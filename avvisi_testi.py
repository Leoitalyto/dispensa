# -*- coding: utf-8 -*-
"""I TESTI DEGLI AVVISI — che cosa c'è da ricordare in un certo giorno e con quali parole (senza Streamlit, senza invii).
ATTENZIONE: questo file esiste in DUE copie identiche: «dispensa/avvisi_testi.py» e «dispensa-dati/avvisi_testi.py». Se lo cambi, copialo in tutte e due.

Fino al 27/12/2026 queste funzioni stavano dentro promemoria.py e le usava solo GitHub. Ora le usa avvisi_google_core.py, così ogni avviso si può mandare
sia da GitHub sia da Google con lo stesso testo. Tutte le funzioni ricevono i dati e il giorno: non leggono file."""
import calendar
import re
from datetime import date, timedelta

SOGLIE = (60, 30, 14, 7, 1, 0)          # medicinali e garanzie: giorni mancanti alla scadenza in cui arriva un messaggio
SOGLIE_PRODOTTI = (30, 14, 7)            # prodotti della dispensa (Leo, 27/12/2026); i già scaduti ogni lunedì
SOGLIE_PRESC = (14, 7, 3, 1, 0)         # per le prescrizioni (ricette), che durano poco
SOGLIE_BOLLETTE = (7, 3, 1, 0)            # giorni mancanti alla scadenza in cui arriva l'avviso di una bolletta da pagare (e, se scaduta, ogni lunedì)
SOGLIE_AMM_DEFAULT = (30, 15, 7, 3, 1, 0)      # se la spesa non ha i suoi giorni di preavviso
_SCORTA_PAROLE = {"mezza": 0.5, "mezzo": 0.5, "un": 1, "una": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}


def data_di(iso):
    try:
        return date.fromisoformat(iso) if iso else None
    except ValueError:
        return None


def quando(giorni):
    if giorni < 0:
        return f"scaduto da {abs(giorni)} giorni"
    return "scade OGGI" if giorni == 0 else "scade domani" if giorni == 1 else f"scade tra {giorni} giorni"


def voci_utente(d):
    """Elenco (icona, nome, scadenza, profilo, primo avviso in più o 0) di prodotti della dispensa e medicinali.
    Il primo avviso in più è il «⏳ Primo avviso di scadenza» scelto nel modulo del medicinale (es. 90 giorni prima), che si aggiunge ai giorni di sempre."""
    voci = []
    for r in d.get("articoli", []):
        s = data_di(r.get("scadenza"))
        if s:
            voci.append(("🥫", r.get("nome", "Prodotto"), s, None, 0))
    f = d.get("farmacia") or {}
    profili = {p["id"]: p.get("nome", "") for p in f.get("profili", [])}
    for m in f.get("medicinali", []):
        s = data_di(m.get("scadenza"))
        if s:
            try:
                primo = max(0, min(400, int(m.get("avviso_scadenza") or 0)))
            except (TypeError, ValueError):
                primo = 0
            voci.append(("💊", m.get("nome", "Medicinale"), s, profili.get(m.get("profilo", "p0"), ""), primo))
    return voci


def _ti_data(iso):
    try:
        return date.fromisoformat(str(iso)[:10]) if iso else None
    except ValueError:
        return None


def ter_intervallo(t):
    """{tipo, ogni} se la terapia è «a intervalli» ed è scritta bene, altrimenti None (cioè: giorni della settimana)."""
    iv = t.get("intervallo") if isinstance(t, dict) else None
    if not isinstance(iv, dict) or iv.get("tipo") not in ("giorni", "settimane", "mesi"):
        return None
    try:
        ogni = int(float(str(iv.get("ogni")).replace(",", ".")))
    except (TypeError, ValueError):
        return None
    return {"tipo": iv["tipo"], "ogni": ogni} if ogni >= 1 else None


def _ti_aggiungi_mesi(d, n):
    m = d.month - 1 + n
    a, m = d.year + m // 12, m % 12 + 1
    return date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def terapia_e_giorno(t, d):
    """La terapia prevede una assunzione nel giorno `d`? (non guarda inizio/fine/stato: quelli si controllano a parte)"""
    iv = ter_intervallo(t)
    if any(str(p.get("dal") or "") <= d.isoformat() < str(p.get("al") or "") for p in t.get("pause") or []):       # sospesa in quei giorni e poi ripresa
        return False
    if iv is None:
        return d.weekday() in (t.get("giorni") or [])
    prima = _ti_data(t.get("inizio"))
    if prima is None or d < prima:
        return False
    if iv["tipo"] == "giorni":
        return (d - prima).days % iv["ogni"] == 0
    if iv["tipo"] == "settimane":
        return (d - prima).days % (7 * iv["ogni"]) == 0
    m = (d.year - prima.year) * 12 + d.month - prima.month
    return m % iv["ogni"] == 0 and d == _ti_aggiungi_mesi(prima, m)


def meno_mesi(d, n):
    """La data n mesi prima di d (il giorno si adatta se il mese è più corto)."""
    m = d.month - 1 - n
    anno, mese = d.year + m // 12, m % 12 + 1
    return date(anno, mese, min(d.day, calendar.monthrange(anno, mese)[1]))


def documenti_utente(d):
    """Documenti con scadenza: (tipo, profilo, scadenza)."""
    f = d.get("farmacia") or {}
    profili = {p["id"]: p.get("nome", "") for p in f.get("profili", [])}
    risultato = []
    for x in f.get("documenti", []):
        s = data_di(x.get("scadenza"))
        if s and not x.get("senza_scadenza"):
            risultato.append((x.get("tipo", "Documento"), profili.get(x.get("profilo", "p0"), ""), s))
    return risultato


