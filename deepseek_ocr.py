# -*- coding: utf-8 -*-
"""🔎 DEEPSEEK-OCR: la trascrizione fedele dei documenti (prefisso dso_).

RICHIESTA (Leo, 18/12/2026): integrare DeepSeek-OCR (https://github.com/deepseek-ai/DeepSeek-OCR, licenza MIT) dove porta più utilità:
riconoscere e classificare meglio i documenti, qualunque essi siano, e aggiungere funzioni utili.

COME FUNZIONA
• DeepSeek-OCR è un modello «solo lettura»: trasforma la foto o la pagina in TESTO (anche tabelle, in Markdown), molto fedele sul testo stampato.
  Non può girare dentro Streamlit Cloud (serve una scheda grafica), quindi si usa un servizio che lo ospita, con lo stesso «linguaggio» OpenAI:
    SiliconFlow  (SILICONFLOW_API_KEY)  modello deepseek-ai/DeepSeek-OCR
    Novita AI    (NOVITA_API_KEY)       modello deepseek/deepseek-ocr-2 (la versione 2, gennaio 2026), poi deepseek/deepseek-ocr
    DeepInfra    (DEEPINFRA_API_KEY)    modello deepseek-ai/DeepSeek-OCR
  Costo: circa 3 centesimi di dollaro per MILIONE di parole-segno; una pagina costa meno di un millesimo di euro.
  Si può forzare il modello con DSO_MODELLO_<SERVIZIO> (es. DSO_MODELLO_NOVITA = "deepseek/deepseek-ocr").
• Senza nessuna di queste chiavi l'app funziona ESATTAMENTE come prima (Tesseract sul server + IA con le immagini).

DOVE SI USA
1) Lettore unico (I miei documenti, Casa, Lavoro, Auto, Animali) e lettura generale (il_leggi_campi): prima di chiedere all'IA «che documento è»
   e i dati, le pagine vengono trascritte da DeepSeek-OCR; l'IA riceve immagine + testo fedele → meno errori su numeri, importi, codici, date
   e una classificazione più sicura. La trascrizione si salva (tagliata) nella lettura, così la RICERCA trova le parole DENTRO i documenti.
2) Documenti sanitari (il_leggi_sanitario): la trascrizione aiuta tutte le letture e l'arbitro (non sostituisce la lettura dei manoscritti).
3) Manuali e PDF scansionati (Casa → Cerca nei miei manuali, Assistente): al posto di Tesseract, se c'è la chiave; se non risponde, Tesseract.
4) Utilità → «📝 Da foto a testo»: foto o PDF → testo da copiare, file .md/.txt e tabelle in Excel.
Ogni pagina letta si ricorda (in memoria del server, per impronta) per non pagarla due volte."""
import base64 as _dso_b64
import hashlib as _dso_hl
import html.parser as _dso_hp
import io as _dso_io
import os as _dso_os
import re as _dso_re
import threading as _dso_thr
import time as _dso_time

import requests as _dso_req
import streamlit as st

DSO_SERVIZI = {
    "siliconflow": {"nome": "SiliconFlow", "base": "https://api.siliconflow.com/v1", "secret": ["SILICONFLOW_API_KEY"],
                    "modelli": ["deepseek-ai/DeepSeek-OCR"], "link": "https://cloud.siliconflow.com/account/ak",
                    "costo": "credito di benvenuto gratuito, poi pochi centesimi per centinaia di pagine"},
    "novita": {"nome": "Novita AI", "base": "https://api.novita.ai/openai", "secret": ["NOVITA_API_KEY"],
               "modelli": ["deepseek/deepseek-ocr-2", "deepseek/deepseek-ocr"], "link": "https://novita.ai/settings/key-management",
               "costo": "0,03 dollari per milione di segni (una pagina costa meno di un millesimo di euro)"},
    "deepinfra": {"nome": "DeepInfra", "base": "https://api.deepinfra.com/v1/openai", "secret": ["DEEPINFRA_API_KEY", "DEEPINFRA_TOKEN"],
                  "modelli": ["deepseek-ai/DeepSeek-OCR"], "link": "https://deepinfra.com/dash/api_keys",
                  "costo": "0,03 $ in entrata e 0,10 $ in uscita per milione di segni"},
}
DSO_ORDINE = ["siliconflow", "novita", "deepinfra"]
DSO_PROMPT = {"markdown": "<|grounding|>Convert the document to markdown.", "libero": "Free OCR.", "figura": "Parse the figure."}
DSO_MAX_GIORNO = 400                                                      # pagine al giorno per tutta l'app (si cambia con il secret DSO_MAX_GIORNO)

