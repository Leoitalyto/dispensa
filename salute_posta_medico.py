# -*- coding: utf-8 -*-
"""SALUTE · 📬 COMUNICAZIONI CON IL MEDICO (05/12/2026).

Dentro «La mia dottoressa / Il mio dottore»: tutte le email scambiate con il medico (e con il suo sostituto), cercate nella TUA casella Gmail.
• Si legge con la stessa «password per le app» che manda gli avvisi (Secrets EMAIL_USER / EMAIL_PASSWORD), in SOLA LETTURA:
  niente si cancella, si sposta o si segna come letto nella posta.
• Si cerca in TUTTA la posta (anche la posta inviata e le etichette), ogni messaggio si importa una volta sola.
• Le email diventano CONVERSAZIONI (come in Gmail), ordinate dalla più recente, ognuna con:
  categoria (💊 Ricette e medicinali, 🩺 Esiti e referti, 📅 Appuntamenti, 💉 Vaccinazioni, 📄 Certificati e impegnative,
  📢 Avvisi dello studio, ✉️ Altro), la PERSONA di cui si parla (tu, tua madre…), le proposte di appuntamento trovate nel testo,
  gli allegati (si aprono e si archiviano nei Documenti sanitari con la solita lettura e conferma).
  Le risposte automatiche dello studio («PROMEMORIA…») si riconoscono e si tengono da parte.
• La categoria e la persona si possono correggere (la correzione resta).
• Nuovi messaggi del medico: numero sul pulsante; la ricerca riparte da sola quando apri la pagina (se sono passati più di 20 minuti).
I testi restano nel tuo archivio privato (posta_medico/<utente>.json); gli allegati nello stesso archivio dei documenti.
Caricato dopo farmacia.py, invio.py e casa.py."""
import base64 as _fpm_b64
import hashlib as _fpm_hl
import html as _fpm_html
import imaplib as _fpm_imap
import json as _fpm_json
import os as _fpm_os
import re as _fpm_re
import uuid as _fpm_uuid
from datetime import datetime as _fpm_dt, timedelta as _fpm_td
from email import message_from_bytes as _fpm_msg, policy as _fpm_pol
from email.utils import getaddresses as _fpm_ind, parsedate_to_datetime as _fpm_data

FPM_MAX_MESSAGGI = 400                    # al massimo, i più recenti
FPM_MAX_FILE = 8 * 1024 * 1024            # allegati oltre 8 MB: non si importano (si dice)
FPM_MIN_IMMAGINE = 25 * 1024              # immagini più piccole (loghi, firme): si ignorano
# piattaforme da cui i medici di famiglia mandano ricette e promemoria (usate da TANTI medici): da qui si prendono solo i messaggi
# che portano il NOME del tuo medico (nel testo o nel PDF allegato). Altre si aggiungono dalla pagina («📮 Altri indirizzi»).
FPM_PIATTAFORME = ["noreply@evolu-s.it"]
FPM_RICERCA_OGNI = 20                     # minuti: aprendo la pagina si cerca da solo se è passato almeno questo

FPM_CATEGORIE = [   # (chiave, etichetta, colore, parole) — l'ordine è la priorità
    ("vaccini", "💉 Vaccinazioni", "#26c6da", r"vaccin|antinfluenzal|richiamo|anti.?covid"),
    ("esiti", "🩺 Esiti, referti ed esami", "#7e57c2", r"esit[oi]|refert|esam[ei]|analisi|doppler|ecograf|radiograf|risonanz|\btac\b|elettrocardio|holter|emocromo|quadro .{0,20}(va|è)|visit[ae] (specialistic|richiest)"),
    ("ricette", "💊 Ricette e medicinali", "#66bb6a", r"ricett|medicinal|farmac|confezion|\d+\s?mg\b|compress|integrator|terapi|\bposolog"),
    ("certificati", "📄 Certificati e impegnative", "#ffa726", r"certificat|impegnativ|malattia|esenzion|invalidit|prescrizion"),
    ("appuntamenti", "📅 Appuntamenti", "#42a5f5", r"appuntament|pu[oò] venire|venga|venite|passi in studio|in studio|alle ore|\balle \d|va bene per|segnato|disponibil"),
    ("avvisi", "📢 Avvisi dello studio", "#ef5350", r"sostituit|sostituto|ferie|assente|chius[oa]|orari|non sar[oò]|comunicazione a tutti"),
    ("altro", "✉️ Altro", "#90a4ae", r""),
]
FPM_NOMI = {k: e for k, e, _c, _p in FPM_CATEGORIE}
FPM_COLORI = {k: c for k, _e, c, _p in FPM_CATEGORIE}
_FPM_GIORNI = r"(luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|domani|oggi|dopodomani)"


# ---------------------------------------------------------------------------------------------------------------------
# lettura e pulizia di un messaggio
# ---------------------------------------------------------------------------------------------------------------------
def _fpm_html_a_testo(h):
    h = _fpm_re.sub(r"(?is)<(script|style).*?</\1>", " ", h or "")
    h = _fpm_re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", h)
    h = _fpm_re.sub(r"<[^>]+>", " ", h)
    return _fpm_re.sub(r"[ \t\xa0]+", " ", _fpm_html.unescape(h))


_FPM_CITAZIONE = _fpm_re.compile(r"(?im)^\s*(?:Il giorno .{4,120}ha scritto:?|Il (?:lun|mar|mer|gio|ven|sab|dom).{4,120}ha scritto:?|On .{4,120}wrote:?|-{3,}\s*Messaggio originale|-{3,}\s*Original Message|Da:\s.+\n\s*Inviato:|>)")


def fpm_pulisci(testo):
    """Il testo NUOVO del messaggio: senza la parte citata della risposta precedente, senza la riga dell'app, senza righe vuote ripetute."""
    t = (testo or "").replace("\r\n", "\n").replace("\r", "\n")
    m = _FPM_CITAZIONE.search(t)
    if m and m.start() > 0:
        t = t[:m.start()]
    t = _fpm_re.sub(r"(?s)\n—\nInviato dall'app «VitaMemo».*$", "", t)
    t = _fpm_re.sub(r"(?i)#*\s*Attenzione: questo messaggio è stato generato automaticamente\.[^\n]*\n?", "", t)     # avviso fisso delle piattaforme
    t = _fpm_re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()[:8000]