def prescrizioni_utente(d):
    """Prescrizioni ancora da usare con una data di validità: (tipo, cosa è prescritto, profilo, valida fino al)."""
    f = d.get("farmacia") or {}
    profili = {p["id"]: p.get("nome", "") for p in f.get("profili", [])}
    risultato = []
    for x in f.get("prescrizioni", []):
        s = data_di(x.get("valida_fino"))
        if s and x.get("stato") != "Usata":
            risultato.append((x.get("tipo", "Prescrizione"), x.get("prescritto", ""), profili.get(x.get("profilo", "p0"), ""), s))
    return risultato


def _giorni_sez(d, sez, base):
    """I giorni di preavviso scelti per una sezione dal campanellino (🔔); se non scelti, quelli di sempre."""
    g = cfg_sez(d, sez).get("giorni")
    if isinstance(g, list):
        v = sorted({int(x) for x in g if isinstance(x, (int, float)) and 0 <= int(x) <= 400}, reverse=True)
        if v:
            return tuple(v)
    return base


def raccogli(d, oggi, sezioni=("dispensa", "salute", "documenti")):
    """Cosa c'e' da avvisare oggi, per le sezioni date (dispensa: prodotti; salute: medicinali, ricette, documenti)."""
    in_soglia, scaduti = [], []
    s_disp = _giorni_sez(d, "dispensa", SOGLIE_PRODOTTI)
    s_sal = _giorni_sez(d, "salute", SOGLIE)
    for icona, nome, s, profilo, primo in voci_utente(d):
        sez = "dispensa" if icona == "🥫" else "salute"
        if sez not in sezioni:
            continue
        g = (s - oggi).days
        if g in (s_disp if sez == "dispensa" else s_sal) or (primo and g == primo):
            in_soglia.append((g, icona, nome, s, profilo))
        elif g < 0 and oggi.weekday() == 0:          # i già scaduti: un promemoria ogni lunedì
            scaduti.append((g, icona, nome, s, profilo))
    docs = []                                   # (livello, tipo, profilo, scadenza, giorni): 1 = sei mesi prima, 2 = tre mesi prima
    if "salute" in sezioni:
        s_presc = _giorni_sez(d, "salute", SOGLIE_PRESC) if isinstance((cfg_sez(d, "salute") or {}).get("giorni"), list) else SOGLIE_PRESC
        for tipo, cosa, profilo, s in prescrizioni_utente(d):          # prescrizioni: icona 📝
            g = (s - oggi).days
            nome = f"Prescrizione {tipo.lower()}" + (f" ({cosa[:40]})" if cosa else "")
            if g in s_presc:
                in_soglia.append((g, "📝", nome, s, profilo))
            elif g < 0 and oggi.weekday() == 0:
                scaduti.append((g, "📝", nome, s, profilo))
    if "documenti" in sezioni:
        for tipo, profilo, s in documenti_utente(d):
            g = (s - oggi).days
            if isinstance(cfg_sez(d, "documenti").get("giorni"), list) and cfg_sez(d, "documenti").get("giorni"):
                if g in _giorni_sez(d, "documenti", ()):                      # giorni scelti dal campanellino: oltre 95 giorni = primo avviso, meno = secondo
                    docs.append((1 if g > 95 else 2, tipo, profilo, s, g))
                elif g < 0 and oggi.weekday() == 0:
                    scaduti.append((g, "📄", tipo, s, profilo))
            elif meno_mesi(s, 6) == oggi:
                docs.append((1, tipo, profilo, s, g))
            elif meno_mesi(s, 3) == oggi:
                docs.append((2, tipo, profilo, s, g))
            elif g < 0 and oggi.weekday() == 0:      # già scaduti: un promemoria ogni lunedì
                scaduti.append((g, "📄", tipo, s, profilo))
    return sorted(in_soglia, key=lambda x: x[0]), sorted(scaduti, key=lambda x: x[0]), docs


def testo_lungo(d, oggi, in_soglia, scaduti, docs=()):
    """Per Telegram ed email."""
    privacy = bool(d.get("telegram_privacy"))
    righe = [f"🔔 Promemoria scadenze del {oggi.strftime('%d/%m/%Y')}"]

    def blocco(titolo, elenco):
        if not elenco:
            return
        righe.extend(["", titolo])
        med = [x for x in elenco if x[1] == "💊"]
        for g, icona, nome, s, profilo in elenco:
            if icona == "💊" and privacy:
                continue                              # in modalità privacy niente nomi di medicinali
            if icona == "📝" and privacy:
                nome = nome.split(" (")[0]            # niente contenuto della prescrizione
            extra = f" ({profilo})" if profilo else ""
            righe.append(f"• {icona} {nome}{extra} – {quando(g)} ({s.strftime('%d/%m/%Y')})")
        if med and privacy:
            righe.append(("• 💊 1 medicinale" if len(med) == 1 else f"• 💊 {len(med)} medicinali")
                         + ": apri Salute per i dettagli")
    secondi = [x for x in docs if x[0] == 2]
    primi = [x for x in docs if x[0] == 1]
    if secondi:                                  # secondo avviso: più insistente
        righe.extend(["", "🚨🚨 DOCUMENTI – SECONDO AVVISO: SCADONO TRA 3 MESI 🚨🚨"])
        righe.extend(f"• 🚨 {tipo.upper()}" + (f" ({profilo})" if profilo else "") + f" – SCADE IL {s.strftime('%d/%m/%Y')}: RINNOVALO SUBITO"
                     for _, tipo, profilo, s, g in secondi)
    if primi:
        righe.extend(["", "📄 Documenti – primo avviso: scadono tra 6 mesi"])
        righe.extend(f"• 📄 {tipo}" + (f" ({profilo})" if profilo else "") + f" – scade il {s.strftime('%d/%m/%Y')}"
                     for _, tipo, profilo, s, g in primi)
    blocco("⚠️ In scadenza:", in_soglia)
    blocco("⚫ Già scaduti (da buttare o controllare):", scaduti)
    return "\n".join(righe)


