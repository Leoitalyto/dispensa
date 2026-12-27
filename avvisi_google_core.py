# -*- coding: utf-8 -*-
"""AVVISI A ORA PRECISA SU GOOGLE — il «motore» comune (senza Streamlit).
ATTENZIONE: questo file esiste in DUE copie identiche: «dispensa/avvisi_google_core.py» e «dispensa-dati/avvisi_google_core.py». Se lo cambi, copialo in tutte e due.

COME FUNZIONA (27/12/2026, richiesta di Leo: dividere gli avvisi fra GitHub e Google)
• Google (programma avvisi_google.gs, ogni 5 minuti) manda gli avvisi a ORA PRECISA: dosi, «Dose non registrata», visite mediche, raccolta differenziata,
  prodotti della dispensa se per loro è stata scelta un'ora col campanellino.
• GitHub (promemoria.py) manda tutti gli altri, quelli da una volta al giorno. Quando Google è attivo GitHub salta quelli qui sopra: niente doppioni.
• Google NON riceve la chiave dei documenti né l'archivio: riceve un pacchetto piccolo con i soli messaggi già pronti dei prossimi giorni (testo, ora, destinatario).
  Lo mandano l'app a ogni salvataggio che cambia qualcosa, e GitHub una volta al giorno.
Le regole (testi, giorni, terapie a intervalli, pause) sono le stesse di promemoria.py: prova_avvisi_google.py controlla che diano gli stessi avvisi."""
import calendar
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

try:
    import scadenziario_core as szc
except Exception:                                                    # nell'app lo mette avvisi_google.py
    szc = None

ROMA = ZoneInfo("Europe/Rome")
GIORNI_AVANTI = 120                     # per quanti giorni si preparano i messaggi: Google continua anche se l'app non viene aperta
INDIETRO_ORE = 6                        # i messaggi appena passati restano nel pacchetto: se il controllo di Google tarda, non si perdono
RITARDO_DOSE_MIN = 90
SOGLIE = (60, 30, 14, 7, 1, 0)
CANALI = ("telegram", "email", "whatsapp")
URL_BUONO = re.compile(r"https://script\.google\.com/macros/(?:u/\d+/)?s/[A-Za-z0-9_\-]{20,}/exec")
GUARDIA_DAL = "2027-01-02"              # i minuti gratuiti di GitHub ripartono l'1/1/2027: prima il guardiano non deve dare l'allarme


# ---------------------------------------------------------------- piccoli strumenti (stesse regole di promemoria.py)
def data_di(iso):
    try:
        return date.fromisoformat(str(iso)[:10]) if iso else None
    except ValueError:
        return None


def minuti_di(ora):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", str(ora or "").strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def istante(giorno, minuti):
    return datetime(giorno.year, giorno.month, giorno.day) + timedelta(minutes=minuti)


def epoca(dt):
    """Millisecondi (come li usa Google) di un'ora italiana, ora legale compresa."""
    return int(dt.replace(tzinfo=ROMA).timestamp() * 1000)


def adesso_roma():
    return datetime.now(ROMA).replace(tzinfo=None)


def cfg_sez(d, sez):
    a = d.get("avvisi_sezioni")
    c = a.get(sez) if isinstance(a, dict) else None
    return c if isinstance(c, dict) else {}


def canali_di(d, sez=None):
    c = cfg_sez(d, sez).get("canali") if sez else None
    if not isinstance(c, list):
        c = d.get("avvisi_canali")
        if c is None:
            c = ["telegram"] if d.get("telegram_chat_id") else []
    campo = {"telegram": "telegram_chat_id", "email": "avviso_email", "whatsapp": "avviso_whatsapp"}
    return [x for x in c if x in CANALI and str(d.get(campo[x]) or "").strip()]