def fpm_leggi_messaggio(grezzo, mio_indirizzo=""):
    """Dal messaggio completo (byte) ai suoi dati: mittente, destinatari, data, oggetto, testo pulito, allegati [(nome, mime, byte)]."""
    m = _fpm_msg(grezzo, policy=_fpm_pol.default)
    da = [a.lower() for _n, a in _fpm_ind(m.get_all("From", [])) if a]
    a_ = [a.lower() for _n, a in _fpm_ind(m.get_all("To", []) + m.get_all("Cc", [])) if a]
    nome_da = next((n for n, a in _fpm_ind(m.get_all("From", [])) if n), "")
    per_conto = ""
    mm_ = _fpm_re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", nome_da or "")             # PEC: «Per conto di: nome@pec.it» <posta-certificata@…>
    if mm_ and (mm_.group(0).lower() not in da):
        per_conto = mm_.group(0).lower()
    try:
        quando = _fpm_data(m.get("Date")).astimezone().replace(tzinfo=None).isoformat(timespec="minutes")
    except Exception:
        quando = _fpm_dt.now().isoformat(timespec="minutes")
    testo, html_t, allegati = "", "", []
    for parte in m.walk():
        if parte.is_multipart():
            continue
        tipo = parte.get_content_type()
        nome = parte.get_filename()
        disp = (parte.get_content_disposition() or "").lower()
        if nome or disp == "attachment" or (tipo.startswith("image/") and disp == "inline"):
            try:
                dati = parte.get_payload(decode=True) or b""
            except Exception:
                dati = b""
            if not dati:
                continue
            if tipo.startswith("image/") and len(dati) < FPM_MIN_IMMAGINE:
                continue
            allegati.append((nome or f"allegato.{tipo.split('/')[-1]}", tipo, dati))
            continue
        if tipo == "text/plain" and not testo:
            try:
                testo = parte.get_content()
            except Exception:
                testo = (parte.get_payload(decode=True) or b"").decode("utf-8", "replace")
        elif tipo == "text/html" and not html_t:
            try:
                html_t = parte.get_content()
            except Exception:
                html_t = (parte.get_payload(decode=True) or b"").decode("utf-8", "replace")
    corpo = testo or _fpm_html_a_testo(html_t)
    mio = (mio_indirizzo or "").lower()
    testo_all = ""
    for nome_a, tipo_a, dati_a in allegati:                                  # il testo dei PDF (nome del paziente, farmaci): per capire di chi è e per cercare
        if tipo_a == "application/pdf" and len(testo_all) < 6000:
            try:
                import pymupdf as _fpm_pdf
                with _fpm_pdf.open(stream=dati_a, filetype="pdf") as doc_:
                    testo_all += "\n".join(pg_.get_text() for pg_ in list(doc_)[:3])[:3000] + "\n"
            except Exception:
                pass
    return {"message_id": str(m.get("Message-ID") or "").strip(), "da": da[0] if da else "", "nome_da": nome_da, "per_conto": per_conto, "a": a_,
            "inviato": bool(mio and da and da[0] == mio), "data": quando, "oggetto": str(m.get("Subject") or "").strip(),
            "testo": fpm_pulisci(corpo), "testo_allegati": _fpm_re.sub(r"[ \t]+", " ", testo_all).strip()[:6000], "allegati": allegati}


# ---------------------------------------------------------------------------------------------------------------------
# classificazione
# ---------------------------------------------------------------------------------------------------------------------
def fpm_automatica(msg):
    """La risposta automatica dello studio (arriva a ogni richiesta: «PROMEMORIA Le richieste … verranno evase …»)."""
    t = (msg.get("testo") or "")[:600].lower()
    o = (msg.get("oggetto") or "").lower()
    if msg.get("inviato"):
        return False
    return bool(_fpm_re.match(r"\s*promemoria\b", t) and _fpm_re.search(r"evase|verranno evase|entro \d+ giorni", t)) or "risposta automatica" in t or "auto-reply" in o or "risposta automatica" in o


def fpm_oggetto_pulito(o):
    """«Studio medico Re: Richiesta medicinali» → «Richiesta medicinali»."""
    o = (o or "").strip()
    for _ in range(4):
        o2 = _fpm_re.sub(r"(?i)^\s*(re|r|fw|fwd|i|inoltra|rif)\s*:\s*", "", o).strip()           # «Re:», «Fwd:», «I:» (sempre con i due punti)
        o2 = _fpm_re.sub(r"(?i)^studio medico(\s+[a-zà-ù]+)?\s*(?=re\s*:|$|[A-Z])", "", o2).strip()   # «Studio medico Re: …», «STUDIO MEDICO BERNI Re: …»
        o2 = _fpm_re.sub(r"(?i)^studio medico\s+[a-zà-ù]+\s+(?=re\s*:)", "", o2).strip()
        if o2 == o:
            break
        o = o2
    return o or "(senza oggetto)"


def fpm_categoria(testo_oggetto, categorie=None):
    t = (testo_oggetto or "").lower()
    for k, _e, _c, pat in (categorie or FPM_CATEGORIE):
        if pat and _fpm_re.search(pat, t):
            return k
    return "altro"


def fpm_appuntamenti(testo):
    """Proposte di giorno e ora trovate nel testo: «lunedì alle 11,30», «il 22 … alle ore 10.30»."""
    t = (testo or "").lower()
    out = []
    for m in _fpm_re.finditer(r"(?:(" + _FPM_GIORNI + r")|(?:il|giorno)\s+(\d{1,2}(?:[/.]\d{1,2})?))[^.\n?!]{0,40}?\balle(?: ore)?\s+(\d{1,2})(?:[.,:](\d{2}))?", t):
        giorno = m.group(1) or m.group(3)
        ora = f"{int(m.group(4)):02d}:{m.group(5) or '00'}"
        voce = f"{giorno} alle {ora}"
        if voce not in out:
            out.append(voce)
    return out[:3]


def fpm_persone(testo, profili, mio_pid=None):
    """Di chi si parla: nomi dei profili scritti nel testo; «mia madre / mamma / mio padre…» = l'altro profilo (se è uno solo); «me / mio / mia» = te."""
    t = " " + (testo or "").lower() + " "
    trovati = []
    for p in profili:
        nome = str(p.get("nome") or "").lower().strip()
        if not nome:
            continue
        parti = nome.split()
        varianti = {nome, " ".join(reversed(parti))}
        if len(parti) >= 2:
            varianti.add(" ".join(parti[:-1]))                           # «maria teresa»
        if any(len(v) > 3 and v in t for v in varianti) and p["id"] not in trovati:
            trovati.append(p["id"])
    altri = [p["id"] for p in profili if p["id"] != mio_pid]
    if _fpm_re.search(r"\b(mia madre|mia mamma|mamma|mio padre|pap[aà]|mia moglie|mio marito|mio figlio|mia figlia|mia nonna|mio nonno|mia suocera|mio suocero)\b", t) and len(altri) == 1 and altri[0] not in trovati:
        trovati.append(altri[0])
    if mio_pid and mio_pid not in trovati and _fpm_re.search(r"\b(per me|anche me|e me|io\b|mi serve|mia ricetta|i miei esami|il mio)\b", t):
        trovati.append(mio_pid)
    return trovati


