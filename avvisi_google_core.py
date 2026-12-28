# -*- coding: utf-8 -*-
"""GLI AVVISI AD APP CHIUSA — il «motore» comune (senza Streamlit): che cosa mandare, a chi, quando, su quali canali e da quale servizio.
ATTENZIONE: questo file esiste in DUE copie identiche: «dispensa/avvisi_google_core.py» e «dispensa-dati/avvisi_google_core.py». Se lo cambi, copialo in tutte e due.

COME FUNZIONA (27/12/2026, richiesta di Leo: dividere gli avvisi fra GitHub e Google e poterli spostare)
• Ogni avviso appartiene a una categoria (CATEGORIE). Per ogni categoria la persona sceglie i canali in Utilità → Avvisi (d["avvisi_scelte"]); chi non ha
  scelto nulla resta con le impostazioni di sempre (campanellino e «Scegli come ricevere gli avvisi»).
• Il capo famiglia sceglie quale servizio la manda (d["avvisi_servizi"] in dispense/admin.json): Google (avvisi_google.gs, ogni 5 minuti) o GitHub
  (promemoria.py, alcune volte al giorno). Gli avvisi previsti PRIMA dello spostamento restano al servizio di prima: niente doppioni e niente buchi.
• Tutti e due usano crea_eventi() con i testi di avvisi_testi.py: lo stesso avviso è uguale da qualunque parte arrivi. Senza Google collegato fa tutto GitHub.
• Google NON riceve la chiave dei documenti né l'archivio: riceve un pacchetto piccolo con i soli messaggi già pronti dei prossimi giorni (testo, ora, destinatario).
  Lo mandano l'app a ogni salvataggio che cambia qualcosa, e GitHub una volta al giorno."""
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
try:
    import avvisi_testi as txt
except Exception:                                                    # come sopra
    txt = None

ROMA = ZoneInfo("Europe/Rome")
GIORNI_AVANTI = 120                     # per quanti giorni si preparano i messaggi: Google continua anche se l'app non viene aperta
INDIETRO_ORE = 6                        # i messaggi appena passati restano nel pacchetto: se il controllo di Google tarda, non si perdono
RITARDO_DOSE_MIN = 90
CANALI = ("telegram", "email", "whatsapp")
CAMPI = {"telegram": "telegram_chat_id", "email": "avviso_email", "whatsapp": "avviso_whatsapp", "sms": "avviso_sms"}      # gli SMS li sa mandare solo GitHub
ORA_MATTINA = 7 * 60                    # gli avvisi senza un'ora scelta
LIMITE_GITHUB_MIN, LIMITE_GOOGLE_EMAIL = 2000, 100          # gratis: minuti al mese (in comune con gli altri progetti dell'account GitHub) ed email al giorno da Google
PUNTUALI = ("dose", "ritardo", "visita", "raccolta")          # su GitHub possono arrivare troppo tardi
CONSUMI = "consumi_avvisi.json"
SOGLIA_CONSUMO = 70                     # per cento: sopra, il controllo ogni due settimane avvisa