_DSO_GUIDE = {
    "siliconflow": ["Apri il link qui sotto e registrati (anche con Google).", "Vai su **API Keys** e tocca **Create new API key**, poi copiala.",
                    "In Streamlit: **Manage app → Settings → Secrets** e scrivi una riga: `SILICONFLOW_API_KEY = \"la-chiave-copiata\"`, poi **Save**."],
    "novita": ["Apri il link e accedi (anche con Google).", "Ricarica qualche dollaro in **Billing** (bastano per migliaia di pagine).",
               "In **Key Management** tocca **Add New Key** e copiala.", "In Streamlit, nei **Secrets**: `NOVITA_API_KEY = \"la-chiave-copiata\"`, poi **Save**."],
    "deepinfra": ["Apri il link e accedi.", "Tocca **New API Key** e copiala.", "Nei **Secrets** di Streamlit: `DEEPINFRA_API_KEY = \"la-chiave-copiata\"`, poi **Save**."],
}


# ---------------------------------------------------------------------------------------------------------------------
# chiavi, stato, memoria delle pagine già lette
# ---------------------------------------------------------------------------------------------------------------------
def _dso_secret(nome):
    if "_il_secret" in globals():
        return _il_secret(nome)
    try:
        return str(st.secrets.get(nome, "") or "").strip()
    except Exception:
        return ""


def dso_chiave(serv):
    return next((v for v in (_dso_secret(s) for s in DSO_SERVIZI[serv]["secret"]) if v), "")


@st.cache_resource
def _dso_stato_globale():
    return {"pausa": {}, "cache": {}, "ordine_cache": [], "in_corso": {}, "usi": {}, "errore": {}}, _dso_thr.Lock()


_DSO_STATO, _DSO_BLOCCO = _dso_stato_globale()
_DSO_CACHE_MAX = 300


def _dso_in_pausa(serv):
    with _DSO_BLOCCO:
        p = _DSO_STATO["pausa"].get(serv)
    return bool(p and p > _dso_time.time())


def _dso_pausa(serv, secondi, motivo):
    with _DSO_BLOCCO:
        _DSO_STATO["pausa"][serv] = _dso_time.time() + secondi
        _DSO_STATO["errore"][serv] = motivo


def dso_disponibili():
    if _dso_os.environ.get("VM_DSO_FINTO"):
        return ["finto"]
    return [s for s in DSO_ORDINE if dso_chiave(s) and not _dso_in_pausa(s)]


def _dso_tetto():
    try:
        return int(_dso_secret("DSO_MAX_GIORNO") or DSO_MAX_GIORNO)
    except Exception:
        return DSO_MAX_GIORNO


def _dso_usi_oggi():
    with _DSO_BLOCCO:
        return sum(v for (s, g), v in _DSO_STATO["usi"].items() if g == _dso_time.strftime("%Y-%m-%d"))


def dso_attivo():
    """True se DeepSeek-OCR si può usare ora (c'è una chiave e non si è superato il tetto del giorno). Si spegne con DSO = "no" nei Secrets."""
    if str(_dso_secret("DSO") or "").lower() in ("no", "0", "off", "false"):
        return False
    return bool(dso_disponibili()) and _dso_usi_oggi() < _dso_tetto()


# ---------------------------------------------------------------------------------------------------------------------
# pulizia del testo restituito
# ---------------------------------------------------------------------------------------------------------------------
_DSO_RE_REFDET = _dso_re.compile(r"<\|ref\|>(.*?)<\|/ref\|>\s*<\|det\|>.*?<\|/det\|>", _dso_re.S)
_DSO_ETICHETTE = {"text", "title", "sub_title", "subtitle", "table", "image", "figure", "table_caption", "table_footnote", "image_caption",
                  "equation", "header", "footer", "page_number", "list", "caption", "formula", "code", "chart", "abstract"}