def _fpm_senza_firma(m, profili, mio_pid, con_pdf=True):
    """Il testo per capire di chi si parla: nei TUOI messaggi tolgo la firma (il tuo nome in fondo non vuol dire «parlo di me»)."""
    t = (m.get("testo") or "") + ("\n" + m["testo_allegati"] if con_pdf and m.get("testo_allegati") else "")
    if m.get("inviato"):
        righe = t.split("\n")
        for i_, r_ in enumerate(righe):
            if r_.strip() in ("--", "-- ", "—"):
                t = "\n".join(righe[:i_] + [x for x in righe[i_ + 1:] if x.lower().startswith("paziente:")])
                break
        mio = next((str(p.get("nome") or "") for p in profili if p["id"] == mio_pid), "")
        if mio:
            t = _fpm_re.sub(r"(?im)^\s*" + _fpm_re.escape(mio) + r"\s*$", "", t)
            t = _fpm_re.sub(r"(?im)^\s*" + _fpm_re.escape(mio.split()[0]) + r"\s*$", "", t)
    return t


def fpm_del_medico(m, diretti, piattaforme, cognome):
    """Il messaggio è della corrispondenza con il medico? Indirizzi suoi: sempre. Piattaforme (usate da tanti medici): solo col suo cognome."""
    if m.get("escluso"):
        return False
    if m.get("da") in diretti or set(m.get("a") or []) & diretti or (m.get("per_conto") and m["per_conto"] in diretti):
        return True
    if m.get("da") in piattaforme or set(m.get("a") or []) & piattaforme:        # anche le tue risposte alla piattaforma
        return not cognome or cognome in ((m.get("testo") or "") + " " + (m.get("testo_allegati") or "") + " " + (m.get("oggetto") or "")).lower()
    return False


def fpm_cognome(d_medico):
    parti = [x for x in _fpm_re.split(r"[\s.]+", str(d_medico.get("nome") or "").lower()) if len(x) > 2 and x not in ("dott", "dottssa", "dottoressa", "dottore", "dr", "drssa")]
    return parti[-1] if parti else ""


def fpm_conversazioni(arch, indirizzi, profili, mio_pid=None, miei=(), piattaforme=(), cognome="", categorie=None):
    """Raggruppa i messaggi in conversazioni (filo di Gmail, se no stesso oggetto pulito): categoria, persone, appuntamenti, numeri.
    miei = i tuoi indirizzi: un messaggio che parte da uno di questi è TUO (anche se la casella collegata non lo sapeva)."""
    indirizzi = {x.lower() for x in indirizzi if x}
    piattaforme = {x.lower() for x in piattaforme if x} - indirizzi
    miei = {x.lower() for x in miei if x} - indirizzi
    msgs = []
    for m in (arch.get("messaggi") or []):
        if fpm_del_medico(m, indirizzi, piattaforme, cognome):
            m = dict(m)
            if m.get("da") in miei:
                m["inviato"], m["automatica"] = True, False
            msgs.append(m)
    gruppi = {}
    for m in msgs:
        k = m.get("filo") or ("o:" + fpm_oggetto_pulito(m.get("oggetto")).lower())
        gruppi.setdefault(k, []).append(m)
    corr = arch.get("correzioni") or {}
    out = []
    for k, lista in gruppi.items():
        lista.sort(key=lambda x: x.get("data") or "")
        veri = [m for m in lista if not m.get("automatica")] or lista
        testo = "\n".join(fpm_oggetto_pulito(m.get("oggetto")) + "\n" + _fpm_senza_firma(m, profili, mio_pid) for m in veri)          # con i PDF: per le persone
        testo_mail = "\n".join(fpm_oggetto_pulito(m.get("oggetto")) + "\n" + _fpm_senza_firma(m, profili, mio_pid, False) for m in veri)   # senza: per la categoria
        cats = categorie or FPM_CATEGORIE
        if categorie:                                                           # altra corrispondenza (es. amministrazione): conta l'OGGETTO della prima mail ricevuta
            cat = fpm_categoria(fpm_oggetto_pulito(veri[0].get("oggetto")), cats)
        else:
            cat = next((fpm_categoria(fpm_oggetto_pulito(m.get("oggetto")) + "\n" + (m.get("testo") or "")) for m in veri if m.get("inviato")), None)
        if not cat or cat == "altro":
            cat = fpm_categoria(testo_mail, cats)
        if cat == "altro":
            cat = fpm_categoria(testo, cats)                                        # solo se la mail non basta, guardo anche i PDF
        pat_avvisi = dict((k_, p_) for k_, _e, _c, p_ in cats).get("avvisi")
        if not categorie and pat_avvisi and not any(m.get("inviato") for m in lista):   # medico: scritta solo dallo studio = avviso
            solo_testo = "\n".join(m.get("testo") or "" for m in veri).lower()
            if _fpm_re.search(pat_avvisi, solo_testo):
                cat = "avvisi"
        pers = fpm_persone(testo, profili, mio_pid)
        app = []
        for m in veri:
            if not m.get("inviato"):
                app += [a for a in fpm_appuntamenti(m.get("testo")) if a not in app]
        c = corr.get(k) or {}
        out.append({"chiave": k, "oggetto": fpm_oggetto_pulito(veri[0].get("oggetto")), "messaggi": lista, "categoria": c.get("categoria") or cat,
                    "persone": c.get("persone") if c.get("persone") is not None else pers, "corretta": bool(c), "appuntamenti": app,
                    "ultima": lista[-1].get("data") or "", "prima": lista[0].get("data") or "",
                    "allegati": sum(len(m.get("allegati") or []) for m in lista), "automatiche": sum(1 for m in lista if m.get("automatica"))})
    out.sort(key=lambda c: c["ultima"], reverse=True)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# la posta (Gmail, sola lettura)
# ---------------------------------------------------------------------------------------------------------------------
_FPM_CARTELLA = ["posta_medico"]      # cambia per la durata di una pagina (es. «posta_amm» per Casa → Amministrazione): vedi fpm_archivio_di


class fpm_archivio_di:
    """Usa per un momento un altro archivio (stesso motore, altra corrispondenza): with fpm_archivio_di("posta_amm"): …"""
    def __init__(self, cartella):
        self.c = cartella

    def __enter__(self):
        _FPM_CARTELLA.insert(0, self.c)
        return self

    def __exit__(self, *a):
        _FPM_CARTELLA.pop(0)
        return False


def _fpm_percorso():
    return f"{_FPM_CARTELLA[0]}/{st.session_state['sess']['uid']}.json"


def fpm_archivio():
    try:
        return carica_dati(crea_archivio(), _fpm_percorso()) or {}
    except Exception:
        return {}