# categoria: (icona, nome, quando arriva, sezione del campanellino, gruppo nel pannello, servizio di partenza, solo per il capo famiglia)
CATEGORIE = {
    "dose": ("💊", "Dosi dei medicinali", "all'ora di ogni dose", "salute", "Salute", "google", False),
    "ritardo": ("⏰", "«Dose non registrata»", "90 minuti dopo, se un familiare non ha segnato la dose", "salute", "Salute", "google", True),
    "visita": ("🩺", "Visite mediche", "12, 7 e 1 giorno prima, e 4 ore prima", "salute", "Salute", "google", False),
    "medicine": ("🧴", "Medicinali e ricette in scadenza", "nei giorni prima della scadenza; il lunedì quelli già scaduti", "salute", "Salute", "github", False),
    "scorte": ("📦", "Scorte dei medicinali", "quando una scatola sta per finire", "salute", "Salute", "github", False),
    "controlli": ("🗓️", "Controlli ed esenzioni", "30, 7 e 1 giorno prima, e il giorno stesso", "salute", "Salute", "github", False),
    "prodotti": ("🥫", "Prodotti in scadenza", "30, 14 e 7 giorni prima; il lunedì quelli già scaduti", "dispensa", "Spesa e casa", "google", False),
    "dispensa_fam": ("🏠", "Dispensa di famiglia", "come i prodotti in scadenza", "dispensa", "Spesa e casa", "github", False),
    "casa": ("💶", "Bollette, rate, garanzie e manutenzioni", "nei giorni prima della scadenza, e dopo finché non sono pagate", "casa", "Spesa e casa", "github", False),
    "raccolta": ("♻️", "Raccolta differenziata", "la sera prima, o all'ora scelta in Casa", "casa", "Spesa e casa", "google", False),
    "auto": ("🚗", "Auto, patente e multe", "nei giorni prima della scadenza; il lunedì se è in ritardo", "auto", "Auto e documenti", "github", False),
    "documenti": ("📄", "Documenti personali", "6 mesi e 3 mesi prima; il lunedì quelli già scaduti", "documenti", "Auto e documenti", "github", False),
    "compleanni": ("🎂", "Compleanni", "7 giorni prima, il giorno prima e il giorno stesso", "compleanni", "Famiglia", "github", False),
    "badante": ("👵", "Soldi della badante", "3 giorni prima che finiscano e l'ultimo giorno", "badante", "Famiglia", "github", True),
    "famiglia": ("👨‍👩‍👧", "Riepilogo della famiglia", "ogni mattina, se c'è qualcosa da controllare", "salute", "Famiglia", "github", True),
    "consumi": ("📊", "Consumi dei servizi gratuiti", "ogni due settimane, solo se un servizio si sta esaurendo", "", "Servizi", "google", True),
}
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
    """I canali generali (o del campanellino di una sezione) che hanno anche il loro recapito."""
    c = cfg_sez(d, sez).get("canali") if sez else None
    if not isinstance(c, list):
        c = d.get("avvisi_canali")
        if c is None:
            c = ["telegram"] if d.get("telegram_chat_id") else []
    return [x for x in c if x in CAMPI and str(d.get(CAMPI[x]) or "").strip()]


def programmi_raccolta(d):
    """Il programma della raccolta di ogni casa (quello attivo, se ce n'è più d'uno)."""
    per_casa = {}
    for p in (d.get("casa") or {}).get("raccolta") or []:
        if isinstance(p, dict) and p.get("id"):
            cid = p.get("casa_id") or ""
            if cid not in per_casa or (p.get("attivo") and not per_casa[cid].get("attivo")):
                per_casa[cid] = p
    return per_casa


def ha_giorni_raccolta(p):
    return any((g or {}).get("tipi") for g in (p.get("giorni") or {}).values())


def canali_cat(d, cat):
    """I canali su cui la persona riceve una categoria: quelli scelti in Utilità → Avvisi, altrimenti quelli delle impostazioni di sempre. [] = solo nell'app."""
    if cat == "raccolta" and not any((p.get("avvisi") or {}).get("attivi") for p in programmi_raccolta(d).values()):
        return []                                                      # si accende e si spegne anche dentro il programma della raccolta
    scelte = d.get("avvisi_scelte")
    c = scelte.get(cat) if isinstance(scelte, dict) else None
    if isinstance(c, list):
        return [x for x in c if x in CAMPI and str(d.get(CAMPI[x]) or "").strip()]
    sez = CATEGORIE[cat][3]
    acceso = {"dose": "avvisi_dosi", "ritardo": "avvisi_famiglia_ritardi", "famiglia": "avvisi_famiglia", "casa": "avvisi_casa", "raccolta": "avvisi_casa"}.get(cat)
    if acceso and not d.get(acceso):
        return []
    if cat == "dispensa_fam" and not (d.get("avvisi_famiglia_dispensa") or d.get("avvisi_famiglia_esaurimento")):
        return []
    if cat in ("dose", "ritardo", "famiglia"):                         # da sempre solo sui canali riservati
        return [x for x in canali_di(d) if x in ("telegram", "email")]
    if cat in ("visita", "dispensa_fam", "consumi"):
        return canali_di(d)
    return [] if cfg_sez(d, sez).get("attivo", True) is False else canali_di(d, sez)