def dispensa_a_ora(d):
    """I prodotti della dispensa passano a Google solo se la persona ha scelto un'ora; senza ora restano nel messaggio del mattino di GitHub."""
    c = cfg_sez(d, "dispensa")
    return c.get("attivo", True) is not False and minuti_di(c.get("ora")) is not None


# ---------------------------------------------------------------- terapie
def _piu_mesi(d, n):
    m = d.month - 1 + n
    a, m = d.year + m // 12, m % 12 + 1
    return date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def terapia_e_giorno(t, d):
    if any(str(p.get("dal") or "") <= d.isoformat() < str(p.get("al") or "") for p in t.get("pause") or []):
        return False
    iv = t.get("intervallo")
    ogni = 0
    if isinstance(iv, dict) and iv.get("tipo") in ("giorni", "settimane", "mesi"):
        try:
            ogni = int(float(str(iv.get("ogni")).replace(",", ".")))
        except (TypeError, ValueError):
            ogni = 0
    if ogni < 1:
        return d.weekday() in (t.get("giorni") or [])
    prima = data_di(t.get("inizio"))
    if prima is None or d < prima:
        return False
    if iv["tipo"] == "giorni":
        return (d - prima).days % ogni == 0
    if iv["tipo"] == "settimane":
        return (d - prima).days % (7 * ogni) == 0
    m = (d.year - prima.year) * 12 + d.month - prima.month
    return m % ogni == 0 and d == _piu_mesi(prima, m)


def dosi_del_giorno(f, giorno, pid=None):
    """[(ora, medicinale, nome del profilo, quantità)] previste quel giorno e NON ancora segnate (né prese né dimenticate)."""
    profili = {p["id"]: p.get("nome", "") for p in f.get("profili") or []}
    nomi = {m["id"]: m.get("nome", "") for m in f.get("medicinali") or []}
    segnate = {**(f.get("registro") or {}), **(f.get("saltate") or {})}
    out = []
    for t in f.get("terapie") or []:
        if pid is not None and t.get("profilo", "p0") != pid:
            continue
        if not terapia_e_giorno(t, giorno):
            continue
        da, a = data_di(t.get("inizio")), data_di(t.get("fine"))
        if (da and giorno < da) or (a and giorno > a):
            continue
        if t.get("stato") == "sospesa":
            dal = data_di(t.get("stato_dal"))
            if dal is None or giorno >= dal:
                continue
        for ora in t.get("orari") or []:
            if minuti_di(ora) is None or f"{t.get('id')}|{giorno.isoformat()}|{ora}" in segnate:
                continue
            out.append((ora, nomi.get(t.get("med"), t.get("nome_med", "Medicinale")), profili.get(t.get("profilo", "p0"), ""), t.get("quantita", "") or ""))
    return sorted(out)


def testo_dosi(d, dosi):
    privacy = bool(d.get("telegram_privacy"))
    righe = [f"⏰ Promemoria terapia – ore {dosi[0][0]}"]
    for ora, nome, profilo, quantita in dosi:
        extra = f" ({profilo})" if profilo else ""
        if privacy:
            righe.append(f"• 💊 Terapia{extra} delle {ora}")
        else:
            righe.append(f"• 💊 {nome}{extra}" + (f" – {quantita}" if quantita else "") + f" – ore {ora}")
    return "\n".join(righe + ["", "Quando l'hai presa, segnalala in Salute nell'app (scheda Terapie)."])


def _per_ora(dosi):
    g = {}
    for x in dosi:
        g.setdefault(minuti_di(x[0]), []).append(x)
    return g


def eventi_dosi(uid, d, giorni):
    canali = [c for c in canali_di(d) if c in ("telegram", "email")]
    if not d.get("avvisi_dosi") or not canali:
        return []
    f = d.get("farmacia") or {}
    out = []
    for g in giorni:
        for m, dosi in _per_ora(dosi_del_giorno(f, g)).items():
            out.append(_evento("dose", uid, istante(g, m), g.isoformat() + "|" + dosi[0][0], canali, "Promemoria terapia - La nostra dispensa", testo_dosi(d, dosi), 180))
    return out