def _fpm_mio_indirizzo():
    return (inv_segreto("EMAIL_USER") if "inv_segreto" in globals() else "").lower()


def fpm_posta_pronta():
    return bool(_fpm_os.environ.get("VM_FPM_FINTO")) or ("inv_segreto" in globals() and inv_segreto("EMAIL_USER") and inv_segreto("EMAIL_PASSWORD"))


class _FpmFinta:
    """Solo per le prove automatiche: una «casella» fatta di file .eml in una cartella (VM_FPM_FINTO)."""
    def __init__(self, cartella):
        self.file = sorted(x for x in _fpm_os.listdir(cartella) if x.endswith(".eml"))
        self.cartella = cartella

    def cerca(self, indirizzi):
        out = []
        for i, n in enumerate(self.file):
            g = open(_fpm_os.path.join(self.cartella, n), "rb").read()
            m = _fpm_msg(g, policy=_fpm_pol.default)
            tutti = " ".join(str(m.get(h) or "") for h in ("From", "To", "Cc")).lower()
            if any(a in tutti for a in indirizzi):
                out.append((f"finto{i}", str(m.get("X-Filo") or f"f{i}"), g))
        return out


def _fpm_gmail_cerca(indirizzi, gia):
    """[(id_gmail, filo_gmail, byte)] dei messaggi NUOVI scambiati con questi indirizzi, in tutta la posta (sola lettura)."""
    if _fpm_os.environ.get("VM_FPM_FINTO"):
        return [x for x in _FpmFinta(_fpm_os.environ["VM_FPM_FINTO"]).cerca(indirizzi) if x[0] not in gia]
    imap = _fpm_imap.IMAP4_SSL("imap.gmail.com", 993, timeout=40)
    try:
        imap.login(inv_segreto("EMAIL_USER"), inv_segreto("EMAIL_PASSWORD"))
        cartella = None
        _t, elenco = imap.list()
        for riga in elenco or []:
            r = riga.decode("utf-8", "replace") if isinstance(riga, bytes) else str(riga)
            if "\\All" in r:
                cartella = r.rsplit(' "/" ', 1)[-1].strip()
                break
        imap.select(cartella or "INBOX", readonly=True)                       # «Tutti i messaggi» (posta inviata compresa); sola lettura
        domanda = " OR ".join(f"from:{a} OR to:{a} OR cc:{a} OR {a}" for a in indirizzi)       # anche come testo: le PEC arrivano «per conto di»
        _t, dati = imap.uid("search", None, "X-GM-RAW", '"' + domanda + '"')
        uids = (dati[0] or b"").split()[-FPM_MAX_MESSAGGI:]
        if not uids:
            return []
        _t, info = imap.uid("fetch", b",".join(uids), "(X-GM-MSGID X-GM-THRID)")
        nuovi = []
        for riga in info or []:
            r = riga.decode() if isinstance(riga, bytes) else (riga[0].decode() if isinstance(riga, tuple) else str(riga))
            mu, mm, mt = _fpm_re.search(r"UID (\d+)", r), _fpm_re.search(r"X-GM-MSGID (\d+)", r), _fpm_re.search(r"X-GM-THRID (\d+)", r)
            if mu and mm and mm.group(1) not in gia:
                nuovi.append((mu.group(1), mm.group(1), mt.group(1) if mt else ""))
        out = []
        for uid_, gm, th in nuovi:
            _t, corpo = imap.uid("fetch", uid_, "(BODY.PEEK[])")                 # PEEK: non segna come letto
            grezzo = next((x[1] for x in corpo or [] if isinstance(x, tuple) and len(x) > 1), b"")
            if grezzo:
                out.append((gm, th, grezzo))
        return out
    finally:
        try:
            imap.logout()
        except Exception:
            pass


def fpm_aggiorna(indirizzi, piattaforme=(), cognome=""):
    """Cerca i messaggi nuovi e li archivia. Ritorna (nuovi, messaggio di errore o '')."""
    indirizzi = sorted({x.strip().lower() for x in indirizzi if x and "@" in x})
    if not indirizzi:
        return 0, "Manca l'email del medico: scrivila in «✏️ Modifica i dati»."
    if not fpm_posta_pronta():
        return 0, ("L'app non ha ancora l'accesso alla tua casella Gmail (Secrets EMAIL_USER ed EMAIL_PASSWORD, gli stessi degli avvisi via email).")
    arch = fpm_archivio()
    gia = {m.get("id") for m in arch.get("messaggi") or []}
    try:
        trovati = _fpm_gmail_cerca(indirizzi, gia)
    except _fpm_imap.IMAP4.error as e_:
        return 0, f"Gmail non mi fa entrare ({str(e_)[:80]}). Controlla che la «password per le app» sia ancora valida."
    except Exception as e_:
        return 0, f"Non riesco a leggere la posta adesso ({type(e_).__name__}). Riprova fra poco."
    mio = _fpm_mio_indirizzo()
    nuovi, troppo = [], 0
    for gm, th, grezzo in trovati:
        try:
            x = fpm_leggi_messaggio(grezzo, mio)
        except Exception:
            continue
        piat = {p_.lower() for p_ in piattaforme}
        if x.get("da") in piat and cognome and cognome not in ((x.get("testo") or "") + " " + (x.get("testo_allegati") or "")).lower():
            nuovi.append({"id": gm, "da": x.get("da"), "data": x.get("data"), "escluso": True, "a": []})   # di un altro medico: solo «già visto»
            continue
        allegati = []
        for nome, mime, dati in x.pop("allegati"):
            if len(dati) > FPM_MAX_FILE:
                troppo += 1
                allegati.append({"nome": nome, "mime": mime, "dimensione": len(dati), "troppo_grande": True})
                continue
            fid = _fpm_uuid.uuid4().hex[:12]
            try:
                _ca_scrivi_file(fid, nome, mime, dati)
                allegati.append({"file_id": fid, "nome": nome, "mime": mime, "dimensione": len(dati), "sha": _fpm_hl.sha256(dati).hexdigest()[:16]})
            except Exception:
                allegati.append({"nome": nome, "mime": mime, "dimensione": len(dati), "errore": True})
        x.update(id=gm, filo=("g:" + th) if th else "", allegati=allegati)
        x["automatica"] = fpm_automatica(x)
        if not x.get("inviato"):
            x["mio"] = mio and mio in (x.get("a") or [])
        nuovi.append(x)

    def _fn(d, nuovi=nuovi):
        d["indirizzi_cercati"] = sorted(set(d.get("indirizzi_cercati") or []) | set(indirizzi))
        visti = {m.get("id") for m in d.get("messaggi") or []}
        d["messaggi"] = (list(d.get("messaggi") or []) + [m for m in nuovi if m["id"] not in visti])[-FPM_MAX_MESSAGGI * 2:]
        d["ultimo_controllo"] = _fpm_dt.now().isoformat(timespec="seconds")
    salva_file(_fpm_percorso(), _fn, f"Salute: comunicazioni con il medico (+{len(nuovi)})")
    try:
        carica_dati.clear()
    except Exception:
        pass
    return sum(1 for x in nuovi if not x.get("escluso")), (f"{troppo} allegati sono troppo grandi (oltre 8 MB): aprili da Gmail." if troppo else "")