def dso_pulisci(testo):
    """Toglie le etichette di posizione (<|ref|>…<|/ref|><|det|>[[…]]<|/det|>) e le ripetizioni a catena che i modelli OCR a volte producono."""
    t = str(testo or "")

    def _ref(m):
        dentro = m.group(1).strip()
        return "" if dentro.lower() in _DSO_ETICHETTE else dentro + "\n"   # in modalità «OCR this image» il testo è DENTRO ref
    t = _DSO_RE_REFDET.sub(_ref, t)
    t = _dso_re.sub(r"<\|/?(ref|det|grounding)\|>", "", t)
    t = _dso_re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)                       # immagini ritagliate che qui non esistono
    righe, out, uguali = t.splitlines(), [], 0
    for r in righe:
        r = r.rstrip()
        if out and r and r == out[-1]:
            uguali += 1
            if uguali >= 3:                                                # più di 3 righe identiche di fila: ripetizione del modello
                continue
        else:
            uguali = 0
        out.append(r)
    t = "\n".join(out)
    t = _dso_re.sub(r"(.{12,80}?)\1{3,}", r"\1", t)                        # stessa frase ripetuta sulla stessa riga
    return _dso_re.sub(r"\n{3,}", "\n\n", t).strip()


# ---------------------------------------------------------------------------------------------------------------------
# la chiamata
# ---------------------------------------------------------------------------------------------------------------------
def _dso_jpeg(img):
    """bytes (jpeg/png/…) oppure PIL.Image → JPEG (lato massimo 2000, sufficiente per la modalità «Gundam» del modello)."""
    from PIL import Image, ImageOps
    if isinstance(img, (bytes, bytearray)):
        if bytes(img[:3]) == b"\xff\xd8\xff" and len(img) < 2_500_000:
            return bytes(img)
        im = ImageOps.exif_transpose(Image.open(_dso_io.BytesIO(img)))
    else:
        im = img
    im = im.convert("RGB")
    im.thumbnail((2000, 2000))
    b = _dso_io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


def _dso_modelli(serv):
    forzato = _dso_secret("DSO_MODELLO_" + serv.upper())
    return ([forzato] if forzato else []) + DSO_SERVIZI[serv]["modelli"]


def _dso_chiama(serv, jpeg, prompt, timeout=90):
    """(testo, errore). errore: '' | 'chiave' | 'limite' | 'modello' | 'rete'."""
    url = DSO_SERVIZI[serv]["base"].rstrip("/") + "/chat/completions"
    intest = {"Authorization": "Bearer " + dso_chiave(serv), "Content-Type": "application/json"}
    immagine = {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + _dso_b64.b64encode(jpeg).decode()}}
    if serv == "siliconflow":
        immagine["image_url"]["detail"] = "high"
    err = "modello"
    for modello in list(dict.fromkeys(_dso_modelli(serv))):
        corpo = {"model": modello, "max_tokens": 4096, "temperature": 0, "stream": False,
                 "messages": [{"role": "user", "content": [immagine, {"type": "text", "text": prompt}]}]}
        try:
            r = _dso_req.post(url, headers=intest, json=corpo, timeout=timeout)
        except Exception as e:
            with _DSO_BLOCCO:
                _DSO_STATO["errore"][serv] = f"rete: {type(e).__name__}"
            return "", "rete"
        if r.status_code == 200:
            try:
                return str(r.json()["choices"][0]["message"]["content"] or ""), ""
            except Exception:
                return "", "rete"
        dett = f"{r.status_code} {modello}: {r.text[:200]}"
        with _DSO_BLOCCO:
            _DSO_STATO["errore"][serv] = dett
        if r.status_code in (401, 403):
            return "", "chiave"
        if r.status_code in (402, 429):
            return "", "limite"
        if r.status_code in (400, 404) and _dso_re.search(r"model", r.text, _dso_re.I):
            continue                                                       # modello non trovato: si prova il prossimo
        if r.status_code >= 500:
            return "", "rete"
        err = "rete"
    return "", err