def persone_famiglia(d_capo, utenti, leggi):
    """[(nome, farmacia, id profilo)] di chi il capo famiglia controlla: i suoi altri profili e le persone con «Parte della famiglia»."""
    f = d_capo.get("farmacia") or {}
    out = [(p.get("nome", ""), f, p["id"]) for p in (f.get("profili") or [])[1:]]
    for u in utenti:
        if u.get("famiglia") and u.get("attivo", True) and u.get("id"):
            fu = leggi(f"dispense/{u['id']}.json").get("farmacia") or {}
            for p in fu.get("profili") or [{"id": "p0", "nome": u.get("nome", "")}]:
                out.append((p.get("nome", "") or u.get("nome", ""), fu, p["id"]))
    return out


def eventi_ritardi(d_capo, persone, giorni):
    canali = [c for c in canali_di(d_capo) if c in ("telegram", "email")]
    if not d_capo.get("avvisi_famiglia_ritardi") or not canali:
        return []
    privacy = bool(d_capo.get("telegram_privacy"))
    out = []
    for g in giorni:
        per_ora = {}
        for nome, f, pid in persone:
            for ora, med, _, _ in dosi_del_giorno(f, g, pid):
                per_ora.setdefault(minuti_di(ora), []).append((ora, nome, med))
        for m, righe in per_ora.items():
            testo = ["⏰ Dose non registrata"]
            for ora, nome, med in sorted(righe):
                testo.append(f"• {nome}: la dose delle {ora}" + ("" if privacy else f" ({med})") + " non risulta ancora registrata")
            testo += ["", "Può essersela dimenticata, oppure averla presa senza segnarla."]
            out.append(_evento("ritardo", "admin", istante(g, m + RITARDO_DOSE_MIN), g.isoformat() + "|" + righe[0][0], canali,
                               "Dose non registrata - La nostra dispensa", "\n".join(testo), 360))
    return out


# ---------------------------------------------------------------- visite mediche (l'unica parte dello Scadenziario che manda messaggi: Leo, 27/12/2026)
def e_visita(v):
    return v.get("categoria") == "visite" and v.get("sezione") == "salute" and not v.get("personale")


def testo_visita(v, quando):
    g = (v["data"] - quando.date()).days
    q = "oggi" if g == 0 else "domani" if g == 1 else f"tra {g} giorni"
    righe = ["⏰ Promemoria visita", v["titolo"], f"📅 {v['data'].strftime('%d/%m/%Y')}" + (f" alle {v['ora']}" if v.get("ora") else "") + f" ({q})"]
    if v.get("descrizione"):
        righe.append(v["descrizione"][:200])
    return "\n".join(righe)