def dosi_del_giorno(f, pid, giorno):
    """Tutte le assunzioni previste in un giorno per un profilo: [(ora, medicinale, registrata?, segnata come dimenticata?)]."""
    nomi_med = {m["id"]: m.get("nome", "") for m in f.get("medicinali", [])}
    registro = f.get("registro") or {}
    risultato = []
    for t in f.get("terapie", []):
        if t.get("profilo", "p0") != pid or not terapia_e_giorno(t, giorno):
            continue
        da, a = data_di(t.get("inizio")), data_di(t.get("fine"))
        if (da and giorno < da) or (a and giorno > a):
            continue
        if t.get("stato") == "sospesa":
            dal = data_di(t.get("stato_dal"))
            if dal is None or giorno >= dal:
                continue
        for ora in t.get("orari", []):
            risultato.append((ora, nomi_med.get(t.get("med"), t.get("nome_med", "Medicinale")),
                              f"{t.get('id')}|{giorno.isoformat()}|{ora}" in (f.get("registro") or {}),
                              f"{t.get('id')}|{giorno.isoformat()}|{ora}" in (f.get("saltate") or {})))
    return sorted(risultato)


def riepilogo_famiglia(persone, oggi, privacy=False):
    """Il messaggio del mattino per il capo famiglia: per ogni persona le cose da controllare. Ritorna (testo, quante persone hanno qualcosa)."""
    giorni_it = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
    blocchi, tranquilli = [], []
    for nome, f, pid in persone:
        righe = []
        di = lambda chiave: [x for x in f.get(chiave, []) if x.get("profilo", "p0") == pid]
        for m in di("medicinali"):
            s = data_di(m.get("scadenza"))
            if s and (s - oggi).days <= 30:
                g = (s - oggi).days
                righe.append(("💊", m.get("nome", "Medicinale"), f"{quando(g)} ({s.strftime('%d/%m/%Y')})"))
        for x in di("prescrizioni"):
            s = data_di(x.get("valida_fino"))
            if s and x.get("stato") != "Usata" and (s - oggi).days <= 7:
                g = (s - oggi).days
                righe.append(("📝", f"Prescrizione {str(x.get('tipo', '')).lower()}" + ("" if privacy or not x.get("prescritto") else f" ({x['prescritto'][:40]})"),
                              ("scaduta da " + str(abs(g)) + " giorni" if g < 0 else "scade OGGI" if g == 0 else f"scade tra {g} giorni") + f" ({s.strftime('%d/%m/%Y')})"))
        for v in di("visite"):
            for chiave in ("prossimo", "data"):
                s = data_di(v.get(chiave))
                if s and 0 <= (s - oggi).days <= 7:
                    righe.append(("📅", v.get("categoria", "Visita"), ("OGGI" if s == oggi else "domani" if (s - oggi).days == 1 else f"il {s.strftime('%d/%m/%Y')}")))
                    break
        for v in di("vaccinazioni"):
            s = data_di(v.get("richiamo"))
            if s and -365 <= (s - oggi).days <= 30:
                righe.append(("💉", f"Richiamo {v.get('nome', '')}", f"il {s.strftime('%d/%m/%Y')}"))
        for x in di("documenti"):
            s = data_di(x.get("scadenza"))
            if s and not x.get("senza_scadenza") and (s - oggi).days <= 90:
                righe.append(("📄", x.get("tipo", "Documento"), f"{quando((s - oggi).days)} ({s.strftime('%d/%m/%Y')})"))
        ieri = [x for x in dosi_del_giorno(f, pid, oggi - timedelta(days=1)) if x[3]]      # 26/12/2026: le dosi non segnate valgono come prese, si dicono solo le dimenticate
        if ieri:
            righe.append(("⚠️", "Ieri 1 dose dimenticata" if len(ieri) == 1 else f"Ieri {len(ieri)} dosi dimenticate", ""))
        if not righe:
            tranquilli.append(nome)
            continue
        blocco = [f"👤 {nome}"]
        meds = [r for r in righe if r[0] == "💊"]
        for icona, cosa, quando_ in righe:
            if icona == "💊" and privacy:
                continue
            blocco.append(f"• {icona} {cosa}" + (f" – {quando_}" if quando_ else ""))
        if meds and privacy:
            blocco.append(("• 💊 1 medicinale" if len(meds) == 1 else f"• 💊 {len(meds)} medicinali") + ": apri Salute per i dettagli")
        blocchi.append("\n".join(blocco))
    testo = [f"👨‍👩‍👧 Riepilogo famiglia · {giorni_it[oggi.weekday()]} {oggi.strftime('%d/%m/%Y')}", ""] + ["\n\n".join(blocchi)] if blocchi else []
    if tranquilli:
        testo += ["", "✅ Nessun problema per: " + ", ".join(tranquilli)]
    if blocchi:
        testo += ["", "Apri Salute → Controllo famiglia per i dettagli."]
    return "\n".join(testo), len(blocchi)


def raccogli_famiglia(d_fam, oggi, con_esaurimento=False):
    """La dispensa di famiglia: (in scadenza, già scaduti il lunedì, in esaurimento il lunedì). I prodotti hanno la stessa regola dei giorni della dispensa personale."""
    in_soglia, scaduti, esaurimento = [], [], []
    for r in d_fam.get("articoli", []):
        s = data_di(r.get("scadenza"))
        if not s:
            continue
        g = (s - oggi).days
        voce = (g, "🥫", r.get("nome", "Prodotto"), s, None)
        if g in SOGLIE_PRODOTTI:
            in_soglia.append(voce)
        elif g < 0 and oggi.weekday() == 0:
            scaduti.append(voce)
    if con_esaurimento and oggi.weekday() == 0:                       # ogni lunedì: prodotti di cui resta una sola unità in tutto
        totali, nomi = {}, {}
        for r in d_fam.get("articoli", []):
            chiave = (r.get("barcode") or "").strip() or (r.get("nome") or "").strip().lower()
            if not chiave:
                continue
            try:
                totali[chiave] = totali.get(chiave, 0.0) + float(r.get("quantita") or 0)
            except (TypeError, ValueError):
                continue
            nomi.setdefault(chiave, r.get("nome", "Prodotto"))
        esaurimento = sorted((nomi[k], q) for k, q in totali.items() if 0 < q <= 1)
    return sorted(in_soglia, key=lambda x: x[0]), sorted(scaduti, key=lambda x: x[0]), esaurimento