def imposta_canali(dd, cat, canali):
    """Salva la scelta di una categoria e tiene d'accordo gli interruttori di sempre, che altre pagine dell'app guardano ancora."""
    canali = [x for x in CAMPI if x in canali]
    casa_prima, raccolta_prima = canali_cat(dd, "casa"), canali_cat(dd, "raccolta")      # hanno lo stesso interruttore generale: l'altra non deve cambiare da sola
    if not isinstance(dd.get("avvisi_scelte"), dict):
        dd["avvisi_scelte"] = {}
    dd["avvisi_scelte"][cat] = canali
    campo = {"dose": "avvisi_dosi", "ritardo": "avvisi_famiglia_ritardi", "famiglia": "avvisi_famiglia", "dispensa_fam": "avvisi_famiglia_dispensa"}.get(cat)
    if campo:
        dd[campo] = bool(canali)
    if cat == "raccolta":
        for p in programmi_raccolta(dd).values():
            if ha_giorni_raccolta(p) or not canali:
                p["avvisi"] = {**(p.get("avvisi") or {}), "attivi": bool(canali)}
        if not canali:
            dd["avvisi_scelte"].pop("raccolta")                        # basta l'interruttore del programma: così si può riaccendere anche da Casa
        dd["avvisi_scelte"].setdefault("casa", casa_prima)
    if cat == "casa" and raccolta_prima:
        dd["avvisi_scelte"].setdefault("raccolta", raccolta_prima)
    if cat in ("casa", "raccolta"):
        dd["avvisi_casa"] = bool(canali_cat(dd, "casa") or canali_cat(dd, "raccolta"))


def togli_canali(dd, spenti):
    """Un canale spento per tutto («Scegli come ricevere gli avvisi») si spegne anche nelle scelte delle singole categorie."""
    for cat, c in list((dd.get("avvisi_scelte") or {}).items()):
        if isinstance(c, list):
            dd["avvisi_scelte"][cat] = [x for x in c if x not in spenti]


# ---------------------------------------------------------------- da quale servizio
def google_collegato(capo):
    c = capo.get("avvisi_google")
    return isinstance(c, dict) and bool(c.get("url"))


def servizio_cat(capo, cat, t=None):
    """«google» o «github» per una categoria (t in millisecondi: per un avviso di quel momento; senza t: adesso)."""
    if not google_collegato(capo):
        return "github"
    tutti = capo.get("avvisi_servizi")
    c = tutti.get(cat) if isinstance(tutti, dict) else None
    base = CATEGORIE[cat][5]
    if not isinstance(c, dict) or c.get("s") not in ("google", "github"):
        return base
    if t is not None and t < (c.get("dal") or 0):
        return c["prima"] if c.get("prima") in ("google", "github") else base
    return c["s"]


def imposta_servizio(dd, cat, servizio, adesso_ms=None):
    prima = servizio_cat(dd, cat)
    if servizio != prima:
        if not isinstance(dd.get("avvisi_servizi"), dict):
            dd["avvisi_servizi"] = {}
        dd["avvisi_servizi"][cat] = {"s": servizio, "dal": int(adesso_ms or time.time() * 1000), "prima": prima}


# ---------------------------------------------------------------- terapie
def dosi_del_giorno(f, giorno, pid=None):
    """[(ora, medicinale, nome del profilo, quantità)] previste quel giorno e NON ancora segnate (né prese né dimenticate)."""
    profili = {p["id"]: p.get("nome", "") for p in f.get("profili") or []}
    nomi = {m["id"]: m.get("nome", "") for m in f.get("medicinali") or []}
    segnate = {**(f.get("registro") or {}), **(f.get("saltate") or {})}
    out = []
    for t in f.get("terapie") or []:
        if pid is not None and t.get("profilo", "p0") != pid:
            continue
        if not txt.terapia_e_giorno(t, giorno):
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
    canali = canali_cat(d, "dose")
    if not canali:
        return []
    f = d.get("farmacia") or {}
    out = []
    for g in giorni:
        for m, dosi in _per_ora(dosi_del_giorno(f, g)).items():
            out.append(_evento("dose", uid, istante(g, m), g.isoformat() + "|" + dosi[0][0], canali, "Promemoria terapia - La nostra dispensa", testo_dosi(d, dosi), 180))
    return out