def _dso_finto(jpeg, modo):
    """Per le prove (VM_DSO_FINTO=1): restituisce il testo scritto in VM_DSO_FINTO_TESTO, con le etichette del modello vero."""
    t = _dso_os.environ.get("VM_DSO_FINTO_TESTO", "Documento di prova")
    return f"<|ref|>text<|/ref|><|det|>[[10, 10, 500, 40]]<|/det|>\n{t}\n"


def dso_leggi_immagine(img, modo="markdown", timeout=90):
    """Trascrive UNA immagine (bytes o PIL). Ritorna (testo pulito, servizio) oppure ("", "") se non si può.
    Le pagine già lette si ricordano per impronta; due richieste uguali nello stesso momento ne fanno una sola."""
    if not dso_attivo():
        return "", ""
    try:
        jpeg = _dso_jpeg(img)
    except Exception:
        return "", ""
    impronta = _dso_hl.sha1(jpeg + modo.encode()).hexdigest()
    with _DSO_BLOCCO:
        if impronta in _DSO_STATO["cache"]:
            return _DSO_STATO["cache"][impronta]
        evento = _DSO_STATO["in_corso"].get(impronta)
        mio = evento is None
        if mio:
            evento = _DSO_STATO["in_corso"][impronta] = _dso_thr.Event()
    if not mio:                                                            # la stessa pagina la sta già leggendo un altro filo
        evento.wait(timeout + 5)
        with _DSO_BLOCCO:
            return _DSO_STATO["cache"].get(impronta, ("", ""))
    esito = ("", "")
    try:
        prompt = DSO_PROMPT.get(modo, DSO_PROMPT["markdown"])
        for serv in dso_disponibili():
            if serv == "finto":
                grezzo, err = _dso_finto(jpeg, modo), ""
            else:
                grezzo, err = _dso_chiama(serv, jpeg, prompt, timeout=timeout)
            if err == "chiave":
                _dso_pausa(serv, 6 * 3600, "chiave non valida")
            elif err == "limite":
                _dso_pausa(serv, 600, "credito o richieste finite")
            elif err == "rete":
                _dso_pausa(serv, 90, "non risponde")
            if grezzo:
                testo = dso_pulisci(grezzo)
                if not testo and modo == "markdown":                       # solo etichette: si riprova senza impaginazione
                    testo = dso_pulisci(_dso_finto(jpeg, "libero") if serv == "finto" else _dso_chiama(serv, jpeg, DSO_PROMPT["libero"], timeout)[0])
                with _DSO_BLOCCO:
                    chiave_g = (serv, _dso_time.strftime("%Y-%m-%d"))
                    _DSO_STATO["usi"][chiave_g] = _DSO_STATO["usi"].get(chiave_g, 0) + 1
                esito = (testo, serv)
                break
    finally:
        with _DSO_BLOCCO:
            if esito[0]:
                _DSO_STATO["cache"][impronta] = esito
                _DSO_STATO["ordine_cache"].append(impronta)
                while len(_DSO_STATO["ordine_cache"]) > _DSO_CACHE_MAX:
                    _DSO_STATO["cache"].pop(_DSO_STATO["ordine_cache"].pop(0), None)
            _DSO_STATO["in_corso"].pop(impronta, None)
        evento.set()
    return esito


def dso_leggi_immagini(immagini, modo="markdown", massimo=4):
    """Più pagine INSIEME (massimo 3 alla volta). Ritorna il testo unito («--- Pagina N ---») oppure ""."""
    immagini = list(immagini or [])[:massimo]
    if not immagini or not dso_attivo():
        return ""
    lavori = [(lambda im=im: dso_leggi_immagine(im, modo)) for im in immagini]
    if "il_in_parallelo" in globals() and len(lavori) > 1:
        ris = il_in_parallelo(lavori, massimo=3)
    else:
        ris = []
        for fn in lavori:
            try:
                ris.append(fn())
            except Exception:
                ris.append(None)
    pezzi = [(i + 1, (r or ("", ""))[0]) for i, r in enumerate(ris)]
    pezzi = [(n, t) for n, t in pezzi if t.strip()]
    if not pezzi:
        return ""
    if len(immagini) == 1:
        return pezzi[0][1]
    return "\n\n".join(f"--- Pagina {n} ---\n{t}" for n, t in pezzi)