def testo_famiglia_dispensa(oggi, in_soglia, scaduti, esaurimento):
    righe = [f"🏠 Dispensa di famiglia – promemoria del {oggi.strftime('%d/%m/%Y')}"]
    if in_soglia:
        righe += ["", "⚠️ In scadenza:"] + [f"• 🥫 {nome} – {quando(g)} ({s.strftime('%d/%m/%Y')})" for g, _, nome, s, _ in in_soglia]
    if scaduti:
        righe += ["", "⚫ Già scaduti (da buttare o controllare):"] + [f"• 🥫 {nome} – {quando(g)} ({s.strftime('%d/%m/%Y')})" for g, _, nome, s, _ in scaduti]
    if esaurimento:
        righe += ["", "📉 In esaurimento (ne resta una sola unità):"] + [f"• {nome}" for nome, _ in esaurimento]
    return "\n".join(righe)


def raccogli_casa(d, oggi):
    """Casa: (garanzie in scadenza, manutenzioni in arrivo o in ritardo). Garanzie a 60, 30, 14, 7, 1 giorno e il giorno stesso; manutenzioni a 30, 14, 7, 1, oggi e, se in ritardo, ogni lunedì."""
    casa = d.get("casa") or {}
    beni = {b.get("id"): b.get("nome", "Bene") for b in casa.get("beni", []) if isinstance(b, dict)}
    garanzie, manut = [], []
    for b in casa.get("beni", []):
        s_ = data_di(b.get("garanzia_fino")) if isinstance(b, dict) else None
        if s_ and (s_ - oggi).days in _giorni_sez(d, "casa", SOGLIE):
            garanzie.append(((s_ - oggi).days, b.get("nome", "Bene"), s_))
    ultime = {}
    for m in sorted([x for x in casa.get("manutenzioni", []) if isinstance(x, dict)], key=lambda x: x.get("data") or ""):
        ultime[(m.get("bene_id"), m.get("tipo"))] = m                  # conta l'ultima di ogni tipo: le vecchie sono già state fatte
    for m in ultime.values():
        s_ = data_di(m.get("prossima"))
        if not s_ or m.get("bene_id") not in beni:
            continue
        g = (s_ - oggi).days
        if g in _giorni_sez(d, "casa", (30, 14, 7, 1, 0)) or (g < 0 and oggi.weekday() == 0):
            manut.append((g, beni[m["bene_id"]], m.get("descrizione") or m.get("tipo") or "Manutenzione", s_))
    return sorted(garanzie, key=lambda x: x[0]), sorted(manut, key=lambda x: x[0])


def raccogli_bollette(d, oggi):
    """Bollette, fatture e polizze di Casa NON ancora pagate (né «pagata il», né ricevuta collegata): [(giorni, «Luce · Octopus Energy», importo, scadenza)]."""
    casa = d.get("casa") or {}
    docs = [x for x in casa.get("documenti", []) if isinstance(x, dict)]
    pagate = {x.get("collegato_a") for x in docs if x.get("collegato_a")}
    out = []
    for x in docs:
        if x.get("tipo") not in ("Bolletta o fattura", "Polizza assicurativa") or x.get("pagata_il") or x.get("id") in pagate:
            continue
        s_ = data_di(x.get("scadenza_doc"))
        if not s_:
            continue
        g = (s_ - oggi).days
        # prima: 7, 3, 1 giorno e il giorno stesso. Dopo la scadenza: ogni giorno per i primi 30 giorni, poi ogni lunedì, fino a un anno.
        if g in _giorni_sez(d, "casa", SOGLIE_BOLLETTE) or (-30 <= g < 0) or (-365 <= g < -30 and oggi.weekday() == 0):
            nome = " · ".join(v for v in ((x.get("argomento") if x.get("argomento") not in (None, "", "Altro") else ""), x.get("ente") or "") if v) or (x.get("titolo") or "Bolletta")
            out.append((g, nome, x.get("importo") or "", s_))
    return sorted(out, key=lambda t: t[0])


def raccogli_spese_amm(d, oggi):
    """Rate dell'AMMINISTRAZIONE di Casa (spese condominiali…) non ancora pagate del tutto: [(giorni, «Descrizione · rata 2/4 · Casa», residuo, scadenza)].
    Avviso nei giorni di preavviso scelti per quella spesa (30, 15, 7, 3, 1 e il giorno stesso se non ne ha scelti); dopo la scadenza ogni giorno per i primi 30 giorni, poi ogni lunedì fino a un anno.
    Le spese con l'avviso spento non compaiono. Con più case il nome della casa è nella riga."""
    casa = d.get("casa") or {}
    case = {x.get("id"): x.get("nome") or "Seconda casa" for x in (casa.get("case") or []) if isinstance(x, dict) and x.get("id")}
    out = []
    for sp in casa.get("spese_amm", []):
        if not isinstance(sp, dict) or sp.get("avvisi_attivi") is False:
            continue
        try:
            giorni = {int(g) for g in (sp.get("avvisi_giorni") or SOGLIE_AMM_DEFAULT)}
        except (TypeError, ValueError):
            giorni = set(SOGLIE_AMM_DEFAULT)
        rate = sorted([r for r in sp.get("rate", []) if isinstance(r, dict)], key=lambda r: r.get("scadenza") or "")
        for k, r in enumerate(rate, 1):
            s_ = data_di(r.get("scadenza"))
            try:
                residuo = round(float(r.get("importo") or 0) - sum(float(x.get("importo") or 0) for x in r.get("pagamenti", []) if isinstance(x, dict)), 2)
            except (TypeError, ValueError):
                continue
            if not s_ or residuo <= 0.004:
                continue
            g = (s_ - oggi).days
            if g in giorni or (-30 <= g < 0) or (-365 <= g < -30 and oggi.weekday() == 0):
                nome = f"{sp.get('descrizione') or 'Spesa'} · rata {r.get('n') or k}/{len(rate)}"
                if case and (sp.get("casa_id") or "") != "":
                    nome += f" · {case.get(sp.get('casa_id'), 'altra casa')}"
                elif case:
                    nome += " · Casa principale"
                out.append((g, nome, residuo, s_))
    return sorted(out, key=lambda t: (t[0], t[1]))