def persone_famiglia(d_capo, utenti, leggi, con_capo=False):
    """[(nome, farmacia, id profilo)] di chi il capo famiglia controlla: i suoi altri profili (e, se con_capo, anche il suo) e le persone con «Parte della famiglia»."""
    f = d_capo.get("farmacia") or {}
    out = [(p.get("nome", ""), f, p["id"]) for p in (f.get("profili") or [{"id": "p0", "nome": "Io"}])[0 if con_capo else 1:]]
    for u in utenti:
        if u.get("famiglia") and u.get("attivo", True) and u.get("id"):
            fu = leggi(f"dispense/{u['id']}.json").get("farmacia") or {}
            for p in fu.get("profili") or [{"id": "p0", "nome": u.get("nome", "")}]:
                out.append((p.get("nome", "") or u.get("nome", ""), fu, p["id"]))
    return out


def eventi_ritardi(d_capo, persone, giorni):
    canali = canali_cat(d_capo, "ritardo")
    if not canali:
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


def momento_visita(quando, minuti, con_ora):
    """Quando mandare l'avviso. Quello di poche ore prima non deve svegliare di notte: mai prima delle 7, se resta almeno un'ora; senza orario di visita, alle 8."""
    t = quando - timedelta(minutes=minuti)
    if minuti >= 1440 or minuti <= 0:
        return t
    if not con_ora:
        return istante(quando.date(), 8 * 60)
    if t < istante(quando.date(), ORA_MATTINA):
        return max(t, min(istante(quando.date(), ORA_MATTINA), quando - timedelta(minutes=60)))
    return t


def eventi_visite(uid, d, adesso, fino):
    canali = canali_cat(d, "visita")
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
        momenti = [(momento_visita(quando, m, bool(v.get("ora"))), str(m)) for m in sorted({max(0, int(szc.sz_num(x) or 0)) for x in cfg.get("anticipi") or []}, reverse=True)]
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
    canali = canali_cat(d, "raccolta")
    casa = d.get("casa") or {}
    if not canali:
        return []
    per_casa = programmi_raccolta(d)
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


# ---------------------------------------------------------------- gli avvisi da una volta al giorno (all'ora del campanellino, o al mattino)
def ora_cat(d, cat):
    m = minuti_di(cfg_sez(d, CATEGORIE[cat][3]).get("ora"))
    return ORA_MATTINA if m is None else m


def _giornalieri(uid, d, cat, giorni, oggetto, testo_del):
    """Un avviso al giorno per i giorni in cui testo_del(giorno) ha qualcosa da dire. Se il servizio tarda vale fino alle 22 (almeno 3 ore, al massimo 12)."""
    canali = canali_cat(d, cat)
    if not canali:
        return []
    m = ora_cat(d, cat)
    limite = max(180, min(720, 22 * 60 - m))
    out = []
    for g in giorni:
        testo = testo_del(g)
        if testo:
            out.append(_evento(cat, uid, istante(g, m), g.isoformat(), canali, oggetto, testo, limite))
    return out


def _scadenze(d, sezione):
    def testo(g):
        a, b, docs = txt.raccogli(d, g, (sezione,))
        return txt.testo_lungo(d, g, a, b, docs) if a or b or docs else ""
    return testo


def _casa(d):
    def testo(g):
        garanzie, manut = txt.raccogli_casa(d, g)
        bollette, spese = txt.raccogli_bollette(d, g), txt.raccogli_spese_amm(d, g)
        return txt.testo_casa(g, garanzie, manut, bollette, spese) if garanzie or manut or bollette or spese else ""
    return testo