def _fpm_salva_correzione(chiave, categoria=None, persone=None):
    def _fn(d):
        c = d.setdefault("correzioni", {}).setdefault(chiave, {})
        if categoria is not None:
            c["categoria"] = categoria
        if persone is not None:
            c["persone"] = list(persone)
    salva_file(_fpm_percorso(), _fn, "Salute: comunicazione con il medico corretta")


def _fpm_segna_visto(pid):
    def _fn(d):
        d.setdefault("visti", {})[str(pid)] = _fpm_dt.now().isoformat(timespec="seconds")
    try:
        salva_file(_fpm_percorso(), _fn, "Salute: comunicazioni con il medico viste")
    except Exception:
        pass


def _fpm_segna_archiviato(mid, fid, pid_dest):
    def _fn(d):
        for m in d.get("messaggi") or []:
            if m.get("id") == mid:
                for a in m.get("allegati") or []:
                    if a.get("file_id") == fid:
                        a["archiviato"] = {"pid": pid_dest, "il": _fpm_dt.now().isoformat(timespec="seconds")}
    salva_file(_fpm_percorso(), _fn, "Salute: allegato del medico archiviato")


def fpm_indirizzi(d_medico):
    """Gli indirizzi DIRETTI del medico (suo e del sostituto)."""
    return [x.strip().lower() for x in (d_medico.get("email"), (d_medico.get("sostituto") or {}).get("email")) if x]


def fpm_altri(d_medico, arch=None):
    """Piattaforme e indirizzi aggiunti da te per questo medico (si ricordano per la sua email: valgono per tutte le persone con lo stesso medico)."""
    arch = arch if arch is not None else fpm_archivio()
    agg = ((arch.get("altri_indirizzi") or {}).get(str(d_medico.get("email") or "").lower()) or [])
    return sorted({x.lower() for x in FPM_PIATTAFORME + list(agg) if x} - set(fpm_indirizzi(d_medico)))


def fpm_nuovi(pid, d_medico):
    """Quanti messaggi del medico (non automatici) sono arrivati dopo l'ultima volta che hai aperto la pagina."""
    arch = fpm_archivio()
    if not arch.get("messaggi"):
        return 0
    visto = (arch.get("visti") or {}).get(str(pid)) or ""
    ind, piat, cog = set(fpm_indirizzi(d_medico)), set(fpm_altri(d_medico, arch)), fpm_cognome(d_medico)
    return sum(1 for m in arch["messaggi"] if (m.get("da") in ind or (m.get("da") in piat and fpm_del_medico(m, ind, piat, cog)))
               and not m.get("automatica") and (m.get("data") or "") > visto[:16])


# ---------------------------------------------------------------------------------------------------------------------
# il pulsante nella scheda del medico e la pagina
# ---------------------------------------------------------------------------------------------------------------------
def fpm_admin():
    """La casella Gmail collegata all'app è quella dell'AMMINISTRATORE: solo lui può cercarci dentro (gli altri leggerebbero la sua posta)."""
    try:
        return bool((st.session_state.get("sess") or {}).get("admin"))
    except Exception:
        return False


def fpm_pulsante(pid, d_medico, femmina):
    if not fpm_admin():
        st.caption("📬 Le email con " + ("la dottoressa" if femmina else "il dottore") + " nell'app: la ricerca usa la casella Gmail di chi gestisce l'app, "
                   "quindi è disponibile solo per lui. Le tue email con il medico restano nella tua posta.")
        return
    n = 0
    try:
        n = fpm_nuovi(pid, d_medico)
    except Exception:
        pass
    numero = vg_numero(n) if "vg_numero" in globals() else (f" 🔔{n}" if n else "")
    if st.button("📬 Comunicazioni con " + ("la dottoressa" if femmina else "il dottore") + numero, key="fpm_apri", type="primary", width="stretch",
                 help="Tutte le email scambiate con il medico, cercate nella tua posta e messe in ordine"):
        st.session_state["fpm_vista"] = pid
        st.rerun()


def _fpm_quando(iso):
    try:
        x = _fpm_dt.fromisoformat(iso)
    except Exception:
        return iso or ""
    oggi_ = _fpm_dt.now().date()
    if x.date() == oggi_:
        return "oggi " + x.strftime("%H:%M")
    if x.date() == oggi_ - _fpm_td(days=1):
        return "ieri " + x.strftime("%H:%M")
    return x.strftime("%d/%m/%Y %H:%M")


_FPM_CSS = """<style>
.fpm-conv{border-radius:18px;padding:10px 12px;margin:10px 0 4px;border-left:6px solid var(--c);background:rgba(16,28,58,.9);color:#eaf2ff;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 0 12px color-mix(in srgb,var(--c) 30%,transparent),0 5px 14px rgba(0,0,0,.42)}
.fpm-conv .t{font-weight:900;font-size:1.02rem;line-height:1.25}
.fpm-chip{display:inline-block;border-radius:999px;padding:2px 9px;margin:4px 4px 0 0;font-size:.78rem;font-weight:800;background:color-mix(in srgb,var(--c) 28%,#0c1630);border:1px solid var(--c);color:#fff}
.fpm-sub{font-size:.82rem;opacity:.85;margin-top:3px}
.fpm-msg{border-radius:16px;padding:8px 11px;margin:7px 0;max-width:92%;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.93rem;line-height:1.45}
.fpm-msg.io{margin-left:auto;background:linear-gradient(160deg,#1565c0,#0b3a8a);border:1px solid #64b5f6;color:#fff}
.fpm-msg.lei{margin-right:auto;background:linear-gradient(160deg,#00695c,#004d40);border:1px solid #4db6ac;color:#fff}
.fpm-msg.auto{margin-right:auto;background:rgba(60,70,90,.6);border:1px dashed #90a4ae;color:#cfd8dc;font-size:.82rem}
.fpm-msg .h{font-size:.76rem;opacity:.85;font-weight:700;margin-bottom:3px;white-space:normal}
</style>"""