def dso_pagine_file(nome, mime, dati, max_pagine=4, lato=2000):
    """Le pagine di una foto o di un PDF come immagini JPEG (per la trascrizione)."""
    out = []
    try:
        if str(mime or "").endswith("pdf") or str(nome or "").lower().endswith(".pdf"):
            try:
                import pymupdf as _mu
            except ImportError:
                import fitz as _mu
            doc = _mu.open(stream=dati, filetype="pdf")
            try:
                for i, pag in enumerate(doc):
                    if i >= max_pagine:
                        break
                    zoom = min(3.0, lato / max(1.0, max(pag.rect.width, pag.rect.height)))
                    out.append(pag.get_pixmap(matrix=_mu.Matrix(zoom, zoom), alpha=False).tobytes("jpeg", jpg_quality=88))
            finally:
                doc.close()
        else:
            out.append(_dso_jpeg(dati))
    except Exception:
        pass
    return out


DSO_INTRO = ("TRASCRIZIONE FEDELE fatta da DeepSeek-OCR (modello specializzato nella lettura dei documenti: molto affidabile su testo stampato, "
             "numeri, importi, codici e tabelle; meno sulla scrittura a mano). Usala per leggere con precisione numeri e parole; "
             "per la struttura e le parti scritte a mano guarda l'immagine.\n")


def dso_aggiungi_al_testo(testo, immagini, massimo=3):
    """Per l'IA: aggiunge al testo la trascrizione delle immagini (se DeepSeek-OCR è attivo e il testo non c'è già)."""
    testo = str(testo or "")
    if not immagini or not dso_attivo() or "DeepSeek-OCR" in testo:
        return testo
    try:
        tr = dso_leggi_immagini(immagini, "markdown", massimo=massimo)
    except Exception:
        tr = ""
    if not tr:
        return testo
    return (DSO_INTRO + tr[:9000] + ("\n\n" + testo if testo.strip() else "")).strip()


def dso_o_tesseract(im, psm="6"):
    """Per i manuali e le scansioni: DeepSeek-OCR se c'è (testo libero, senza impaginazione); altrimenti Tesseract come prima."""
    if dso_attivo():
        t, _s = dso_leggi_immagine(im, "libero")
        if t.strip():
            return t
    if "_doc_tesseract" in globals():
        try:
            return _doc_tesseract(im, psm) or ""
        except Exception:
            return ""
    return ""


def dso_ocr_possibile():
    """C'è almeno un modo di leggere le scansioni (DeepSeek-OCR o Tesseract sul server)."""
    if dso_attivo():
        return True
    return "_doc_ocr_lingue" in globals() and "_doc_tesseract" in globals() and bool(_doc_ocr_lingue())


# ---------------------------------------------------------------------------------------------------------------------
# tabelle (HTML o Markdown) → righe, per Excel
# ---------------------------------------------------------------------------------------------------------------------
class _DsoTabelle(_dso_hp.HTMLParser):
    def __init__(self):
        super().__init__()
        self.tabelle, self._t, self._r, self._c = [], None, None, None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._t = []
        elif tag == "tr" and self._t is not None:
            self._r = []
        elif tag in ("td", "th") and self._r is not None:
            self._c = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._c is not None and self._r is not None:
            self._r.append(" ".join("".join(self._c).split()))
            self._c = None
        elif tag == "tr" and self._r is not None and self._t is not None:
            if any(self._r):
                self._t.append(self._r)
            self._r = None
        elif tag == "table" and self._t is not None:
            if self._t:
                self.tabelle.append(self._t)
            self._t = None

    def handle_data(self, data):
        if self._c is not None:
            self._c.append(data)


def dso_tabelle(testo):
    """Le tabelle trovate nella trascrizione: [[riga, …], …] per ciascuna (HTML <table> o Markdown con |)."""
    testo = str(testo or "")
    p = _DsoTabelle()
    try:
        p.feed(testo)
    except Exception:
        pass
    tabelle = list(p.tabelle)
    blocco = []
    for riga in testo.splitlines() + [""]:
        r = riga.strip()
        if r.startswith("|") and r.count("|") >= 2:
            if not _dso_re.match(r"^\|?\s*:?-{2,}", r.replace(" ", "")[:6]) and not set(r) <= set("|-: "):
                blocco.append([c.strip() for c in r.strip("|").split("|")])
        else:
            if len(blocco) >= 2:
                tabelle.append(blocco)
            blocco = []
    return tabelle