def _euro(v):
    try:
        return "€ " + f"{float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return ""


def testo_casa(oggi, garanzie, manut, bollette=(), spese=()):
    righe = [f"🏡 Casa – promemoria del {oggi.strftime('%d/%m/%Y')}"]
    if spese:
        righe += ["", "🏢 Amministrazione – rate da pagare:"] + [f"• {nome}: {_euro(imp)} – {quando(g)} ({s_.strftime('%d/%m/%Y')})" for g, nome, imp, s_ in spese]
    if bollette:
        righe += ["", "💶 Bollette da pagare:"] + [f"• {nome}" + (f" ({_euro(imp)})" if _euro(imp) else "") + f" – {quando(g)} ({s_.strftime('%d/%m/%Y')})" for g, nome, imp, s_ in bollette]
    if garanzie:
        righe += ["", "🛡️ Garanzie in scadenza:"] + [f"• {nome} – {quando(g)} ({s_.strftime('%d/%m/%Y')})" for g, nome, s_ in garanzie]
    if manut:
        righe += ["", "🔧 Manutenzioni:"] + [f"• {nome}: {voce} – {quando(g)} ({s_.strftime('%d/%m/%Y')})" for g, nome, voce, s_ in manut]
    return "\n".join(righe)


def _aggiungi_mesi(d, n):
    m = d.month - 1 + int(n)
    a, me = d.year + m // 12, m % 12 + 1
    giorno = min(d.day, [31, 29 if (a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][me - 1])
    return date(a, me, giorno)


def raccogli_controlli(d, oggi):
    """Controlli periodici della Salute (dentista, vista, vaccini…) e scadenze di invalidità ed esenzioni: [(giorni, «Nome · Persona», scadenza)]. Avviso a 30, 7, 1 giorno prima, il giorno stesso, e ogni lunedì se in ritardo (fino a 180 giorni).
    Solo quelli con l'avviso acceso. Il «prossimo» è l'ultimo fatto + ogni quanti mesi."""
    out = []
    for p in ((d.get("farmacia") or {}).get("profili") or []):
        for c in (p.get("controlli") or []):
            if not isinstance(c, dict) or c.get("avvisa") is False:
                continue
            ultimo = data_di(c.get("ultimo"))
            try:
                mesi = int(c.get("ogni_mesi") or 0)
            except (TypeError, ValueError):
                mesi = 0
            prossimo = data_di(c.get("prossimo")) or (_aggiungi_mesi(ultimo, mesi) if (ultimo and mesi > 0) else None)
            if not prossimo:
                continue
            g = (prossimo - oggi).days
            if g in (30, 7, 1, 0) or (-180 <= g < 0 and oggi.weekday() == 0):
                nome = c.get("nome") or "Controllo"
                if len((d.get("farmacia") or {}).get("profili") or []) > 1:
                    nome += f" · {p.get('nome', '')}"
                out.append((g, nome, prossimo))
        # invalidità ed esenzioni: fine validità (se non è permanente) o prossima revisione. Avviso a 60, 30, 7, 1 giorno prima, il giorno stesso, e ogni lunedì se in ritardo (fino a 180 giorni)
        for e in (p.get("esenzioni") or []):
            if not isinstance(e, dict) or e.get("avvisa") is False:
                continue
            fino = None if e.get("permanente") else data_di(e.get("valida_fino"))
            rev = data_di(e.get("revisione"))
            cand = [x for x in (fino, rev) if x]
            if not cand:
                continue
            scad = min(cand)
            g = (scad - oggi).days
            if g in (60, 30, 7, 1, 0) or (-180 <= g < 0 and oggi.weekday() == 0):
                nome = "🪪 " + (e.get("tipo") or "Esenzione") + ((" " + e["codice"]) if e.get("codice") else "") + (" (revisione)" if (rev and scad == rev and not (fino and fino == rev)) else " (scadenza)")
                if len((d.get("farmacia") or {}).get("profili") or []) > 1:
                    nome += f" · {p.get('nome', '')}"
                out.append((g, nome, scad))
    # AUTO: bollo, assicurazione, revisione, garanzie, tagliando, documenti con scadenza, cambio gomme. Avviso a 30, 15 e 3 giorni prima, il giorno stesso, e ogni lunedì se in ritardo (fino a 180 giorni)
    veicoli = ((d.get("auto") or {}).get("veicoli")) or []
    for v in veicoli:
        if not isinstance(v, dict):
            continue
        nome_v = " ".join(x for x in (v.get("marca"), v.get("modello")) if x) or v.get("nome") or "Veicolo"
        sc = v.get("scadenze") or {}
        etich = {"bollo": "Bollo", "assicurazione": "Assicurazione", "revisione": "Revisione", "garanzia_auto": "Garanzia", "garanzia_batteria": "Garanzia batteria", "tagliando": "Tagliando", "tachigrafo": "Tachigrafo (taratura)"}
        voci = [(etich.get(k, k), data_di((s_ or {}).get("data"))) for k, s_ in sc.items() if isinstance(s_, dict) and s_.get("avvisa") is not False]
        for dc in (v.get("documenti") or []):
            dd = data_di(dc.get("scadenza"))
            if dd and not ((dc.get("tipo") == "Polizza assicurativa" and data_di((sc.get("assicurazione") or {}).get("data")) == dd) or (dc.get("tipo") == "Revisione (certificato)" and data_di((sc.get("revisione") or {}).get("data")) == dd)):
                voci.append((dc.get("titolo") or dc.get("tipo") or "Documento", dd))
        for pn in (v.get("pneumatici") or []):
            if pn.get("stato") != "In deposito" and data_di(pn.get("cambio_entro")):
                voci.append(("Cambio gomme", data_di(pn.get("cambio_entro"))))
        for us in (v.get("usura") or []):
            if data_di(us.get("prossima_data")):
                voci.append((f"{us.get('parte', 'Parte')} (usura)", data_di(us.get("prossima_data"))))
        for etichetta, dd in voci:
            if not dd:
                continue
            g = (dd - oggi).days
            if g in _giorni_sez(d, "auto", (90, 30, 15, 3, 0)) or (-180 <= g < 0 and oggi.weekday() == 0):
                out.append((g, f"🚗 {etichetta} · {nome_v}" + (f" ({v.get('targa')})" if v.get("targa") else ""), dd))
    # CONDUCENTE: patente, visita medica, CQC (90, 30, 15, 3 giorni prima) e verbali da pagare (15, 5, 3, 0 giorni prima)
    cond = (d.get("auto") or {}).get("conducente") or {}
    for pt in (cond.get("patenti") or []):
        for k, et in (("scadenza", "Patente"), ("visita_medica", "Visita medica della patente"), ("cqc", "CQC")):
            dd = data_di(pt.get(k))
            if not dd or pt.get("avvisa") is False or (pt.get("doc_id") and k in ("scadenza", "cqc")):    # collegata a I miei documenti: avvisa già lì
                continue
            g = (dd - oggi).days
            if g in _giorni_sez(d, "auto", (90, 30, 15, 3, 0)) or (-180 <= g < 0 and oggi.weekday() == 0):
                out.append((g, f"🪪 {et} · {pt.get('nome', '')}", dd))
    for vb in (cond.get("verbali") or []):
        dd = data_di(vb.get("scadenza_pagamento"))
        if dd and vb.get("stato") == "Da pagare":
            g = (dd - oggi).days
            if g in (15, 5, 3, 0) or (-180 <= g < 0 and oggi.weekday() == 0):
                out.append((g, f"🧾 Verbale da pagare ({vb.get('tipo') or vb.get('luogo') or 'multa'})", dd))
    return sorted(out, key=lambda t: t[0])


def testo_controlli(oggi, controlli):
    return "\n".join([f"⏰ Controlli periodici – {oggi.strftime('%d/%m/%Y')}", ""] + [f"• {nome} – " + ("in ritardo di %d giorni" % -g if g < 0 else "OGGI" if g == 0 else "domani" if g == 1 else f"tra {g} giorni") + f" ({s_.strftime('%d/%m/%Y')})" for g, nome, s_ in controlli])


def _e_auto(voce):
    """Le voci di Auto (veicoli, patente, verbali) dentro l'elenco dei controlli."""
    n = voce[1]
    return n.startswith("🚗") or n.startswith("🧾") or "Patente" in n or "patente" in n or "CQC" in n


def _scorta_num(v):
    """Un numero scritto come «2», «0,5», «1/15» (una frazione). None se non è un numero."""
    t = str(v).strip().replace(",", ".")
    try:
        if "/" in t:
            a, b = t.split("/", 1)
            return float(a) / float(b) if float(b) else None
        return float(t)
    except (ValueError, TypeError):
        return None


def _scorta_data(iso):
    try:
        return date.fromisoformat(str(iso)[:10]) if iso else None
    except ValueError:
        return None


def scorta_parse_dose(testo):
    """«1 compressa», «2 compresse», «1/2», «½ compressa», «mezza compressa», «1,5», «una cpr», «due» → quante pastiglie per assunzione (None se non si capisce)."""
    t = str(testo or "").lower().strip()
    if not t:
        return None
    t = t.replace("½", " 0.5 ").replace("¼", " 0.25 ").replace("¾", " 0.75 ")
    m = re.search(r"(\d+)\s*/\s*(\d+)", t)
    if m and int(m.group(2)) > 0:
        return round(int(m.group(1)) / int(m.group(2)), 4)
    m = re.search(r"\d+(?:[.,]\d+)?", t)
    if m:
        return _scorta_num(m.group(0))
    for parola, valore in _SCORTA_PAROLE.items():
        if re.search(r"\b" + parola + r"\b", t):
            return float(valore)
    return None


def _scorta_terapie_di(terapie, pid, med_id):
    return [t for t in terapie if isinstance(t, dict) and t.get("profilo", "p0") == pid and t.get("med") == med_id]


def _scorta_consumo_terapie(rilevanti, d):
    """Pastiglie previste dalle terapie in un giorno (stesse regole di Terapie: giorni, inizio, fine, sospesa)."""
    tot = 0.0
    for t in rilevanti:
        if not terapia_e_giorno(t, d):
            continue
        ini, fin = _scorta_data(t.get("inizio")), _scorta_data(t.get("fine"))
        if (ini and d < ini) or (fin and d > fin):
            continue
        if t.get("stato") in ("sospesa", "terminata"):
            dal = _scorta_data(t.get("stato_dal"))
            if dal is None or d >= dal:
                continue
        q = scorta_parse_dose(t.get("quantita"))
        if q is None:
            continue
        tot += q * len(t.get("orari") or [])
    return tot


def _scorta_aggiungi_mesi(d, n):
    import calendar as _cal
    m = d.month - 1 + n
    a, m = d.year + m // 12, m % 12 + 1
    return date(a, m, min(d.day, _cal.monthrange(a, m)[1]))


def scorta_freq_valida(freq):
    """La frequenza «a intervalli» (una dose ogni N giorni, settimane o mesi) se è scritta bene, altrimenti None."""
    if not isinstance(freq, dict) or freq.get("tipo") not in ("giorni", "settimane", "mesi"):
        return None
    ogni, dose = _scorta_num(freq.get("ogni")), _scorta_num(freq.get("dose"))
    if not ogni or ogni < 1 or not dose or dose <= 0:
        return None
    return {"tipo": freq["tipo"], "ogni": int(ogni), "dose": dose, "prima": _scorta_data(freq.get("prima"))}


def _scorta_e_giorno_di_dose(f, prima, d):
    if d < prima:
        return False
    if f["tipo"] == "giorni":
        return (d - prima).days % f["ogni"] == 0
    if f["tipo"] == "settimane":
        return (d - prima).days % (7 * f["ogni"]) == 0
    m = (d.year - prima.year) * 12 + d.month - prima.month
    return m % f["ogni"] == 0 and d == _scorta_aggiungi_mesi(prima, m)


def scorta_calcola(med, terapie, pid, oggi_):
    """Lo stato della scorta di un medicinale.
    → {stato: spento | dati_mancanti | senza_terapia | dose_non_capita | nessun_consumo | ok | ok_lungo | in_esaurimento | finito, ultima (ultima dose coperta), fino_al (l'ultimo giorno
    in cui la scorta basta: il giorno PRIMA della prima dose non coperta), giorni (da oggi a fino_al), restano, per_giorno, preavviso, richiesto}
    Le assunzioni possono essere ogni giorno (dalla terapia o scritte a mano) oppure A INTERVALLI (una dose ogni N giorni, settimane o mesi, per esempio una fiala ogni 15 giorni)."""
    sc = med.get("scorta") or {}
    if not sc.get("attiva"):
        return {"stato": "spento"}
    avvio, iniz = _scorta_data(sc.get("avvio")), _scorta_num(sc.get("pastiglie"))
    pre = int(_scorta_num(sc.get("preavviso")) or 7)
    ris = {"stato": "dati_mancanti", "ultima": None, "fino_al": None, "giorni": None, "restano": None, "per_giorno": None, "preavviso": pre, "richiesto": _scorta_data(sc.get("rinnovo_richiesto"))}
    if avvio is None or iniz is None or iniz < 0:
        return ris
    freq = scorta_freq_valida(sc.get("frequenza"))
    manuale = _scorta_num(sc.get("per_giorno"))
    if manuale is not None and manuale <= 0:
        manuale = None
    rilevanti = _scorta_terapie_di(terapie, pid, med.get("id"))
    if freq is None and manuale is None:
        if not rilevanti:
            ris["stato"] = "senza_terapia"
            return ris
        if any(scorta_parse_dose(t.get("quantita")) is None for t in rilevanti if t.get("stato") not in ("terminata",)):
            ris["stato"] = "dose_non_capita"
            return ris
    prima = (freq["prima"] if freq else None) or avvio

    def consumo(d):
        if freq is not None:
            return freq["dose"] if _scorta_e_giorno_di_dose(freq, prima, d) else 0.0
        return manuale if manuale is not None else _scorta_consumo_terapie(rilevanti, d)
    piu, meno = {}, {}                                                                  # dosi in più e dimenticate, segnate con «Ho preso un medicinale» (salute_assunzioni.py)
    for x in med.get("mov") or []:
        dm_, qm_ = _scorta_data(x.get("d")), _scorta_num(x.get("q"))
        if dm_ and qm_ and not x.get("qta"):
            verso = piu if qm_ > 0 else meno
            verso[dm_] = verso.get(dm_, 0.0) + abs(qm_)
    cum, ultima, d, finisce, passati, scoperta = 0.0, None, min(avvio, prima), False, 0.0, None
    for _ in range(2400):
        c = max(0.0, consumo(d) - meno.get(d, 0.0)) + piu.get(d, 0.0)
        if d >= avvio and d < oggi_:
            passati += c
        elif d == oggi_:
            passati += piu.get(d, 0.0)                                                  # le dosi previste di oggi si scalano domani, quelle in più subito
        if c > 0 and d >= avvio:
            if cum + c > iniz + 1e-9:
                finisce, scoperta = True, d
                break
            cum += c
            ultima = d
        d += timedelta(days=1)
    ris["restano"] = max(0.0, round(iniz - passati, 2))
    ris["per_giorno"] = round(sum(consumo(oggi_ + timedelta(days=k)) for k in range(7)) / 7, 2)
    if ultima is None and not finisce:
        ris["stato"] = "nessun_consumo"
        return ris
    if not finisce:
        ris["stato"], ris["ultima"], ris["fino_al"], ris["giorni"] = "ok_lungo", ultima, ultima, (ultima - oggi_).days
        return ris
    if ultima is None:                                                                  # non bastano nemmeno per la prima dose
        ultima = avvio - timedelta(days=1)
    fino_al = scoperta - timedelta(days=1)                                              # la scorta basta fino al giorno prima della prima dose che non si riesce a coprire
    if freq is None:
        fino_al = max(fino_al, ultima)
    ris["ultima"], ris["fino_al"], ris["giorni"] = ultima, fino_al, (fino_al - oggi_).days
    ris["stato"] = "finito" if ris["giorni"] < 0 else ("in_esaurimento" if ris["giorni"] <= pre else "ok")
    return ris


def raccogli_scorte(d, oggi):
    """[(medicinale con dosaggio, persona o '', giorni, ultimo giorno coperto, restano, stato)] per i medicinali da avvisare oggi."""
    f = d.get("farmacia") or {}
    profili = {x.get("id"): x.get("nome", "") for x in (f.get("profili") or []) if isinstance(x, dict)}
    out = []
    for m in f.get("medicinali", []):
        if not isinstance(m, dict):
            continue
        pid = m.get("profilo", "p0")
        try:
            r = scorta_calcola(m, f.get("terapie", []), pid, oggi)
        except Exception:
            continue
        if r["stato"] not in ("in_esaurimento", "finito") or r.get("richiesto"):
            continue
        g = r["giorni"]
        if g in {r["preavviso"], 3, 1, 0} or -3 <= g < 0:
            nome = (m.get("nome") or "Medicinale") + (f" {m['dosaggio']}" if m.get("dosaggio") else "")
            out.append((nome, profili.get(pid, "") if len(profili) > 1 else "", g, r.get("fino_al") or r["ultima"], r["restano"], r["stato"]))
    return sorted(out, key=lambda x: x[2])


def testo_scorte(oggi, voci):
    righe = [f"💊 Scorte – promemoria del {oggi.strftime('%d/%m/%Y')}", ""]
    for nome, pers, g, ultima, restano, stato in voci:
        quando = "è finito" if g < 0 else "finisce oggi" if g == 0 else "finisce domani" if g == 1 else f"finisce tra {g} giorni"
        righe.append(f"• {nome}" + (f" ({pers})" if pers else "") + f": {quando}" + (f" (le pastiglie bastano fino al {ultima.strftime('%d/%m/%Y')})" if ultima and g >= 0 else "") + (f" – ne restano circa {restano:g}" if g >= 0 and restano is not None else "") + ".")
    righe += ["", "Per chiedere la ricetta: apri l'app → Salute → 💊 Scorte e rinnovo ricette. Lì trovi la bozza dell'email per la dottoressa: la ricontrolli e la mandi tu."]
    return "\n".join(righe)


def raccogli_compleanni(d, oggi):
    """[(giorni, nome, anni, data)] dei compleanni che cadono nei giorni di preavviso scelti (di solito 7, 1, 0). Chi non c'e' piu' non si avvisa."""
    giorni_ok = set(_giorni_sez(d, "compleanni", (7, 1, 0)))
    risultato = []
    for x in d.get("compleanni") or []:
        if not isinstance(x, dict) or x.get("scomparso"):
            continue
        nasc = data_di(x.get("nascita"))
        if not nasc:
            continue
        for anno in (oggi.year, oggi.year + 1):
            try:
                prossimo = nasc.replace(year=anno)
            except ValueError:
                prossimo = nasc.replace(year=anno, day=28)
            if prossimo >= oggi:
                g = (prossimo - oggi).days
                if g in giorni_ok:
                    nome = (str(x.get("nome") or "") + " " + str(x.get("cognome") or "")).strip() or "?"
                    risultato.append((g, nome, None if x.get("anno_ignoto") else anno - nasc.year, prossimo))
                break
    return sorted(risultato, key=lambda r: (r[0], r[1]))


def _quando_compl(g):
    return "OGGI 🎉" if g == 0 else ("domani" if g == 1 else f"tra {g} giorni")


def testo_compleanni(oggi, voci):
    righe = [f"🎂 Compleanni – {oggi.strftime('%d/%m/%Y')}", ""]
    for g, nome, anni, quando_ in voci:
        righe.append(f"• {nome}" + (f" compie {anni} anni" if anni else "") + f" – {_quando_compl(g)} ({quando_.strftime('%d/%m')})")
    return "\n".join(righe)


def _bdt_inizio(b):
    """Come badante.py dell'app: la data scelta nelle Impostazioni, altrimenti il giorno della PRIMA consegna di soldi."""
    ini = data_di(b.get("inizio"))
    if ini:
        return ini
    date_ = [data_di(c.get("data")) for c in (b.get("consegne") or []) if isinstance(c, dict)]
    date_ = [x for x in date_ if x]
    return min(date_) if date_ else None


def _bdt_costo(b, giorno):
    ov = (b.get("giorni") or {}).get(giorno.isoformat())
    if isinstance(ov, dict):
        return float(ov.get("importo") or 0)
    ini = _bdt_inizio(b)
    if ini and giorno < ini:
        return 0.0
    gs = b.get("giorni_sett") if isinstance(b.get("giorni_sett"), list) else list(range(7))
    return float(b.get("tariffa", 20) or 0) if giorno.weekday() in gs else 0.0


def calcolo_badante(b, oggi):
    """Come badante.py dell'app: ultimo giorno in cui i soldi consegnati bastano. -> (saldo, fine o None)"""
    dato = sum(float(c.get("importo") or 0) for c in (b.get("consegne") or []) if isinstance(c, dict) and (data_di(c.get("data")) or oggi) <= oggi)
    ini = _bdt_inizio(b)
    speso, g = 0.0, ini
    while ini and g <= oggi:
        speso += _bdt_costo(b, g)
        g += timedelta(days=1)
    saldo = dato - speso
    fine, resto, g = None, saldo, oggi
    for _ in range(730):
        g += timedelta(days=1)
        c = _bdt_costo(b, g)
        if c <= 0:
            continue
        if resto - c < -0.005:
            break
        resto -= c
        fine = g
    if fine is None and saldo >= 0:
        fine = oggi
    return saldo, fine


def cfg_sez(d, sez):
    """Le impostazioni del campanellino 🔔 di una sezione (d["avvisi_sezioni"][sez]); vuote se mai toccate."""
    c = (d.get("avvisi_sezioni") or {}).get(sez) if isinstance(d.get("avvisi_sezioni"), dict) else None
    return c if isinstance(c, dict) else {}