def eventi_visite(uid, d, adesso, fino):
    canali = canali_di(d)
    if szc is None or not canali:
        return []
    sz = d["scadenziario"] if isinstance(d.get("scadenziario"), dict) else szc.sz_migra(dict(d))
    ora_avv = (sz.get("impostazioni") or {}).get("ora_avvisi") or "09:00"
    out = []
    for v in szc.sz_raccogli(d, adesso, solo_aperte=True):
        if not e_visita(v):
            continue
        cfg = szc.sz_cfg_avvisi(sz, v)
        if not cfg.get("attivi", True):
            continue
        quando = szc.sz_quando(v["data"], v.get("ora"), ora_avv)
        base = f"{v['chiave']}|{quando.isoformat(timespec='minutes')}"
        momenti = [(quando - timedelta(minutes=m), str(m)) for m in sorted({max(0, int(szc.sz_num(x) or 0)) for x in cfg.get("anticipi") or []}, reverse=True)]
        try:
            momenti += [(datetime.fromisoformat(str(cfg["rinvio_al"])[:16]), "rinvio")] if cfg.get("rinvio_al") else []
        except ValueError:
            pass
        for t, nome in momenti:
            if t > fino or (cfg.get("silenzio_fino") and str(cfg["silenzio_fino"])[:10] >= t.date().isoformat()):
                continue
            fine_utile = quando if v.get("ora") else istante(v["data"], 20 * 60)                      # dopo la visita il promemoria non serve più
            limite = max(10, min(720, int((fine_utile - t).total_seconds() // 60)))
            out.append(_evento("visita", uid, t, f"{base}|{nome}", canali, "Promemoria visita - VitaMemo", testo_visita(v, t), limite))
    return out


# ---------------------------------------------------------------- raccolta differenziata e ingombranti
GIORNI_IT = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
COLORI_EMOJI = {"verde": "🟢", "blu": "🔵", "giallo": "🟡", "rosso": "🔴", "arancione": "🟠", "viola": "🟣", "marrone": "🟤", "grigio": "🔘", "bianco": "⚪", "nero": "⚫"}
COLORI_RIFIUTI = {"Organico": "marrone", "Indifferenziato": "verde", "Carta": "giallo", "Vetro": "blu", "Plastica": "rosso", "Metalli": "grigio"}
AVVISI_RACCOLTA = {"attivi": False, "sera": True, "ora_sera": "20:00", "mattina": False, "ora_mattina": "07:00", "secondo": False, "ora_secondo": "21:30", "tipi_spenti": []}


def _icona_rifiuto(tipo, colori):
    nome = (colori or {}).get(tipo)
    return COLORI_EMOJI[nome if nome in COLORI_EMOJI else COLORI_RIFIUTI.get(tipo, "viola")]


def _piano(programma, eccezioni, giorno):
    for e in eccezioni:
        if e.get("data") == giorno.isoformat():
            return ([] if e.get("nessuna") else list(e.get("tipi") or [])), e.get("nota") or ""
    g = (programma.get("giorni") or {}).get(str(giorno.weekday())) or {}
    return ([] if g.get("nessuna") else list(g.get("tipi") or [])), g.get("nota") or ""


def eventi_raccolta(uid, d, giorni):
    canali = canali_di(d, "casa")
    casa = d.get("casa") or {}
    if not d.get("avvisi_casa") or cfg_sez(d, "casa").get("attivo", True) is False or not canali:
        return []
    per_casa = {}
    for p in casa.get("raccolta") or []:
        if isinstance(p, dict) and p.get("id"):
            cid = p.get("casa_id") or ""
            if cid not in per_casa or (p.get("attivo") and not per_casa[cid].get("attivo")):
                per_casa[cid] = p
    eccezioni = [e for e in casa.get("raccolta_ecc") or [] if isinstance(e, dict)]
    ingombranti = [m for m in casa.get("ingombranti") or [] if isinstance(m, dict) and m.get("prossimo_ritiro")]
    case = {x.get("id"): x.get("nome") or "Seconda casa" for x in casa.get("case") or [] if isinstance(x, dict) and x.get("id")}
    out = []
    for cid, p in per_casa.items():
        av = {**AVVISI_RACCOLTA, **(p.get("avvisi") or {})}
        if not av.get("attivi"):
            continue
        spenti = set(av.get("tipi_spenti") or [])
        ecc = [e for e in eccezioni if (e.get("programma_id") or p["id"]) == p["id"] and (e.get("casa_id") or "") == cid]
        casa_n = f" ({case.get(cid, 'altra casa') if cid else 'Casa principale'})" if case else ""
        for oggi in giorni:
            for chiave, dopo, intro in (("sera", 1, "Domani"), ("mattina", 0, "Oggi"), ("secondo", 1, "⏰ Promemoria: domani")):
                m = minuti_di(av.get("ora_" + chiave))
                if not av.get(chiave) or m is None:
                    continue
                giorno = oggi + timedelta(days=dopo)
                tipi, nota = _piano(p, ecc, giorno)
                tipi = [t for t in tipi if t not in spenti]
                righe = [f"• {_icona_rifiuto(t, p.get('colori'))} {t}" for t in tipi] + ([f"({nota})"] if tipi and nota else [])
                righe += [f"🛋️ Ritiro ingombranti prenotato: {x.get('nome', '')}" + (f" – {x['orari']}" if x.get("orari") else "")
                          for x in ingombranti if (x.get("casa_id") or "") == cid and x.get("prossimo_ritiro") == giorno.isoformat()]
                if not righe:
                    continue
                quale = f"{GIORNI_IT[giorno.weekday()]} {giorno.strftime('%d/%m')}"
                testo = (f"♻️ {intro}, {quale}{casa_n}, si ritira:\n" + "\n".join(righe) + "\nRicordati di esporre.") if chiave == "secondo" \
                    else f"♻️ Raccolta differenziata{casa_n} – {intro}, {quale}:\n" + "\n".join(righe)
                out.append(_evento("raccolta", uid, istante(oggi, m), f"{cid}|{chiave}|{oggi.isoformat()}", canali, "Raccolta differenziata - La nostra dispensa", testo, 180))
    return out


# ---------------------------------------------------------------- prodotti della dispensa, all'ora scelta
def _quando(g):
    return f"scaduto da {-g} giorni" if g < 0 else "scade OGGI" if g == 0 else "scade domani" if g == 1 else f"scade tra {g} giorni"


def eventi_prodotti(uid, d, giorni):
    canali = canali_di(d, "dispensa")
    if not dispensa_a_ora(d) or not canali:
        return []
    c = cfg_sez(d, "dispensa")
    m = minuti_di(c.get("ora"))
    soglie = {int(x) for x in c["giorni"] if isinstance(x, (int, float)) and 0 <= int(x) <= 400} if isinstance(c.get("giorni"), list) else set()
    soglie = soglie or set(SOGLIE)
    voci = sorted(((s, r.get("nome", "Prodotto")) for r in d.get("articoli") or [] for s in [data_di(r.get("scadenza"))] if s), key=lambda x: x[0])
    out = []
    for g in giorni:
        riga = lambda s, n: f"• 🥫 {n} – {_quando((s - g).days)} ({s.strftime('%d/%m/%Y')})"
        pros = [riga(s, n) for s, n in voci if (s - g).days in soglie]
        gia = [riga(s, n) for s, n in voci if s < g] if g.weekday() == 0 else []
        if not pros and not gia:
            continue
        testo = [f"🔔 Promemoria scadenze del {g.strftime('%d/%m/%Y')}"]
        testo += ["", "⚠️ In scadenza:"] + pros if pros else []
        testo += ["", "⚫ Già scaduti (da buttare o controllare):"] + gia if gia else []
        out.append(_evento("prodotti", uid, istante(g, m), g.isoformat(), canali, "Promemoria scadenze - La nostra dispensa", "\n".join(testo), 180))
    return out


# ---------------------------------------------------------------- il pacchetto
def _evento(tipo, uid, t, chiave, canali, oggetto, testo, limite_min):
    """k = chiave unica (Google la ricorda: lo stesso avviso parte una volta sola); s = dopo quanti minuti di ritardo non serve più mandarlo."""
    return {"k": f"{tipo}|{uid}|{chiave}", "t": epoca(t), "s": int(limite_min), "u": uid, "c": list(canali), "o": oggetto, "x": testo[:3800]}


def crea_pacchetto(leggi, adesso=None, creato=None, giorni=GIORNI_AVANTI):
    """Il file piccolo per Google. `leggi(percorso)` restituisce i dati aperti di un file (dispense/admin.json, utenti.json…)."""
    adesso = adesso or adesso_roma()
    da, fino = adesso - timedelta(hours=INDIETRO_ORE), adesso + timedelta(days=giorni)
    elenco = [(da - timedelta(days=1)).date() + timedelta(days=i) for i in range(giorni + 3)]
    utenti = [u for u in leggi("utenti.json").get("utenti") or [] if isinstance(u, dict) and u.get("id")]
    bloccati = {u["id"] for u in utenti if not u.get("attivo", True)}
    capo = leggi("dispense/admin.json")
    persone = [("admin", capo)] if "admin" not in bloccati else []
    persone += [(u["id"], leggi(f"dispense/{u['id']}.json")) for u in utenti if u["id"] not in bloccati and u["id"] != "admin"]
    eventi, gente = [], {}
    for uid, d in persone:
        miei = eventi_dosi(uid, d, elenco) + eventi_visite(uid, d, adesso, fino) + eventi_raccolta(uid, d, elenco) + eventi_prodotti(uid, d, elenco)
        if uid == "admin":
            miei += eventi_ritardi(d, persone_famiglia(d, utenti, leggi), elenco)
        if miei or uid == "admin":
            gente[uid] = {"telegram": str(d.get("telegram_chat_id") or "").strip(), "email": str(d.get("avviso_email") or "").strip(),
                          "whatsapp": str(d.get("avviso_whatsapp") or "").strip(), "chiave_wa": str(d.get("avviso_whatsapp_chiave") or "").strip()}
        eventi += miei
    a, z = epoca(da), epoca(fino)
    eventi = sorted((e for e in eventi if a <= e["t"] <= z), key=lambda e: (e["t"], e["k"]))
    return {"v": 1, "creato": creato or int(time.time() * 1000), "fino": z, "guardia_dal": GUARDIA_DAL, "gente": gente, "eventi": eventi}


def impronta(p):
    """Per non rimandare lo stesso pacchetto a ogni salvataggio: cambia solo se cambiano i messaggi futuri o i destinatari."""
    import hashlib
    oggi = int(time.time() // 86400)
    return hashlib.sha256(json.dumps([oggi, p["gente"], p["eventi"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def url_valido(url):
    return bool(URL_BUONO.fullmatch(str(url or "").strip()))


def chiama(cfg, azione, attesa=40, **altro):
    """Manda una richiesta al programma di Google. Ritorna la sua risposta (dict); in caso di problemi {"ok": False, "errore": …}. Non solleva mai errori."""
    if not url_valido((cfg or {}).get("url")):
        return {"ok": False, "errore": "indirizzo non valido"}
    corpo = json.dumps({"segreto": cfg.get("segreto"), "azione": azione, **altro}, ensure_ascii=False).encode("utf-8")
    try:
        # Google risponde con un rinvio a un altro indirizzo: urllib lo segue da solo
        with urllib.request.urlopen(urllib.request.Request(cfg["url"].strip(), corpo, {"Content-Type": "application/json; charset=utf-8", "User-Agent": "VitaMemo/1.0"}), timeout=attesa) as r:
            testo = r.read(200000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:                               # 401/403: accesso non «Chiunque» o autorizzazione mancante
        return {"ok": False, "errore": "pagina" if e.code in (401, 403) else f"risposta {e.code}"}
    except Exception as e:
        return {"ok": False, "errore": type(e).__name__}
    try:
        j = json.loads(testo)
        return j if isinstance(j, dict) else {"ok": False, "errore": "risposta non riconosciuta"}
    except ValueError:                                                # una pagina (accesso o errore) invece della risposta del programma
        return {"ok": False, "errore": "pagina"}


def google_vivo(risposta, adesso_ms=None, minuti=60):
    """Vero se il programma di Google ha risposto e il suo controllo automatico è girato da poco."""
    g = (risposta or {}).get("ultimo_giro") or 0
    return bool((risposta or {}).get("ok")) and (adesso_ms or time.time() * 1000) - g < minuti * 60000