def fpm_pagina(pid):
    """La pagina 📬 Comunicazioni con il medico."""
    if not fpm_admin():
        st.session_state.pop("fpm_vista", None)
        st.warning("Questa pagina è disponibile solo per chi gestisce l'app (la ricerca usa la sua casella Gmail).")
        return
    f = _fa_dati()
    profili = _fa_profili(f)
    profilo = next((p for p in profili if p["id"] == pid), profili[0])
    d_medico = profilo.get("dottore") or {}
    femmina = d_medico.get("tipo") == "Dottoressa"
    chi = "la dottoressa" if femmina else "il dottore"
    mio_pid = profili[0]["id"] if profili else None
    nomi = {p["id"]: p.get("nome", "") for p in profili}
    if st.button("← Torna alla scheda " + ("della dottoressa" if femmina else "del dottore"), key="fpm_indietro"):
        st.session_state.pop("fpm_vista", None)
        st.rerun()
    st.subheader("📬 Comunicazioni con " + chi + (f" · {d_medico['nome']}" if d_medico.get("nome") else ""))
    st.markdown(_FPM_CSS, unsafe_allow_html=True)
    indirizzi = fpm_indirizzi(d_medico)
    arch = fpm_archivio()
    altri = fpm_altri(d_medico, arch)
    cognome = fpm_cognome(d_medico)
    st.caption("Le email scambiate con " + chi + (" e con il sostituto" if len(indirizzi) > 1 else "") + ", cercate nella tua casella Gmail (" +
               ", ".join(indirizzi + altri) + "), in **sola lettura**: nella posta non si cancella e non si sposta niente."
               + (f" Dalle piattaforme prendo solo i messaggi firmati **{cognome.capitalize()}**." if altri and cognome else ""))
    _fpm_altri_ui(d_medico, arch, cognome)
    # ---- ricerca automatica (se è passato un po') e a richiesta
    try:
        ultimo = _fpm_dt.fromisoformat(arch.get("ultimo_controllo") or "2000-01-01")
    except Exception:
        ultimo = _fpm_dt(2000, 1, 1)
    c1, c2 = st.columns([3, 2], gap="small", vertical_alignment="center")
    cerca = c1.button("🔄 Cerca nuovi messaggi nella mia posta", key="fpm_cerca", width="stretch")
    c2.caption("Ultima ricerca: " + (_fpm_quando(arch["ultimo_controllo"]) if arch.get("ultimo_controllo") else "mai"))
    gia_cercati = set(arch.get("indirizzi_cercati") or [])
    indirizzi_nuovi = bool(set(indirizzi + altri) - gia_cercati) and not st.session_state.get("fpm_tentato_" + pid)   # indirizzo mai cercato: si cerca SUBITO (una volta per sessione)
    if indirizzi_nuovi:
        st.session_state["fpm_tentato_" + pid] = True
    if cerca or indirizzi_nuovi or st.session_state.pop("fpm_cerca_ora", False) or (
            not st.session_state.get("fpm_cercato_" + pid) and _fpm_dt.now() - ultimo > _fpm_td(minutes=FPM_RICERCA_OGNI)):
        st.session_state["fpm_cercato_" + pid] = True
        with st.spinner("Cerco nella tua posta le email con " + chi + "…"):
            n, err = fpm_aggiorna(indirizzi + altri, altri, cognome)
        if err and not n:
            st.session_state.pop("fpm_esito_pre", None)
            st.warning(err)
        else:
            st.session_state["fpm_esito"] = (st.session_state.pop("fpm_esito_pre", "") + " " + (f"✅ {n} messaggi nuovi trovati." if n else "Nessun messaggio nuovo.") + (f" {err}" if err else "")).strip()
            st.rerun()
    if st.session_state.get("fpm_esito"):
        st.success(st.session_state.pop("fpm_esito"))
    arch = fpm_archivio()
    miei = [_fpm_mio_indirizzo(), d_medico.get("mia_email")]
    try:
        miei.append(carica_dati(crea_archivio(), st.session_state["percorso"]).get("avviso_email"))
    except Exception:
        pass
    miei_s = {x.lower() for x in miei if x}
    conv = fpm_conversazioni(arch, indirizzi, profili, mio_pid, miei, altri, cognome)
    if not conv:
        st.info("Ancora nessuna email con " + chi + " nella tua posta. Quando le scrivi (anche da qui, con «✉️ Scrivi un messaggio») o ti risponde, "
                "la conversazione compare qui da sola.")
        return
    if not st.session_state.get("fpm_f_auto", False):                         # le conversazioni fatte SOLO di risposte automatiche non si contano
        conv = [c for c in conv if c["automatiche"] < len(c["messaggi"])]
    if not conv:
        st.info("Ci sono solo risposte automatiche dello studio: accendi «Mostra anche le risposte automatiche» per vederle.")
        st.toggle("Mostra anche le risposte automatiche dello studio", key="fpm_f_auto", value=False)
        return
    # ---- riepilogo per categoria
    conta = {}
    for c in conv:
        conta[c["categoria"]] = conta.get(c["categoria"], 0) + 1
    st.markdown("".join(f"<span class='fpm-chip' style='--c:{FPM_COLORI[k]}'>{FPM_NOMI[k]} · {conta[k]}</span>" for k, *_r in FPM_CATEGORIE if k in conta),
                unsafe_allow_html=True)
    # ---- filtri
    with st.container(border=True):
        f1, f2 = st.columns(2, gap="small")
        cat = f1.selectbox("Categoria", ["tutte"] + [k for k, *_r in FPM_CATEGORIE if k in conta], key="fpm_f_cat",
                           format_func=lambda k: "Tutte" if k == "tutte" else f"{FPM_NOMI[k]} ({conta[k]})")
        opz_p = ["tutte"] + [p["id"] for p in profili] + ["nessuna"]
        per = f2.selectbox("Persona", opz_p, key="fpm_f_per", format_func=lambda k: "Tutte" if k == "tutte" else ("Non indicata" if k == "nessuna" else nomi.get(k, k)))
        cerca_t = st.text_input("🔎 Cerca nelle email", key="fpm_f_txt", placeholder="es. doppler, ricetta, vaccino, lunedì…")
        auto = st.toggle("Mostra anche le risposte automatiche dello studio", key="fpm_f_auto", value=False)
    sel = []
    for c in conv:
        if cat != "tutte" and c["categoria"] != cat:
            continue
        if per == "nessuna" and c["persone"]:
            continue
        if per not in ("tutte", "nessuna") and per not in c["persone"]:
            continue
        if cerca_t.strip():
            q = cerca_t.strip().lower()
            if not any(q in (m.get("testo") or "").lower() or q in (m.get("oggetto") or "").lower() or q in (m.get("testo_allegati") or "").lower() or any(q in (a.get("nome") or "").lower() for a in m.get("allegati") or []) for m in c["messaggi"]):
                continue
        if not auto and c["automatiche"] == len(c["messaggi"]):
            continue
        sel.append(c)
    st.caption(f"**{len(sel)}** conversazioni" + (f" su {len(conv)}" if len(sel) != len(conv) else "") + " · dalla più recente")
    ind = {x.lower() for x in indirizzi}
    ultimo_suo = max((m.get("data") or "" for m in arch.get("messaggi") or [] if fpm_del_medico(m, ind, set(altri), cognome) and m.get("da") not in miei_s
                      and not m.get("automatica")), default="")
    if ultimo_suo and ultimo_suo > ((arch.get("visti") or {}).get(str(pid)) or "")[:16]:
        _fpm_segna_visto(pid)                                                  # solo se c'è qualcosa di nuovo (niente salvataggi a ogni tocco)
    for i, c in enumerate(sel[:60]):
        _fpm_conversazione(c, i, profili, nomi, femmina, auto, pid)
    if len(sel) > 60:
        st.caption(f"…e altre {len(sel) - 60}: usa i filtri o la ricerca.")