def _controlli(d, auto):
    def testo(g):
        voci = [c for c in txt.raccogli_controlli(d, g) if txt._e_auto(c) == auto]
        return txt.testo_controlli(g, voci) if voci else ""
    return testo


def _scorte(d):
    def testo(g):
        voci = txt.raccogli_scorte(d, g)
        return txt.testo_scorte(g, voci) if voci else ""
    return testo


def _compleanni(d):
    def testo(g):
        voci = txt.raccogli_compleanni(d, g)
        return txt.testo_compleanni(g, voci) if voci else ""
    return testo


def _badante(d):
    b = d.get("badante")
    if not isinstance(b, dict) or not txt._bdt_inizio(b):
        return lambda g: ""

    def testo(g):
        saldo, fine = txt.calcolo_badante(b, g)
        if saldo < 0:
            return "👵 Badante: i soldi consegnati sono finiti. Devi darne altri."
        if fine is None or (fine - g).days not in set(txt._giorni_sez(d, "badante", (3, 0))):
            return ""
        n = (fine - g).days
        return ("👵 Badante: OGGI è l'ultimo giorno coperto dai soldi consegnati." if n == 0
                else f"👵 Badante: i soldi bastano ancora {n} giorni (fino al {fine.strftime('%d/%m/%Y')}). Preparati a consegnarne altri.")
    return testo


def _dispensa_fam(d, leggi):
    scad, esaur = d.get("avvisi_famiglia_dispensa"), bool(d.get("avvisi_famiglia_esaurimento"))
    d_fam = leggi("famiglia/dispensa.json") if canali_cat(d, "dispensa_fam") else {}

    def testo(g):
        a, b, e = txt.raccogli_famiglia(d_fam, g, esaur)
        if not scad:
            a, b = [], []
        return txt.testo_famiglia_dispensa(g, a, b, e) if a or b or e else ""
    return testo if d_fam.get("articoli") else (lambda g: "")


def _famiglia(d, persone):
    def testo(g):
        t, n = txt.riepilogo_famiglia(persone, g, bool(d.get("telegram_privacy")))
        return t if n else ""
    return testo