def dso_excel(tabelle):
    """Le tabelle in un file Excel (un foglio per tabella). bytes."""
    from openpyxl import Workbook
    wb = Workbook()
    wb.remove(wb.active)
    for i, t in enumerate(tabelle, 1):
        ws = wb.create_sheet(f"Tabella {i}")
        for riga in t:
            valori = []
            for c in riga:
                s = str(c)
                num = _dso_re.sub(r"[€\s]", "", s)
                if _dso_re.fullmatch(r"-?\d{1,3}(\.\d{3})*(,\d+)?|-?\d+(,\d+)?", num):
                    try:
                        valori.append(float(num.replace(".", "").replace(",", ".")))
                        continue
                    except Exception:
                        pass
                valori.append(s)
            ws.append(valori)
    b = _dso_io.BytesIO()
    wb.save(b)
    return b.getvalue()


def dso_testo_semplice(testo):
    """La trascrizione senza Markdown né HTML (per il file .txt e per copiare)."""
    t = str(testo or "")
    t = _dso_re.sub(r"</(td|th)>\s*", "\t", t)
    t = _dso_re.sub(r"</tr>\s*", "\n", t)
    t = _dso_re.sub(r"<[^>]+>", "", t)
    t = _dso_re.sub(r"^#{1,6}\s*", "", t, flags=_dso_re.M)
    t = t.replace("**", "").replace("__", "")
    return _dso_re.sub(r"\n{3,}", "\n\n", t).strip()


# ---------------------------------------------------------------------------------------------------------------------
# Utilità → «📝 Da foto a testo»
# ---------------------------------------------------------------------------------------------------------------------
def dso_pannello_utilita():
    st.markdown("#### 📝 Da foto a testo (DeepSeek-OCR)")
    st.caption("Fotografa o carica una pagina (anche un PDF scansionato): l'app la trascrive fedelmente, con le tabelle. "
               "Poi puoi copiare il testo, scaricarlo o aprire le tabelle in Excel.")
    if not dso_attivo():
        if dso_ocr_possibile():
            st.info("DeepSeek-OCR non è ancora attivo (manca la chiave): uso la lettura di base del server, meno precisa e senza tabelle.")
        else:
            st.warning("La trascrizione non è disponibile: serve la chiave di DeepSeek-OCR (Utilità → 🤖 Intelligenza artificiale).")
            return
    f = st.file_uploader("Foto o PDF", type=["jpg", "jpeg", "png", "webp", "heic", "pdf"], key="dso_file")
    if not f:
        return
    dati = f.getvalue()
    impronta = _dso_hl.sha1(dati).hexdigest()[:12]
    chiave = "dso_esito_" + impronta
    if chiave not in st.session_state:
        if st.button("📝 Trascrivi", key="dso_vai", type="primary", width="stretch"):
            with st.spinner("Leggo il documento… (circa 10-20 secondi per pagina)"):
                pagine = dso_pagine_file(f.name, f.type, dati, max_pagine=6)
                if dso_attivo():
                    testo = dso_leggi_immagini(pagine, "markdown", massimo=6)
                    fonte = "DeepSeek-OCR"
                else:
                    from PIL import Image
                    testo = "\n\n".join(dso_o_tesseract(Image.open(_dso_io.BytesIO(p)), "6") for p in pagine)
                    fonte = "lettura di base"
            st.session_state[chiave] = {"testo": testo, "fonte": fonte, "nome": _dso_re.sub(r"\.[^.]+$", "", f.name) or "documento"}
            st.rerun()
        return
    es = st.session_state[chiave]
    if not str(es.get("testo") or "").strip():
        st.error("Non sono riuscito a leggere il documento: riprova con una foto più nitida e dritta.")
        if st.button("🔄 Riprova", key="dso_riprova"):
            st.session_state.pop(chiave, None)
            st.rerun()
        return
    st.success(f"Fatto ✅ (letto con {es['fonte']})")
    semplice = dso_testo_semplice(es["testo"])
    st.text_area("Testo (tieni premuto per copiarlo)", semplice, height=320, key="dso_testo_" + impronta)
    with st.expander("👁️ Vedi impaginato"):
        st.markdown(es["testo"], unsafe_allow_html=False)
    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Testo (.txt)", semplice.encode("utf-8"), file_name=es["nome"] + ".txt", mime="text/plain", width="stretch", key="dso_txt")
    c2.download_button("⬇️ Markdown (.md)", es["testo"].encode("utf-8"), file_name=es["nome"] + ".md", mime="text/markdown", width="stretch", key="dso_md")
    tabelle = dso_tabelle(es["testo"])
    if tabelle:
        try:
            st.download_button(f"📊 Tabelle in Excel ({len(tabelle)})", dso_excel(tabelle), file_name=es["nome"] + "_tabelle.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", key="dso_xlsx")
        except Exception:
            pass