def _fpm_conversazione(c, _pos, profili, nomi, femmina, auto, pid):
    i = _fpm_hl.md5(c["chiave"].encode()).hexdigest()[:10]                 # nome FISSO della conversazione (non la posizione: con i filtri cambia)
    col = FPM_COLORI[c["categoria"]]
    msgs = [m for m in c["messaggi"] if auto or not m.get("automatica")]
    pers = "".join(f"<span class='fpm-chip' style='--c:#4fc3f7'>👤 {_fpm_html.escape(nomi.get(p_, p_))}</span>" for p_ in c["persone"]) or \
        "<span class='fpm-chip' style='--c:#78909c'>👤 persona non indicata</span>"
    app = "".join(f"<span class='fpm-chip' style='--c:#42a5f5'>📅 {_fpm_html.escape(a)}</span>" for a in c["appuntamenti"])
    st.markdown(f"<div class='fpm-conv' style='--c:{col}'><div class='t'>{_fpm_html.escape(c['oggetto'])}</div>"
                f"<span class='fpm-chip' style='--c:{col}'>{FPM_NOMI[c['categoria']]}{' ✏️' if c['corretta'] else ''}</span>{pers}{app}"
                f"<div class='fpm-sub'>✉️ {len(c['messaggi']) - c['automatiche']} messaggi" + (f" · 📎 {c['allegati']} allegati" if c["allegati"] else "")
                + f" · ultimo {_fpm_quando(c['ultima'])}</div></div>", unsafe_allow_html=True)
    with st.expander("Leggi la conversazione", expanded=False):
        for j, m in enumerate(msgs):
            classe = "auto" if m.get("automatica") else ("io" if m.get("inviato") else "lei")
            chi = "🤖 Risposta automatica dello studio" if classe == "auto" else ("Tu" if classe == "io" else (m.get("nome_da") or ("La dottoressa" if femmina else "Il dottore")))
            if classe == "lei" and m.get("da") and m.get("da") not in {x.lower() for x in fpm_indirizzi(_fpm_medico_corrente(pid))}:
                chi = "📨 " + (m.get("nome_da") or m.get("da")) + " (messaggio automatico per conto " + ("della dottoressa" if femmina else "del dottore") + ")"
            st.markdown(f"<div class='fpm-msg {classe}'><div class='h'>{_fpm_html.escape(chi)} · {_fpm_quando(m.get('data'))}</div>"
                        f"{_fpm_html.escape(m.get('testo') or '(nessun testo)')}</div>", unsafe_allow_html=True)
            for k_, a in enumerate(m.get("allegati") or []):
                _fpm_allegato(m, a, f"{i}_{a.get('file_id') or k_}", c, profili, nomi)
        r1, r2 = st.columns(2, gap="small")
        with r1.popover("✏️ Correggi", width="stretch"):
            cats = [k for k, *_r in FPM_CATEGORIE]
            nc = st.selectbox("Categoria", cats, index=cats.index(c["categoria"]), format_func=lambda k: FPM_NOMI[k], key=f"fpm_cc_{i}")
            np_ = st.multiselect("Di chi si parla", [p["id"] for p in profili], default=[x for x in c["persone"] if x in nomi], format_func=lambda k: nomi.get(k, k), key=f"fpm_cp_{i}")
            if st.button("💾 Salva la correzione", key=f"fpm_cs_{i}", type="primary", width="stretch"):
                _fpm_salva_correzione(c["chiave"], nc, np_)
                st.rerun()
        if r2.button("↩️ Rispondi", key=f"fpm_risp_{i}", width="stretch", help="Torna alla scheda con il messaggio già pronto (oggetto «Re: …»)"):
            kd = "fa_dott_" + _fpm_re.sub(r"\W+", "_", str(pid))
            st.session_state[kd + "ogg"] = "Re: " + c["oggetto"]
            st.session_state.pop("fpm_vista", None)
            st.rerun()


def fpm_anteprima(nome, mime, dati):
    """Fa vedere l'allegato nella pagina: la foto intera, oppure le pagine del PDF come immagini nitide (si legge anche lo scritto piccolo:
    allarga con due dita). Se il PDF non si apre, si usa l'anteprima di Casa."""
    if str(mime).startswith("image/"):
        st.image(dati, width="stretch")
        return
    try:
        import pymupdf as _fpm_pdf
        with _fpm_pdf.open(stream=dati, filetype="pdf") as doc_:
            n = doc_.page_count
            for i_ in range(min(4, n)):
                pag = doc_[i_]
                largo = max(pag.rect.width, 1)
                dpi = 170 if largo > pag.rect.height else 130                       # pagina orizzontale (come la ricetta): più nitida
                st.image(pag.get_pixmap(dpi=dpi, alpha=False).tobytes("png"), caption=f"{nome} · pagina {i_ + 1} di {n}", width="stretch", _lettore=False)
            if n > 4:
                st.caption(f"Ti mostro le prime 4 pagine su {n}: per le altre usa «⬇️ Salva sul telefono».")
        return
    except TypeError:
        pass
    except Exception:
        pass
    if "_ca_anteprima" in globals():
        try:
            return _ca_anteprima(nome, mime, dati)
        except Exception:
            pass
    st.caption("Anteprima non disponibile per questo file: usa «⬇️ Salva sul telefono».")