# ---------------------------------------------------------------- consumi dei servizi gratuiti
def giorno_consumi(g):
    """Il controllo dei consumi: un lunedì sì e uno no."""
    return g.weekday() == 0 and (g.toordinal() // 7) % 2 == 0


def valuta_consumi(oggi, cons=None, email_giorno=0):
    """Quanto si sta usando: minuti di GitHub di VitaMemo questo mese (misurati da promemoria.py) e previsti a fine mese; email di Google nel giorno più pieno.
    Il totale dell'account GitHub, con gli altri progetti, da qui non si può leggere."""
    cons = cons if isinstance(cons, dict) and cons.get("mese") == oggi.strftime("%Y-%m") else {}
    minuti, letto = cons.get("minuti"), data_di(cons.get("letto"))
    giorni_mese = ((oggi.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)).day
    previsti = round(minuti / letto.day * giorni_mese) if minuti is not None and letto and letto.day >= 5 else None      # nei primi giorni del mese la previsione non vale niente
    return {"minuti": minuti, "avvii": cons.get("avvii"), "letto": letto, "previsti": previsti, "email": email_giorno,
            "github_pct": None if minuti is None else round(100 * max(minuti, previsti or 0) / LIMITE_GITHUB_MIN), "google_pct": round(100 * email_giorno / LIMITE_GOOGLE_EMAIL)}


def email_al_giorno(eventi):
    """{giorno: quante email} dei messaggi preparati per Google."""
    n = {}
    for e in eventi:
        if "email" in e["c"]:
            g = datetime.fromtimestamp(e["t"] / 1000, ROMA).date()
            n[g] = n.get(g, 0) + 1
    return n


def _consumi(leggi, oggi, eventi_google):
    def testo(g):
        if not giorno_consumi(g):
            return ""
        c = valuta_consumi(oggi, leggi(CONSUMI), max(email_al_giorno(eventi_google).values(), default=0))
        righe = []
        if (c["github_pct"] or 0) >= SOGLIA_CONSUMO:
            righe.append(f"• GitHub: VitaMemo ha usato {c['minuti']} minuti questo mese, su {LIMITE_GITHUB_MIN} gratuiti" + (f". A questo ritmo a fine mese saranno circa {c['previsti']}" if c["previsti"] else "") + ". Sposta su Google qualche avviso.")
        if (c["google_pct"] or 0) >= SOGLIA_CONSUMO:
            righe.append(f"• Google: fino a {c['email']} email in un giorno, su {LIMITE_GOOGLE_EMAIL} gratuite. Sposta su GitHub qualche avviso o spegni qualche email.")
        return "\n".join(["📊 VitaMemo: un servizio gratuito si sta esaurendo", ""] + righe + ["", "Apri l'app: Utilità → Avvisi."]) if righe else ""
    return testo


# ---------------------------------------------------------------- tutti gli avvisi di un periodo
def _evento(tipo, uid, t, chiave, canali, oggetto, testo, limite_min):
    """k = chiave unica (Google la ricorda: lo stesso avviso parte una volta sola); s = dopo quanti minuti di ritardo non serve più mandarlo.
    L'apostrofo diventa quello tipografico: CallMeBot (WhatsApp) toglie quello semplice e si leggeva «lapp», «dellemail»."""
    return {"k": f"{tipo}|{uid}|{chiave}", "t": epoca(t), "s": int(limite_min), "u": uid, "c": list(canali), "o": oggetto, "x": testo.replace("'", "’")[:3800]}


def crea_eventi(leggi, da, fino, adesso, chi=None):
    """Tutti gli avvisi fra «da» e «fino», in ordine di ora: ([evento…], {persona: dati}). chi = «google» o «github»: solo quelli del servizio.
    `leggi(percorso)` restituisce i dati aperti di un file (dispense/admin.json, utenti.json…)."""
    elenco = [(da - timedelta(days=1)).date() + timedelta(days=i) for i in range((fino.date() - da.date()).days + 3)]
    utenti = [u for u in leggi("utenti.json").get("utenti") or [] if isinstance(u, dict) and u.get("id")]
    bloccati = {u["id"] for u in utenti if not u.get("attivo", True)}
    capo = leggi("dispense/admin.json")
    persone = [("admin", capo)] if "admin" not in bloccati else []
    persone += [(u["id"], leggi(f"dispense/{u['id']}.json")) for u in utenti if u["id"] not in bloccati and u["id"] != "admin"]
    membri = {"admin"} | {u["id"] for u in utenti if u.get("famiglia")}
    a, z = epoca(da), epoca(fino)
    serve = lambda cat: chi is None or chi in (servizio_cat(capo, cat, a), servizio_cat(capo, cat, z))
    eventi = []
    for uid, d in persone:
        e_capo, scad = uid == "admin", "Promemoria scadenze - La nostra dispensa"
        fonti = {
            "dose": lambda: eventi_dosi(uid, d, elenco),
            "ritardo": lambda: eventi_ritardi(d, persone_famiglia(d, utenti, leggi), elenco) if e_capo else [],
            "visita": lambda: eventi_visite(uid, d, adesso, fino),
            "raccolta": lambda: eventi_raccolta(uid, d, elenco),
            "prodotti": lambda: _giornalieri(uid, d, "prodotti", elenco, scad, _scadenze(d, "dispensa")),
            "medicine": lambda: _giornalieri(uid, d, "medicine", elenco, scad, _scadenze(d, "salute")),
            "documenti": lambda: _giornalieri(uid, d, "documenti", elenco, scad, _scadenze(d, "documenti")),
            "scorte": lambda: _giornalieri(uid, d, "scorte", elenco, "Scorte dei medicinali - La nostra dispensa", _scorte(d)),
            "controlli": lambda: _giornalieri(uid, d, "controlli", elenco, "Controlli periodici - La nostra dispensa", _controlli(d, False)),
            "auto": lambda: _giornalieri(uid, d, "auto", elenco, "Auto - La nostra dispensa", _controlli(d, True)),
            "casa": lambda: _giornalieri(uid, d, "casa", elenco, "Casa - La nostra dispensa", _casa(d)),
            "compleanni": lambda: _giornalieri(uid, d, "compleanni", elenco, "Compleanni - La nostra dispensa", _compleanni(d)),
            "badante": lambda: _giornalieri(uid, d, "badante", elenco, "Badante - La nostra dispensa", _badante(d)),
            "dispensa_fam": lambda: _giornalieri(uid, d, "dispensa_fam", elenco, "Dispensa di famiglia - La nostra dispensa", _dispensa_fam(d, leggi)) if uid in membri else [],
            "famiglia": lambda: _giornalieri(uid, d, "famiglia", elenco, "Riepilogo famiglia - La nostra dispensa",
                                             _famiglia(d, persone_famiglia(d, utenti, leggi, True))) if e_capo else [],
        }
        for cat, fonte in fonti.items():
            if serve(cat):
                eventi += [e for e in fonte() if a <= e["t"] <= z and chi in (None, servizio_cat(capo, cat, e["t"]))]
    if "admin" not in bloccati and serve("consumi"):
        # quante email fa partire Google in un giorno si sa solo quando prepara lui il pacchetto
        eventi += [e for e in _giornalieri("admin", capo, "consumi", elenco, "VitaMemo: consumi degli avvisi", _consumi(leggi, adesso.date(), eventi if chi == "google" else []))
                   if a <= e["t"] <= z and chi in (None, servizio_cat(capo, "consumi", e["t"]))]
    return sorted(eventi, key=lambda e: (e["t"], e["k"])), dict(persone)


def recapiti(d):
    return {"telegram": str(d.get("telegram_chat_id") or "").strip(), "email": str(d.get("avviso_email") or "").strip(),
            "whatsapp": str(d.get("avviso_whatsapp") or "").strip(), "chiave_wa": str(d.get("avviso_whatsapp_chiave") or "").strip()}


def eventi_prova(uid, d, adesso):
    """«📨 Mandami un messaggio di prova» chiesto nell'app nelle ultime 3 ore: se Google è collegato lo manda lui, entro 5 minuti."""
    rich = d.get("avviso_prova")
    try:
        quando = datetime.fromisoformat(str(rich["quando"])[:16]) if isinstance(rich, dict) and rich.get("id") else None
    except (KeyError, ValueError):
        quando = None
    canali = canali_di(d)
    if quando is None or not canali or not timedelta(0) <= adesso - quando + timedelta(minutes=1) <= timedelta(hours=3):
        return []
    return [_evento("prova", uid, quando, rich["id"], canali, "Prova riuscita - VitaMemo", "✅ Prova riuscita! Qui ricevi gli avvisi di VitaMemo. Se stai leggendo questo messaggio, questo canale funziona.", 180)]


# ---------------------------------------------------------------- il pacchetto per Google
def crea_pacchetto(leggi, adesso=None, creato=None, giorni=GIORNI_AVANTI):
    """Il file piccolo per Google: solo i messaggi delle categorie assegnate a lui, già pronti."""
    adesso = adesso or adesso_roma()
    da, fino = adesso - timedelta(hours=INDIETRO_ORE), adesso + timedelta(days=giorni)
    eventi, persone = crea_eventi(leggi, da, fino, adesso, "google")
    for uid, d in persone.items():
        eventi += eventi_prova(uid, d, adesso)
    for e in eventi:
        e["c"] = [c for c in e["c"] if c in CANALI]
    eventi = sorted((e for e in eventi if e["c"]), key=lambda e: (e["t"], e["k"]))
    gente = {uid: recapiti(persone.get(uid) or {}) for uid in {"admin"} | {e["u"] for e in eventi}}
    return {"v": 1, "creato": creato or int(time.time() * 1000), "fino": epoca(fino), "guardia_dal": GUARDIA_DAL, "gente": gente, "eventi": eventi}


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