# ---------------------------------------------------------------------------------------------------------------------
# Utilità → 🤖 Intelligenza artificiale (amministratore): stato e prova della chiave
# ---------------------------------------------------------------------------------------------------------------------
def dso_blocco_utilita():
    st.markdown("**🔎 DeepSeek-OCR — lettura fedele dei documenti** (facoltativa: trascrive foto e scansioni prima dell'IA, con tabelle; migliora "
                "classificazione, numeri e importi, ricerca dentro i documenti e manuali scansionati)")
    oggi = _dso_time.strftime("%Y-%m-%d")
    st.caption(f"Pagine lette oggi: {_dso_usi_oggi()} su un massimo di {_dso_tetto()} (si cambia con DSO_MAX_GIORNO nei Secrets).")
    for serv in DSO_ORDINE:
        cfg = DSO_SERVIZI[serv]
        ha = bool(dso_chiave(serv))
        with _DSO_BLOCCO:
            pausa = _DSO_STATO["pausa"].get(serv) or 0
            usi = _DSO_STATO["usi"].get((serv, oggi), 0)
            dett = _DSO_STATO["errore"].get(serv) or ""
        stato = ("🟢 chiave presente" if ha else "⚪ nessuna chiave") + (" · ⏸️ in pausa" if ha and pausa > _dso_time.time() else "") + (f" · {usi} pagine oggi" if usi else "")
        with st.expander(f"DeepSeek-OCR con {cfg['nome']} — {stato}"):
            st.markdown(f"**Costo:** {cfg['costo']}  \n**Modello:** {', '.join(_dso_modelli(serv))}")
            if ha:
                if st.button("🧪 Prova questa chiave", key=f"dso_prova_{serv}", width="stretch"):
                    with st.spinner("Provo con una piccola immagine di prova…"):
                        testo, err = _dso_chiama(serv, _dso_immagine_prova(), DSO_PROMPT["libero"], timeout=60)
                    if testo:
                        st.success("Funziona ✅ Ha letto: «" + dso_pulisci(testo)[:120] + "»")
                        with _DSO_BLOCCO:
                            _DSO_STATO["pausa"].pop(serv, None)
                    else:
                        st.error({"chiave": "La chiave non è valida: ricopiala nei Secrets.", "limite": "Credito o richieste finiti: ricarica o riprova più tardi.",
                                  "modello": "Il servizio non ha il modello: scrivimelo e lo aggiorno.", "rete": "Il servizio non risponde: riprova."}.get(err, "Non ha funzionato."))
                        with _DSO_BLOCCO:
                            dett = _DSO_STATO["errore"].get(serv) or dett
                        if dett:
                            st.caption("Dettaglio per Claude: " + dett)
            else:
                st.markdown("**Come avere la chiave (dal telefono):**")
                for i, passo in enumerate(_DSO_GUIDE.get(serv, []), 1):
                    st.markdown(f"{i}. {passo}")
                st.link_button("🔑 Apri la pagina per la chiave", cfg["link"], width="stretch")


def _dso_immagine_prova():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (640, 160), "white")
    d = ImageDraw.Draw(im)
    try:
        from PIL import ImageFont
        fnt = ImageFont.load_default(size=40)
    except Exception:
        fnt = None
    d.text((20, 50), "VitaMemo 2026 OK", fill="black", font=fnt)
    b = _dso_io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return b.getvalue()