def _fpm_allegato(m, a, k, c, profili, nomi):
    nome = a.get("nome") or "allegato"
    icona = "🖼️" if str(a.get("mime", "")).startswith("image/") else "📄"
    if a.get("troppo_grande") or a.get("errore") or not a.get("file_id"):
        st.caption(f"{icona} {nome} · " + ("troppo grande: aprilo da Gmail" if a.get("troppo_grande") else "non salvato: aprilo da Gmail"))
        return
    arch = a.get("archiviato")
    st.markdown(f"<div style='font-size:.88rem;font-weight:700;margin-top:4px'>{icona} {_fpm_html.escape(nome)} · {max(1, int(a.get('dimensione', 0)) // 1024)} KB"
                + (f" · ✅ archiviato in Documenti sanitari ({_fpm_html.escape(nomi.get(arch.get('pid'), ''))})" if arch else "") + "</div>", unsafe_allow_html=True)
    chiave_dl = "fpm_dl_" + a["file_id"]
    if st.session_state.get(chiave_dl):                                     # 👁️ ANTEPRIMA nella pagina (prima di archiviare)
        car = _fa_inv_allegati([{"id": a["file_id"], "nome": nome, "mime": a.get("mime")}]) if "_fa_inv_allegati" in globals() else []
        if not car:
            st.warning("Non riesco ad aprirlo adesso: riprova fra poco.")
        else:
            with st.container(border=True):
                fpm_anteprima(*car[0])
                d1, d2 = st.columns(2, gap="small")
                d1.download_button("⬇️ Salva sul telefono", car[0][2], file_name=car[0][0], mime=car[0][1], key="fpm_dlb_" + k, width="stretch")
                if d2.button("✖ Chiudi anteprima", key="fpm_chiudi_" + k, width="stretch"):
                    st.session_state.pop(chiave_dl, None)
                    st.rerun()
    b1, b2 = st.columns(2, gap="small")
    if not st.session_state.get(chiave_dl) and b1.button("👁️ Apri", key="fpm_ap_" + k, width="stretch", help="Lo vedi qui, prima di archiviarlo"):
        st.session_state[chiave_dl] = True
        st.rerun()
    if not arch:
        dest = (c["persone"] or [None])[0] or (profili[0]["id"] if profili else None)
        if b2.button("🗂️ Archivia in Documenti sanitari", key="fpm_ar_" + k, width="stretch",
                     help=f"Si apre la lettura del documento per {nomi.get(dest, '')}: controlli e confermi, come sempre"):
            car = _fa_inv_allegati([{"id": a["file_id"], "nome": nome, "mime": a.get("mime")}]) if "_fa_inv_allegati" in globals() else []
            if not car:
                st.error("Non riesco ad aprire il file: riprova fra poco.")
                return
            nome_, _mime, dati = car[0]
            coda = st.session_state.setdefault("sp_ds_coda", [])
            sha = _fpm_hl.sha256(dati).hexdigest()
            if not any(x.get("sha") == sha for x in coda):
                coda.insert(0, {"nome": nome_, "dati": dati, "sha": sha})
            _fpm_segna_archiviato(m.get("id"), a["file_id"], dest)
            for kk in ("fpm_vista", "fa_modulo_dottore", "fa_modulo_med", "fa_modulo_evita", "fa_modulo_foglio", "fa_modulo_sanitario", "fa_modulo_tessera"):
                st.session_state.pop(kk, None)
            st.session_state["fa_profilo"] = dest
            st.session_state["sp_modulo"] = {"vista": "docsan", "pid": dest}
            st.rerun()


def _fpm_medico_corrente(pid):
    try:
        return next((p.get("dottore") or {} for p in _fa_profili(_fa_dati()) if p["id"] == pid), {})
    except Exception:
        return {}


def _fpm_altri_ui(d_medico, arch, cognome):
    """📮 Gli altri indirizzi da cui ti scrive il medico (piattaforme per ricette, segreteria): si aggiungono e si tolgono qui."""
    chiave = str(d_medico.get("email") or "").lower()
    agg = list((arch.get("altri_indirizzi") or {}).get(chiave) or [])
    with st.expander(f"📮 Altri indirizzi da cui ti scrive ({len(FPM_PIATTAFORME) + len(agg)})"):
        st.caption("Per esempio la piattaforma che manda i promemoria delle ricette o la segreteria dello studio. Da questi indirizzi prendo **solo** i messaggi "
                   + (f"che portano il nome **{cognome.capitalize()}**" if cognome else "del tuo medico") + " (nel testo o nel PDF allegato): così non entrano quelli di altri medici.")
        for x in FPM_PIATTAFORME:
            st.markdown(f"• {_fpm_html.escape(x)} · _sempre incluso_")
        for x in agg:
            c1, c2 = st.columns([5, 1], gap="small", vertical_alignment="center")
            c1.markdown(f"• {_fpm_html.escape(x)}")
            if c2.button("🗑️", key="fpm_tog_" + _fpm_hl.md5(x.encode()).hexdigest()[:8], help="Togli questo indirizzo"):
                def _fn(d, x=x):
                    lst = d.setdefault("altri_indirizzi", {}).setdefault(chiave, [])
                    if x in lst:
                        lst.remove(x)
                salva_file(_fpm_percorso(), _fn, "Salute: indirizzo del medico tolto")
                st.rerun()
        nuovo = st.text_input("Aggiungi un indirizzo email", key="fpm_nuovo_ind", placeholder="es. segreteria@studiomedico.it")
        if st.button("➕ Aggiungi e cerca", key="fpm_agg_ind", width="stretch"):
            n_ = nuovo.strip().lower()
            if not _fpm_re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", n_):
                st.error("Non sembra un indirizzo email: controlla.")
            elif n_ in fpm_indirizzi(d_medico) or n_ in FPM_PIATTAFORME or n_ in agg:
                st.session_state["fpm_cerca_ora"] = True                           # c'è già: cerco di nuovo comunque
                st.session_state["fpm_esito_pre"] = f"«{n_}» c'era già: ho rifatto la ricerca."
                st.rerun()
            else:
                def _fn(d, n_=n_):
                    d.setdefault("altri_indirizzi", {}).setdefault(chiave, []).append(n_)
                    d["ultimo_controllo"] = "2000-01-01T00:00:00"                 # si cerca subito
                salva_file(_fpm_percorso(), _fn, "Salute: indirizzo del medico aggiunto")
                for k_ in [k_ for k_ in st.session_state if str(k_).startswith("fpm_cercato_")]:
                    st.session_state.pop(k_, None)
                st.rerun()


# ---------------------------------------------------------------------------------------------------------------------
# aggancio alla scheda del medico
# ---------------------------------------------------------------------------------------------------------------------
if "_fa_modulo_dottore" in globals() and "_fpm_dottore_prima" not in globals():
    _fpm_dottore_prima = _fa_modulo_dottore                                                     # noqa: F821

    def _fa_modulo_dottore(pid):                                                                # noqa: F811
        if st.session_state.get("fpm_vista") == pid:
            try:
                _fa_ctx("farmacia:comunicazioni")
            except Exception:
                pass
            return fpm_pagina(pid)
        return _fpm_dottore_prima(pid)
