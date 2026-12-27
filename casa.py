# -*- coding: utf-8 -*-
"""SEZIONE «CASA»: i beni della casa, i loro manuali e documenti, le manutenzioni.

È una sezione NUOVA e autonoma: non modifica nessuna funzione esistente. Si aggancia alla Home e alla navigazione "avvolgendo" due funzioni già presenti
(icona_farmacia della Home e schermata_farmacia, che smista le sezioni) e per tutto il resto usa quello che c'è già: salvataggio dei dati, archivio dei file,
sistema di invio (email, WhatsApp, Telegram…), lettura del testo dalle foto (OCR) e la guida con l'assistente. I dati stanno nel file personale, sotto la chiave «casa».

DATI («casa»):
  beni          {id, nome, categoria, sottocategoria, marca, modello, seriale, stanza, acquisto, garanzia_fino, note, creato_il}
  documenti     {id, bene_id, tipo, titolo, categoria, sottocategoria, marca, modello, seriale, data_doc, lingua, link, note,
                 file          il documento ORIGINALE, identico byte per byte (id, nome, mime, sha256, dimensione, originale=True)
                 riconosciuto  i dati letti dal documento, congelati com'erano (con affidabilità e fonte di ogni dato)
                 classificazione  la proposta automatica (tipo, categoria, sottocategoria, bene)
                 conferma      chi l'ha confermata, quando, e cosa ha corretto rispetto alla proposta}
  manutenzioni  {id, bene_id, data, tipo, descrizione, ditta, costo, prossima, documento_id, note}
Quattro livelli separati, come richiesto: documento originale · dati riconosciuti · classificazione · conferma dell'utente. Un errore del riconoscimento
automatico non tocca mai l'originale e non si salva niente senza la conferma di chi usa l'app.
Caricato da app_dispensa.py dopo navigazione.py e trasferimento.py."""
import base64
import hashlib
import io
import html as _html_ca
import json
import re
import urllib.parse
import uuid
from datetime import date, datetime

import streamlit as st

CA_TIPI = ["Manuale d'uso", "Manuale di installazione", "Manuale di manutenzione", "Scheda tecnica", "Certificato di garanzia", "Libretto di impianto",
           "Dichiarazione di conformità", "Istruzioni di montaggio", "Fattura o scontrino", "Documentazione di un intervento",
           "Bolletta o fattura", "Contratto", "Polizza assicurativa", "Ricevuta di pagamento", "Verbale o convocazione di assemblea", "Lettera o comunicazione", "Busta paga", "Certificazione Unica (CU)", "Documento INPS", "Altro"]
_CA_TIPI_LAVORO = ("Busta paga", "Certificazione Unica (CU)", "Documento INPS")                      # stanno nella sezione LAVORO, non in Casa
_CA_TIPI_MANUALI = {"Manuale d'uso", "Manuale di installazione", "Manuale di manutenzione", "Scheda tecnica", "Certificato di garanzia", "Libretto di impianto", "Dichiarazione di conformità", "Istruzioni di montaggio"}
CA_LINGUE = {"it": "Italiano", "en": "Inglese", "de": "Tedesco", "fr": "Francese", "es": "Spagnolo", "": "Non so"}
CA_STANZE = ["Cucina", "Soggiorno", "Camera da letto", "Bagno", "Ingresso", "Studio", "Lavanderia", "Garage", "Cantina", "Giardino", "Terrazzo", "Tutta la casa", "Altro"]
CA_TIPI_MANUTENZIONE = ["Controllo", "Manutenzione ordinaria", "Manutenzione straordinaria", "Riparazione", "Pulizia o sostituzione filtri", "Altro"]
_CA_MIME = {"application/pdf", "image/jpeg", "image/png", "image/webp", "text/plain"}
_CA_MAX_BYTE = 8 * 1024 * 1024
CA_CATEGORIE = {
    "Riscaldamento e acqua calda": ["Caldaia", "Scaldabagno", "Stufa o camino", "Pompa di calore", "Termostato e cronotermostato", "Radiatori e termosifoni"],
    "Climatizzazione": ["Condizionatore", "Deumidificatore", "Purificatore d'aria", "Ventilatore"],
    "Elettrodomestici": ["Frigorifero", "Congelatore", "Lavatrice", "Asciugatrice", "Lavastoviglie", "Forno", "Piano cottura", "Microonde", "Cappa", "Altro elettrodomestico"],
    "TV e elettronica": ["Televisore", "Decoder e lettore", "Impianto audio", "Computer e stampante", "Rete e modem", "Altro dispositivo"],
    "Sicurezza e allarmi": ["Allarme e antifurto", "Videocitofono e telecamere", "Rilevatore di fumo o gas", "Serratura e cancello"],
    "Impianti elettrici e idraulici": ["Impianto elettrico", "Impianto idraulico", "Fotovoltaico", "Pompa e autoclave"],
    "Attrezzature e utensili": ["Utensile elettrico", "Giardinaggio", "Pulizia e aspirazione", "Altra attrezzatura"],
    "Altro": ["Altro"],
}

# parole che fanno riconoscere (categoria, sottocategoria)
_CA_PAROLE = [
    ("Riscaldamento e acqua calda", "Caldaia", ["caldaia", "boiler", "generatore di calore", "condensazione", "boilers", "heating boiler", "kessel", "chaudiere", "caldera"]),
    ("Riscaldamento e acqua calda", "Scaldabagno", ["scaldabagno", "scaldacqua", "water heater", "warmwasserspeicher"]),
    ("Riscaldamento e acqua calda", "Stufa o camino", ["stufa", "camino", "pellet", "inserto"]),
    ("Riscaldamento e acqua calda", "Pompa di calore", ["pompa di calore", "heat pump", "waermepumpe"]),
    ("Riscaldamento e acqua calda", "Termostato e cronotermostato", ["cronotermostato", "termostato", "thermostat"]),
    ("Climatizzazione", "Condizionatore", ["condizionatore", "climatizzatore", "split", "air conditioner", "klimaanlage", "climatiseur", "aire acondicionado"]),
    ("Climatizzazione", "Deumidificatore", ["deumidificatore", "dehumidifier"]),
    ("Climatizzazione", "Purificatore d'aria", ["purificatore", "air purifier"]),
    ("Elettrodomestici", "Frigorifero", ["frigorifero", "frigo", "refrigerator", "fridge", "kuehlschrank", "refrigerateur", "frigorifico", "combinato"]),
    ("Elettrodomestici", "Congelatore", ["congelatore", "freezer", "gefrierschrank"]),
    ("Elettrodomestici", "Lavatrice", ["lavatrice", "washing machine", "waschmaschine", "lave-linge", "lavadora"]),
    ("Elettrodomestici", "Asciugatrice", ["asciugatrice", "tumble dryer", "dryer", "trockner"]),
    ("Elettrodomestici", "Lavastoviglie", ["lavastoviglie", "dishwasher", "geschirrspueler", "lave-vaisselle", "lavavajillas"]),
    ("Elettrodomestici", "Forno", ["forno", "oven", "backofen", "four "]),
    ("Elettrodomestici", "Piano cottura", ["piano cottura", "piano di cottura", "cooktop", "hob", "kochfeld"]),
    ("Elettrodomestici", "Microonde", ["microonde", "microwave", "mikrowelle"]),
    ("Elettrodomestici", "Cappa", ["cappa aspirante", "cappa", "range hood", "dunstabzugshaube"]),
    ("TV e elettronica", "Televisore", ["televisore", "televisione", "smart tv", "led tv", "oled", "qled", "television", "fernseher", "telefunken"]),
    ("TV e elettronica", "Impianto audio", ["soundbar", "altoparlante", "speaker", "impianto audio", "casse"]),
    ("TV e elettronica", "Computer e stampante", ["stampante", "printer", "notebook", "laptop", "computer", "tablet"]),
    ("TV e elettronica", "Rete e modem", ["router", "modem", "ripetitore wifi", "access point"]),
    ("TV e elettronica", "Decoder e lettore", ["decoder", "lettore dvd", "blu-ray", "set-top"]),
    ("Sicurezza e allarmi", "Allarme e antifurto", ["antifurto", "allarme", "centralina", "sirena", "alarm system"]),
    ("Sicurezza e allarmi", "Videocitofono e telecamere", ["videocitofono", "citofono", "telecamera", "videosorveglianza", "camera ip"]),
    ("Sicurezza e allarmi", "Rilevatore di fumo o gas", ["rilevatore di fumo", "rilevatore di gas", "smoke detector", "co detector"]),
    ("Sicurezza e allarmi", "Serratura e cancello", ["serratura", "cancello", "automazione cancello", "porta blindata"]),
    ("Impianti elettrici e idraulici", "Fotovoltaico", ["fotovoltaico", "inverter", "pannelli solari", "photovoltaic"]),
    ("Impianti elettrici e idraulici", "Impianto elettrico", ["quadro elettrico", "interruttore differenziale", "salvavita", "impianto elettrico", "contatore elettrico"]),
    ("Impianti elettrici e idraulici", "Impianto idraulico", ["impianto idraulico", "rubinetto", "miscelatore", "scarico", "addolcitore"]),
    ("Impianti elettrici e idraulici", "Pompa e autoclave", ["autoclave", "pompa sommersa", "elettropompa"]),
    ("Attrezzature e utensili", "Utensile elettrico", ["trapano", "avvitatore", "smerigliatrice", "sega", "levigatrice", "power tool"]),
    ("Attrezzature e utensili", "Giardinaggio", ["tagliaerba", "decespugliatore", "tosaerba", "soffiatore", "motosega", "lawn mower"]),
    ("Attrezzature e utensili", "Pulizia e aspirazione", ["aspirapolvere", "idropulitrice", "scopa elettrica", "vacuum cleaner", "robot aspirapolvere", "staubsauger"]),
]
_CA_MARCHE = ["Bosch", "Siemens", "Whirlpool", "Samsung", "LG", "Beko", "Candy", "Hoover", "Ariston", "Indesit", "Hotpoint", "Electrolux", "AEG", "Zanussi", "Miele", "Smeg",
              "Haier", "Hisense", "Panasonic", "Philips", "Sony", "Sharp", "Toshiba", "Telefunken", "TCL", "Xiaomi", "Apple", "Daikin", "Mitsubishi", "Fujitsu", "Midea", "Hitachi",
              "Vaillant", "Baxi", "Immergas", "Beretta", "Riello", "Viessmann", "Junkers", "Ferroli", "Bertelli", "Saunier Duval", "Tecnogas", "Chaffoteaux", "Lg Electronics",
              "De'Longhi", "Delonghi", "Dyson", "Rowenta", "Bialetti", "Kenwood", "Bticino", "Vimar", "Gewiss", "Hager", "Abb", "Legrand", "Ajax", "Urmet", "Comelit", "Fermax",
              "Makita", "Black+Decker", "Black & Decker", "Stihl", "Husqvarna", "Karcher", "Kärcher", "Einhell", "Bosch Professional", "Brother", "Epson", "Canon", "Hp", "Tp-Link", "Netgear",
              "Fritz", "Teka", "Franke", "Foster", "Rex", "Electrolux Rex", "Ignis", "Liebherr", "Gorenje", "Bauknecht", "Neff", "Gaggenau", "Grundig", "Brandt", "Fagor"]
_CA_STOPWORD = {
    "it": {"il", "lo", "la", "gli", "le", "di", "del", "della", "dei", "che", "per", "con", "non", "una", "uno", "sono", "questo", "questa", "prima", "dopo", "utilizzo", "istruzioni", "apparecchio", "uso", "della"},
    "en": {"the", "and", "of", "to", "is", "in", "for", "with", "this", "that", "are", "not", "before", "use", "instructions", "appliance", "you", "your", "please", "warning"},
    "de": {"der", "die", "das", "und", "ist", "nicht", "mit", "fuer", "für", "bedienungsanleitung", "gerät", "geraet", "vor", "sie", "bitte", "sicherheitshinweise"},
    "fr": {"le", "la", "les", "et", "de", "des", "du", "pour", "avec", "pas", "est", "avant", "utilisation", "appareil", "vous", "notice", "veuillez"},
    "es": {"el", "los", "las", "y", "de", "del", "para", "con", "no", "es", "antes", "uso", "aparato", "usted", "instrucciones", "manual"},
}
_CA_TIPI_PAROLE = [
    ("Manuale di installazione", ["manuale di installazione", "istruzioni per l'installazione", "istruzioni di installazione", "installation manual", "installation instructions", "montageanleitung", "notice d'installation", "manual de instalacion", "installatore"]),
    ("Manuale di manutenzione", ["manuale di manutenzione", "manutenzione ordinaria", "maintenance manual", "wartungsanleitung", "servicing", "libretto di manutenzione"]),
    ("Libretto di impianto", ["libretto di impianto", "libretto d'impianto", "rapporto di controllo", "rapporto di efficienza energetica", "libretto di centrale"]),
    ("Certificato di garanzia", ["certificato di garanzia", "condizioni di garanzia", "garanzia convenzionale", "warranty card", "warranty certificate", "garantie", "garantia"]),
    ("Dichiarazione di conformità", ["dichiarazione di conformit", "declaration of conformity", "konformitaetserklaerung", "dichiarazione ce", "marcatura ce"]),
    ("Istruzioni di montaggio", ["istruzioni di montaggio", "istruzioni per il montaggio", "assembly instructions", "assembly guide", "montaggio"]),
    ("Scheda tecnica", ["scheda tecnica", "datasheet", "data sheet", "technical data", "dati tecnici", "caratteristiche tecniche", "technische daten", "fiche technique", "etichetta energetica"]),
    ("Fattura o scontrino", ["fattura", "scontrino", "ricevuta fiscale", "invoice", "receipt", "rechnung", "documento commerciale"]),
    ("Documentazione di un intervento", ["rapporto di intervento", "foglio di intervento", "intervento tecnico", "service report", "verbale di intervento"]),
    ("Manuale d'uso", ["manuale d'uso", "manuale di istruzioni", "istruzioni per l'uso", "libretto di istruzioni", "user manual", "owner's manual", "operating instructions", "instruction manual",
                       "bedienungsanleitung", "gebrauchsanweisung", "mode d'emploi", "notice d'utilisation", "manual de usuario", "manual de instrucciones", "istruzioni d'uso", "manuale utente"]),
]
_CA_MESI_NOMI = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
                 "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12}


def _ca_sha(b):
    return hashlib.sha256(b).hexdigest()


def _ca_norm(t):
    import unicodedata
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.category(c).startswith("M"))


# ---------------------------------------------------------------------------------------------------------------------
# Lettura del testo
# ---------------------------------------------------------------------------------------------------------------------
def _ca_ocr_due(im):
    """I due modi di leggere una foto (testo in righe e testo sparso). Se il server ha più di un processore, insieme (si dimezza l'attesa); il testo è lo stesso."""
    try:
        if (os.cpu_count() or 1) >= 2:
            from concurrent.futures import ThreadPoolExecutor as _TPE
            with _TPE(2) as _ex:
                a_, b_ = _ex.submit(_doc_tesseract, im, "6"), _ex.submit(_doc_tesseract, im, "11")
                return [a_.result(), b_.result()]
    except Exception:
        pass
    return [_doc_tesseract(im, "6"), _doc_tesseract(im, "11")]


def _ca_ocr_pdf(dati, max_pagine=3):
    """Per i PDF che sono solo immagini (scansioni): trasforma le prime pagine in immagini e le legge con l'OCR, come una foto. Ritorna il testo (vuoto se non riesce).
    18/12/2026: con la chiave di DeepSeek-OCR le pagine le trascrive lui (più fedele, tabelle comprese); se non risponde, Tesseract come prima."""
    if "dso_attivo" in globals() and dso_attivo():
        try:
            t_ = dso_leggi_immagini(dso_pagine_file("scansione.pdf", "application/pdf", dati, max_pagine=max_pagine), "markdown", massimo=max_pagine)
            if len(re.sub(r"\s+", "", t_)) >= 40:
                return t_
        except Exception:
            pass
    if not ("_doc_ocr_lingue" in globals() and "_doc_tesseract" in globals() and _doc_ocr_lingue()):
        return ""
    try:
        try:
            import pymupdf as _mu
        except Exception:
            import fitz as _mu
        from PIL import Image
        doc = _mu.open(stream=dati, filetype="pdf")
        lavori = []
        for i in range(min(max_pagine, doc.page_count)):
            pix = doc[i].get_pixmap(dpi=170, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            im.thumbnail((2400, 2400))
            lavori.append((im, "6"))
            if i == 0:                                                       # la prima pagina (copertina, dati dell'apparecchio) si legge con due metodi
                lavori.append((im, "11"))
        doc.close()
        try:                                                                 # tutte le letture INSIEME, una per processore (stesso testo, nello stesso ordine)
            from concurrent.futures import ThreadPoolExecutor as _TPE
            with _TPE(max(1, min(len(lavori), os.cpu_count() or 1))) as _ex:
                parti = list(_ex.map(lambda x: _doc_tesseract(x[0], x[1]), lavori))
        except Exception:
            parti = [_doc_tesseract(im_, psm_) for im_, psm_ in lavori]
        return "\n".join(parti)
    except Exception:
        return ""


@st.cache_resource
def _ca_memoria_testi():
    """Testi già estratti (per impronta del file): rileggere lo stesso file (rilettura, ricatalogazione, anteprima) non rifà l'OCR. Una per tutto il server."""
    import collections as _col_ca
    import threading as _thr_ca
    return _col_ca.OrderedDict(), _thr_ca.Lock()


def ca_estrai_testo(nome, mime, dati, max_pagine=8, max_car=24000):
    """(testo, info) — come _ca_estrai_testo_vero, ma lo stesso file si legge una volta sola (l'OCR di una foto può richiedere molti secondi)."""
    try:
        import hashlib as _hl_ca
        chiave = (_hl_ca.sha1(dati or b"").hexdigest(), str(mime or ""), int(max_pagine), int(max_car))
        mem, blocco = _ca_memoria_testi()
        with blocco:
            if chiave in mem:
                mem.move_to_end(chiave)
                t_, i_ = mem[chiave]
                return t_, dict(i_)
    except Exception:
        mem = blocco = chiave = None
    t_, i_ = _ca_estrai_testo_vero(nome, mime, dati, max_pagine, max_car)
    if mem is not None and (t_ or "").strip():                              # si ricorda solo una lettura riuscita (se fallisce, la prossima volta si riprova)
        try:
            with blocco:
                mem[chiave] = (t_, dict(i_ or {}))
                while len(mem) > 300:
                    mem.popitem(last=False)
        except Exception:
            pass
    return t_, i_


def _ca_estrai_testo_vero(nome, mime, dati, max_pagine=8, max_car=24000):
    """(testo, info). Dai PDF con testo si legge il testo; dalle foto e dalle scansioni, se c'è, con l'OCR. info = {pagine, titolo, data_meta, scansione, metodo}."""
    info = {"pagine": None, "titolo": "", "data_meta": None, "scansione": False, "metodo": ""}
    if mime == "text/plain":                                                  # il testo di un messaggio di posta (senza allegati)
        try:
            testo = (dati or b"").decode("utf-8")
        except UnicodeDecodeError:
            testo = (dati or b"").decode("latin-1", "replace")
        info["metodo"], info["testo_p1"] = "testo del messaggio", testo[:6000]
        return testo[:max_car], info
    if mime == "application/pdf":
        try:                                                                  # 1) PyMuPDF, se c'è: tiene meglio in ordine righe, colonne e tabelle
            try:
                import pymupdf as _mu
            except Exception:
                import fitz as _mu
            doc = _mu.open(stream=dati, filetype="pdf")
            info["pagine"] = doc.page_count
            try:
                meta = doc.metadata or {}
                info["titolo"] = str(meta.get("title") or "").strip()
                m = re.match(r"D:(\d{4})(\d{2})(\d{2})", str(meta.get("creationDate") or ""))
                if m:
                    info["data_meta"] = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except Exception:
                pass
            parti = []
            for i in range(min(max_pagine, doc.page_count)):
                try:
                    parti.append(doc[i].get_text("text", sort=True) or "")
                except Exception:
                    parti.append("")
            doc.close()
            testo = "\n".join(parti)[:max_car]
            if len(re.sub(r"\s+", "", testo)) >= 40:
                info["metodo"], info["testo_p1"] = "testo del PDF", (parti[0] if parti else "")[:6000]
                return testo, info
        except Exception:
            pass
        try:                                                                  # 2) pypdf
            import pypdf
            r = pypdf.PdfReader(io.BytesIO(dati))
            info["pagine"] = len(r.pages)
            try:
                meta = r.metadata or {}
                info["titolo"] = str(meta.get("/Title") or "").strip()
                m = re.match(r"D:(\d{4})(\d{2})(\d{2})", str(meta.get("/CreationDate") or ""))
                if m:
                    info["data_meta"] = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except Exception:
                pass
            parti = []
            for pag in list(r.pages)[:max_pagine]:
                try:
                    parti.append(pag.extract_text() or "")
                except Exception:
                    continue
            testo = "\n".join(parti)[:max_car]
            info["metodo"], info["testo_p1"] = "testo del PDF", (parti[0] if parti else "")[:6000]
            if len(re.sub(r"\s+", "", testo)) < 40:
                ocr = _ca_ocr_pdf(dati)                                      # PDF senza testo = scansione: si prova a leggerlo come una foto
                if len(re.sub(r"\s+", "", ocr)) >= 40:
                    info["metodo"], info["ocr_pdf"] = "lettura del PDF scansionato (OCR)", True
                    return ocr[:max_car], info
                info["scansione"] = True
                return "", info
            return testo, info
        except Exception:
            ocr = _ca_ocr_pdf(dati)
            if len(re.sub(r"\s+", "", ocr)) >= 40:
                info["metodo"], info["ocr_pdf"] = "lettura del PDF scansionato (OCR)", True
                return ocr[:max_car], info
            info["scansione"] = True
            return "", info
    if "_doc_ocr_lingue" in globals() and "_doc_tesseract" in globals() and _doc_ocr_lingue():
        try:
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(dati))).convert("RGB")
            im.thumbnail((2400, 2400))
            if "dso_attivo" in globals() and dso_attivo():               # 18/12/2026: DeepSeek-OCR, se c'è la chiave
                t_ds, _s = dso_leggi_immagine(im, "markdown")
                if len(re.sub(r"\s+", "", t_ds)) >= 20:
                    info["metodo"] = "lettura della foto (DeepSeek-OCR)"
                    return t_ds[:max_car], info
            testi = _ca_ocr_due(im)
            info["metodo"] = "lettura della foto (OCR)"
            return "\n".join(testi)[:max_car], info
        except Exception:
            return "", info
    return "", info


# ---------------------------------------------------------------------------------------------------------------------
# Riconoscimento dei dati
# ---------------------------------------------------------------------------------------------------------------------
def ca_lingua(testo):
    parole = re.findall(r"[a-zà-ÿ']+", (testo or "").lower())
    if len(parole) < 12:
        return "", "bassa"
    punti = {l: sum(1 for p in parole if p in sw) for l, sw in _CA_STOPWORD.items()}
    ordine = sorted(punti.items(), key=lambda x: -x[1])
    (l1, p1), (_, p2) = ordine[0], ordine[1]
    if p1 < 3:
        return "", "bassa"
    return l1, ("alta" if p1 >= 2 * max(p2, 1) and p1 >= 6 else "media")


def ca_tipo(testo, nome_file=""):
    t = _ca_norm((nome_file or "") + "\n" + (testo or "")[:6000])
    migliore, punti_m = "", 0
    for tipo, parole in _CA_TIPI_PAROLE:
        punti = sum(t.count(_ca_norm(p)) for p in parole)
        if tipo == "Fattura o scontrino":
            punti = max(0, punti - 1)                                         # una sola parola «fattura» non basta: nei manuali compare per ricordare di conservarla
        if punti > punti_m or (punti == punti_m and punti and tipo.startswith("Manuale")):
            migliore, punti_m = tipo, punti
    if migliore:
        return migliore, ("alta" if punti_m >= 3 else "media")
    return "", "bassa"


def ca_categoria(testo, nome_file=""):
    """(categoria, sottocategoria, affidabilità). Dà più peso al nome del file e all'inizio del documento."""
    inizio = _ca_norm((nome_file or "") + " " + (testo or "")[:1500])
    tutto = _ca_norm(testo or "")
    miglior, punti_m = None, 0
    for cat, sotto, parole in _CA_PAROLE:
        p = 0
        for w in parole:
            wn = _ca_norm(w)
            p += 4 * inizio.count(wn) + min(tutto.count(wn), 12)
        if p > punti_m:
            miglior, punti_m = (cat, sotto), p
    if miglior and punti_m >= 3:
        return miglior[0], miglior[1], ("alta" if punti_m >= 12 else "media")
    return "", "", "bassa"


def ca_marca(testo, nome_file=""):
    """(marca, affidabilità): la marca più citata all'inizio del documento (o nel nome del file); poi quella dopo «prodotto da / fabbricante»."""
    inizio = (nome_file or "") + " " + (testo or "")[:2500]
    migliore, punti_m = "", 0
    for marca in _CA_MARCHE:
        n = len(re.findall(r"(?<![A-Za-z])" + re.escape(marca) + r"(?![A-Za-z])", inizio, re.I)) * 3 + len(re.findall(r"(?<![A-Za-z])" + re.escape(marca) + r"(?![A-Za-z])", testo or "", re.I))
        if n > punti_m:
            migliore, punti_m = marca, n
    if migliore:
        migliore = {"Lg Electronics": "LG", "Delonghi": "De'Longhi", "Hp": "HP", "Abb": "ABB", "Aeg": "AEG", "Tcl": "TCL"}.get(migliore, migliore)
        return migliore, ("alta" if punti_m >= 4 else "media")
    m = re.search(r"(?:prodotto da|fabbricante|fabbricato da|costruttore|manufacturer|produced by|made by|distribuito da|hersteller)\s*[:.]?\s*([A-Z][A-Za-z0-9&.\- ]{2,30})", testo or "")
    if m:
        return m.group(1).strip().split("\n")[0].strip(" .-"), "bassa"
    return "", "bassa"


_RE_MODELLO = re.compile(r"(?<![A-Za-z])(?:mod(?:ello|el|\.)|model(?:l)?|tipo|type|art(?:icolo|\.)|cod(?:ice)?\.?|ref(?:erence|\.)?|modell)\s*(?:n(?:umber|\.)?|no\.?|nr\.?|:)?\s*[:.#]?\s*"
                         r"([A-Z0-9][A-Z0-9\-/.]{0,24}(?:[ ][A-Z0-9][A-Z0-9\-/.]{1,14})?)", re.I)
_RE_SERIALE = re.compile(r"(?<![A-Za-z])(?:s/?n\b|serial(?:\s*(?:number|no\.?|nr\.?))?|n(?:umero|\.|°)?\s*(?:di\s*)?serie|matricola|seriennummer|n[º°]\s*de\s*serie|num[ée]ro de s[ée]rie)\s*[:.#]?\s*([A-Z0-9][A-Z0-9\-]{5,24})", re.I)


def _cerca_tutti(modello, testo):
    """Tutte le corrispondenze, anche vicine: se una non va bene si riparte da un carattere dopo (così non si «mangia» la successiva)."""
    pos = 0
    while True:
        m = modello.search(testo, pos)
        if not m:
            return
        yield m
        pos = m.start() + 1


def ca_modello(testo, marca=""):
    """(modello, affidabilità): dalle etichette «Modello / Model / Tipo…»; altrimenti il codice scritto accanto alla marca."""
    t = testo or ""
    for m in _cerca_tutti(_RE_MODELLO, t):
        pezzi = m.group(1).strip(".-/").split()
        if len(pezzi) == 2 and not re.search(r"\d", pezzi[1]):
            pezzi = pezzi[:1]
        v = " ".join(pezzi)
        if re.search(r"\d", v) and len(v) >= 4 and not re.fullmatch(r"\d{4}", v) and v.lower() not in ("1234", "000000"):
            return v.upper(), "alta"
    if marca:
        m = re.search(re.escape(marca) + r"\s+([A-Z][A-Z0-9\-/]{3,20})", t)
        if m and re.search(r"\d", m.group(1)):
            return m.group(1).upper(), "media"
    return "", "bassa"


def ca_seriale(testo):
    for m in _cerca_tutti(_RE_SERIALE, testo or ""):
        v = m.group(1).strip(".-")
        if re.search(r"\d", v):
            return v.upper(), "alta"
    return "", "bassa"


def ca_data(testo, data_meta=None, anni_validi=(1990, 2100)):
    """(data, fonte, affidabilità). Cerca date vicine a parole come «data / edizione / revisione»; poi una data qualsiasi; poi i metadati del PDF."""
    t = testo or ""
    def costruisci(g, m, a):
        try:
            a = int(a); a = a + 2000 if a < 100 else a
            if not (anni_validi[0] <= a <= anni_validi[1]):
                return None
            return date(a, int(m), int(g) if g else 1)
        except (ValueError, TypeError):
            return None
    chiave = r"(?:data|date|datum|edizione|edition|rev(?:isione|\.)?|revision|versione|version|aggiornamento|stand|fecha|publicado)"
    for m in re.finditer(chiave + r"\s*[:.]?\s*(?:(\d{1,2})[./\-])?(\d{1,2})[./\-](\d{4}|\d{2})\b", t, re.I):
        d = costruisci(m.group(1), m.group(2), m.group(3))
        if d:
            return d, "testo", "media"
    for m in re.finditer(chiave + r"\s*[:.]?\s*(\d{1,2})?\s*(" + "|".join(_CA_MESI_NOMI) + r")\s+(\d{4})", t, re.I):
        d = costruisci(m.group(1), _CA_MESI_NOMI[m.group(2).lower()], m.group(3))
        if d:
            return d, "testo", "media"
    for m in re.finditer(r"(?:ed(?:izione|ition|\.)|rev\.?)\s*[:.]?\s*(?:\d+\s*[-/ ])?(20\d{2}|19\d{2})\b", t, re.I):
        d = costruisci(None, 1, m.group(1))
        if d:
            return d, "testo", "bassa"
    for m in re.finditer(r"\b(\d{1,2})[./\-](\d{1,2})[./\-](20\d{2}|19\d{2})\b", t):
        d = costruisci(m.group(1), m.group(2), m.group(3))
        if d:
            return d, "testo", "bassa"
    if data_meta:
        return data_meta, "dati del file", "bassa"
    return None, "", "bassa"


# ---------------------------------------------------------------------------------------------------------------------
# BOLLETTE, FATTURE E DOCUMENTI DI CASA (non solo manuali): chi li ha emessi, di cosa parlano, quanto, quando, per quale periodo
# ---------------------------------------------------------------------------------------------------------------------
CA_ARGOMENTI = ["Luce", "Gas", "Luce e Gas", "Acqua", "Telefono e Internet", "Rifiuti (TARI)", "Condominio", "Assicurazioni", "Tasse e imposte",
                "Contratti, affitto e mutuo", "Interventi e riparazioni", "Buste paga", "Acquisti e garanzie", "Manuali e istruzioni", "Altro"]
_CA_ICONE_ARG = {"Luce": "💡", "Gas": "🔥", "Luce e Gas": "💡🔥", "Acqua": "💧", "Telefono e Internet": "📞", "Rifiuti (TARI)": "🗑️", "Condominio": "🏢", "Assicurazioni": "🛡️",
                 "Tasse e imposte": "🏛️", "Contratti, affitto e mutuo": "📝", "Interventi e riparazioni": "🛠️", "Buste paga": "💼", "Acquisti e garanzie": "🧾", "Manuali e istruzioni": "📚", "Altro": "📁"}
_CA_ARG_APPARECCHIO = {"Manuali e istruzioni", "Acquisti e garanzie"}
_CA_TIPI_UTENZA = ["Bolletta o fattura", "Contratto", "Polizza assicurativa", "Ricevuta di pagamento", "Lettera o comunicazione"]

# parole che fanno capire l'argomento: (parola, peso)
_CA_PAROLE_ARG = {
    "Luce": [("energia elettrica", 3), ("kwh", 3), (" pod ", 4), ("potenza impegnata", 3), ("potenza disponibile", 2), ("bolletta luce", 4), ("fattura luce", 4), ("fornitura di energia elettrica", 4),
             ("servizio elettrico", 2), ("mercato libero dell'energia elettrica", 3), ("energia attiva", 2), ("trasporto dell'energia elettrica", 3)],
    "Gas": [("gas naturale", 3), ("smc", 3), (" pdr ", 4), ("bolletta gas", 4), ("fattura gas", 4), ("gas metano", 3), ("fornitura di gas", 4), ("potere calorifico", 3), ("metri cubi", 1), ("coefficiente c", 2)],
    "Acqua": [("servizio idrico", 4), ("acquedotto", 3), ("fognatura", 3), ("depurazione", 3), ("acqua potabile", 3), ("consumo di acqua", 3), ("bolletta acqua", 4), ("fattura acqua", 4), ("idrico integrato", 4)],
    "Telefono e Internet": [("linea fissa", 3), ("fibra", 2), ("adsl", 3), ("ftth", 3), ("internet", 2), ("giga", 2), ("traffico", 2), ("numero di telefono", 3), ("telefonia", 3), ("chiamate", 2), ("canone mensile", 1), ("sim ", 1), ("offerta mobile", 2)],
    "Rifiuti (TARI)": [("tari", 5), ("tassa rifiuti", 5), ("tariffa rifiuti", 5), ("rifiuti", 3), ("igiene urbana", 4), ("raccolta differenziata", 2)],
    "Condominio": [("condominio", 4), ("condominiale", 4), ("amministratore di condominio", 4), ("millesimi", 4), ("quota condominiale", 4), ("rendiconto condominiale", 4)],
    "Assicurazioni": [("polizza", 4), ("assicurazione", 3), ("premio", 2), ("massimale", 3), ("contraente", 3), ("assicurato", 3), ("rc auto", 3), ("rca", 2)],
    "Tasse e imposte": [("imu", 5), ("tasi", 5), ("f24", 4), ("agenzia delle entrate", 3), ("imposta", 2), ("tributo", 2), ("bollo auto", 3), ("canone rai", 4), ("cartella esattoriale", 5), ("agenzia delle entrate-riscossione", 5)],
    "Contratti, affitto e mutuo": [("contratto di locazione", 5), ("canone di locazione", 4), ("affitto", 3), ("locatore", 3), ("conduttore", 3), ("mutuo", 4), ("rata del mutuo", 4), ("piano di ammortamento", 4)],
    "Interventi e riparazioni": [("intervento", 2), ("riparazione", 3), ("sostituzione", 2), ("manodopera", 3), ("assistenza tecnica", 3), ("idraulico", 3), ("elettricista", 3), ("manutenzione", 2), ("tecnico", 1), ("ricambi", 2)],
    "Acquisti e garanzie": [("scontrino", 4), ("ricevuta fiscale", 3), ("documento commerciale", 4), ("garanzia", 1), ("acquisto", 1)],
}
# parole che dicono «questa è una bolletta / fattura / avviso di pagamento»: (parola, peso); le «forti» da sole fanno quasi una fattura
_CA_PAROLE_FATTURA = [("fattura", 2), ("bolletta", 2), ("totale da pagare", 3), ("importo da pagare", 3), ("importo dovuto", 3), ("totale fattura", 3), ("totale bolletta", 3), ("totale documento", 3),
                      ("periodo di fatturazione", 3), ("codice cliente", 2), ("numero cliente", 2), ("imponibile", 3), ("iva", 1), ("avviso di pagamento", 3), ("bollettino", 2), ("pagopa", 2),
                      ("scadenza", 1), ("modalita di pagamento", 2), ("addebito", 1), ("partita iva", 1), ("codice fiscale", 1), ("importo", 1), ("rata", 1), ("premio", 1), ("canone", 1)]
_CA_FATTURA_FORTI = ("totale da pagare", "importo da pagare", "importo dovuto", "totale fattura", "totale bolletta", "totale documento", "periodo di fatturazione", "imponibile",
                     "avviso di pagamento", "fattura n", "bolletta n", "numero fattura", "n. fattura", "rata", "premio", "canone di locazione")

# gli enti (aziende, comuni, assicurazioni…) che compaiono più spesso: (nome da mostrare, [pezzi di testo senza accenti])
_CA_ENTI = [
    ("Enel Energia", ["enel energia"]), ("Servizio Elettrico Nazionale", ["servizio elettrico nazionale"]), ("Plenitude (Eni)", ["plenitude", "eni gas e luce", "eni gas e luce"]),
    ("A2A Energia", ["a2a energia", "a2a"]), ("Edison Energia", ["edison energia", "edison"]), ("Hera Comm", ["hera comm", "gruppo hera"]), ("Iren Mercato", ["iren mercato"]),
    ("Acea Energia", ["acea energia"]), ("E.ON Energia", ["e.on energia", "eon energia", "e.on "]), ("Sorgenia", ["sorgenia"]), ("Illumia", ["illumia"]), ("Engie", ["engie"]),
    ("Axpo", ["axpo"]), ("Dolomiti Energia", ["dolomiti energia"]), ("Alperia", ["alperia"]), ("Estra", ["estra energie", "estra "]), ("AGSM AIM", ["agsm aim", "agsm"]),
    ("Green Network", ["green network"]), ("Wekiwi", ["wekiwi"]), ("Octopus Energy", ["octopus energy"]), ("Pulsee", ["pulsee"]), ("Enel", ["enel "]),
    ("SMAT (Torino)", ["smat", "societa metropolitana acque torino"]), ("Acea Ato 2", ["acea ato"]), ("Acquedotto Pugliese", ["acquedotto pugliese"]), ("Publiacqua", ["publiacqua"]),
    ("Veritas", ["veritas"]), ("MM (Milano)", ["metropolitana milanese"]), ("Gaia", ["gaia s.p.a", "gaia spa"]), ("CAP Holding", ["cap holding"]), ("Abbanoa", ["abbanoa"]),
    ("TIM", ["telecom italia", "tim s.p.a", " tim "]), ("Vodafone", ["vodafone"]), ("WindTre", ["windtre", "wind tre"]), ("Iliad", ["iliad"]), ("Fastweb", ["fastweb"]),
    ("Tiscali", ["tiscali"]), ("PosteMobile", ["postemobile", "poste mobile"]), ("Sky Italia", ["sky italia"]), ("Linkem", ["linkem"]), ("EOLO", ["eolo "]),
    ("AMIAT (Torino)", ["amiat"]), ("Iren Ambiente", ["iren ambiente"]), ("AMA (Roma)", ["azienda municipale ambiente"]),
    ("Generali", ["generali italia", "assicurazioni generali"]), ("UnipolSai", ["unipolsai", "unipol sai"]), ("Allianz", ["allianz"]), ("AXA", ["axa assicurazioni", "axa italia"]),
    ("Reale Mutua", ["reale mutua"]), ("Zurich", ["zurich"]), ("Cattolica Assicurazioni", ["cattolica assicurazioni"]), ("Vittoria Assicurazioni", ["vittoria assicurazioni"]),
    ("Poste Assicura", ["poste assicura"]), ("Linear", ["linear assicurazioni"]), ("Genertel", ["genertel"]), ("Direct Line", ["direct line"]),
    ("Agenzia delle Entrate", ["agenzia delle entrate"]),
]
# frasi che dicono con certezza «questa è la prova di un pagamento»…
_CA_RE_RICEVUTA_FORTE = (r"ricevuta di pagamento|quietanza|esito (?:del )?pagamento|pagamento (?:effettuato|eseguito|riuscito|completato|andato a buon fine)|ricevuta (?:pagopa|telematica|di versamento|del bonifico)|"
                         r"contabile|bonifico (?:eseguito|disposto|istantaneo)|attestazione di pagamento|conferma (?:di|del) pagamento|ordine di bonifico|payment receipt|transazione (?:eseguita|completata)")
# …e frasi che compaiono anche DENTRO una bolletta («metodo di pagamento: addebito diretto»): valgono solo per un testo breve (uno screenshot) senza i segni di una bolletta
_CA_RE_RICEVUTA_DEBOLE = r"pagat[oa] in data|pagat[oa] il|addebito diretto|addebito effettuato|addebitato il|pagamento ricevuto|pagamento registrato|saldat[oa]|regolarmente pagat|bolletta pagata|fattura pagata"
_CA_RE_SEGNI_BOLLETTA = (r"totale da pagare|importo da pagare|periodo di fatturazione|periodo di riferimento|importo dovuto|dovrai pagare|da pagare entro|imponibile|potenza impegnata|kwh|smc|\bpod\b|\bpdr\b|"
                         r"scadenza|data fattura|numero fattura|consumo fatturato")
_CA_FORMA_LEGALE = r"(?:S\.?\s?p\.?\s?A\.?|S\.?\s?r\.?\s?l\.?|S\.?\s?c\.?\s?a\.?\s?r\.?\s?l\.?|S\.?\s?n\.?\s?c\.?|S\.?\s?a\.?\s?s\.?|Soc(?:ieta|ietà)?\.?\s+Coop(?:erativa)?\.?)"
_CA_MESI_ABB = {"gen": 1, "feb": 2, "mar": 3, "apr": 4, "mag": 5, "giu": 6, "lug": 7, "ago": 8, "set": 9, "ott": 10, "nov": 11, "dic": 12}
_CA_RE_DATA = r"(\d{1,2})\s*[./\-]\s*(\d{1,2})\s*[./\-]\s*(\d{4}|\d{2})\b|(\d{1,2})\s+(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\.?\s+(\d{4})\b"
_CA_RE_IMPORTO = r"(?:€|eur(?:o)?\.?)?\s*(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,6},\d{2})(?!\d)"


def _ca_data_da_match(m):
    """Da un risultato di _CA_RE_DATA a un oggetto data (oppure None)."""
    try:
        if m.group(1):
            g, mo, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            g, a = int(m.group(4)), int(m.group(6))
            n = m.group(5).lower()
            mo = _CA_MESI_NOMI.get(n) or _CA_MESI_ABB.get(n[:3])
        a = a + 2000 if a < 100 else a
        if not (2000 <= a <= 2100):
            return None
        return date(a, mo, g)
    except (ValueError, TypeError):
        return None


def _ca_etichetta(et):
    return re.escape(et).replace(r"\ ", r"\s+")


def _ca_dopo(testo, etichette, regex_valore, finestra=90):
    """Il primo valore che compare DOPO una delle etichette (nell'ordine dato, dalla più sicura alla meno sicura). Ritorna (match, etichetta) o (None, '')."""
    for et in etichette:
        for m in re.finditer(_ca_etichetta(et), testo, re.I):
            v = re.search(regex_valore, testo[m.end(): m.end() + finestra], re.I)
            if v:
                return v, et
    return None, ""


def _ca_importo_str(s):
    """«1.234,56» → «1234.56»."""
    return s.replace(".", "").replace(",", ".")


def ca_importo_fmt(valore):
    """«1234.56» → «1.234,56»."""
    try:
        x = float(str(valore).replace(",", "."))
    except (ValueError, TypeError):
        return str(valore or "")
    s = f"{x:,.2f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


CA_CAMPI_IMPORTO = ("importo", "netto", "lordo", "trattenute", "cu_reddito", "cu_ritenute", "cu_add_reg", "cu_add_com")


def ca_num(valore):
    """Il numero scritto in un importo, comunque sia scritto: «1.234,56», «1234,56 €», «€ 87.35», 1234.56… None se non è un numero (non dà mai errore)."""
    if isinstance(valore, (int, float)):
        return float(valore) if valore == valore else None
    x = re.sub(r"€|eur[o]?|\s", "", str(valore or ""), flags=re.I)
    if not re.fullmatch(r"[-+]?\d[\d.,]*", x):
        return None
    if "," in x and "." in x:                                              # l'ultimo dei due segni è quello dei decimali
        x = x.replace(".", "").replace(",", ".") if x.rfind(",") > x.rfind(".") else x.replace(",", "")
    elif "," in x:
        x = x.replace(",", ".")
    elif re.fullmatch(r"[-+]?[1-9]\d{0,2}(\.\d{3})+", x):                  # «1.450» = millequattrocentocinquanta
        x = x.replace(".", "")
    try:
        return float(x)
    except ValueError:
        return None


def ca_importi_sani(docs):
    """Gli importi scritti all'italiana (per esempio dalla lettura con l'IA: «1.234,56 €») diventano «1234.56», come li vuole il resto dell'app. Quello che non è un numero resta com'è."""
    for d in docs or []:
        if not isinstance(d, dict):
            continue
        for k in CA_CAMPI_IMPORTO:
            v = d.get(k)
            if isinstance(v, str) and v.strip() and not re.fullmatch(r"-?\d+(\.\d{1,2})?", v):
                n = ca_num(v)
                if n is not None:
                    d[k] = f"{n:.2f}"


def ca_leggi_ente(testo, testo_p1="", nome_file=""):
    """(ente, affidabilità, fonte): chi ha emesso il documento."""
    p1 = _ca_norm(" " + (testo_p1 or (testo or "")[:3500]) + " ")
    tutto = _ca_norm(" " + (testo or "") + " ")
    migliore, punti_m = "", 0
    for nome, pezzi in _CA_ENTI:
        punti = 0
        for z in pezzi:
            zn = _ca_norm(z)
            punti += 3 * p1.count(zn) + tutto.count(zn)
            if zn.strip() and p1[:500].find(zn) >= 0:
                punti += 8                                                  # in cima alla prima pagina: è quasi sempre l'intestazione
        if punti > punti_m:
            migliore, punti_m = nome, punti
    if migliore and punti_m >= 3:
        return migliore, ("alta" if punti_m >= 8 else "media"), "testo"
    prime = [r.strip() for r in (testo_p1 or testo or "").splitlines()[:45] if r.strip()]
    for riga in prime:                                                      # ragione sociale: «A2A Energia S.p.A.», «Rossi Impianti S.r.l.»…
        m = re.search(r"([A-Z][\w&.'’\-]*(?:\s+[A-Za-zÀ-ÿ&.'’\-]+){0,5}?)\s*,?\s+(" + _CA_FORMA_LEGALE + r")(?![\w])", riga)
        if m and len(m.group(1)) >= 3:
            return re.sub(r"\s+", " ", m.group(1) + " " + m.group(2)).strip(" -–,"), "media", "testo"
    for riga in prime:
        m = re.search(r"\bComune\s+di\s+([A-ZÀ-Ý][\wà-ÿ'’\-]+(?:\s+[A-ZÀ-Ý][\wà-ÿ'’\-]+){0,2})", riga)
        if m:
            return "Comune di " + m.group(1), "media", "testo"
    stem = re.sub(r"[\d_\-\.]+", " ", nome_file or "").strip()
    stem = re.sub(r"\b(fattura|bolletta|scansione|documento|allegato|copia|pdf|img|scan|ricevuta|pagamento|pagato|pagata|quietanza|bonifico|contabile|esito|senza|riferimenti|foto|immagine|whatsapp|image|screenshot|schermata|download|manuale|scontrino|copia|scheda|vuota)\b", "", stem, flags=re.I).strip()
    if len(stem) >= 3:
        return stem[:40].title(), "bassa", "nome del file"
    return "", "bassa", ""


def ca_leggi_argomento(testo, nome_file=""):
    """(argomento, punti, punti_luce, punti_gas): di che cosa parla la bolletta o il documento."""
    t = " " + _ca_norm((nome_file or "") + " " + (testo or "")) + " "
    punti = {}
    for arg, parole in _CA_PAROLE_ARG.items():
        p = 0
        for parola, peso in parole:
            p += peso * min(t.count(_ca_norm(parola)), 6)
        punti[arg] = p
    if punti["Luce"] >= 6 and punti["Gas"] >= 6 and min(punti["Luce"], punti["Gas"]) * 2 >= max(punti["Luce"], punti["Gas"]):
        return "Luce e Gas", punti["Luce"] + punti["Gas"], punti["Luce"], punti["Gas"]
    arg = max(punti, key=lambda k: punti[k])
    if punti[arg] < 4:
        return "", 0, punti["Luce"], punti["Gas"]
    return arg, punti[arg], punti["Luce"], punti["Gas"]


def ca_leggi_utenza(testo, testo_p1="", nome_file=""):
    """Legge una bolletta, una fattura, un avviso di pagamento, una polizza…
    Ritorna {'e_utenza': bool, 'campi': {nome: {'valore', 'affidabilita', 'fonte'}}}. NON salva niente."""
    t = testo or ""
    tn = " " + _ca_norm(t) + " "
    punti_f = sum(peso * min(tn.count(_ca_norm(p)), 4) for p, peso in _CA_PAROLE_FATTURA)
    forti = sum(1 for p in _CA_FATTURA_FORTI if _ca_norm(p) in tn)
    arg, punti_a, p_luce, p_gas = ca_leggi_argomento(t, nome_file)
    ha_importo = bool(re.search(_CA_RE_IMPORTO, t))                           # (il simbolo € non si pretende: la lettura ottica lo sbaglia spesso)
    ha_scadenza = bool(re.search(r"scadenza|scade|entro il|da pagare", tn))
    e_ricevuta = ha_importo and ((bool(re.search(_CA_RE_RICEVUTA_FORTE, tn)) and not re.search(r"totale da pagare|importo da pagare|periodo di fatturazione|importo dovuto|dovrai pagare|imponibile", tn))
                                 or (bool(re.search(_CA_RE_RICEVUTA_DEBOLE, tn)) and len(t) < 700 and not re.search(_CA_RE_SEGNI_BOLLETTA, tn)))
    e_utenza = bool(t) and (arg not in _CA_ARG_APPARECCHIO) and ((punti_f >= 7 and forti >= 1) or (arg and punti_a >= 8 and ha_importo and ha_scadenza) or e_ricevuta)
    if not e_utenza:
        return {"e_utenza": False, "campi": {}}
    campi = {}

    def metti(k, valore, aff, fonte="testo"):
        if valore:
            campi[k] = {"valore": valore, "affidabilita": aff, "fonte": fonte}
    p1 = testo_p1 or t[:5000]
    # --- tipo di documento
    if "polizza" in tn and arg == "Assicurazioni":
        tipo = "Polizza assicurativa"
    elif e_ricevuta:
        tipo = "Ricevuta di pagamento"
    elif re.search(r"contratto di (?:fornitura|locazione|somministrazione)|condizioni generali di contratto", tn) and "fattura" not in tn and "bolletta" not in tn:
        tipo = "Contratto"
    else:
        tipo = "Bolletta o fattura"
    metti("tipo", tipo, "alta" if forti >= 2 else "media")
    metti("argomento", arg or "Altro", ("alta" if punti_a >= 12 else "media") if arg else "bassa")
    ente, aff_e, fonte_e = ca_leggi_ente(t, p1, nome_file)
    if arg == "Condominio":
        mc = re.search(r"\b(Condominio\s+[A-Za-zÀ-ÿ0-9][^\n]{3,50})", p1 + "\n" + t)
        if mc:
            ente, aff_e, fonte_e = re.sub(r"\s+", " ", mc.group(1)).strip(" -–,."), "media", "testo"
    metti("ente", ente, aff_e, fonte_e)
    # --- importo (dal più sicuro al più generico)
    et_imp = ["totale da pagare", "importo da pagare", "questo mese dovrai pagare", "dovrai pagare", "importo da versare", "saldo da pagare", "totale dovuto", "importo dovuto", "totale bolletta", "totale fattura", "totale documento", "totale importo", "importo totale",
              "totale complessivo", "totale del documento", "da pagare", "premio totale", "premio da pagare", "importo rata", "totale"]
    if tipo == "Ricevuta di pagamento":
        et_imp = ["importo pagato", "importo versato", "totale pagato", "importo del pagamento", "importo addebitato", "importo bonifico", "importo", "totale"]
    v, et = _ca_dopo(t, et_imp, _CA_RE_IMPORTO, 110)
    if not v:                                                               # alcuni documenti mettono l'importo PRIMA dell'etichetta
        for et in ("totale da pagare", "importo da pagare", "importo dovuto", "totale bolletta", "totale fattura", "totale documento", "importo pagato", "importo versato"):
            m = re.search(_CA_RE_IMPORTO + r"\s*(?:€|eur(?:o)?)?\s*\n?\s*" + _ca_etichetta(et), t, re.I)
            if m:
                v = m
                break
    if v:
        metti("importo", _ca_importo_str(v.group(1)), "alta" if et != "totale" else "media")
    elif tipo == "Ricevuta di pagamento":                                       # screenshot senza etichette: se nel testo c'è UN solo importo, è quello
        importi = sorted({_ca_importo_str(x) for x in re.findall(_CA_RE_IMPORTO, t)})
        if len(importi) == 1:
            metti("importo", importi[0], "media")
    # --- numero del documento: dopo l'etichetta, il primo «pezzo» con cifre che non sia una data («Numero fattura elettronica valida ai fini fiscali: KE-26-D92452D9-006»)
    def _numero_dopo(rx, finestra, min_cifre):
        for m in re.finditer(rx, t, re.I):
            for tok in re.findall(r"[A-Z0-9][A-Z0-9/\-\.]{1,24}", t[m.end(): m.end() + finestra], re.I):
                tok = tok.rstrip(".-/")
                if len(re.findall(r"\d", tok)) >= min_cifre and not re.fullmatch(r"\d{1,2}[./\-]\d{1,2}[./\-]\d{2,4}", tok) and not re.fullmatch(r"(?:19|20)\d{2}", tok):
                    return tok
        return ""
    numero = (_numero_dopo(r"(?:numero|n\s*[.°º]|nr\.?)\s*(?:della\s*)?(?:fattura|bolletta|documento|avviso)", 95, 2)
              or _numero_dopo(r"(?:fattura|bolletta|documento|avviso)\s*(?:elettronica\s*)?(?:n\s*[.°º]?|nr\.?|numero)", 70, 1)
              or _numero_dopo(r"(?:fattura|bolletta)\s*[:\-]?\s*(?=[A-Z0-9/\-]*\d)", 30, 4))
    if numero:
        metti("numero_doc", numero, "alta")
    # --- data di emissione (per una ricevuta: la data del PAGAMENTO)
    emessa = None
    if tipo == "Ricevuta di pagamento":
        v, _ = _ca_dopo(t, ["pagato in data", "pagata in data", "data pagamento", "data del pagamento", "data operazione", "data esecuzione", "data di esecuzione", "data valuta", "eseguito il", "pagato il", "pagata il", "addebitato il", "data addebito", "ricevuto il", "effettuato il", "data"], _CA_RE_DATA, 50)
        emessa = _ca_data_da_match(v) if v else None
        if emessa:
            metti("data_doc", emessa.isoformat(), "alta")
    m = re.search(r"(?:fattura|bolletta|documento)[^\n]{0,70}?\bdel\s+(" + _CA_RE_DATA + ")", t, re.I) if tipo != "Ricevuta di pagamento" else None
    if m:
        mm = re.search(_CA_RE_DATA, m.group(1))
        emessa = _ca_data_da_match(mm) if mm else None
    if not emessa and tipo != "Ricevuta di pagamento":
        v, _ = _ca_dopo(t, ["data emissione", "data di emissione", "emessa il", "emesso il", "data fattura", "data bolletta", "data documento", "emissione", "data"], _CA_RE_DATA, 40)
        emessa = _ca_data_da_match(v) if v else None
    if emessa and tipo != "Ricevuta di pagamento":
        metti("data_doc", emessa.isoformat(), "alta")
    # --- scadenza di pagamento
    v, _ = _ca_dopo(t, ["data scadenza", "scadenza pagamento", "scade il", "da pagare entro il", "da pagare entro", "pagare entro il", "pagabile entro il", "scadenza", "entro il"], _CA_RE_DATA, 50)
    sc = _ca_data_da_match(v) if (v and tipo != "Ricevuta di pagamento") else None
    if sc and (not emessa or sc >= emessa):
        metti("scadenza_doc", sc.isoformat(), "alta")
    # --- periodo
    m = re.search(r"(?:periodo(?:\s+di)?\s*(?:fatturazione|consumo|competenza|riferimento)?|competenza|relativ[ao]\s+al\s+periodo)[^\d]{0,45}(?P<d1>" + _CA_RE_DATA + r")\s*(?:-|–|a|al|fino\s+al)\s*(?P<d2>" + _CA_RE_DATA + ")", p1 + "\n" + t, re.I)
    if not m:
        m = re.search(r"\bdal\s+(?P<d1>" + _CA_RE_DATA + r")\s+al\s+(?P<d2>" + _CA_RE_DATA + ")", p1 + "\n" + t, re.I)
    if m:
        a1, a2 = re.search(_CA_RE_DATA, m.group("d1")), re.search(_CA_RE_DATA, m.group("d2"))
        d1 = _ca_data_da_match(a1) if a1 else None
        d2 = _ca_data_da_match(a2) if a2 else None
        if d1 and d2 and d1 <= d2:
            metti("periodo_da", d1.isoformat(), "alta")
            metti("periodo_a", d2.isoformat(), "alta")
    # --- codici
    m = re.search(r"\bIT\s?\d{3}\s?E\s?\d{8}\b", t)
    if m:
        pdr, _ = _ca_dopo(t, ["pdr", "punto di riconsegna"], r"\b(\d{14})\b", 40)
        metti("codice_fornitura", re.sub(r"\s", "", m.group(0)) + (" · PDR " + pdr.group(1) if pdr else ""), "alta")
    else:
        v, _ = _ca_dopo(t, ["pdr", "punto di riconsegna"], r"\b(\d{14})\b", 40)
        if v:
            metti("codice_fornitura", v.group(1), "alta")
        else:
            v, _ = _ca_dopo(t, ["numero di telefono", "numero linea", "linea fissa", "numero telefonico"], r"(\+?\d[\d\s/]{7,14}\d)", 40)
            if v:
                metti("codice_fornitura", re.sub(r"\s+", " ", v.group(1)).strip(), "media")
            else:
                v, _ = _ca_dopo(t, ["codice utenza", "id fornitura", "codice fornitura", "matricola contatore", "numero polizza", "n. polizza", "polizza n"], r"([A-Z0-9][A-Z0-9\-/\.]{4,20})", 40)
                if v and re.search(r"\d", v.group(1)):
                    metti("codice_fornitura", v.group(1).rstrip(".-/"), "media")
    v, _ = _ca_dopo(t, ["codice cliente", "numero cliente", "cod. cliente", "codice contratto", "numero contratto", "contratto n", "codice anagrafica", "n. cliente"], r"([A-Z0-9][A-Z0-9\-/]{4,19})", 45)
    if v and re.search(r"\d", v.group(1)):
        metti("codice_cliente", v.group(1).rstrip("-/"), "alta")
    # --- come si paga (se la bolletta lo dice) e quanto si è consumato (kWh, Smc, mc)
    mp, _ = _ca_dopo(t, ["metodo di pagamento", "metodo pagamento", "modalita di pagamento", "modalità di pagamento", "modalita pagamento", "pagamento"], r"(addebito diretto|addebito sul c/?c|addebito in conto|\bsdd\b|domiciliazion\w+|bollettino postale|c/?c postale|pagopa|bonifico|carta di credito)", 70)
    if mp:
        x = mp.group(1).lower()
        metti("modo_pagamento", "Bollettino postale" if ("postale" in x) else "PagoPA o pagamento online" if "pagopa" in x else "Bonifico" if "bonifico" in x else "Carta di credito o debito" if "carta" in x else "Addebito su conto bancario", "media")
    cm, _ = _ca_dopo(t, ["consumo fatturato", "consumo totale", "consumi fatturati", "consumo del periodo", "consumo di acqua potabile", "consumo di", "consumo", "consumi"], r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,3})?|\d+(?:[.,]\d+)?)\s*(kwh|smc|mc|m3|m³|gb|giga)", 60)
    if cm:
        try:
            q = float(cm.group(1).replace(".", "").replace(",", ".")) if "," in cm.group(1) or cm.group(1).count(".") > 1 else float(cm.group(1))
            metti("consumo", f"{q:g}", "media")
            metti("unita_consumo", {"m3": "mc", "m³": "mc", "giga": "GB"}.get(cm.group(2).lower(), cm.group(2).lower().replace("kwh", "kWh").replace("smc", "Smc").replace("gb", "GB")), "media")
        except ValueError:
            pass
    lingua, aff = ca_lingua(t)
    metti("lingua", lingua, aff)
    return {"e_utenza": True, "campi": campi}


_CA_NEGOZI = ["MediaWorld", "Unieuro", "Euronics", "Expert", "Trony", "Leroy Merlin", "Brico", "Bricocenter", "Ikea", "Amazon", "ePRICE", "Conforama", "Mondo Convenienza",
              "Esselunga", "Coop", "Conad", "Carrefour", "Lidl", "Decathlon", "Castorama", "OBI", "Brico io", "Auchan"]


def ca_leggi_negozio(testo, testo_p1=""):
    """Il negozio che ha emesso uno scontrino o una fattura di acquisto."""
    p1 = _ca_norm(" " + (testo_p1 or testo or "")[:1500] + " ")
    for n in _CA_NEGOZI:
        if " " + _ca_norm(n) in p1 or _ca_norm(n) + " " in p1:
            return n
    for riga in [r.strip() for r in (testo_p1 or testo or "").splitlines()[:6] if r.strip()]:
        if 3 <= len(riga) <= 40 and not re.search(r"\d{3,}|totale|scontrino|fattura|ricevuta|documento", riga, re.I) and re.search(r"[A-Za-zÀ-ÿ]{3}", riga):
            return riga.title() if riga.isupper() else riga
    return ""


_CA_MESI_NOMI_IT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


_BP_RE_IMPORTO = r"(?:€|eur(?:o)?\.?)?\s*(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,6},\d{2}|\d{1,6}\.\d{2})(?!\d)"           # «1.234,56», «234,56» e anche «234.56»


def _bp_importo_str(x):
    return x.replace(".", "").replace(",", ".") if "," in x else x


def _bp_importi(riga):
    return [_bp_importo_str(m.group(1)) for m in re.finditer(_BP_RE_IMPORTO, riga or "")]


def _bp_solo_numeri(riga):
    return bool(_bp_importi(riga)) and not re.search(r"[A-Za-zÀ-ÿ]{4,}", re.sub(_BP_RE_IMPORTO, "", riga or ""))


def _bp_cerca(righe, rx, escludi=None, ultimo_importo=False):
    """Le righe dove c'è la scritta, con gli importi trovati: DOPO la scritta sulla stessa riga, oppure PRIMA, oppure su una delle due righe sotto se contengono solo numeri."""
    out = []
    for i, r in enumerate(righe):
        m = re.search(rx, r, re.I)
        if not m or (escludi and re.search(escludi, r, re.I)):
            continue
        ams = _bp_importi(r[m.end():]) or _bp_importi(r[:m.start()])
        if not ams and len(set(x.lower() for x in re.findall(r"competenze|trattenute|ritenute|netto|lordo", r, re.I))) < 2:     # con più scritte sulla stessa riga i numeri sotto sono in colonna: li legge un'altra regola
            for j in (i + 1, i + 2):
                if j < len(righe) and _bp_solo_numeri(righe[j]):
                    ams = _bp_importi(righe[j])
                    break
        if ams:
            out.append((i, ams[-1] if ultimo_importo else ams[0], ams))
    return out


def _bp_totali(t):
    """Lordo, netto e trattenute di una busta paga, con vari modi di leggerli. Ritorna {'lordo', 'netto', 'trattenute'} (stringhe «1234.56», solo quelli trovati) e come sono stati trovati."""
    righe = [r for r in t.splitlines()]
    trovati, come = {}, {}

    def metti(k, v, c):
        if v and k not in trovati:
            trovati[k], come[k] = v, c
    # 1) il NETTO: prima le scritte precise (in fondo alla busta), poi qualunque «netto»; vale l'ultima riga trovata
    for rx, esc in ((r"netto\s+(?:del\s+mese|in\s+busta|a\s+pagare|da\s+pagare|da\s+corrispondere|busta|pagato|erogato|mensile)|totale\s+netto|netto\s+paga|netto\s+retribuzione|importo\s+netto", None),
                    (r"\bnetto\b", r"imponibile|netto\s+imposta|imposta\s+netta|\bnetto\s+\d+\s*%|detrazion")):
        c = _bp_cerca(righe, rx, esc, ultimo_importo=True)
        if c:
            metti("netto", c[-1][1], "scritta")
            break
    # 2) il LORDO (competenze)
    for rx in (r"totale\s+competenze|tot\.?\s*competenze|competenze\s+totali|totale\s+lordo|lordo\s+totale|totale\s+retribuzione|retribuzione\s+lorda|totale\s+emolumenti|totale\s+voci\s+a\s+favore",
               r"\blordo\b", r"\bcompetenze\b"):
        c = _bp_cerca(righe, rx, r"imponibile|contributi|irpef|competenze\s+mese|ore\s+lavor")
        if c:
            metti("lordo", c[0][1], "scritta")
            break
    # 3) le TRATTENUTE
    for rx in (r"totale\s+trattenute|tot\.?\s*trattenute|trattenute\s+totali|totale\s+ritenute|totale\s+voci\s+a\s+carico|totale\s+a\s+carico\s+del\s+dipendente",
               r"^\s*trattenute\b", r"\btrattenute\b|\britenute\b"):
        c = _bp_cerca(righe, rx, r"irpef|inps|addizionale|previdenz|sindacal|cessione|fondo|assistenz|imponibile|\bpercentuale\b")
        if c:
            metti("trattenute", c[-1][1] if rx.startswith("totale") or rx.startswith("tot") else c[0][1], "scritta")
            break
    # 4) la riga «TOTALI 2.129,51 512,30»: competenze e trattenute una accanto all'altra
    for i, r in enumerate(righe):
        if re.match(r"\s*(?:totali|totale\s+generale|totale\s+mese)\b", r, re.I):
            ams = _bp_importi(r) or (_bp_importi(righe[i + 1]) if i + 1 < len(righe) and _bp_solo_numeri(righe[i + 1]) else [])
            if len(ams) >= 2:
                metti("lordo", ams[0], "riga totali")
                metti("trattenute", ams[1], "riga totali")
                if len(ams) >= 3:
                    metti("netto", ams[2], "riga totali")
    # 5) l'intestazione a colonne: «TOTALE COMPETENZE   TOTALE TRATTENUTE   NETTO» e sotto i tre numeri
    for i, r in enumerate(righe[:-1]):
        sigle = [(m.start(), k) for k, rx in (("lordo", r"competenze"), ("trattenute", r"trattenute|ritenute"), ("netto", r"\bnetto\b")) for m in [re.search(rx, r, re.I)] if m]
        if len(sigle) >= 2 and not _bp_importi(r):
            for j in (i + 1, i + 2):
                if j < len(righe) and _bp_solo_numeri(righe[j]) and len(_bp_importi(righe[j])) >= len(sigle):
                    for (pos, k), v_ in zip(sorted(sigle), _bp_importi(righe[j])):
                        metti(k, v_, "colonne")
                    break
    # 6) il terzo valore dagli altri due (lordo − trattenute = netto), segnalato come «calcolato»
    def f(k):
        return float(trovati[k]) if k in trovati else None
    L, N, T = f("lordo"), f("netto"), f("trattenute")
    if L is not None and N is not None and T is None and N <= L:
        metti("trattenute", f"{L - N:.2f}", "calcolato")
    elif L is not None and T is not None and N is None and T <= L:
        metti("netto", f"{L - T:.2f}", "calcolato")
    elif N is not None and T is not None and L is None:
        metti("lordo", f"{N + T:.2f}", "calcolato")
    return trovati, come


# ---------------------------------------------------------------------------------------------------------------------
# BUSTE PAGA: leggere dove stanno le cose sulla pagina (la scritta e il numero che le sta sotto o accanto)
# ---------------------------------------------------------------------------------------------------------------------
def _ca_tsv_parole(im, psm="6"):
    """Le parole di un'immagine con la loro posizione, dal Tesseract (comando): [{t, x0, y0, x1, y1}]."""
    if not ("_doc_ocr_lingue" in globals() and _doc_ocr_lingue()):
        return []
    import subprocess
    import tempfile
    import os
    try:
        with tempfile.TemporaryDirectory() as cartella:
            percorso = os.path.join(cartella, "pag.png")
            im.save(percorso)
            r = subprocess.run(["tesseract", percorso, "stdout", "-l", _doc_ocr_lingue(), "--psm", psm, "tsv"], capture_output=True, text=True, timeout=60)
    except Exception:
        return []
    out = []
    for riga in (r.stdout or "").splitlines()[1:]:
        c = riga.split("\t")
        if len(c) >= 12 and c[11].strip():
            try:
                x, y, w, h = int(c[6]), int(c[7]), int(c[8]), int(c[9])
            except ValueError:
                continue
            out.append({"t": c[11].strip(), "x0": x, "y0": y, "x1": x + w, "y1": y + h})
    return out


def _ca_prepara_per_ocr(im):
    """Grigio, contrasto al massimo e ingrandimento: le foto scure o grigie (screenshot di un PDF) si leggono molto meglio."""
    from PIL import ImageOps
    g = ImageOps.autocontrast(ImageOps.grayscale(im))
    if g.width < 2200:
        g = g.resize((g.width * 2, g.height * 2))
    return g


def ca_parole_posizionate(nome, mime, dati, pagine=1):
    """Le parole delle prime pagine con le coordinate (ogni pagina ha il suo scarto in verticale: 10000 per pagina). Da un PDF con testo: direttamente; da una foto o da una scansione: con l'OCR. [] se non riesce."""
    try:
        if mime == "application/pdf":
            try:
                import pymupdf as _mu
            except Exception:
                import fitz as _mu
            doc = _mu.open(stream=dati, filetype="pdf")
            pag = doc[0]
            parole = []
            for k_ in range(min(max(1, pagine), doc.page_count)):
                parole += [{"t": w[4], "x0": w[0], "y0": w[1] + 10000 * k_, "x1": w[2], "y1": w[3] + 10000 * k_} for w in doc[k_].get_text("words") if str(w[4]).strip()]
            if len(parole) >= 40:
                doc.close()
                return parole
            from PIL import Image
            pix = pag.get_pixmap(dpi=170, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            doc.close()
            return _ca_tsv_parole(_ca_prepara_per_ocr(im), "6")
        if mime.startswith("image/"):
            from PIL import Image
            im = Image.open(io.BytesIO(dati)).convert("RGB")
            return _ca_tsv_parole(_ca_prepara_per_ocr(im), "6")
    except Exception:
        return []
    return []


def _bp_num(t):
    m = re.fullmatch(r"€?(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,6},\d{2})", str(t).strip(" |:;_"))
    return _bp_importo_str(m.group(1)) if m else None


def _bp_unisci_numeri(parole):
    """L'OCR a volte spezza un importo in due («440,» e «68»): si riuniscono se sono vicini sulla stessa riga. Nessuna parola va persa."""
    ordine = sorted(parole, key=lambda p: ((p["y0"] + p["y1"]) / 2, p["x0"]))
    usati, out = set(), []
    for idx, p in enumerate(ordine):
        if idx in usati:
            continue
        t0 = p["t"].strip("|:; ")
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})*,", t0):
            h = max(p["y1"] - p["y0"], 1)
            migliore = None
            for j, x in enumerate(ordine):
                if j == idx or j in usati or not re.fullmatch(r"\d{2}", x["t"].strip("|:; ")):
                    continue
                if 0 <= x["x0"] - p["x1"] <= 2 * h and abs((x["y0"] + x["y1"]) / 2 - (p["y0"] + p["y1"]) / 2) <= 0.6 * h and (migliore is None or x["x0"] < ordine[migliore]["x0"]):
                    migliore = j
            if migliore is not None:
                q = ordine[migliore]
                usati.add(migliore)
                out.append({"t": t0 + q["t"].strip("|:; "), "x0": p["x0"], "y0": min(p["y0"], q["y0"]), "x1": q["x1"], "y1": max(p["y1"], q["y1"])})
                continue
        out.append(p)
    return out


def _bp_righe_parole(parole):
    """Le parole raggruppate per riga (stessa altezza), da sinistra a destra."""
    if not parole:
        return []
    alt = sorted(p["y1"] - p["y0"] for p in parole)[len(parole) // 2] or 1
    righe = []
    for p in sorted(parole, key=lambda p: ((p["y0"] + p["y1"]) / 2, p["x0"])):
        yc = (p["y0"] + p["y1"]) / 2
        if righe and abs(righe[-1]["yc"] - yc) <= 0.6 * alt:
            righe[-1]["p"].append(p)
        else:
            righe.append({"yc": yc, "p": [p]})
    for r in righe:
        r["p"].sort(key=lambda p: p["x0"])
    return [r["p"] for r in righe]


def _bp_trova_frase(righe, frasi, dopo_vieta=None, unico=None):
    """Le caselle (x0, y0, x1, y1) delle scritte fatte da quelle parole di fila: «TOTALE» «LORDO»… Se dopo_vieta c'è, la parola che segue non deve corrispondere (per non confondere «TOTALE TRATTENUTE» con «TOTALE TRATTENUTE IRPEF»)."""
    trovate = []
    for r in righe:
        toks = [re.sub(r"[^A-Za-z0-9ÀÈÉÌÒÙ%']", "", p["t"]).upper() for p in r]
        if unico:
            for i, tk in enumerate(toks):
                if re.fullmatch(unico, tk):
                    trovate.append((r[i]["x0"], r[i]["y0"], r[i]["x1"], r[i]["y1"]))
        for i in range(len(toks) - len(frasi) + 1):
            if all(re.match(f, toks[i + j]) for j, f in enumerate(frasi)):
                seguente = toks[i + len(frasi)] if i + len(frasi) < len(toks) else ""
                if dopo_vieta and seguente and re.match(dopo_vieta, seguente):
                    continue
                blocco = r[i:i + len(frasi)]
                trovate.append((min(p["x0"] for p in blocco), min(p["y0"] for p in blocco), max(p["x1"] for p in blocco), max(p["y1"] for p in blocco)))
    return trovate


def _bp_numero_vicino(parole, casella, giu=6.0, dx_max=30.0):
    """Il numero scritto SOTTO (o appena a destra di) una scritta: nella stessa casella del cedolino."""
    x0, y0, x1, y1 = casella
    h = max(y1 - y0, 1)
    scelti = []
    for p in parole:
        n = _bp_num(p["t"])
        if n is None:
            continue
        dy = p["y0"] - y0
        if dy < -0.3 * h or dy > giu * h + h:
            continue
        if p["x0"] < x0 - 3 * h or p["x0"] > x1 + dx_max * h:
            continue
        scelti.append((abs(dy) + 0.35 * abs(p["x0"] - x0), n))
    return min(scelti)[1] if scelti else None


def _bp_spaziale(parole):
    """Lordo, netto e trattenute dalla POSIZIONE sulla pagina: «TOTALE LORDO», «TOTALE TRATTENUTE», «NETTO BUSTA» e la riga «TOTALI». Ritorna ({campo: valore}, {campo: come})."""
    parole = _bp_unisci_numeri(parole)
    righe = _bp_righe_parole(parole)
    tot, come = {}, {}

    def metti(k, v, c):
        if v and k not in tot:
            tot[k], come[k] = v, c
    for casella in _bp_trova_frase(righe, [r"NETTO", r"[BR]U[ST]T[A4]"], unico=r"NETTO[BR]U[ST]T[A4]"):
        metti("netto", _bp_numero_vicino(parole, casella, giu=5.0, dx_max=34.0), "posizione")
    for casella in _bp_trova_frase(righe, [r"TOTALE", r"LORDO"]):
        metti("lordo", _bp_numero_vicino(parole, casella, giu=5.0, dx_max=14.0), "posizione")
    for casella in _bp_trova_frase(righe, [r"TOTALE", r"TRATTENUTE"], dopo_vieta=r"IRPEF|T\.?S"):
        metti("trattenute", _bp_numero_vicino(parole, casella, giu=5.0, dx_max=14.0), "posizione")
    # la riga «TOTALI  2.088,96  440,68»: competenze e trattenute (i numeri che stanno alla stessa altezza della scritta, alla sua destra)
    for p in parole:
        if re.sub(r"[^A-Za-z]", "", p["t"]).upper() == "TOTALI":
            h = max(p["y1"] - p["y0"], 1)
            nums = sorted(((q["x0"], _bp_num(q["t"])) for q in parole if _bp_num(q["t"]) and q["x0"] >= p["x1"] - 5 and p["y0"] - 0.25 * h <= (q["y0"] + q["y1"]) / 2 <= p["y1"] + 0.25 * h), key=lambda x: x[0])
            nums = [n for _, n in nums]
            if len(nums) >= 2:
                metti("lordo", nums[0], "riga totali")
                metti("trattenute", nums[1], "riga totali")
            elif len(nums) == 1:
                metti("lordo", nums[0], "riga totali")
    return tot, come


def _bp_ente(t):
    """Il datore di lavoro: la riga sotto «Ditta» (a volte spezzata su due righe)."""
    righe = [r.strip() for r in t.splitlines()]
    for i, r in enumerate(righe):
        if re.fullmatch(r"ditta[:\s]*", r, re.I):
            seguenti = [x for x in righe[i + 1:i + 8] if x][:3]
            if not seguenti:
                return ""
            nome = seguenti[0]
            if (len(nome) < 14 or re.search(r"(coop\.?|soc\.?)$", nome, re.I)) and len(seguenti) > 1 and not re.search(r"strada|via\b|viale|piazza|cod|fiscale|voce", seguenti[1], re.I):
                nome += " " + seguenti[1]
            return re.sub(r"\s+", " ", nome).strip(" -–,:")
    return ""


def ca_leggi_busta(testo, testo_p1="", nome_file="", forza=False, parole=None):
    """Legge una busta paga (cedolino): competenza (mese e anno), netto, lordo, trattenute, 13ª/14ª, datore di lavoro. Ritorna {'e_busta', 'campi'}."""
    t = testo or ""
    tn = " " + _ca_norm(t) + " "
    punti = sum(peso * min(tn.count(parola), 3) for parola, peso in (("cedolino", 4), ("busta paga", 4), ("prospetto paga", 4), ("libro unico", 3), ("competenze", 2), ("trattenute", 2), ("retribuzione", 2),
                                                                      ("netto in busta", 4), ("netto del mese", 4), ("netto a pagare", 3), ("tfr", 2), ("irpef", 2), ("inps", 1), ("ritenute", 1), ("giorni lavorati", 2), ("ore ordinarie", 2), ("paga base", 3)))
    if not forza and not (punti >= 8 and "netto" in tn):
        return {"e_busta": False, "campi": {}}
    campi = {}

    def metti(k, valore, aff, fonte="testo"):
        if valore:
            campi[k] = {"valore": valore, "affidabilita": aff, "fonte": fonte}
    metti("tipo", "Busta paga", "alta"); metti("argomento", "Buste paga", "alta")
    tot_sp, come_sp = _bp_spaziale(parole) if parole else ({}, {})
    t_testo, c_testo = _bp_totali(t)
    tre = ("lordo", "netto", "trattenute")

    def _err(d):                                                                              # quanto i tre numeri «tornano»: lordo − trattenute ≈ netto
        return abs(float(d["lordo"]) - float(d["trattenute"]) - float(d["netto"])) if all(k in d for k in tre) else None
    misto, come_m = {}, {}
    for k_ in tre:                                                                             # per ogni valore: quello letto dalla posizione, altrimenti quello letto dal testo
        if k_ in tot_sp:
            misto[k_], come_m[k_] = tot_sp[k_], come_sp[k_]
        elif k_ in t_testo:
            misto[k_], come_m[k_] = t_testo[k_], c_testo[k_]
    tot, come = misto, come_m
    if tot_sp and t_testo:                                                                     # se i due modi non concordano, vale quello i cui tre numeri tornano meglio
        e_m, e_t = _err(misto), _err(t_testo)
        if e_t is not None and (e_m is None or e_t < e_m):
            tot, come = dict(t_testo), dict(c_testo)
    L_, N_, T_ = (float(tot[k]) if k in tot else None for k in ("lordo", "netto", "trattenute"))
    if L_ is not None and N_ is not None and T_ is None and N_ <= L_:                         # il terzo valore si ricava dagli altri due
        tot["trattenute"], come["trattenute"] = f"{L_ - N_:.2f}", "calcolato"
    elif L_ is not None and T_ is not None and N_ is None and T_ <= L_:
        tot["netto"], come["netto"] = f"{L_ - T_:.2f}", "calcolato"
    for et in ("netto", "lordo", "trattenute"):
        if et in tot:
            metti(et, tot[et], "alta" if come[et] in ("scritta", "riga totali", "posizione") else "media" if come[et] == "colonne" else "bassa",
                  {"scritta": "testo", "riga totali": "posizione sulla pagina", "posizione": "posizione sulla pagina", "colonne": "testo", "calcolato": "calcolato dagli altri due"}[come[et]])
    # competenza: «Periodo di paga: OTTOBRE 2026», «Mese: 10/2026», o il mese scritto in cima
    comp = ""
    m = re.search(r"(?:periodo\s+di\s+paga|mese\s+di\s+retribuzione|competenza|periodo|mese)[^\n\d]{0,25}?(" + "|".join(_CA_MESI_NOMI_IT) + r")\s+(\d{4})", t, re.I)
    if not m:
        m = re.search(r"\b(" + "|".join(_CA_MESI_NOMI_IT) + r")\s+(\d{4})\b", (testo_p1 or t)[:1500], re.I)
    if m:
        comp = f"{int(m.group(2)):04d}-{_CA_MESI_NOMI_IT.index(m.group(1).lower()) + 1:02d}"
    else:
        m = re.search(r"(?:periodo|mese|competenza|mensilit[aà]|retribuzione)[^\n\d]{0,24}(\d{1,2})\s*[/\-. ]\s*(20\d{2})", t, re.I)
        if m and 1 <= int(m.group(1)) <= 12:
            comp = f"{int(m.group(2)):04d}-{int(m.group(1)):02d}"
        else:
            m = re.search(r"(?:dal|periodo)[^\n]{0,24}?(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})[^\n]{0,20}?(?:al|a|-|–)\s*(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})", t, re.I)
            if m and 1 <= int(m.group(5)) <= 12:                           # un periodo «dal 01/10/2026 al 31/10/2026»: vale il mese in cui finisce
                comp = f"{int(m.group(6)):04d}-{int(m.group(5)):02d}"
    # 13ª o 14ª: nell'intestazione, al posto del mese, c'è «13^ MENSILITA' 2025» (anche letto «13% MENSIL2025» o senza il numero)
    cap = t[:2500]
    m_agg = re.search(r"\b(?:(13|14|I3)\s*[\^%ªaAº°\.]?\s*)?MENSIL[A-ZÀ']{0,6}\s*(20\d{2})\b", cap, re.I)
    m_par = re.search(r"\b(tredicesima|quattordicesima)\b", cap, re.I)
    men, anno_agg, aff_men = "Mensile", None, "media"
    if m_agg:
        num = (m_agg.group(1) or "13").upper().replace("I", "1")
        men, anno_agg, aff_men = ("14ª mensilità" if num == "14" else "13ª mensilità"), int(m_agg.group(2)), ("alta" if m_agg.group(1) else "media")
    elif m_par:
        men = "13ª mensilità" if "tredic" in m_par.group(1).lower() else "14ª mensilità"
    if men != "Mensile" and anno_agg:                                                       # la 13ª è di dicembre; la 14ª, se non è scritto il mese, si propone giugno (da controllare)
        comp = f"{anno_agg}-12" if men.startswith("13") else f"{anno_agg}-06"
    metti("competenza", comp, ("media" if men != "Mensile" and anno_agg else "alta") if comp else "bassa")
    metti("mensilita", men, aff_men)
    ente, aff_e, fonte_e = "", "bassa", ""
    ente_ditta = _bp_ente(t)
    v, _ = _ca_dopo(t, ["datore di lavoro", "ragione sociale"], r"([A-ZÀ-Ý][^\n]{3,50})", 45) if not ente_ditta else (None, None)
    if ente_ditta:
        ente, aff_e, fonte_e = ente_ditta, "alta", "testo"
    elif v and not re.search(r"posizione|codice|cognome|matricola|azienda", v.group(1), re.I):
        ente, aff_e, fonte_e = re.sub(r"\s+", " ", v.group(1)).strip(" -–,:"), "media", "testo"
    else:
        trovato = ""
        for riga in [x.strip() for x in (testo_p1 or t)[:2500].splitlines() if x.strip()][:10]:                  # il datore di lavoro è quasi sempre scritto in alto
            if re.search(r"\bcoop(?:erativa)?\b|\bs\.?r\.?l\b|\bs\.?p\.?a\b|\bsnc\b|\bsas\b", riga, re.I) and len(riga) <= 80 and not re.search(r"cedolino|busta paga|libro unico|periodo", riga, re.I):
                pulita = re.sub(r"\s*(società|societa|soc\.?)\s+coop(?:erativa)?\.?(\s+a\s+r\.?\s*l\.?)?\s*$", "", riga, flags=re.I).strip(" -–,:") or riga
                trovato = pulita.title() if pulita.isupper() else pulita
                break
        if trovato:
            ente, aff_e, fonte_e = trovato, "media", "testo"
        else:
            ente, aff_e, fonte_e = ca_leggi_ente(t, testo_p1, "")
    metti("ente", ente, aff_e, fonte_e or "testo")
    if comp:
        a_, m_ = int(comp[:4]), int(comp[5:])
        metti("data_doc", date(a_, m_, 1).isoformat(), "media", "mese di competenza")
    lingua, aff = ca_lingua(t)
    metti("lingua", lingua, aff)
    return {"e_busta": True, "campi": campi}


def ca_titolo_auto(d):
    """Il titolo che si scrive da solo, se non ne viene dato uno: «Luce · Enel Energia · Fattura n. 123 del 12/03/2026 · € 87,35»."""
    arg, ente = d.get("argomento") or "", d.get("ente") or ""
    if d.get("tipo") == "Busta paga" or arg == "Buste paga":
        comp = d.get("competenza") or ""
        mese = f"{_CA_MESI_NOMI_IT[int(comp[5:]) - 1].capitalize()} {comp[:4]}" if re.fullmatch(r"\d{4}-\d{2}", comp) and 1 <= int(comp[5:]) <= 12 else ""
        return " · ".join(x for x in ("Busta paga", mese, (d.get("mensilita") if d.get("mensilita") not in (None, "", "Mensile") else ""), ("netto € " + ca_importo_fmt(d["netto"])) if d.get("netto") else "", ente) if x)[:140]
    if d.get("tipo") == "Certificazione Unica (CU)":
        return " · ".join(x for x in ("Certificazione Unica " + str(d.get("cu_anno") or ""), (f"redditi {d['cu_anno_imposta']}" if d.get("cu_anno_imposta") else ""), ente,
                                      ("reddito € " + ca_importo_fmt(d["cu_reddito"])) if d.get("cu_reddito") else "") if x.strip())[:140]
    if d.get("tipo") == "Documento INPS":
        return " · ".join(x for x in ("INPS", d.get("inps_tipo") or "", _ca_data_it(d.get("data_doc")) if d.get("data_doc") else "") if x)[:140]
    if arg and arg not in _CA_ARG_APPARECCHIO and (ente or d.get("importo") or d.get("numero_doc")):
        parti = [arg, ente]
        tipo = {"Rifiuti (TARI)": "Avviso di pagamento", "Tasse e imposte": "Avviso di pagamento", "Condominio": "Rata condominiale"}.get(arg) or \
               {"Bolletta o fattura": "Fattura", "Polizza assicurativa": "Polizza", "Ricevuta di pagamento": "Ricevuta"}.get(d.get("tipo"), d.get("tipo") or "Documento")
        corpo = tipo + (f" n. {d['numero_doc']}" if d.get("numero_doc") else "") + (f" del {_ca_data_it(d['data_doc'])}" if d.get("data_doc") else "")
        parti.append(corpo)
        if d.get("importo"):
            parti.append("€ " + ca_importo_fmt(d["importo"]))
        return " · ".join(p for p in parti if p)[:140]
    return " ".join(x for x in (d.get("tipo"), d.get("marca"), d.get("modello")) if x)


_CA_TIPI_PAGABILI = {"Bolletta o fattura", "Polizza assicurativa"}
_CA_MODI_PAGAMENTO = ["Addebito su conto bancario", "Bollettino postale", "Bonifico", "Carta di credito o debito", "PagoPA o pagamento online", "Contanti", "Altro"]


def ca_ricevute_di(docs, bid):
    """Le ricevute di pagamento collegate a una bolletta, dalla più vecchia alla più recente."""
    return sorted([x for x in docs if x.get("collegato_a") == bid], key=lambda x: (_ca_ordine(x), x.get("creato_il", "")))


def ca_stato_pagamento(d, docs, oggi_):
    """('pagata', data) · ('da_pagare', giorni) · ('scaduta', giorni) · None (se non è una bolletta o non ha scadenza)."""
    if d.get("tipo") not in _CA_TIPI_PAGABILI:
        return None
    r = ca_ricevute_di(docs, d.get("id"))
    if r:
        return "pagata", (r[-1].get("data_doc") or d.get("pagata_il") or "")
    if d.get("pagata_il"):
        return "pagata", d["pagata_il"]
    if str(d.get("modo_pagamento") or "").startswith("Addebito"):                    # addebito diretto in conto: si paga da sola alla scadenza
        return "pagata", (d.get("scadenza_doc") or d.get("data_doc") or "")
    sc = _data(d.get("scadenza_doc"))
    if not sc:
        return "da_pagare", None                                                    # non c'è una scadenza scritta: si paga, ma senza data
    g = (sc - oggi_).days
    return ("scaduta", -g) if g < 0 else ("da_pagare", g)


def ca_stato_documento(d, docs, spese, oggi_):
    """Lo stato di pagamento di QUALSIASI documento, per vederlo a colpo d'occhio nei Documenti:
    ('pagata', data, testo) · ('da_pagare', giorni, testo) · ('scaduta', giorni, testo) · None (documento senza pagamenti, es. un manuale).
    - ricevuta di pagamento → pagata;  - bolletta/fattura → come ca_stato_pagamento (ricevuta, pagata_il, addebito in conto, scadenza);
    - documento usato come ricevuta sotto una rata dell'Amministrazione → pagata;  - documento allegato a una spesa dell'Amministrazione
      (preventivo, sollecito, verbale con le rate…) → lo stato di quella spesa: tutta pagata, oppure la prossima rata da pagare/scaduta."""
    did = d.get("id")
    if str(d.get("tipo") or "").startswith("Ricevuta"):
        return "pagata", (d.get("data_doc") or ""), "Ricevuta: pagamento fatto"
    st_ = ca_stato_pagamento(d, docs, oggi_) if docs is not None else None
    if st_:
        return st_[0], st_[1], ""
    for sp in spese or []:
        for r in sp.get("rate") or []:
            for p in r.get("pagamenti") or []:
                if did and (did in (p.get("ricevute") or []) or p.get("ricevuta_id") == did):
                    return "pagata", (p.get("data") or ""), "Ricevuta di «" + str(sp.get("descrizione") or "spesa") + "»"
    for sp in spese or []:
        if not did or did not in (sp.get("allegati") or []):
            continue
        aperte, ultima = [], ""
        for r in sorted(sp.get("rate") or [], key=lambda r: str(r.get("scadenza") or "")):
            pagato = sum(float(p.get("importo") or 0) for p in r.get("pagamenti") or [])
            ultima = max([ultima] + [str(p.get("data") or "") for p in r.get("pagamenti") or []])
            if pagato + 0.005 < float(r.get("importo") or 0):
                aperte.append((r, round(float(r.get("importo") or 0) - pagato, 2)))
        nome = str(sp.get("descrizione") or "spesa")
        if not sp.get("rate"):
            continue
        if not aperte:
            return "pagata", ultima, f"«{nome}» tutta pagata"
        r, resto = aperte[0]
        sc = _data(r.get("scadenza"))
        g = (sc - oggi_).days if sc and oggi_ else None
        txt = f"«{nome}»: rata {r.get('n')} € {ca_importo_fmt(resto)}" + (f" · {len(aperte)} rate da pagare" if len(aperte) > 1 else "")
        if g is not None and g < 0:
            return "scaduta", -g, txt
        return "da_pagare", g, txt
    return None


def ca_candidate_bollette(docs, campi, escludi_id=None):
    """Le bollette ancora NON pagate che potrebbero essere quelle di una ricevuta o di uno screenshot di pagamento, dalla più probabile: [{id, punti, esatto, motivi}]."""
    v = lambda k: (campi.get(k) or {}).get("valore", "") if isinstance(campi.get(k), dict) else (campi.get(k) or "")
    num, ente = _ca_norm(v("numero_doc")), _ca_norm(v("ente"))
    try:
        imp = float(v("importo")) if v("importo") else None
    except ValueError:
        imp = None
    out = []
    for b in docs:
        if b.get("tipo") not in _CA_TIPI_PAGABILI or b.get("id") == escludi_id or ca_ricevute_di(docs, b.get("id")) or b.get("pagata_il"):
            continue
        p, motivi, esatto = 0, [], False
        if num and _ca_norm(b.get("numero_doc")) == num:
            p += 6; motivi.append("stesso numero di fattura")
        try:
            if imp is not None and b.get("importo") and abs(float(b["importo"]) - imp) < 0.005:
                p += 4; esatto = True; motivi.append("stesso importo")
        except ValueError:
            pass
        eb = _ca_norm(b.get("ente"))
        if ente and eb and ente == eb:
            p += 3; motivi.append("stessa azienda")
        elif ente and eb and (ente in eb or eb in ente):
            p += 2; motivi.append("azienda simile")
        out.append({"id": b["id"], "punti": p, "esatto": esatto or bool(num and _ca_norm(b.get("numero_doc")) == num), "motivi": motivi, "ordine": _ca_ordine(b)})
    try:
        pag = date.fromisoformat(v("data_doc"))
    except (ValueError, TypeError):
        pag = None
    if pag:
        for x in out:
            b = next((y for y in docs if y.get("id") == x["id"]), {})
            rif = _data(b.get("scadenza_doc")) or _data(b.get("data_doc"))
            x["vicino"] = -abs((pag - rif).days) if rif else -9999
    out.sort(key=lambda x: (x["esatto"], x["punti"], x.get("vicino", 0), x["ordine"]), reverse=True)
    return out


def ca_proponi_bolletta(docs, campi, escludi_id=None):
    """La bolletta a cui sembra riferirsi una ricevuta: (id, motivi) oppure (None, []). Una sola bolletta con lo stesso importo basta."""
    cand = ca_candidate_bollette(docs, campi, escludi_id)
    if not cand:
        return None, []
    m = cand[0]
    esatte = [x for x in cand if x["esatto"]]
    if m["punti"] >= 6 or (m["esatto"] and len(esatte) == 1):
        return m["id"], m["motivi"]
    return None, []


def ca_trova_doppioni(docs, ric, sha, escludi_id=None):
    """I documenti già archiviati che somigliano a quello che si sta per archiviare: [(documento, [motivi], forza)] dalla forza più alta (3 = quasi certo, 2 = molto probabile, 1 = da controllare)."""
    c = ric.get("campi") or {}
    v = lambda k: (c.get(k) or {}).get("valore", "") if isinstance(c.get(k), dict) else (c.get(k) or "")
    tipo, ente, num, imp, dat, comp = v("tipo"), _ca_norm(v("ente")), _ca_norm(v("numero_doc")), v("importo"), v("data_doc"), v("competenza")
    def stessa_azienda(d):
        e = _ca_norm(d.get("ente"))
        return bool(ente and e and (ente == e or ente in e or e in ente))
    def stesso_importo(d):
        try:
            return bool(imp and d.get("importo") and abs(float(imp) - float(d["importo"])) < 0.005)
        except ValueError:
            return False
    out = []
    for d in docs:
        if d.get("id") == escludi_id:
            continue
        motivi, forza = [], 0
        if sha and (d.get("file") or {}).get("sha256") == sha:
            motivi.append("è lo stesso identico file"); forza = 3
        elif d.get("tipo") == tipo and tipo:
            if comp and d.get("competenza") == comp and (stessa_azienda(d) or not ente):
                motivi.append(f"stessa busta paga ({comp})"); forza = max(forza, 3)
            if num and d.get("numero_doc") and _ca_norm(d["numero_doc"]) == num and (stessa_azienda(d) or not ente):
                motivi.append("stesso numero di documento"); forza = max(forza, 3)
            if stesso_importo(d) and dat and d.get("data_doc") == dat and (stessa_azienda(d) or not ente):
                motivi.append("stesso importo e stessa data" + (" della stessa azienda" if stessa_azienda(d) else "")); forza = max(forza, 2)
            if tipo in _CA_TIPI_MANUALI and v("modello") and _ca_norm(d.get("modello")) == _ca_norm(v("modello")) and _ca_norm(d.get("marca")) == _ca_norm(v("marca")):
                motivi.append("stesso apparecchio e stesso tipo di manuale"); forza = max(forza, 1)
        if motivi:
            out.append((d, motivi, forza))
    out.sort(key=lambda x: x[2], reverse=True)
    return out


_CA_MESI_TXT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def _ca_testo_date(d):
    """Tutte le date e gli importi di un documento scritti in più modi, per la ricerca: «09/06/2026», «06/2026», «giugno 2026», «2026-06», «43,01»."""
    out = []
    for k in ("data_doc", "scadenza_doc", "periodo_da", "periodo_a", "pagata_il"):
        v = d.get(k)
        try:
            x = date.fromisoformat(str(v)[:10])
        except (ValueError, TypeError):
            continue
        out += [x.strftime("%d/%m/%Y"), x.strftime("%m/%Y"), x.isoformat(), x.strftime("%Y-%m"), f"{_CA_MESI_TXT[x.month - 1]} {x.year}", str(x.year)]
    try:
        if d.get("importo"):
            out += [f"{float(d['importo']):.2f}", f"{float(d['importo']):.2f}".replace(".", ",")]
    except ValueError:
        pass
    return " ".join(out)


def ca_cerca_documenti(docs, testo="", argomento=""):
    """Le fatture/bollette/polizze (e ogni documento con un importo) già archiviate che corrispondono a quello che si scrive (ente, numero, importo, data, argomento…), le non pagate per prime."""
    toks = [t_ for t_ in _ca_norm(testo).split() if t_]
    out = []
    for d in docs:
        if d.get("tipo") == "Ricevuta di pagamento" or d.get("tipo") in _CA_TIPI_LAVORO:
            continue
        if not (d.get("tipo") in _CA_TIPI_PAGABILI or d.get("importo")):
            continue
        if argomento and _ca_argomento_di(d) != argomento:
            continue
        try:
            imp = f"{float(d['importo']):.2f}" if d.get("importo") else ""
        except ValueError:
            imp = str(d.get("importo") or "")
        pagaglia = " ".join(str(x or "") for x in (d.get("ente"), d.get("titolo"), d.get("numero_doc"), _ca_argomento_di(d), d.get("tipo"), imp, imp.replace(".", ","), _ca_data_it(d.get("data_doc")) if d.get("data_doc") else "",
                                                 d.get("data_doc"), d.get("periodo_a"), d.get("scadenza_doc"), d.get("codice_cliente"), d.get("codice_fornitura")))
        hay = _ca_norm(pagaglia)
        if all(t_ in hay for t_ in toks):
            out.append(d)
    return sorted(out, key=lambda d: (bool(ca_ricevute_di(docs, d.get("id")) or d.get("pagata_il")), -int(str(_ca_ordine(d) or "0000-00-00").replace("-", "")[:8] or 0)))


def _ca_scelta_allega(sorgente, sha, ric, bozza, n, docs):
    """«🔗 Allega a una fattura già inserita»: si scrive il nome dell'ente (o numero, o importo) e la lista si restringe; il file diventa la ricevuta di pagamento di quella fattura."""
    st.markdown("#### 🔗 Allega a una fattura già inserita")
    if not ((ric["campi"].get("importo") or {}).get("valore") or (ric["campi"].get("numero_doc") or {}).get("valore")):
        st.info("Questo file non ha riferimenti che io riesca a leggere (nessun importo, nessun numero): dimmi tu a quale fattura appartiene. Cerca qui sotto per nome dell'ente.")
    st.caption("Scrivi il nome dell'ente (o il numero, o l'importo) e premi Invio: la lista si restringe. Puoi anche scegliere la sezione. Il file diventa la **ricevuta di pagamento** di quella fattura e resta dentro di lei.")
    sezioni = sorted({_ca_argomento_di(d) for d in docs if d.get("tipo") != "Ricevuta di pagamento" and d.get("tipo") not in _CA_TIPI_LAVORO and (d.get("tipo") in _CA_TIPI_PAGABILI or d.get("importo"))})
    cerca = st.text_input("🔍 Cerca", key=f"ca_allega_q_{n}", placeholder="es. Octopus, Enel, SMAT, 43,01, numero fattura…")
    sez = st.selectbox("Sezione", [""] + sezioni, key=f"ca_allega_s_{n}", format_func=lambda x: "📂 Tutte le sezioni" if not x else f"{_CA_ICONE_ARG.get(x, '')} {x}")
    trovati = ca_cerca_documenti(docs, cerca, sez)
    imp_r = (ric["campi"].get("importo") or {}).get("valore", "") if ric else ""
    if imp_r and not cerca:                                                           # a ricerca vuota, quelle con lo stesso importo del file vanno in cima
        def _stesso(d):
            try:
                return abs(float(d.get("importo") or 0) - float(imp_r)) < 0.005
            except ValueError:
                return False
        trovati = sorted(trovati, key=lambda d: 0 if _stesso(d) else 1)
    scelta = None
    if not trovati:
        st.info("Nessuna fattura corrisponde. Cambia le parole della ricerca o scegli «Tutte le sezioni».")
    else:
        st.caption(f"{len(trovati)} trovat{'a' if len(trovati) == 1 else 'e'}" + (f" (ti mostro le prime 25)" if len(trovati) > 25 else ""))
        mappa = {d["id"]: d for d in trovati[:25]}

        def _et(i):
            d = mappa[i]
            stato = "✅ già pagata" if (ca_ricevute_di(docs, i) or d.get("pagata_il")) else "⏳ da pagare"
            return f"{_CA_ICONE_ARG.get(_ca_argomento_di(d), '')} {_ca_etichetta_bolletta(d)} · {stato}"
        scelta = st.radio("Scegli la fattura", list(mappa), format_func=_et, key=f"ca_allega_r_{n}_{abs(hash((cerca, sez))) % 100000}")
    a1, a2 = st.columns(2, gap="small")
    if scelta and a1.button("✅ Allega come ricevuta di pagamento", key=f"ca_allega_ok_{n}", type="primary", width="stretch"):
        try:
            val = _ca_val_da_ric(ric, collegato_a=scelta, tipo="Ricevuta di pagamento", argomento="", ente="")
            st.session_state["messaggio"] = _ca_archivia(sorgente, sha, ric, bozza, val, n)
            st.rerun()
        except Exception as e:
            st.error(f"Non sono riuscito a salvare: {e}")
    if a2.button("📂 Non è una ricevuta: scelgo io dove metterlo", key=f"ca_allega_no_{n}", width="stretch"):
        st.session_state.pop(f"ca_allega_{n}", None)
        st.session_state[f"ca_allega_off_{n}"] = True
        _ca_ridisegna_finestra()


def _ca_ridisegna_finestra():
    """Ridisegna solo la finestra in cui si è (così non si chiude e non va riaperta); fuori da una finestra, tutta la pagina."""
    try:
        st.rerun(scope="fragment")
    except Exception:
        st.rerun()


def _ca_etichetta_bolletta(b):
    return " · ".join(x for x in (b.get("ente") or "Senza ente", ("n. " + b["numero_doc"]) if b.get("numero_doc") else "", ("€ " + ca_importo_fmt(b["importo"])) if b.get("importo") else "",
                                  _ca_data_it(b.get("data_doc")) if b.get("data_doc") else "") if x)


# ---------------------------------------------------------------------------------------------------------------------
# DOVE VA UN DOCUMENTO (richiesta di Leo, 17/12/2026: SORIS e Poste finiti in «Altro», un verbale di assemblea letto come fattura).
# 1) le regole che hai insegnato tu («📂 Sposta in…» → «Ricorda»): c["posti_enti"] = {chiave dell'ente: argomento}; vincono sempre;
# 2) gli enti che si riconoscono dal nome (SORIS = TARI di Torino, «Condominio …» e gli amministratori, PosteMobile…), solo se il testo non ha deciso;
# 3) se resta il dubbio, l'app CHIEDE dove metterlo (non lo butta in «Altro»). Un documento spostato a mano ha posto_scelto e non si tocca più.
# ---------------------------------------------------------------------------------------------------------------------
_CA_POSTO_ENTI = [
    (r"\bsoris\b", "Rifiuti (TARI)"),                                                                # SORIS S.p.A.: riscossione della TARI per Torino
    (r"\bamiat\b|iren ambiente|igiene urbana|\btari\b|tassa rifiuti|tariffa rifiuti", "Rifiuti (TARI)"),
    (r"\bcondomini[oa]\b|\bcondominial|\bsupercondominio\b", "Condominio"),
    (r"amministrazion[ei]\s+(?:di\s+)?(?:stabili|immobili|condomin)|amministrator[ei]\s+(?:di\s+)?(?:stabili|condomin)|\bstudio\s+(?:di\s+)?amministrazion", "Condominio"),
    (r"\bposte\s*mobile\b|\bposte\s+italiane\b|^poste\b|\btim\b|telecom italia|vodafone|wind\s*tre|\biliad\b|fastweb|tiscali|\bsky\b|linkem|\beolo\b|\bho\.?\s*mobile\b|\bkena\b|very mobile|\bcoopvoce\b", "Telefono e Internet"),
    (r"\bsmat\b|acquedotto|servizio idrico|publiacqua|abbanoa|acea ato", "Acqua"),
    (r"agenzia delle entrate|\bf24\b|\bimu\b|canone rai", "Tasse e imposte"),
    (r"assicurazion|\bpolizza\b|unipol|generali italia|allianz|reale mutua|genertel|\blinear\b|\bzurich\b|\baxa\b", "Assicurazioni"),
]
_CA_RE_VERBALE = (r"verbale\s+(?:di\s+|dell[a\W]\s*)?(?:riunione\s+(?:di\s+|dell[a\W]\s*)?)?assemblea|convocazione\s+(?:di\s+|dell[a\W]\s*)?assemblea|"
                  r"avviso\s+di\s+convocazione|assemblea\s+(?:ordinaria|straordinaria)\b[\s\S]{0,400}ordine\s+del\s+giorno")


def ca_chiave_ente(ente):
    """«SORIS S.p.A.» e «Soris spa» → «soris»: la stessa azienda scritta in modi diversi."""
    t = _ca_norm(str(ente or ""))
    t = re.sub(r"\b(?:s\.?\s?p\.?\s?a|s\.?\s?r\.?\s?l|s\.?\s?a\.?\s?s|s\.?\s?n\.?\s?c|soc(?:ieta)?|coop(?:erativa)?|& ?c|e c)\b\.?", " ", t)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def ca_posto_da_ente(ente, regole=None):
    """(argomento, perché) per un ente: prima le regole insegnate da te, poi quelle che conosce l'app. ("", "") se non si sa."""
    k = ca_chiave_ente(ente)
    if not k:
        return "", ""
    for kk, arg in (regole or {}).items():
        if arg in CA_ARGOMENTI and kk and (k == kk or (min(len(k), len(kk)) >= 5 and (k.startswith(kk) or kk.startswith(k)))):
            return arg, "regola tua"
    for rx, arg in _CA_POSTO_ENTI:
        if re.search(rx, k):
            return arg, "ente conosciuto"
    return "", ""


def ca_posto_dubbio(campi):
    """True se l'app non sa con sicurezza dove mettere il documento (argomento vuoto, «Altro» o poco sicuro; tipo sconosciuto)."""
    g = lambda k: (campi.get(k) or {}) if isinstance(campi.get(k), dict) else {"valore": campi.get(k) or ""}
    a, t = g("argomento"), g("tipo")
    if a.get("fonte") in ("scelto da te", "regola tua"):
        return False
    return (a.get("valore") in ("", None, "Altro") or a.get("affidabilita") == "bassa" or not t.get("valore") or t.get("affidabilita") == "bassa")


def ca_sistema_posto(campi, regole=None, testo=""):
    """Dopo la lettura (e l'IA): applica le regole dell'ente e i controlli. Cambia «campi» sul posto."""
    g = lambda k: (campi.get(k) or {}).get("valore", "") if isinstance(campi.get(k), dict) else ""
    ente, arg, tipo = g("ente"), g("argomento"), g("tipo")
    if tipo in _CA_TIPI_LAVORO:
        return campi
    p, perche = ca_posto_da_ente(ente, regole)
    if p and perche == "regola tua":
        campi["argomento"] = {"valore": p, "affidabilita": "alta", "fonte": "regola tua"}
    elif p and (arg in ("", "Altro") or (campi.get("argomento") or {}).get("affidabilita") == "bassa"):
        campi["argomento"] = {"valore": p, "affidabilita": "alta", "fonte": "ente conosciuto"}
    # «Bolletta o fattura» senza nessun importo da pagare non è credibile (il verbale di assemblea del 14/12/2026): si chiede
    if tipo == "Bolletta o fattura" and not g("importo") and not re.search(_CA_RE_IMPORTO, testo or ""):
        campi["tipo"] = dict(campi.get("tipo") or {}, affidabilita="bassa")
    return campi


def _ca_argomento_di(d):
    """L'argomento di un documento, anche vecchio (archiviato prima che esistesse questo campo). Un documento rimasto in «Altro» (e non messo lì da te)
    va dove dice il suo ente: SORIS → TARI, «Condominio …» → Condominio, Poste → Telefono e Internet."""
    a = d.get("argomento")
    if a in CA_ARGOMENTI and (a != "Altro" or d.get("posto_scelto")):
        return a
    if d.get("tipo") == "Verbale o convocazione di assemblea":
        return "Condominio"
    if d.get("tipo") not in _CA_TIPI_LAVORO:
        p, _ = ca_posto_da_ente(d.get("ente") or d.get("titolo"))
        if p:
            return p
    if a in CA_ARGOMENTI:
        return a
    return "Acquisti e garanzie" if d.get("tipo") == "Fattura o scontrino" else ("Manuali e istruzioni" if d.get("tipo") in _CA_TIPI_MANUALI else "Altro")


def _ca_ente_di(d):
    return (d.get("ente") or d.get("marca") or "").strip() or "Senza indicazione"


def _ca_ordine(d):
    """Per ordinare: la data del documento (o, se manca, quella di archiviazione)."""
    return (d.get("data_doc") or str(d.get("creato_il") or "")[:10] or "0000-00-00")


def _cu_spaziale(parole):
    """I dati fiscali di una CU dalla posizione: i numeri stanno SOTTO le scritte («Redditi di lavoro dipendente…», «Ritenute Irpef», «Addizionale regionale», «Acconto/Saldo» comunale)."""
    parole = [dict(p) for p in parole]
    # i numeri che hanno una SCRITTA sulla stessa riga, alla loro sinistra, non sono «sotto un'etichetta» (è un altro tipo di impaginazione): qui non si usano
    def _con_etichetta(p):
        if not _bp_num(p["t"]):
            return False
        h = max(p["y1"] - p["y0"], 1)
        return any(0 <= p["x0"] - q["x1"] <= 14 and abs((q["y0"] + q["y1"]) / 2 - (p["y0"] + p["y1"]) / 2) < 0.5 * h and re.search(r"[A-Za-zÀ-ÿ]{3,}", q["t"]) for q in parole)
    parole = [p for p in parole if not _con_etichetta(p)]
    righe = _bp_righe_parole(parole)
    out = {}
    visti, red = set(), 0.0
    for frasi in ([r"REDDITI", r"DI", r"LAVORO", r"DIPENDENTE", r"E", r"ASSIMILATI"], [r"REDDITI", r"DI", r"PENSIONE"], [r"ALTRI", r"REDDITI", r"ASSIMILATI"]):
        for cas in _bp_trova_frase(righe, frasi):
            n = _bp_numero_vicino(parole, cas, giu=4.0, dx_max=2.0)
            q = next((p for p in parole if _bp_num(p["t"]) == n and abs(p["y0"] - cas[1]) < 60), None) if n else None
            if q is not None and id(q) not in visti and (round(q["x0"]), round(q["y0"])) not in visti:
                visti.add((round(q["x0"]), round(q["y0"])))
                red += float(n)
    if red:
        out["cu_reddito"] = f"{red:.2f}"
    for cas in _bp_trova_frase(righe, [r"RITENUTE", r"IRPEF"], dopo_vieta=r"SOSPESE"):
        y0, y1 = cas[1], cas[3]
        numeri = sorted((p["x0"], _bp_num(p["t"])) for p in parole if _bp_num(p["t"]) and y1 - 2 <= p["y0"] <= y1 + 28 and p["x0"] >= cas[0] - 30)
        if not numeri:
            continue
        # le scritte di quella fila (Ritenute Irpef | Addizionale regionale | Acconto 2022 | Saldo 2022 | Acconto 2023): ogni numero va alla scritta più vicina a sinistra
        colonne = []
        for nome, frasi in (("rit", [r"RITENUTE", r"IRPEF"]), ("reg", [r"ADDIZIONALE", r"REGIONALE"]), ("com", [r"ACCONTO", r"20\d\d"]), ("com", [r"SALDO", r"20\d\d"])):
            for c in _bp_trova_frase(righe, frasi, dopo_vieta=r"SOSPESA|SOSPESE"):
                if y0 - 4 <= c[1] <= y0 + 6:
                    colonne.append((c[0], nome))
        colonne.sort()
        if len(colonne) < 2:                                                          # layout diverso: non si indovina, ci pensa la lettura dal testo
            continue
        com = 0.0
        for x, n in numeri:
            nome = next((nm for cx, nm in reversed(colonne) if cx <= x + 25), colonne[0][1])
            if nome == "rit" and "cu_ritenute" not in out:
                out["cu_ritenute"] = n
            elif nome == "reg" and "cu_add_reg" not in out:
                out["cu_add_reg"] = n
            elif nome == "com":
                com += float(n)
        if com:
            out["cu_add_com"] = f"{com:.2f}"
        break
    return out


def ca_leggi_cu(testo, testo_p1="", nome_file="", forza=False, parole=None):
    """Legge una Certificazione Unica (CU): anno, anno d'imposta, chi l'ha emessa (sostituto d'imposta), reddito, ritenute IRPEF, addizionali. Ritorna {'e_cu', 'campi'}. Le somme si cercano accanto alle scritte: da controllare."""
    t = testo or ""
    e_cu = (bool(re.search(r"certificazione\s+unica|\bCU\s*20\d{2}\b", t[:5000], re.I)) or (bool(re.search(r"certificazione", t[:5000], re.I)) and bool(re.search(r"\bunica\s*20\d{2}", t[:5000], re.I)))) \
        and bool(re.search(r"sostituto|dati\s+fiscali|redditi|ritenute", t, re.I))
    if not forza and not e_cu:
        return {"e_cu": False, "campi": {}}
    campi = {}

    def metti(k, v, aff, fonte="testo"):
        if v:
            campi[k] = {"valore": v, "affidabilita": aff, "fonte": fonte}
    m = re.search(r"certificazione\s+unica\s*(20\d{2})|\bunica\s*(20\d{2})\b|\bCU\s*(20\d{2})\b", t, re.I)
    anno_cu = int(next(g for g in m.groups() if g)) if m else None
    m2 = re.search(r"relativa\s+all['’]anno\s+(20\d{2})", t, re.I) or re.search(r"(?:redditi|anno\s+d'imposta|periodo\s+d'imposta|anno\s+di\s+riferimento)\D{0,12}(20\d{2})", t, re.I)
    anno_imp = int(m2.group(1)) if m2 else (anno_cu - 1 if anno_cu else None)
    if anno_cu is None and anno_imp:
        anno_cu = anno_imp + 1
    metti("cu_anno", str(anno_cu) if anno_cu else "", "alta" if m else "media")
    metti("cu_anno_imposta", str(anno_imp) if anno_imp else "", "alta" if m2 else "media")
    righe = t.splitlines()
    ente = ""
    cand = []
    for mm_ in re.finditer(r"denominazione\b[:\s]*([A-Z0-9][^\n]{3,70})", t, re.I):
        g_ = re.sub(r"\s+", " ", mm_.group(1)).strip(" -–,:")
        if not re.match(r"(nome|cognome|codice|sesso|data|comune|indirizzo|telefono)\b", g_, re.I) and len(g_) >= 5:
            cand.append(g_)
    cand = [g_ for g_ in cand if re.search(r"coop|\bsoc|s\.?\s?r\.?\s?l|s\.?\s?p\.?\s?a|s\.?\s?n\.?\s?c|\bets\b|\bonlus\b|\bspa\b|\bsrl\b|\bsas\b|\bsnc\b|\bltd\b|\bgmbh\b|associazione|fondazione|comune di|azienda|ditta|studio", g_, re.I)]
    if re.search(r"\bINPS\b|istituto\s+nazionale\s+(?:della|di)\s+previdenza\s+sociale", t[:3000], re.I) and not re.search(r"datore|dipendente\s+di", t[:600], re.I):
        ente = "INPS"
    for mm_ in re.finditer(r"\b\d{11}\b\s+([A-Z0-9][^\n]{5,70}?)(?=\s{2,}|\n|$)", t):                  # la ragione sociale scritta dopo il codice fiscale/partita IVA del datore
        g_ = re.sub(r"\s+", " ", mm_.group(1)).strip(" -–,:")
        if re.search(r"coop|\bsoc|s\.?\s?r\.?\s?l|s\.?\s?p\.?\s?a|s\.?\s?n\.?\s?c|\bets\b|\bonlus\b|\bspa\b|\bsrl\b|\bsas\b|\bsnc\b|associazione|fondazione", g_, re.I):
            cand.append(g_)
    if not ente and cand:
        ente = max(cand, key=len)
    if not ente and "_bp_ente" in globals():
        ente = _bp_ente(t)
    metti("ente", ente, "media" if ente else "bassa")
    sp_ = _cu_spaziale(parole) if parole else {}
    for k_, v_ in sp_.items():
        metti(k_, v_, "alta")
    for chiave, rx in (("cu_reddito", r"redditi?\s+di\s+lavoro\s+dipendente(?:\s+e\s+assimilati)?|reddito\s+di\s+lavoro\s+dipendente|reddito\s+di\s+pensione|redditi?\s+di\s+pensione"),
                       ("cu_ritenute", r"ritenute\s+irpef"), ("cu_add_reg", r"addizionale\s+regionale"), ("cu_add_com", r"addizionale\s+comunale")):
        trov = _bp_cerca(righe, rx) if ("_bp_cerca" in globals() and chiave not in campi) else []
        if trov:
            metti(chiave, trov[0][1], "media")
    return {"e_cu": True, "campi": campi}


def ca_riconosci(nome, mime, dati, testo=None, info=None):
    """Legge un documento e propone i dati. Ritorna {'testo_ok', 'info', 'campi': {nome: {'valore', 'affidabilita', 'fonte'}}, 'testo_inizio'}. NON salva niente."""
    if testo is None:
        testo, info = ca_estrai_testo(nome, mime, dati)
    info = info or {}
    stem = re.sub(r"\.[A-Za-z0-9]{2,4}$", "", nome or "").replace("_", " ").replace("-", " ")
    campi = {}

    ocr = "OCR" in str(info.get("metodo") or "")

    def metti(k, valore, aff, fonte):
        if valore:
            if ocr and fonte != "nome del file":                             # la lettura ottica sbaglia più facilmente (lettere e numeri scambiati): un gradino di sicurezza in meno
                aff = {"alta": "media", "media": "bassa"}.get(aff, aff)
            campi[k] = {"valore": valore, "affidabilita": aff, "fonte": fonte}
    tipo, aff = ca_tipo(testo, stem)
    metti("tipo", tipo, aff, "testo" if testo else "nome del file")
    cat, sotto, aff = ca_categoria(testo, stem)
    metti("categoria", cat, aff, "testo" if testo else "nome del file")
    metti("sottocategoria", sotto, aff, "testo" if testo else "nome del file")
    marca, aff = ca_marca(testo, stem)
    metti("marca", marca, aff, "testo" if marca and marca.lower() in (testo or "").lower() else "nome del file")
    modello, aff = ca_modello(testo, marca)
    metti("modello", modello, aff, "testo")
    seriale, aff = ca_seriale(testo)
    metti("seriale", seriale, aff, "testo")
    d, fonte, aff = ca_data(testo, info.get("data_meta"))
    metti("data_doc", d.isoformat() if d else "", aff, fonte)
    lingua, aff = ca_lingua(testo)
    metti("lingua", lingua, aff, "testo")
    sotto_v = campi.get("sottocategoria", {}).get("valore", "")
    nome_prop = " ".join(x for x in (sotto_v if sotto_v and sotto_v != "Altro" else "", marca, modello) if x).strip()
    metti("nome_apparecchio", nome_prop or stem[:60], "media" if nome_prop else "bassa", "testo" if nome_prop else "nome del file")
    # --- è una bolletta, una fattura, un avviso di pagamento, una polizza? Allora NON è un apparecchio: si leggono ente, importo, numero, date, periodo e codici
    bp = ca_leggi_busta(testo, info.get("testo_p1") or "", stem) if testo else {"e_busta": False, "campi": {}}
    if bp["e_busta"] and dati:                                                                  # è una busta paga: si rilegge anche dalla posizione delle parole
        try:
            bp = ca_leggi_busta(testo, info.get("testo_p1") or "", stem, parole=ca_parole_posizionate(nome, mime, dati)) or bp
        except Exception:
            pass
    cu_ = ca_leggi_cu(testo, info.get("testo_p1") or "", stem) if (testo and not bp["e_busta"]) else {"e_cu": False, "campi": {}}
    if cu_["e_cu"] and dati:                                                                   # è una CU: si rilegge anche dalla posizione dei numeri
        try:
            cu_ = ca_leggi_cu(testo, info.get("testo_p1") or "", stem, parole=ca_parole_posizionate(nome, mime, dati, pagine=4)) or cu_
        except Exception:
            pass
    e_verbale = bool(testo) and not bp["e_busta"] and not cu_["e_cu"] and bool(re.search(_CA_RE_VERBALE, _ca_norm((testo or "")[:5000] + " " + stem)))
    ut = ca_leggi_utenza(testo, info.get("testo_p1") or "", stem) if (testo and not bp["e_busta"] and not cu_["e_cu"] and not e_verbale) else {"e_utenza": False, "campi": {}}
    if e_verbale:                                                                              # verbale o convocazione di assemblea: NON è una fattura
        campi = {}
        tn_v = _ca_norm(testo)
        metti("tipo", "Verbale o convocazione di assemblea", "alta", "testo")
        metti("argomento", "Condominio" if re.search(r"condomin|millesim|amministrator", tn_v) else "", "alta", "testo")
        mc = re.search(r"\b(Condominio\s+[A-Za-zÀ-ÿ0-9][^\n]{3,50})", testo, re.I)
        if mc:
            metti("ente", re.sub(r"\s+", " ", mc.group(1)).strip(" -–,."), "media", "testo")
        md = re.search(r"\b(?:oggi|in data|il giorno|addi|addì)\s*,?\s*(?:il\s+)?(" + _CA_RE_DATA + ")", testo, re.I)
        dd = _ca_data_da_match(re.search(_CA_RE_DATA, md.group(1))) if md else None
        if dd:
            metti("data_doc", dd.isoformat(), "alta", "testo")
        else:
            dd, fonte_d, aff_d = ca_data(testo, info.get("data_meta"))
            metti("data_doc", dd.isoformat() if dd else "", aff_d, fonte_d)
        lingua, aff = ca_lingua(testo)
        metti("lingua", lingua, aff, "testo")
    elif bp["e_busta"]:
        campi = {}
        for k, v_ in bp["campi"].items():
            metti(k, v_["valore"], v_["affidabilita"], v_["fonte"])
    elif cu_["e_cu"]:                                                                          # una Certificazione Unica
        campi = {}
        metti("tipo", "Certificazione Unica (CU)", "alta", "testo")
        metti("argomento", "Certificazioni Uniche", "alta", "testo")
        for k, v_ in cu_["campi"].items():
            metti(k, v_["valore"], v_["affidabilita"], v_["fonte"])
        dd, fonte_d, aff_d = ca_data(testo, info.get("data_meta"))
        metti("data_doc", dd.isoformat() if dd else "", aff_d, fonte_d)
    elif ut["e_utenza"]:
        campi = {}
        for k, v in ut["campi"].items():
            metti(k, v["valore"], v["affidabilita"], v["fonte"])
        if "data_doc" not in campi:
            dd, fonte_d, aff_d = ca_data(testo, info.get("data_meta"))
            metti("data_doc", dd.isoformat() if dd else "", aff_d, fonte_d)
    else:
        tipo_v = (campi.get("tipo") or {}).get("valore", "")
        metti("argomento", "Acquisti e garanzie" if tipo_v == "Fattura o scontrino" else "Manuali e istruzioni", "media" if tipo_v else "bassa", "testo")
        if tipo_v == "Fattura o scontrino":
            negozio = ca_leggi_negozio(testo, info.get("testo_p1") or "")
            if negozio:
                metti("ente", negozio, "media", "testo")
            else:
                metti("ente", marca, "bassa", "nome del file")
            imp, _ = _ca_dopo(testo, ["totale complessivo", "totale da pagare", "importo pagato", "totale euro", "totale"], _CA_RE_IMPORTO, 60)
            if imp:
                metti("importo", _ca_importo_str(imp.group(1)), "media", "testo")
        else:
            metti("ente", marca, "media" if marca else "bassa", "testo" if marca and marca.lower() in (testo or "").lower() else "nome del file")
            if testo and len(testo) < 700 and not tipo_v:
                importi = sorted({_ca_importo_str(x) for x in re.findall(_CA_RE_IMPORTO, testo)})
                if len(importi) == 1:
                    metti("importo", importi[0], "bassa", "testo")
    return {"testo_ok": bool(testo), "info": {k: (v.isoformat() if isinstance(v, date) else v) for k, v in info.items()}, "campi": campi, "testo_inizio": (testo or "")[:400]}


def ca_proponi_bene(beni, campi):
    """Il bene dell'inventario che sembra quello del documento: (bene_id, punteggio, motivi) oppure (None, 0, [])."""
    v = lambda k: (campi.get(k) or {}).get("valore", "") if isinstance(campi.get(k), dict) else (campi.get(k) or "")
    modello, seriale, marca, sotto, cat = _ca_norm(v("modello")), _ca_norm(v("seriale")), _ca_norm(v("marca")), _ca_norm(v("sottocategoria")), _ca_norm(v("categoria"))
    migliore, punti_m, motivi_m = None, 0, []
    for b in beni:
        p, motivi = 0, []
        if seriale and _ca_norm(b.get("seriale")) == seriale:
            p += 6; motivi.append("stesso numero di serie")
        if modello and _ca_norm(b.get("modello")) == modello:
            p += 5; motivi.append("stesso modello")
        if marca and _ca_norm(b.get("marca")) == marca:
            p += 2; motivi.append("stessa marca")
            if sotto and _ca_norm(b.get("sottocategoria")) == sotto:
                p += 2; motivi.append("stesso tipo di apparecchio")
        elif sotto and _ca_norm(b.get("sottocategoria")) == sotto and cat and _ca_norm(b.get("categoria")) == cat:
            p += 1
        if p > punti_m:
            migliore, punti_m, motivi_m = b.get("id"), p, motivi
    return (migliore, punti_m, motivi_m) if punti_m >= 4 else (None, 0, [])


CA_AI_CAMPI = ("tipo", "argomento", "categoria", "sottocategoria", "marca", "modello", "seriale", "lingua", "data_doc", "ente", "numero_doc", "importo", "scadenza_doc", "periodo_da", "periodo_a")


CA_REGOLE_IA = ("COME CLASSIFICARE: «Bolletta o fattura» solo se il documento chiede di pagare un importo a un fornitore (totale da pagare, scadenza). "
                "Un verbale, una convocazione o un ordine del giorno di assemblea è «Verbale o convocazione di assemblea» (argomento Condominio se è di un condominio), anche se parla di spese o preventivi. "
                "Una ricevuta, un bonifico o un pagamento già fatto è «Ricevuta di pagamento». Argomento: SORIS (Torino) = Rifiuti (TARI); pagamenti, rate, riscaldamento e lettere "
                "del condominio o dell'amministratore = Condominio; PosteMobile e Poste Italiane per SIM, telefono o internet = Telefono e Internet. Se non sei sicuro, lascia vuoto: non inventare.")


def ca_ai_classifica(testo, base=None, sorgente=None):
    """Migliora la lettura con l'intelligenza artificiale: i servizi gratuiti (ia_lettura.py, con le foto se il documento è una scansione) oppure la chiave
    dell'assistente. Ritorna un dizionario o None."""
    if "lu_leggi" in globals() and lu_attivo() and (sorgente or {}).get("dati"):    # il lettore unico: tipo → scheda su misura → controlli
        _t_loc = (((base or {}).get("campi") or {}).get("tipo") or {}) if isinstance((base or {}).get("campi"), dict) else {}
        _atteso = (_t_loc.get("valore") or "") if _t_loc.get("affidabilita") == "alta" else ""         # solo se la lettura locale è sicura: allora la scheda parte subito
        r = lu_leggi([(sorgente.get("nome") or "doc", sorgente.get("mime") or "", sorgente["dati"])], "casa", [t for t in CA_TIPI if t not in _CA_TIPI_LAVORO],
                     LU_SEZIONI["casa"]["contesto"], testo=testo, tipo_atteso=str(_atteso), memoria=CA_REGOLE_IA)
        if r:
            d = {k: v for k, v in (r.get("campi") or {}).items() if k not in (r.get("problemi") or {})}
            if r.get("tipo"):
                d["tipo"] = r["tipo"]
            d["_fonte"] = "IA: " + (il_nomi_fonti(r.get("fonti") or []) if "il_nomi_fonti" in globals() else "")
            return d
    if "il_leggi_campi" in globals() and il_disponibili(IL_ORDINE_VISTA):
        sorg = sorgente or {}
        scansione = bool(((base or {}).get("info") or {}).get("scansione") or "OCR" in str(((base or {}).get("info") or {}).get("metodo") or "")) or len((testo or "").strip()) < 300
        immagini = il_immagini(sorg.get("nome") or "doc", sorg.get("mime") or "", sorg["dati"], max_pagine=2) if scansione and sorg.get("dati") else None
        if not (testo or "").strip() and not immagini:
            return None
        campi = {"tipo": "uno di: " + " | ".join(CA_TIPI), "argomento": "uno di: " + " | ".join(CA_ARGOMENTI), "categoria": "categoria dell'apparecchio se è un manuale (es. Elettrodomestici)",
                 "sottocategoria": "che apparecchio è (es. Lavatrice)", "marca": "marca", "modello": "modello esatto", "seriale": "numero di serie", "lingua": "it|en|de|fr|es",
                 "data_doc": "data del documento AAAA-MM-GG", "ente": "chi lo ha emesso (azienda, ente, negozio)", "numero_doc": "numero della fattura/bolletta/polizza",
                 "importo": "importo totale da pagare, es. 85,40", "scadenza_doc": "data di scadenza del pagamento AAAA-MM-GG", "periodo_da": "inizio periodo fatturato AAAA-MM-GG",
                 "periodo_a": "fine periodo fatturato AAAA-MM-GG"}
        d, fonti = il_leggi_campi("un documento di CASA (bolletta, fattura, manuale d'uso, garanzia, polizza, contratto, ricevuta…)", campi, testo=testo, immagini=immagini,
                                  quante=2 if immagini else 1, critici=("tipo",), regole=CA_REGOLE_IA)
        if d:
            d.pop("_dubbi", None)
            d["_fonte"] = "IA: " + (il_nomi_fonti(fonti) if "il_nomi_fonti" in globals() else ", ".join(fonti))
            return d
    if not (testo or "").strip() or "ai_attivo" not in globals() or not ai_attivo():
        return None
    import json
    import requests
    try:
        r = requests.post(AI_URL, timeout=(5, 40), headers={"x-api-key": _ai_chiave(), "anthropic-version": "2023-06-01", "content-type": "application/json"},
                          json={"model": AI_MODELLO, "max_tokens": 500,
                                "system": "Leggi l'inizio di un manuale o documento tecnico di una casa e rispondi SOLO con un oggetto JSON con le chiavi: tipo, categoria, sottocategoria, "
                                          "marca, modello, seriale, lingua (it/en/de/fr/es), data_doc (AAAA-MM-GG o vuoto). Se non sei sicuro di un dato lascialo vuoto: non inventare.",
                                "messages": [{"role": "user", "content": (testo or "")[:3500]}]})
        if r.status_code != 200:
            return None
        t = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        m = re.search(r"\{.*\}", t, re.S)
        j = json.loads(m.group(0)) if m else None
        return {k: str(v).strip() for k, v in j.items() if isinstance(v, (str, int)) and str(v).strip()} if isinstance(j, dict) else None
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------------------------------
# Dati (funzioni pure: lavorano su un dizionario «casa»)
# ---------------------------------------------------------------------------------------------------------------------
_CAMPI_BENE = ("nome", "categoria", "sottocategoria", "marca", "modello", "seriale", "stanza", "acquisto", "garanzia_fino", "note")
_CAMPI_DOC = ("tipo", "titolo", "argomento", "ente", "importo", "numero_doc", "scadenza_doc", "periodo_da", "periodo_a", "codice_cliente", "codice_fornitura",
              "categoria", "sottocategoria", "marca", "modello", "seriale", "data_doc", "lingua", "bene_id", "collegato_a", "pagata_il", "modo_pagamento", "nota_pagamento",
              "consumo", "unita_consumo", "competenza", "mensilita", "netto", "lordo", "trattenute", "voci", "manutenzione_id", "link", "note", "posto_scelto",
              "cu_anno", "cu_anno_imposta", "cu_reddito", "cu_ritenute", "cu_add_reg", "cu_add_com", "inps_tipo", "lavoro_id")
_CAMPI_CONTROLLATI = ("tipo", "argomento", "ente", "importo", "numero_doc", "scadenza_doc", "periodo_da", "periodo_a", "codice_cliente", "codice_fornitura", "modo_pagamento", "consumo", "unita_consumo",
                      "competenza", "mensilita", "netto", "lordo", "trattenute", "cu_anno", "cu_anno_imposta", "cu_reddito", "cu_ritenute", "cu_add_reg", "cu_add_com", "inps_tipo",
                      "categoria", "sottocategoria", "marca", "modello", "seriale", "data_doc", "lingua")


def ca_vuoto():
    return {"beni": [], "documenti": [], "manutenzioni": []}


def _ca_pulisci(valori, campi):
    def uno(v):
        if isinstance(v, date):
            return v.isoformat()
        if isinstance(v, (list, dict)):
            return v
        return str(v or "").strip()
    return {k: uno(valori.get(k)) for k in campi}


def ca_nuovo_bene(c, valori, ora):
    b = _ca_pulisci(valori, _CAMPI_BENE)
    b["nome"] = b["nome"] or "Bene senza nome"
    b.update({"id": uuid.uuid4().hex[:10], "creato_il": ora})
    c.setdefault("beni", []).append(b)
    return b


def ca_aggiorna_bene(c, bid, valori):
    b = next((x for x in c.get("beni", []) if x.get("id") == bid), None)
    if b is None:
        return None
    b.update({k: v for k, v in _ca_pulisci(valori, _CAMPI_BENE).items() if k != "nome" or v})
    return b


def ca_elimina_bene(c, bid, con_documenti=False):
    """Toglie un bene. I suoi documenti restano (non collegati) oppure vanno via con lui. Ritorna gli id dei file da cancellare dall'archivio."""
    file_da_togliere = []
    docs = c.get("documenti", [])
    if con_documenti:
        file_da_togliere = [x["file"]["id"] for x in docs if x.get("bene_id") == bid and x.get("file")]
        c["documenti"] = [x for x in docs if x.get("bene_id") != bid]
    else:
        for x in docs:
            if x.get("bene_id") == bid:
                x["bene_id"] = ""
    c["beni"] = [x for x in c.get("beni", []) if x.get("id") != bid]
    c["manutenzioni"] = [m for m in c.get("manutenzioni", []) if m.get("bene_id") != bid]
    return file_da_togliere


def _ca_eredita_dalla_bolletta(c, fin):
    """Una ricevuta collegata a una bolletta prende da lei argomento ed ente (se non li ha), così sta nello stesso posto."""
    b = next((x for x in c.get("documenti", []) if x.get("id") == fin.get("collegato_a")), None) if fin.get("collegato_a") else None
    if b:
        if fin.get("argomento") in ("", "Altro", None):
            fin["argomento"] = b.get("argomento") or fin.get("argomento", "")
        if not fin.get("ente"):
            fin["ente"] = b.get("ente") or ""
        if not fin.get("importo") and b.get("importo"):
            fin["importo"] = b["importo"]


def _ca_modificati(campi_prop, fin, presenti=None):
    """I campi che chi usa l'app ha cambiato rispetto a ciò che aveva letto il programma (un campo lasciato vuoto o «Altro» non conta come correzione; un campo non indicato non conta)."""
    def uguale(k):
        a, b = str(campi_prop.get(k) or ""), str(fin.get(k) or "")
        return a == b or (not a and b in ("", "Altro"))
    return [k for k in _CAMPI_CONTROLLATI if (presenti is None or k in presenti) and not uguale(k)]


def ca_aggiungi_documento(c, file_ref, riconosciuto, proposta, finale, utente, ora):
    """Archivia un documento con i QUATTRO livelli separati: file originale · dati riconosciuti · classificazione proposta · conferma di chi usa l'app."""
    campi_prop = {k: (v.get("valore") if isinstance(v, dict) else v) for k, v in ((riconosciuto or {}).get("campi") or {}).items()}
    fin = _ca_pulisci(finale, _CAMPI_DOC)
    _ca_eredita_dalla_bolletta(c, fin)
    modificati = _ca_modificati(campi_prop, fin, set(finale))
    doc = dict(fin)
    doc.update({
        "id": uuid.uuid4().hex[:10], "creato_il": ora,
        "file": dict(file_ref, originale=not file_ref.get("ridotta")),
        "riconosciuto": riconosciuto or {},
        "classificazione": dict(proposta or {}),
        "conferma": {"stato": "confermato", "da": utente, "il": ora, "modificati": modificati, "bene_proposto": (proposta or {}).get("bene_id") or ""},
    })
    doc["titolo"] = doc["titolo"] or ca_titolo_auto(doc) or (file_ref.get("nome") or "Documento")
    c.setdefault("documenti", []).append(doc)
    return doc


def ca_aggiungi_busta_a_mano(c, v, utente, ora):
    """Una busta paga (o una voce) scritta a mano, senza file."""
    d = _ca_pulisci(v, _CAMPI_DOC)
    d.update({"tipo": "Busta paga", "argomento": "Buste paga", "id": uuid.uuid4().hex[:10], "creato_il": ora, "file": {}, "a_mano": True,
              "conferma": {"stato": "confermato", "da": utente, "il": ora, "modificati": [], "bene_proposto": ""}})
    d["titolo"] = d.get("titolo") or ca_titolo_auto(d)
    c.setdefault("documenti", []).append(d)
    return d


def ca_correggi_documento(c, did, finale, utente, ora):
    """Corregge i dati di un documento già archiviato: l'originale, i dati riconosciuti e la proposta automatica restano com'erano; si aggiorna solo la conferma."""
    d = next((x for x in c.get("documenti", []) if x.get("id") == did), None)
    if d is None:
        return None
    fin = _ca_pulisci(finale, _CAMPI_DOC)
    campi_prop = {k: (v.get("valore") if isinstance(v, dict) else v) for k, v in ((d.get("riconosciuto") or {}).get("campi") or {}).items()}
    _ca_eredita_dalla_bolletta(c, fin)
    if fin.get("titolo") in ("", ca_titolo_auto(d), d.get("file", {}).get("nome", "")):          # il titolo era quello automatico: si riscrive con i dati corretti
        fin["titolo"] = ""
    d.update({k: fin[k] for k in _CAMPI_DOC if k in fin})
    d["titolo"] = d["titolo"] or ca_titolo_auto(d) or (d.get("file") or {}).get("nome", "Documento")
    conf = d.setdefault("conferma", {})
    conf.update({"stato": "confermato", "da": utente, "il": ora, "modificati": _ca_modificati(campi_prop, d, set(finale))})
    conf["correzioni"] = int(conf.get("correzioni", 0) or 0) + 1
    return d


def ca_elimina_documento(c, did):
    d = next((x for x in c.get("documenti", []) if x.get("id") == did), None)
    if d is None:
        return None
    c["documenti"] = [x for x in c["documenti"] if x.get("id") != did]
    for m in c.get("manutenzioni", []):
        if m.get("documento_id") == did:
            m["documento_id"] = ""
    return (d.get("file") or {}).get("id")


def ca_aggiungi_manutenzione(c, valori):
    campi = ("bene_id", "data", "tipo", "descrizione", "ditta", "costo", "prossima", "documento_id", "note", "intervento")
    m = _ca_pulisci(valori, campi)
    m["id"] = uuid.uuid4().hex[:10]
    c.setdefault("manutenzioni", []).append(m)
    return m


def _data(v):
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None


def ca_stato_garanzia(bene, oggi_):
    """('nessuna' | 'ok' | 'presto' entro 60 giorni | 'scaduta', giorni)."""
    d = _data(bene.get("garanzia_fino"))
    if not d:
        return "nessuna", None
    g = (d - oggi_).days
    return ("scaduta" if g < 0 else "presto" if g <= 60 else "ok"), g


def ca_scadenze(c, oggi_, giorni=60):
    """Garanzie e manutenzioni in arrivo o scadute: {'garanzie': [(bene, giorni)], 'manutenzioni': [(bene_nome, voce, giorni)]}."""
    nomi = {b["id"]: b.get("nome", "") for b in c.get("beni", [])}
    garanzie, manut = [], []
    for b in c.get("beni", []):
        stato, g = ca_stato_garanzia(b, oggi_)
        if stato == "presto":
            garanzie.append((b.get("nome", ""), g))
    ultime = {}
    for m in sorted(c.get("manutenzioni", []), key=lambda x: x.get("data") or ""):
        ultime[(m.get("intervento") or "", m.get("bene_id"), m.get("tipo")) if m.get("intervento") else (m.get("bene_id"), m.get("tipo"))] = m
    for m in ultime.values():
        d = _data(m.get("prossima"))
        if d and (d - oggi_).days <= giorni and (m.get("bene_id") in nomi or not m.get("bene_id")):
            manut.append((nomi.get(m.get("bene_id")) or "Casa", m.get("intervento") or m.get("descrizione") or m.get("tipo") or "Manutenzione", (d - oggi_).days))
    docs = c.get("documenti", [])
    bollette, bollette_x = [], []                                                    # bollette da pagare tra 10 giorni o già scadute (fino a un anno fa) senza ricevuta
    for d in docs:
        sp = ca_stato_pagamento(d, docs, oggi_)
        g = None
        if sp and sp[0] == "da_pagare" and sp[1] is not None and sp[1] <= 10:
            g = sp[1]
        elif sp and sp[0] == "scaduta" and sp[1] <= 365:
            g = -sp[1]
        if g is not None:
            bollette.append((f"{_ca_argomento_di(d)} · {_ca_ente_di(d)}", g, d.get("importo")))
            bollette_x.append({"nome": f"{_ca_argomento_di(d)} · {_ca_ente_di(d)}", "g": g, "importo": d.get("importo"), "id": d.get("id"), "casa_id": d.get("casa_id") or ""})
    return {"garanzie": sorted(garanzie, key=lambda x: x[1]), "manutenzioni": sorted(manut, key=lambda x: x[2]), "bollette": sorted(bollette, key=lambda x: x[1]),
            "bollette_x": sorted(bollette_x, key=lambda x: x["g"])}


# ---------------------------------------------------------------------------------------------------------------------
# Salvataggio e lettura (sul file personale, chiave «casa»)
# ---------------------------------------------------------------------------------------------------------------------
def _ca_dati():
    try:
        d = carica_dati(crea_archivio(), st.session_state["percorso"])
    except Exception:
        return ca_vuoto()
    c = dict(d.get("casa") or {})
    for k in ("beni", "documenti", "manutenzioni"):
        c.setdefault(k, [])
    ca_importi_sani(c["documenti"])                                       # carica_dati dà una copia: qui si sistema solo quello che si vede
    return c


_CA_LISTE_CASA = ("beni", "documenti", "manutenzioni", "contatti_casa", "amministratori", "spese_amm", "contatti_extra", "interventi_prof", "raccolta", "raccolta_ecc", "ingombranti", "ingombranti_pdf", "visure")   # le ultime nove: scheda «🏢 Amministrazione» (casa_amministrazione.py)


def _ca_salva(fn, messaggio):
    sel = st.session_state.get("ca_casa_sel") or ""

    def _m(d):
        c = d.setdefault("casa", {})
        for k in ("beni", "documenti", "manutenzioni"):
            c.setdefault(k, [])
        prima = {k: {id(x) for x in c.get(k, [])} for k in _CA_LISTE_CASA}
        fn(c)
        ca_importi_sani(c.get("documenti"))
        if sel:                                                                  # con una seconda casa scelta, le voci nuove stanno in quella casa
            lavoro = globals().get("_CA_TIPI_LAVORO", ())
            for k in _CA_LISTE_CASA:
                for x in c.get(k, []):
                    if isinstance(x, dict) and id(x) not in prima[k] and not x.get("casa_id") and not (k == "documenti" and x.get("tipo") in lavoro):
                        x["casa_id"] = sel
    salva(_m, messaggio)


def ca_case(c):
    """[{id, nome, indirizzo}]: la casa principale (id vuoto) e le altre."""
    return [{"id": "", "nome": "Casa principale", "indirizzo": ""}] + [x for x in (c.get("case") or []) if isinstance(x, dict) and x.get("id")]


def ca_vista_casa(c, sel):
    """I dati di UNA casa (la scelta): gli elenchi senza le voci delle altre case. I documenti del lavoro non si toccano."""
    sel = sel or ""
    lavoro = globals().get("_CA_TIPI_LAVORO", ())
    v = dict(c)
    for k in _CA_LISTE_CASA:
        v[k] = [x for x in c.get(k, []) if not isinstance(x, dict) or (k == "documenti" and x.get("tipo") in lavoro) or (x.get("casa_id") or "") == sel]
    try:
        st.session_state["_ca_spese_vista"] = v.get("spese_amm") or []
        st.session_state["_ca_casa_vista"] = sel                 # le schede dei documenti mostrano lo stato delle rate collegate
    except Exception:
        pass
    return v


def _ca_dialogo_togli_casa(cid, nome):
    def _finestra():
        st.warning(f"Togliere la casa **{html.escape(nome)}**? Quello che hai registrato per lei (beni, documenti, interventi, riferimenti) **non si cancella**: passa alla casa principale.")
        s1, s2 = st.columns(2, gap="small")
        if s1.button("🗑️ Sì, toglila", key=f"ca_casa_si_{cid}", type="primary", width="stretch"):
            def _fn(cc):
                cc["case"] = [x for x in cc.get("case", []) if x.get("id") != cid]
                for k in _CA_LISTE_CASA:
                    for x in cc.get(k, []):
                        if isinstance(x, dict) and x.get("casa_id") == cid:
                            x["casa_id"] = ""
            _ca_salva(_fn, "Casa: casa tolta")
            st.session_state["ca_casa_sel"] = ""
            st.rerun()
        if s2.button("No, tienila", key=f"ca_casa_no_{cid}", width="stretch"):
            st.rerun()
    st.dialog("🗑️ Elimina la casa")(_finestra)()


def ca_selettore_casa(c):
    """Le pillole «Casa principale · Seconda casa…» e l'aggiunta di un'altra casa. Ritorna l'id della casa scelta ('' = principale)."""
    import uuid
    case = ca_case(c)
    sel = st.session_state.get("ca_casa_sel") or ""
    if sel not in [x["id"] for x in case]:
        sel = ""
    if len(case) > 1:
        etichette = [f"🏡 {x['nome']}" for x in case]
        corrente = etichette[[x["id"] for x in case].index(sel)]
        if hasattr(st, "pills"):
            scelta = st.pills("Quale casa", etichette, default=corrente, key="ca_casa_pillole", label_visibility="collapsed")
        else:
            scelta = st.radio("Quale casa", etichette, index=etichette.index(corrente), horizontal=True, key="ca_casa_pillole", label_visibility="collapsed")
        if scelta and scelta in etichette:
            sel = case[etichette.index(scelta)]["id"]
    st.session_state["ca_casa_sel"] = sel
    with st.expander("➕ Aggiungi un'altra casa (seconda casa, casa dei genitori…)"):
        st.caption("Per seguire **più case**: ognuna ha i suoi beni, documenti, bollette, manutenzioni e riferimenti. In alto scegli quale guardare; gli **avvisi di scadenza** valgono per tutte.")
        with st.form("ca_casa_nuova", border=False, clear_on_submit=True):
            nome = st.text_input("Nome della casa", placeholder="es. Casa al mare, Casa della nonna")
            ind = st.text_input("Indirizzo (facoltativo)")
            ok = st.form_submit_button("💾 Aggiungi la casa", type="primary", width="stretch")
        if ok:
            if not nome.strip():
                st.error("Scrivi un nome per la casa.")
            else:
                nv = {"id": uuid.uuid4().hex[:8], "nome": nome.strip(), "indirizzo": ind.strip()}
                _ca_salva(lambda cc, nv=nv: cc.__setitem__("case", list(cc.get("case", [])) + [nv]), "Casa: nuova casa")
                st.session_state["ca_casa_sel"] = nv["id"]
                st.session_state.pop("ca_casa_pillole", None)
                st.session_state["messaggio"] = f"✅ Aggiunta «{nv['nome']}». Ora stai guardando quella casa."
                st.rerun()
        for x in case[1:]:
            r1, r2 = st.columns([3, 1], gap="small")
            r1.markdown(f"🏡 **{html.escape(x['nome'])}**" + (f" · {html.escape(x['indirizzo'])}" if x.get("indirizzo") else ""))
            if r2.button("🗑️", key=f"ca_casa_t_{x['id']}", width="stretch"):
                _ca_dialogo_togli_casa(x["id"], x["nome"])
    return sel


def _ca_scrivi_file(nid, nome, mime, dati):
    """Il file ORIGINALE, identico byte per byte, nello stesso archivio dei documenti di Salute."""
    corpo = {"nome": nome, "mime": mime, "b64": base64.b64encode(dati).decode()}
    salva_file(_fa_percorso_doc(nid), lambda d, c=corpo: d.update(c), "Casa: documento archiviato")


def _ca_leggi_file(rif):
    """[(nome, mime, byte)] del documento originale."""
    return _fa_inv_allegati([rif]) if "_fa_inv_allegati" in globals() else []


def _ca_ora():
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------------------------------------------------------------
# Schermate
# ---------------------------------------------------------------------------------------------------------------------
_CA_AFF = {"alta": "🟢", "media": "🟡", "bassa": "🟠"}
# Avvisi al neon colorati per PERSONA: la casa principale (Leonardo) blu elettrico, la seconda persona fucsia, poi verde e arancio.
# U = scaduto/oggi (pulsa veloce, 🔴) · P = in scadenza (pulsa piano, 🟠).
_CA_NEON_COLORI = (("B", "#1e90ff", "#8fd0ff", "0,10,40"), ("F", "#ff1fd2", "#ff9bef", "40,0,34"), ("V", "#39ff14", "#b6ff9e", "6,32,0"), ("O", "#ff8c00", "#ffc680", "40,20,0"))


def _ca_neon_css():
    out = []
    for k, col, chiaro, bg in _CA_NEON_COLORI:
        out.append(f'[class*="st-key-neon{k}U_"] button,[class*="st-key-neon{k}P_"] button{{border:2px solid {col}!important;color:#fff!important;background:rgba({bg},.92)!important;'
                   f'font-weight:800!important;text-shadow:0 0 6px {chiaro},0 0 12px {col};box-shadow:0 0 5px {col},0 0 14px {col},inset 0 0 6px {col};'
                   f'border-radius:16px!important;white-space:normal!important;text-align:left}}')
        out.append(f'@keyframes neon{k}{{0%,100%{{box-shadow:0 0 4px {col},0 0 10px {col},inset 0 0 4px {col}}}50%{{box-shadow:0 0 12px {col},0 0 30px {col},0 0 52px {col},inset 0 0 12px {col}}}}}')
        out.append(f'@media (prefers-reduced-motion:no-preference){{[class*="st-key-neon{k}U_"] button{{animation:neon{k} 1.2s ease-in-out infinite}}'
                   f'[class*="st-key-neon{k}P_"] button{{animation:neon{k} 2.2s ease-in-out infinite}}}}')
    out.append('.st-key-ca_neon_box{gap:.45rem!important}.ca-neon-chi{font-weight:800;font-size:.9rem;margin:4px 2px -2px}')
    return "\n".join(out)


_CA_NEON_CSS = _ca_neon_css()


_CA_CSS = """<style>
.ca-hero{background:linear-gradient(135deg,#7a5c00 0%,#d4a017 45%,#4aa3df 100%);color:#fff;padding:18px 22px;border-radius:24px;margin:6px 0 12px;
box-shadow:0 10px 30px rgba(0,0,0,.15);display:flex;align-items:center;gap:16px}
.ca-hero img{height:132px;width:auto;max-width:40%;object-fit:contain;flex:0 0 auto;filter:drop-shadow(0 0 7px rgba(255,255,255,.55)) drop-shadow(0 4px 6px rgba(0,0,0,.4))}
.ca-hero h1{margin:0;font-size:1.7rem;line-height:1.15;color:#fff;padding:0}.ca-hero p{margin:2px 0 0;font-size:.95rem;opacity:.95}
.ca-card{background:#ffffffcc;border:1px solid #e3d9b8;border-radius:18px;padding:12px 14px;margin:6px 0}
.ca-card b{font-size:1.02rem}.ca-chip{display:inline-block;border-radius:999px;padding:2px 10px;font-size:.78rem;font-weight:700;margin:2px 4px 2px 0}
.ca-evid{background:#fff8d6;border:1px solid #f1d36b;border-left:5px solid #f0b400;border-radius:12px;padding:7px 10px;margin:8px 0 2px;font-size:.92rem;color:#3e2e00;line-height:1.35}
.ca-evid div{margin:2px 0}
[class*="st-key-neon_"] button{border:2px solid #ff3d6e!important;color:#fff!important;background:rgba(40,0,14,.92)!important;font-weight:800!important;
text-shadow:0 0 6px #ff7aa0,0 0 12px #ff3d6e;box-shadow:0 0 5px #ff3d6e,0 0 14px #ff3d6e,inset 0 0 6px #ff3d6e;border-radius:16px!important;white-space:normal!important;text-align:left}
[class*="st-key-neonA_"] button{border-color:#ffb300!important;background:rgba(40,24,0,.92)!important;text-shadow:0 0 6px #ffd54f,0 0 12px #ffb300;box-shadow:0 0 5px #ffb300,0 0 14px #ffb300,inset 0 0 6px #ffb300}
@media (prefers-reduced-motion:no-preference){[class*="st-key-neon_"] button{animation:neonRosso 1.5s ease-in-out infinite}[class*="st-key-neonA_"] button{animation:neonAmbra 1.7s ease-in-out infinite}}
@keyframes neonRosso{0%,100%{box-shadow:0 0 4px #ff3d6e,0 0 10px #ff3d6e,inset 0 0 4px #ff3d6e}50%{box-shadow:0 0 12px #ff3d6e,0 0 30px #ff3d6e,0 0 52px #ff1f5a,inset 0 0 12px #ff3d6e}}
"""+_CA_NEON_CSS+"""
@keyframes neonAmbra{0%,100%{box-shadow:0 0 4px #ffb300,0 0 10px #ffb300,inset 0 0 4px #ffb300}50%{box-shadow:0 0 12px #ffb300,0 0 30px #ffb300,0 0 50px #ff9800,inset 0 0 12px #ffb300}}.ca-ok{background:#e8f5e9;color:#1b5e20}.ca-stato{display:block;margin:-2px 0 8px;padding:7px 12px;border-radius:12px;font-weight:900;font-size:1.02rem;letter-spacing:.3px;color:#fff;line-height:1.3}
.ca-stato-sub{display:block;font-weight:600;font-size:.82rem;letter-spacing:0;opacity:.95}
.ca-stato-pagata{background:linear-gradient(90deg,#1b7f3b,#2e9d52);box-shadow:0 0 8px rgba(46,157,82,.55)}
.ca-stato-da_pagare{background:linear-gradient(90deg,#d35400,#f39c12);box-shadow:0 0 8px rgba(243,156,18,.6)}
.ca-stato-scaduta{background:linear-gradient(90deg,#b71c1c,#e53935);box-shadow:0 0 10px rgba(229,57,53,.7)}.ca-presto{background:#fff3e0;color:#bf360c}.ca-scaduta{background:#eceff1;color:#263238}.ca-neutro{background:#e3f2fd;color:#0d47a1}
</style>"""


_CA_RE_EVID = re.compile(r"(€\s?\d|\d\s?€|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b|\bentro\b|\bscadenz|\brat[ae]\b|\bore\s\d)", re.I)


def ca_evidenze(d, spese=None, oggi_=None):
    """Le righe da mettere in evidenza sulla scheda di un documento, senza aprirlo: importi, date, rate collegate (stato).
    1) d["evidenze"] (scritte quando il documento è stato archiviato); 2) altrimenti le frasi delle note con importi o date;
    3) le spese con rate in Amministrazione collegate a questo documento (prossima rata da pagare o «tutte pagate"); 4) le ricevute di un pagamento."""
    out = [str(x) for x in (d.get("evidenze") or []) if str(x).strip()]
    if not out and d.get("note"):
        pezzi = [p.strip(" ;") for p in re.split(r"\n|(?<=[.;])\s+(?=[A-ZÀ-Ü0-9])", str(d["note"])) if p.strip()]
        for p in pezzi:
            if p.lower().startswith(("email completa", "allegato «")) or not _CA_RE_EVID.search(p):
                continue
            out.append(("📌 " + p) if len(p) <= 170 else ("📌 " + p[:167].rsplit(" ", 1)[0] + "…"))
            if len(out) >= 3:
                break
    oggi_ = oggi_ or date.today()
    for sp in spese or []:
        if not isinstance(sp, dict):
            continue
        rif_pag = any(d.get("id") in (p.get("ricevute") or []) or p.get("ricevuta_id") == d.get("id") for r in sp.get("rate") or [] for p in r.get("pagamenti") or [])
        if d.get("id") not in (sp.get("allegati") or []) and not rif_pag:
            continue
        rate = sorted(sp.get("rate") or [], key=lambda r: r.get("scadenza") or "")
        resto = lambda r: round(float(r.get("importo") or 0) - sum(float(p.get("importo") or 0) for p in r.get("pagamenti") or []), 2)
        aperte = [r for r in rate if resto(r) > 0.004]
        nome = str(sp.get("descrizione") or "Spesa")
        if rif_pag:
            out.append(f"🧾 Ricevuta di un pagamento di «{nome}»")
        elif not aperte:
            out.append(f"✅ «{nome}»: tutte le {len(rate)} rate risultano pagate")
        else:
            r = aperte[0]
            try:
                g = (date.fromisoformat(r["scadenza"]) - oggi_).days
            except Exception:
                g = None
            quando = "" if g is None else (f" ⚠️ scaduta da {-g} giorni" if g < 0 else " · oggi" if g == 0 else f" · tra {g} giorni")
            out.append(f"🏢 «{nome}»: prossima rata <b>{_ca_data_it(r.get('scadenza'))}</b> € <b>{ca_importo_fmt(resto(r))}</b>{quando}"
                       + (f" · da pagare in tutto € {ca_importo_fmt(round(sum(resto(x) for x in aperte), 2))} ({len(aperte)} rate)" if len(aperte) > 1 else ""))
    return out


def _ca_evidenze_html(d):
    try:
        righe = ca_evidenze(d, st.session_state.get("_ca_spese_vista"), oggi() if "oggi" in globals() else None)
    except Exception:
        righe = []
    if not righe:
        return ""
    sicuro = lambda t: _html_ca.escape(t).replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
    return "<div class='ca-evid'>" + "".join(f"<div>{sicuro(t)}</div>" for t in righe[:5]) + "</div>"


def ca_nuove_ricevute(files, titolo, importo="", data_doc="", ente="", argomento="", extra=None):
    """Salva nell'archivio una o più ricevute di pagamento (foto o PDF) e restituisce le schede-documento da aggiungere alla Casa.
    Ogni file resta originale (le foto molto grandi vengono solo rimpicciolite); i dati della ricevuta arrivano da chi la allega."""
    nuove = []
    for i, up in enumerate(files or [], 1):
        try:
            meta, dati = _fa_prepara_file(up)
        except Exception as e:
            raise ValueError(str(e))
        nid = uuid.uuid4().hex[:12]
        _ca_scrivi_file(nid, meta["nome"], meta["mime"], dati)
        x = {"tipo": "Ricevuta di pagamento", "titolo": titolo + (f" ({i})" if len(files) > 1 else ""), "argomento": argomento or "", "ente": ente or "",
             "importo": str(importo or ""), "data_doc": data_doc or "", "lingua": "it", "note": "", "id": uuid.uuid4().hex[:10], "creato_il": _ca_ora(),
             "file": {"id": nid, "nome": meta["nome"], "mime": meta["mime"], "sha256": hashlib.sha256(dati).hexdigest(), "dimensione": len(dati), "originale": True},
             "conferma": {"stato": "confermato", "da": (st.session_state.get("sess") or {}).get("nome", ""), "il": _ca_ora(), "modificati": [], "correzioni": 0}}
        x.update(extra or {})
        nuove.append(x)
    return nuove


def _ca_dlg_ricevute_bolletta(d):
    """Una o più ricevute (foto o PDF) per una bolletta/fattura, caricate qui senza andare nella scheda Documenti: la bolletta risulta pagata."""
    def _finestra():
        k = f"ca_rb_{d['id']}"
        st.markdown(f"**{_ca_testo(d.get('titolo'))}**", unsafe_allow_html=True)
        files = st.file_uploader("📎 Ricevute di pagamento (foto o PDF, anche più di una)", type=["pdf", "jpg", "jpeg", "png", "webp"], accept_multiple_files=True, key=k + "_f")
        c1, c2 = st.columns(2)
        dt = c1.date_input("Pagata il", value=oggi() if "oggi" in globals() else date.today(), format="DD/MM/YYYY", key=k + "_d")
        imp = c2.text_input("Importo pagato (€)", value=ca_importo_fmt(d.get("importo")) if d.get("importo") else "", key=k + "_i")
        s1, s2 = st.columns(2, gap="small")
        if s1.button("💾 Salva le ricevute", key=k + "_ok", type="primary", width="stretch", disabled=not files):
            try:
                nuove = ca_nuove_ricevute(files, "Ricevuta · " + str(d.get("titolo") or "bolletta")[:80], (imp or "").replace(".", "").replace(",", "."), dt.isoformat(),
                                          d.get("ente"), d.get("argomento"), {"collegato_a": d["id"], "casa_id": d.get("casa_id") or ""})
            except ValueError as e:
                st.error(str(e))
                return

            def _fn(cc, did=d["id"]):
                cc.setdefault("documenti", []).extend(nuove)
                x = next((y for y in cc.get("documenti", []) if y.get("id") == did), None)
                if x is not None and not x.get("pagata_il"):
                    x["pagata_il"] = dt.isoformat()
            _ca_salva(_fn, "Casa: ricevute di pagamento")
            st.session_state["messaggio"] = f"🧾 {len(nuove)} ricevut{'a salvata' if len(nuove) == 1 else 'e salvate'}: la bolletta risulta pagata."
            st.rerun()
        if s2.button("Annulla", key=k + "_no", width="stretch"):
            st.rerun()
    st.dialog("🧾 Aggiungi le ricevute")(_finestra)()


def ca_vai_a(casa_id=None, tab=None, amm_vista=None, spese=None, doc=None):
    """Porta alla «cartella» giusta di Casa: la casa (e la persona) giusta, la scheda, la schermata di Amministrazione, la spesa o il documento aperti."""
    ss = st.session_state
    if casa_id is not None:
        try:
            c = _ca_dati()
            casa = next((x for x in (c.get("case") or []) if isinstance(x, dict) and x.get("id") == casa_id), None)
            profili = cpf_profili() if "cpf_profili" in globals() else []
            pids, nomi_p = [p for p, _n in profili], dict(profili)
            if pids:
                pers = cpf_di_chi(casa, pids) if casa else pids[0]
                ss["ca_pers_sel"] = pers
                if len(pids) > 1:
                    ss["ca_pers_pillole"] = f"👤 {nomi_p[pers]}"                     # le pillole «di chi è la casa» si mettono sulla persona giusta (anche nel telefono)
                case_p = cpf_case_persona(c, pers, pids)
                if len(case_p) > 1:
                    nome_c = next((x["nome"] for x in case_p if x["id"] == (casa_id or "")), None)
                    if nome_c:
                        ss[f"ca_casa_pillole_{pers}"] = f"🏡 {nome_c}"
        except Exception:
            pass
        ss["ca_casa_sel"] = casa_id or ""
    if tab:
        ss["_vai_tab"] = tab
    if amm_vista:
        ss["amm_vista"] = amm_vista
    ss.pop("_amm_scroll_fatto", None)
    ss.pop("ca_doc_tenere", None)
    if spese:
        ss["amm_apri"] = [x for x in spese if x]
        ss["amm_filtro"], ss["amm_cerca"] = "Tutte", ""
    if doc:
        ss["ca_doc_apri"] = doc
        ss["ca_farg"], ss["ca_fbene"], ss["ca_cerca"] = "", "", ""
        ss.pop("ca_fanno", None)
    st.rerun()


def ca_avviso_neon(testo, chiave, urgente=True, colore=None):
    """Un avviso che PULSA di luce al neon ed è un pulsante: ritorna True se è stato toccato.
    colore = lettera della persona (ca_neon_colore): B blu elettrico (casa principale), F fucsia (seconda persona)…; senza colore: rosso/ambra."""
    if colore:
        return st.button(("🔴 " if urgente else "🟠 ") + testo, key=f"neon{colore}{'U' if urgente else 'P'}_" + chiave, width="stretch")
    return st.button(testo, key=("neon_" if urgente else "neonA_") + chiave, width="stretch")


def ca_neon_chi(c, casa_id):
    """(lettera colore, colore, etichetta «👤 Persona · casa») per gli avvisi di quella casa: ogni persona ha il suo colore neon."""
    casa_id = casa_id or ""
    case = ca_case(c)
    casa = next((x for x in case if (x.get("id") or "") == casa_id), case[0])
    profili = []
    if "cpf_profili" in globals():
        try:
            profili = list(cpf_profili())
        except Exception:
            profili = []
    pids = [p for p, _n in profili]
    pid = (pids[0] if pids else "") if not casa_id else (casa.get("profilo") or "")
    if pid and pid in pids:
        i = pids.index(pid)
    else:
        i = next((k for k, x in enumerate(case) if (x.get("id") or "") == casa_id), 0)
    k, col, _ch, _bg = _CA_NEON_COLORI[0 if i == 0 else 1 + (i - 1) % (len(_CA_NEON_COLORI) - 1)]
    nome_p = dict(profili).get(pid, "") if pid else ""
    dove = casa.get("indirizzo") or casa.get("nome") or ""
    return k, col, " · ".join(x for x in (("👤 " + nome_p) if nome_p else "", dove) if x) or "🏡 Casa principale"


def ca_neon_colore(c, casa_id):
    return ca_neon_chi(c, casa_id)[0]


def _ca_scroll_a(sel):
    """Porta la pagina sull'elemento indicato (dopo un tocco su un avviso)."""
    if "_inietta" in globals():
        try:
            _inietta("(function(){var n=0;function v(){var e=window.document.querySelector(" + json.dumps(sel) + ");if(e){e.scrollIntoView({block:'center'});return}if(++n<20)window.setTimeout(v,200)}v()})();")
        except Exception:
            pass


def _ca_chip(testo, classe="ca-neutro"):
    return f"<span class='ca-chip {classe}'>{testo}</span>"


def _ca_testo(v):
    import html as _h
    return _h.escape(str(v or ""))


def _ca_data_it(iso):
    d = _data(iso)
    return d.strftime("%d/%m/%Y") if d else ""


def _ca_form_bene(chiave, b=None):
    """Il modulo di un bene (nuovo o da modificare). Ritorna (inviato, valori)."""
    b = b or {}
    with st.form(chiave, border=False):
        nome = st.text_input("Nome del bene *", value=b.get("nome", ""), placeholder="es. Caldaia del bagno, Lavatrice, TV del soggiorno")
        cats = list(CA_CATEGORIE)
        c1, c2 = st.columns(2)
        cat = c1.selectbox("Categoria", cats, index=cats.index(b["categoria"]) if b.get("categoria") in cats else 0)
        sotto_opz = CA_CATEGORIE[cat]
        sotto = c2.text_input("Che apparecchio è", value=b.get("sottocategoria", ""), placeholder="es. " + sotto_opz[0], help="Per esempio: " + ", ".join(sotto_opz[:4]))
        c3, c4 = st.columns(2)
        marca = c3.text_input("Marca", value=b.get("marca", ""))
        modello = c4.text_input("Modello", value=b.get("modello", ""))
        seriale = st.text_input("Numero di serie (se c'è)", value=b.get("seriale", ""))
        stanza = st.selectbox("Dove si trova", [""] + CA_STANZE, index=(CA_STANZE.index(b["stanza"]) + 1) if b.get("stanza") in CA_STANZE else 0, format_func=lambda x: x or "—")
        c5, c6 = st.columns(2)
        acq = c5.date_input("Data di acquisto", value=_data(b.get("acquisto")), format="DD/MM/YYYY")
        gar = c6.date_input("Garanzia fino al", value=_data(b.get("garanzia_fino")), format="DD/MM/YYYY")
        note = st.text_input("Note (facoltative)", value=b.get("note", ""))
        ok = st.form_submit_button("💾 Salva", type="primary", width="stretch")
    return ok, {"nome": nome, "categoria": cat, "sottocategoria": sotto, "marca": marca, "modello": modello, "seriale": seriale, "stanza": stanza,
                "acquisto": acq, "garanzia_fino": gar, "note": note}


def _ca_voci_da_testo(txt):
    """«Premio produzione = 150,00» (una per riga) → [{'descrizione', 'importo'}]. Le righe senza importo si ignorano."""
    voci = []
    for riga in str(txt or "").splitlines():
        m = re.match(r"\s*(.+?)\s*[=:;]\s*([-+]?\s*[\d.]*\d(?:,\d{1,2})?)\s*(?:€|eur)?\s*$", riga, re.I)
        if m:
            imp = _ca_importo_da_testo(m.group(2).replace(" ", ""))
            try:
                voci.append({"descrizione": m.group(1).strip()[:60], "importo": f"{float(imp):.2f}"})
            except ValueError:
                pass
    return voci


def _ca_voci_a_testo(voci):
    return "\n".join(f"{v.get('descrizione', '')} = {ca_importo_fmt(v.get('importo', ''))}" for v in (voci or []) if isinstance(v, dict))


def _ca_importo_da_testo(x):
    """«€ 1.234,56» o «87.35» → «1234.56» (se non è un numero, si tiene com'è scritto)."""
    x = str(x or "").replace("€", "").replace("EUR", "").replace("eur", "").strip().replace(" ", "")
    if not x:
        return ""
    if "," in x:
        x = x.replace(".", "").replace(",", ".")
    try:
        return f"{float(x):.2f}"
    except ValueError:
        return x


def _ca_anteprima(nome, mime, dati):
    """Fa vedere il documento nella pagina: la foto intera, oppure le prime pagine del PDF."""
    if (mime or "").startswith("image/"):
        st.image(dati, width="stretch")
        return
    if mime == "text/plain":
        st.text((dati or b"").decode("utf-8", "replace")[:5000])
        return
    try:
        try:
            import pymupdf as _mu
        except Exception:
            import fitz as _mu
        doc = _mu.open(stream=dati, filetype="pdf")
        n = doc.page_count
        _imp = hashlib.md5(dati).hexdigest()[:16] if "le_pulsante" in globals() else ""
        for i in range(min(3, n)):
            st.image(doc[i].get_pixmap(dpi=100, alpha=False).tobytes("png"), caption=f"Pagina {i + 1} di {n}", width="stretch", _lettore=False)
            if _imp:                                               # il lettore dello scritto lavora sulla pagina NITIDA (non su questa anteprima leggera)
                le_pulsante(f"{_imp}p{i + 1}", (lambda i=i: le_pagina_pdf(dati, i)), etichetta="🔍 Leggi lo scritto" + (f" di pagina {i + 1}" if n > 1 else ""))
        if n > 3:
            st.caption(f"Ti mostro le prime 3 pagine su {n}: per il resto usa «Apri / scarica».")
        doc.close()
        if n > 3 and "le_pulsanti_pdf" in globals():
            le_pulsanti_pdf(dati, 3)
    except Exception:
        st.info("Qui l'anteprima non è disponibile: usa «⬇ Apri / scarica» per vedere il documento.")


def _ca_finestra_elimina_doc(d):
    """Conferma in una finestra sopra la pagina (non in mezzo all'elenco, dove bisognerebbe cercarla scorrendo)."""
    def _finestra():
        st.warning(f"Eliminare questo documento?\n\n**{_ca_testo(d.get('titolo'))}**")
        st.caption("Il file originale verrà cancellato." + (" Anche le ricevute collegate restano nell'archivio come documenti a sé." if d.get("tipo") in _CA_TIPI_PAGABILI else ""))
        e1, e2 = st.columns(2, gap="small")
        if e1.button("🗑️ Sì, elimina", key=f"ca_dlg_si_{d['id']}", type="primary", width="stretch"):
            try:
                ids = []
                _ca_salva(lambda cc: ids.append(ca_elimina_documento(cc, d["id"])), "Casa: documento eliminato")
                if "_fa_cancella_files" in globals():
                    _fa_cancella_files([i for i in ids if i])
                st.session_state["messaggio"] = "🗑️ Documento eliminato."
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito: {e}")
        if e2.button("No, tienilo", key=f"ca_dlg_no_{d['id']}", width="stretch"):
            st.rerun()
    st.dialog("🗑️ Elimina il documento")(_finestra)()


def _ca_finestra_elimina_bene(b, n_docs):
    def _finestra():
        st.warning(f"Eliminare il bene «{_ca_testo(b.get('nome'))}»?")
        con = st.radio(f"Cosa faccio dei suoi {n_docs} documenti?", ["Tienili (restano senza bene)", "Eliminali insieme al bene"], key=f"ca_dlg_rad_{b['id']}") if n_docs else "Tienili (restano senza bene)"
        s1, s2 = st.columns(2, gap="small")
        if s1.button("🗑️ Sì, elimina", key=f"ca_dlg_bsi_{b['id']}", type="primary", width="stretch"):
            try:
                ids = []
                _ca_salva(lambda cc: ids.extend(ca_elimina_bene(cc, b["id"], con.startswith("Eliminali"))), "Casa: bene eliminato")
                if ids and "_fa_cancella_files" in globals():
                    _fa_cancella_files(ids)
                st.session_state.pop("ca_bene_aperto", None)
                st.session_state["messaggio"] = "🗑️ Bene eliminato."
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito: {e}")
        if s2.button("No, tienilo", key=f"ca_dlg_bno_{b['id']}", width="stretch"):
            st.rerun()
    st.dialog("🗑️ Elimina il bene")(_finestra)()


def _ca_finestra_elimina_manutenzione(m, nome_bene):
    def _finestra():
        st.warning(f"Eliminare questa manutenzione?\n\n**{_ca_data_it(m.get('data'))} · {_ca_testo(nome_bene)} · {_ca_testo(m.get('tipo'))}: {_ca_testo(m.get('descrizione'))}**")
        s1, s2 = st.columns(2, gap="small")
        if s1.button("🗑️ Sì, elimina", key=f"ca_dlg_msi_{m['id']}", type="primary", width="stretch"):
            _ca_salva(lambda cc: cc.__setitem__("manutenzioni", [x for x in cc.get("manutenzioni", []) if x.get("id") != m["id"]]), "Casa: manutenzione eliminata")
            st.session_state["messaggio"] = "🗑️ Manutenzione eliminata."
            st.rerun()
        if s2.button("No, tienila", key=f"ca_dlg_mno_{m['id']}", width="stretch"):
            st.rerun()
    st.dialog("🗑️ Elimina la manutenzione")(_finestra)()


def _ca_finestra_scarta_posta(it):
    def _finestra():
        st.warning(f"Scartare questo file della posta in arrivo?\n\n**{_ca_testo(it.get('nome'))}**")
        st.caption("Il file verrà cancellato dall'archivio.")
        s1, s2 = st.columns(2, gap="small")
        if s1.button("🗑️ Sì, scarta", key=f"ca_dlg_psi_{it['id']}", type="primary", width="stretch"):
            try:
                _ca_posta_togli(it["id"], cancella_file=True)
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito: {e}")
        if s2.button("No, tienilo", key=f"ca_dlg_pno_{it['id']}", width="stretch"):
            st.rerun()
    st.dialog("🗑️ Scarta il file")(_finestra)()


def _ca_pannello_pagamento(d, docs, k, stato_p):
    """Su ogni bolletta/fattura/polizza: segnare «pagata», come si è pagato, aggiungere la ricevuta. Tutto si può cambiare quando si vuole."""
    pagata = stato_p[0] == "pagata"
    aperto = st.session_state.get("ca_pag_ed") == d["id"]
    r1, r2 = st.columns(2, gap="small")
    if r1.button("✏️ Modifica il pagamento" if pagata else "✅ Segna come pagata", key=f"ca_pgb_{k}", width="stretch"):
        st.session_state["ca_pag_ed"] = None if aperto else d["id"]
        st.rerun()
    if r2.button("📎 Aggiungi ricevute", key=f"ca_pgr_{k}", width="stretch"):
        _ca_dlg_ricevute_bolletta(d)
    if not aperto:
        return
    ricevute = ca_ricevute_di(docs, d["id"])
    with st.form(f"ca_pgf_{k}", border=True):
        st.markdown("**💶 Pagamento**")
        pagata_v = st.checkbox("La bolletta è stata pagata", value=True, help="Togli la spunta per rimetterla «da pagare».")
        c1, c2 = st.columns(2)
        data_p = c1.date_input("Pagata il", value=_data(stato_p[1] if pagata else None) or oggi(), format="DD/MM/YYYY")
        att = d.get("modo_pagamento") or ""
        base = att.split(":")[0].strip()
        modo = c2.selectbox("Come si paga", _CA_MODI_PAGAMENTO, index=_CA_MODI_PAGAMENTO.index(base) if base in _CA_MODI_PAGAMENTO else 0)
        altro = st.text_input("Se «Altro», scrivi come (facoltativo)", value=att.split(":", 1)[1].strip() if att.startswith("Altro:") else "")
        nota = st.text_input("Nota (facoltativa)", value=d.get("nota_pagamento", ""))
        if ricevute:
            st.caption("Questa bolletta ha una ricevuta collegata, quindi risulta pagata: per cambiarla correggi la ricevuta.")
        salva_ = st.form_submit_button("💾 Salva il pagamento", type="primary", width="stretch")
    if salva_:
        mod = (f"Altro: {altro.strip()}" if modo == "Altro" and altro.strip() else modo)

        def _fn(cc, did=d["id"]):
            x = next((y for y in cc.get("documenti", []) if y.get("id") == did), None)
            if x is None:
                return
            if pagata_v:
                x["pagata_il"] = data_p.isoformat()
            else:
                x.pop("pagata_il", None)
            x["modo_pagamento"], x["nota_pagamento"] = mod, nota.strip()
        _ca_salva(_fn, "Casa: pagamento aggiornato")
        st.session_state.pop("ca_pag_ed", None)
        st.session_state["messaggio"] = "✅ Pagamento salvato."
        st.rerun()


def _ca_riga_documento(d, beni_nomi, pre="", docs=None):
    """Un documento in elenco: dati, apri/scarica, anteprima, invia, correggi, elimina. Se è una bolletta, ci sono dentro anche le sue ricevute di pagamento."""
    f = d.get("file") or {}
    k = f"{pre}{d['id']}"
    stato_p = ca_stato_pagamento(d, docs, oggi()) if docs is not None else None
    chip_p = ""
    stato_d = ca_stato_documento(d, docs, st.session_state.get("_ca_spese_vista"), oggi()) if (docs is not None or str(d.get("tipo") or "").startswith("Ricevuta")) else None
    if stato_d:                                                         # fascia grande e colorata: PAGATO (verde) · DA PAGARE (arancio) · SCADUTO (rosso)
        tipo_s, val_s, txt_s = stato_d
        testo_s = {"pagata": lambda v: "✅ PAGATO" + (f" il {_ca_data_it(v)}" if v else ""),
                   "da_pagare": lambda g: "⏳ DA PAGARE" + ("" if g is None else " OGGI" if g == 0 else f" entro {g} giorni"),
                   "scaduta": lambda g: f"⚠️ SCADUTO da {g} giorni · NON PAGATO"}[tipo_s](val_s)
        chip_p = (f"<div class='ca-stato ca-stato-{tipo_s}'>{testo_s}"
                  + (f"<span class='ca-stato-sub'>{_ca_testo(txt_s)}</span>" if txt_s else "") + "</div>")
    righe = []
    if d.get("tipo") == "Busta paga":
        if d.get("netto"):
            righe.append("💶 netto <b>€ " + ca_importo_fmt(d["netto"]) + "</b>")
        if d.get("lordo"):
            righe.append("lordo € " + ca_importo_fmt(d["lordo"]))
        if d.get("trattenute"):
            righe.append("trattenute € " + ca_importo_fmt(d["trattenute"]))
        if d.get("mensilita") and d["mensilita"] != "Mensile":
            righe.append("⭐ " + _ca_testo(d["mensilita"]))
        extra = sum(ca_num(v_.get("importo")) or 0 for v_ in (d.get("voci") or []) if isinstance(v_, dict))
        if d.get("voci"):
            righe.append(f"➕ voci aggiunte: {', '.join(_ca_testo(v_.get('descrizione')) for v_ in d['voci'] if isinstance(v_, dict))} (€ {ca_importo_fmt(round(extra, 2))})")
    if d.get("importo"):
        righe.append("💶 <b>€ " + ca_importo_fmt(d["importo"]) + "</b>")
    if d.get("numero_doc"):
        righe.append("n. " + _ca_testo(d["numero_doc"]))
    if d.get("data_doc") and d.get("tipo") != "Busta paga":
        righe.append("del " + _ca_data_it(d["data_doc"]))
    if d.get("periodo_da") and d.get("periodo_a"):
        righe.append("periodo " + _ca_data_it(d["periodo_da"]) + " → " + _ca_data_it(d["periodo_a"]))
    if d.get("scadenza_doc"):
        righe.append("scadenza " + _ca_data_it(d["scadenza_doc"]))
    app = " · ".join(x for x in (_ca_testo(d.get("marca")), _ca_testo(d.get("modello")), ("S/N " + _ca_testo(d.get("seriale"))) if d.get("seriale") else "") if x)
    cod = " · ".join(x for x in (("cliente " + _ca_testo(d.get("codice_cliente"))) if d.get("codice_cliente") else "", ("fornitura " + _ca_testo(d.get("codice_fornitura"))) if d.get("codice_fornitura") else "") if x)
    st.markdown(f"<div class='ca-card'>{chip_p}<b>📄 {_ca_testo(d.get('titolo'))}</b><br>"
                + _ca_chip(_ca_testo(d.get("tipo") or "Documento")) + (_ca_chip("💳 " + _ca_testo(d["modo_pagamento"])) if d.get("modo_pagamento") and docs is not None else "")
                + (_ca_chip("🏠 " + _ca_testo(beni_nomi.get(d.get("bene_id"), "")), "ca-ok") if beni_nomi.get(d.get("bene_id")) else "")
                + ("<br><span style='font-size:.9rem'>" + " · ".join(righe) + "</span>" if righe else "")
                + _ca_evidenze_html(d)
                + ("<br><span style='font-size:.85rem'>" + app + "</span>" if app else "")
                + ("<br><span style='font-size:.8rem;opacity:.85'>" + cod + "</span>" if cod else "")
                + (("<br><span style='font-size:.8rem;opacity:.85'>" + CA_LINGUE.get(d.get("lingua"), "") + "</span>") if d.get("lingua") and CA_LINGUE.get(d.get("lingua")) else "")
                + "</div>", unsafe_allow_html=True)
    caricato = _ca_leggi_file(f) if f.get("id") else []
    vedi = st.session_state.setdefault("ca_vedi", [])
    aperto = d["id"] in vedi
    b1, b2 = st.columns(2, gap="small")
    if caricato:
        nome, mime, dati = caricato[0]
        b1.download_button("⬇ Apri / scarica", dati, file_name=nome, mime=mime, key=f"ca_dl_{k}", width="stretch")
        if b2.button("🙈 Chiudi l'anteprima" if aperto else "👁️ Vedi qui", key=f"ca_pv_{k}", width="stretch"):
            if aperto:
                vedi.remove(d["id"])
            else:
                vedi.append(d["id"])
            st.rerun()
    elif d.get("link"):
        b1.link_button("🔗 Apri il link", d["link"], width="stretch")
    else:
        b1.caption("⚠️ Il file non è più disponibile.")
    b3, b4 = st.columns(2, gap="small")
    if b3.button("✏️ Modifica", key=f"ca_cor_{k}", width="stretch"):
        st.session_state["ca_correggi"] = d["id"]
        st.rerun()
    if b4.button("🗑️ Elimina", key=f"ca_del_{k}", width="stretch"):
        _ca_finestra_elimina_doc(d)
    if d.get("tipo") not in _CA_TIPI_LAVORO and not (d.get("collegato_a") and docs is None):
        if st.button(f"📂 Sposta in un altro posto (ora: {_CA_ICONE_ARG.get(_ca_argomento_di(d), '')} {_ca_argomento_di(d)})", key=f"ca_sposta_{k}", width="stretch",
                     help="Se è finito nel posto sbagliato: scegli dove va. Puoi spostare insieme tutti i documenti dello stesso ente e far ricordare la scelta per i prossimi."):
            _ca_dlg_sposta(d)
    if caricato and aperto:
        _ca_anteprima(*caricato[0])
    if stato_p and docs is not None:
        _ca_pannello_pagamento(d, docs, k, stato_p)
    if docs is not None:
        for r in ca_ricevute_di(docs, d["id"]):
            with st.container(border=True):
                st.markdown("🧾 **Ricevuta di pagamento**" + (f" · {_ca_data_it(r['data_doc'])}" if r.get("data_doc") else "") + (f" · € {ca_importo_fmt(r['importo'])}" if r.get("importo") else ""))
                _ca_riga_documento(r, beni_nomi, k + "r", None)
    if "_fa_inv_voce" in globals() and caricato:
        _fa_inv_voce(f"casa_{k}", "📤 Invia questo documento (email, WhatsApp…)", f"📄 {d.get('titolo', 'Documento')}",
                     [("Tipo", d.get("tipo")), ("Emesso da", d.get("ente")), ("Importo", ("€ " + ca_importo_fmt(d["importo"])) if d.get("importo") else ""), ("Numero", d.get("numero_doc")),
                      ("Scadenza", _ca_data_it(d.get("scadenza_doc")) if d.get("scadenza_doc") else ""), ("Marca", d.get("marca")), ("Modello", d.get("modello")), ("Numero di serie", d.get("seriale"))], [f])
    conf = d.get("conferma") or {}
    if conf:
        st.caption(f"Confermato da {conf.get('da', '')} il {_ca_data_it(conf.get('il'))}" + (f" · corretti: {', '.join(conf['modificati'])}" if conf.get("modificati") else " · nessuna correzione"))


def ca_sposta_documenti(c, did, argomento, tutti_ente=True, ricorda=True):
    """Sposta un documento (e, se vuoi, tutti quelli dello stesso ente, con le loro ricevute) in «argomento» e ricorda la scelta. Ritorna quanti ne ha spostati."""
    docs = c.get("documenti", [])
    d = next((x for x in docs if x.get("id") == did), None)
    if d is None or argomento not in CA_ARGOMENTI:
        return 0
    k = ca_chiave_ente(_ca_ente_di(d) if (d.get("ente") or d.get("marca")) else "")
    scelti = {d["id"]}
    if tutti_ente and k:
        scelti |= {x["id"] for x in docs if x.get("id") and x.get("tipo") not in _CA_TIPI_LAVORO and ca_chiave_ente(x.get("ente") or x.get("marca")) == k}
    scelti |= {x["id"] for x in docs if x.get("collegato_a") in scelti and x.get("id")}           # le ricevute seguono la loro bolletta
    for x in docs:
        if x.get("id") in scelti:
            x["argomento"] = argomento
            x["posto_scelto"] = "si"
    if ricorda and k:
        c.setdefault("posti_enti", {})[k] = argomento
    return len(scelti)


def _ca_dlg_sposta(d):
    """La finestra «📂 Sposta in…»."""
    def _finestra():
        ente = (d.get("ente") or d.get("marca") or "").strip()
        st.markdown(f"**📄 {_ca_testo(d.get('titolo'))}**")
        ora = _ca_argomento_di(d)
        args = [a for a in CA_ARGOMENTI if a != "Buste paga"]
        nuovo = st.radio("Dove va?", args, index=args.index(ora) if ora in args else len(args) - 1, format_func=lambda a: f"{_CA_ICONE_ARG.get(a, '')} {a}" + ("  ← ora è qui" if a == ora else ""),
                         key=f"ca_sp_arg_{d['id']}")
        k = ca_chiave_ente(ente)
        altri = sum(1 for x in (_ca_dati().get("documenti") or []) if x.get("id") != d.get("id") and x.get("tipo") not in _CA_TIPI_LAVORO and not x.get("collegato_a")
                    and k and ca_chiave_ente(x.get("ente") or x.get("marca")) == k) if k else 0
        tutti = st.checkbox(f"Sposta anche gli altri {altri} documenti di «{ente}»", value=True, key=f"ca_sp_tutti_{d['id']}") if altri else False
        ricorda = st.checkbox(f"📌 Ricorda: i prossimi documenti di «{ente}» mettili sempre lì", value=True, key=f"ca_sp_ric_{d['id']}") if ente else False
        q1, q2 = st.columns(2, gap="small")
        if q1.button("📂 Sposta", key=f"ca_sp_ok_{d['id']}", type="primary", width="stretch"):
            esito = {}
            _ca_salva(lambda cc, did=d["id"], a=nuovo, t=tutti, r=ricorda: esito.__setitem__("n", ca_sposta_documenti(cc, did, a, t, r)), "Casa: documento spostato")
            n_ = esito.get("n", 1)
            st.session_state["messaggio"] = (f"📂 Spostat{'o' if n_ == 1 else 'i'} {n_} document{'o' if n_ == 1 else 'i'} in {_CA_ICONE_ARG.get(nuovo, '')} {nuovo}"
                                             + (f". D'ora in poi i documenti di «{ente}» vanno lì da soli." if ricorda else "."))
            st.session_state["ca_doc_apri"] = d["id"]
            st.rerun()
        if q2.button("Annulla", key=f"ca_sp_no_{d['id']}", width="stretch"):
            st.rerun()
    st.dialog("📂 Sposta il documento")(_finestra)()


def _ca_form_documento(chiave, d, beni, riconosciuto=None, proposta_bene=None, motivi=None, bollette=None, proposta_bolletta=None, motivi_bolletta=None):
    """Il modulo «Controlla e conferma» (anche per correggere). Ritorna (inviato, valori)."""
    campi = (riconosciuto or {}).get("campi") or {}
    val = lambda k: (d or {}).get(k) if d else (campi.get(k) or {}).get("valore", "")
    def aff(k):
        c = campi.get(k) or {}
        return f" {_CA_AFF.get(c.get('affidabilita'), '')}" if c and not d else ""
    arg_v = _ca_argomento_di(d) if d else (val("argomento") if val("argomento") in CA_ARGOMENTI else "Altro")
    e_app = arg_v in _CA_ARG_APPARECCHIO
    with st.form(chiave, border=False):
        argomento = st.selectbox("Argomento: dove lo ritroverai" + aff("argomento"), CA_ARGOMENTI, index=CA_ARGOMENTI.index(arg_v), format_func=lambda a: f"{_CA_ICONE_ARG.get(a, '')} {a}")
        tipo_v = val("tipo") if val("tipo") in CA_TIPI else ("Manuale d'uso" if e_app else "Bolletta o fattura")
        tipo = st.selectbox("Che documento è" + aff("tipo"), CA_TIPI, index=CA_TIPI.index(tipo_v))
        ente = st.text_input("Chi lo ha emesso (azienda, ente, negozio o marca)" + aff("ente"), value=val("ente") or "", help="Con questo nome i documenti si raggruppano: tutte le bollette di «Enel Energia» stanno insieme.")
        c3, c4 = st.columns(2)
        data_doc = c3.date_input("Data del documento" + aff("data_doc"), value=_data(val("data_doc")), format="DD/MM/YYYY")
        lingue = list(CA_LINGUE)
        lingua = c4.selectbox("Lingua" + aff("lingua"), lingue, index=lingue.index(val("lingua")) if val("lingua") in lingue else lingue.index(""), format_func=lambda x: CA_LINGUE[x])
        with st.expander("🧾 Dati della bolletta o della fattura", expanded=not e_app):
            c5, c6 = st.columns(2)
            numero_doc = c5.text_input("Numero del documento" + aff("numero_doc"), value=val("numero_doc") or "")
            importo = c6.text_input("Importo totale in € (es. 87,35)" + aff("importo"), value=ca_importo_fmt(val("importo")) if val("importo") else "")
            c7, c8 = st.columns(2)
            periodo_da = c7.date_input("Periodo: dal" + aff("periodo_da"), value=_data(val("periodo_da")), format="DD/MM/YYYY")
            periodo_a = c8.date_input("Periodo: al" + aff("periodo_a"), value=_data(val("periodo_a")), format="DD/MM/YYYY")
            scadenza_doc = st.date_input("Scadenza del pagamento" + aff("scadenza_doc"), value=_data(val("scadenza_doc")), format="DD/MM/YYYY")
            modi = [""] + _CA_MODI_PAGAMENTO
            att_m = (val("modo_pagamento") or "").split(":")[0].strip()
            modo_pagamento = st.selectbox("Come si paga" + aff("modo_pagamento"), modi, index=modi.index(att_m) if att_m in modi else 0, format_func=lambda x: "— non indicato —" if not x else x)
            c9, c10 = st.columns(2)
            consumo = c9.text_input("Consumo del periodo (per i grafici)" + aff("consumo"), value=val("consumo") or "", placeholder="es. 245")
            unita_consumo = c10.selectbox("Unità", ["", "kWh", "Smc", "mc", "GB"], index=(["", "kWh", "Smc", "mc", "GB"].index(val("unita_consumo")) if val("unita_consumo") in ["", "kWh", "Smc", "mc", "GB"] else 0),
                                          format_func=lambda x: "—" if not x else x)
            codice_cliente = st.text_input("Codice cliente o contratto" + aff("codice_cliente"), value=val("codice_cliente") or "")
            codice_fornitura = st.text_input("Codice della fornitura (POD luce, PDR gas, telefono, polizza…)" + aff("codice_fornitura"), value=val("codice_fornitura") or "")
        with st.expander("🔧 Dati dell'apparecchio (per manuali, garanzie e acquisti)", expanded=e_app):
            cats = list(CA_CATEGORIE)
            cat = st.selectbox("Categoria" + aff("categoria"), cats, index=cats.index(val("categoria")) if val("categoria") in cats else len(cats) - 1)
            sotto = st.text_input("Che apparecchio è" + aff("sottocategoria"), value=val("sottocategoria") or "")
            c1, c2 = st.columns(2)
            marca = c1.text_input("Marca" + aff("marca"), value=val("marca") or "")
            modello = c2.text_input("Modello" + aff("modello"), value=val("modello") or "")
            seriale = st.text_input("Numero di serie" + aff("seriale"), value=val("seriale") or "")
        e_ricevuta = tipo == "Ricevuta di pagamento" or val("tipo") == "Ricevuta di pagamento"
        with st.expander("💶 Pagamento: collega la ricevuta alla sua bolletta", expanded=bool(e_ricevuta or (d or {}).get("collegato_a"))):
            bol = [b for b in (bollette or []) if b.get("tipo") in _CA_TIPI_PAGABILI and b.get("id") != (d or {}).get("id")]
            opz_b = [""] + [b["id"] for b in bol]
            att_b = (d or {}).get("collegato_a") if d else (proposta_bolletta or "")
            nomi_b = {b["id"]: _ca_etichetta_bolletta(b) for b in bol}
            collegato_a = st.selectbox("Questa è la ricevuta di pagamento della bolletta…" + (f" ({', '.join(motivi_bolletta)})" if motivi_bolletta and not d and proposta_bolletta else ""), opz_b,
                                       index=opz_b.index(att_b) if att_b in opz_b else 0, format_func=lambda x: "— nessuna: non è una ricevuta, o la bolletta non c'è ancora —" if not x else nomi_b.get(x, x),
                                       help="Così la ricevuta sta dentro la bolletta e questa risulta «pagata».")
            pagata_il = st.date_input("Oppure: questa bolletta è già stata pagata il (senza ricevuta)", value=_data((d or {}).get("pagata_il")), format="DD/MM/YYYY")
        e_busta = val("tipo") == "Busta paga" or val("argomento") == "Buste paga"
        with st.expander("💼 Busta paga: mese, importi e voci", expanded=bool(e_busta)):
            st.caption("Compila solo se il documento è una busta paga (scegli il tipo «Busta paga»).")
            comp0 = val("competenza") or ""
            mese0 = int(comp0[5:]) if re.fullmatch(r"\d{4}-\d{2}", comp0) and 1 <= int(comp0[5:]) <= 12 else oggi().month
            anno0 = int(comp0[:4]) if re.fullmatch(r"\d{4}-\d{2}", comp0) else oggi().year
            b1, b2 = st.columns(2)
            mese_c = b1.selectbox("Mese di competenza" + aff("competenza"), list(range(1, 13)), index=mese0 - 1, format_func=lambda m_: _CA_MESI_NOMI_IT[m_ - 1].capitalize())
            anno_c = b2.number_input("Anno", min_value=1990, max_value=2100, value=anno0, step=1)
            men_l = ["Mensile", "13ª mensilità", "14ª mensilità", "Altra"]
            mensilita = st.selectbox("Che busta è", men_l, index=men_l.index(val("mensilita")) if val("mensilita") in men_l else 0)
            b3, b4, b5 = st.columns(3)
            netto = b3.text_input("Netto in busta (€)" + aff("netto"), value=val("netto") or "", placeholder="es. 1450,00")
            lordo = b4.text_input("Lordo (€)", value=val("lordo") or "", placeholder="es. 1900,00")
            trattenute = b5.text_input("Trattenute (€)", value=val("trattenute") or "", placeholder="es. 450,00")
            voci_t = st.text_area("Voci aggiunte a mano (una per riga: descrizione = importo)", value=_ca_voci_a_testo((d or {}).get("voci") if d else None), height=90,
                                  placeholder="Premio produzione = 150,00\nStraordinari = 80,00\nArretrati = 120,00",
                                  help="Servono per i grafici: si sommano al netto di quel mese.")
        opz = ["__nuovo__", ""] + [b["id"] for b in beni]
        nomi = {b["id"]: f"{b.get('nome', '')} ({b.get('marca', '')} {b.get('modello', '')})".replace("( )", "").strip() for b in beni}
        corrente = (d or {}).get("bene_id") if d else (proposta_bene or ("__nuovo__" if (e_app and (val("marca") or val("modello"))) else ""))
        etic = {"__nuovo__": "➕ Crea un nuovo bene con questi dati", "": "— Non collegare a nessun bene —"}
        bene = st.selectbox("Collega a un bene dell'inventario (facoltativo)" + (f" ({', '.join(motivi)})" if motivi and not d and proposta_bene else ""), opz, index=opz.index(corrente) if corrente in opz else 1,
                            format_func=lambda x: etic.get(x) or nomi.get(x, x), help="Le bollette di solito non vanno collegate a un bene: restano nel loro argomento.")
        with st.expander("✏️ Il nome del bene ha un errore? Correggilo qui"):
            st.caption("Vale per il bene scelto qui sopra (o per quello nuovo). Scrivi solo quello che va corretto; le caselle vuote restano come sono. Puoi anche: Casa → 🏠 Beni → apri il bene → ✏️ Modifica i dati.")
            bn_nome = st.text_input("Nome del bene corretto", key=f"{chiave}_bn_nome", placeholder="es. Giradischi Philips TAV9000")
            q1, q2 = st.columns(2)
            bn_marca = q1.text_input("Marca corretta", key=f"{chiave}_bn_marca")
            bn_mod = q2.text_input("Modello corretto", key=f"{chiave}_bn_mod")
        titolo = st.text_input("Titolo", value=(d or {}).get("titolo", "") if d else "", placeholder="se lo lasci vuoto lo scrivo io (argomento, ente, numero, data, importo)")
        link = st.text_input("Link al documento online (facoltativo)", value=(d or {}).get("link", "") if d else "")
        note = st.text_input("Note (facoltative)", value=(d or {}).get("note", "") if d else "")
        ok = st.form_submit_button("✅ Conferma e archivia" if not d else "💾 Salva le correzioni", type="primary", width="stretch")
    return ok, {"argomento": "Buste paga" if tipo == "Busta paga" else argomento, "tipo": tipo, "ente": ente, "data_doc": data_doc, "lingua": lingua, "numero_doc": numero_doc, "importo": _ca_importo_da_testo(importo), "periodo_da": periodo_da,
                "periodo_a": periodo_a, "scadenza_doc": scadenza_doc, "modo_pagamento": modo_pagamento, "consumo": consumo, "unita_consumo": unita_consumo, "codice_cliente": codice_cliente, "codice_fornitura": codice_fornitura, "categoria": cat, "sottocategoria": sotto,
                "marca": marca, "modello": modello, "seriale": seriale, "bene_id": bene, "bene_correzione": {"nome": bn_nome.strip(), "marca": bn_marca.strip(), "modello": bn_mod.strip()}, "collegato_a": collegato_a, "pagata_il": pagata_il, "titolo": titolo, "link": link, "note": note,
                    "competenza": f"{int(anno_c):04d}-{int(mese_c):02d}" if tipo == "Busta paga" else "", "mensilita": mensilita if tipo == "Busta paga" else "",
                    "netto": _ca_importo_da_testo(netto) if tipo == "Busta paga" else "", "lordo": _ca_importo_da_testo(lordo) if tipo == "Busta paga" else "",
                    "trattenute": _ca_importo_da_testo(trattenute) if tipo == "Busta paga" else "", "voci": _ca_voci_da_testo(voci_t) if tipo == "Busta paga" else []}


def _ca_mime(nome, tipo, dati):
    """Che file è davvero, guardando com'è fatto dentro (non fidandosi del telefono, che a volte dichiara un tipo vuoto o sbagliato) e poi dall'estensione."""
    testa = (dati or b"")[:1024]
    if b"%PDF" in testa:
        return "application/pdf"
    if testa.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if testa.startswith(b"\x89PNG"):
        return "image/png"
    if testa[:4] == b"RIFF" and testa[8:12] == b"WEBP":
        return "image/webp"
    est = str(nome or "").lower().rsplit(".", 1)[-1]
    if est == "txt" and not testa.startswith((b"%PDF", b"\xff\xd8", b"\x89PNG")):
        return "text/plain"
    return {"pdf": "application/pdf", "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(est, tipo or "application/octet-stream")


_CA_JS_PDF = r"""
(function () {
  var w = window, doc = w.document;
  if (w.__caPdfAttivo2) return;
  w.__caPdfAttivo2 = true;
  var T = w.__caTempi || {lettura: 12000, primoAck: 20000, ack: 30000, upl: 40000};
  var CHUNK = 3 * 200 * 1024, MAX = __MAX__, ultimo = null, occupato = false, consegnati = {}, log = [];
  var AIUTO = ' METODO SICURO: apri il PDF, fai uno screenshot di una pagina (o fotografalo) e usa «🖼️ Dalla galleria». Oppure caricalo su Google Drive, condividilo con «chiunque abbia il link» e incolla il link in «🔗 …oppure prendi il manuale da un link».';
  function riga(t) {
    try {
      log.push(new Date().toLocaleTimeString() + '  ' + t);
      var el = doc.querySelector('[data-ca-log]');
      if (el) el.textContent = log.slice(-14).join('\n');
    } catch (e) {}
  }
  function stato(testo, errore) {
    var el = doc.querySelector('[data-ca-stato]');
    if (el) { el.textContent = testo; el.style.color = errore ? '#b71c1c' : '#0f766e'; }
    riga(testo);
  }
  function campo() { return doc.querySelector('input[aria-label="ca-pdf-trasf"]'); }
  function ack() { var e = doc.querySelector('[data-ca-ack]'); return e ? e.getAttribute('data-ca-ack') : ''; }
  function pausa(ms) { return new Promise(function (r) { w.setTimeout(r, ms); }); }
  function conTempo(p, ms, nome) {
    return new Promise(function (ok, ko) {
      var t = w.setTimeout(function () { ko(new Error(nome + ': nessuna risposta dal telefono dopo ' + Math.round(ms / 1000) + ' secondi')); }, ms);
      p.then(function (v) { w.clearTimeout(t); ok(v); }, function (e) { w.clearTimeout(t); ko(e); });
    });
  }
  function leggiFR(file) {
    return new Promise(function (ok, ko) {
      var r = new w.FileReader();
      r.onload = function () { ok(r.result); };
      r.onerror = function () { ko(r.error || new Error('lettura non riuscita')); };
      r.readAsArrayBuffer(file);
    });
  }
  async function leggiTutto(file) {
    var errori = [], metodi = [
      ['FileReader', function () { return leggiFR(file); }],
      ['arrayBuffer', function () { return file.arrayBuffer(); }],
      ['fetch', function () { return w.fetch(w.URL.createObjectURL(file)).then(function (r) { return r.arrayBuffer(); }); }]
    ];
    for (var m = 0; m < metodi.length; m++) {
      try {
        riga('lettura con ' + metodi[m][0] + '…');
        var buf = await conTempo(Promise.resolve().then(metodi[m][1]), T.lettura, metodi[m][0]);
        if (buf && buf.byteLength > 0) return buf;
        errori.push(metodi[m][0] + ': file vuoto');
      } catch (e) { errori.push(String(e && e.message ? e.message : e)); }
    }
    throw new Error(errori.join(' · '));
  }
  function scrivi(valore) {
    var inp = campo();
    if (!inp) return false;
    var setter = Object.getOwnPropertyDescriptor(w.HTMLInputElement.prototype, 'value').set;
    try { inp.focus(); } catch (e) {}
    setter.call(inp, valore);
    inp.dispatchEvent(new w.Event('input', {bubbles: true}));
    ['keydown', 'keypress', 'keyup'].forEach(function (t) {
      inp.dispatchEvent(new w.KeyboardEvent(t, {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
    });
    try { inp.blur(); } catch (e) {}
    inp.dispatchEvent(new w.FocusEvent('focusout', {bubbles: true}));
    return true;
  }
  function b64(buf, da, a) {
    var u = new Uint8Array(buf, da, a - da), s = '', passo = 0x8000;
    for (var i = 0; i < u.length; i += passo) s += String.fromCharCode.apply(null, u.subarray(i, Math.min(i + passo, u.length)));
    return w.btoa(s);
  }
  async function attendiAck(voluto, id, ms) {
    var t0 = Date.now();
    while (Date.now() - t0 < ms) {
      await pausa(300);
      var a = ack();
      if (a === voluto || a === id + ':fine') return true;
    }
    return false;
  }
  /* CANALE 1: il file passa a pezzi dal collegamento della pagina */
  async function canale1(buf, file, prefisso) {
    var n = Math.max(1, Math.ceil(buf.byteLength / CHUNK)), id = (prefisso || '') + Date.now().toString(36), nome = encodeURIComponent(file.name || 'documento');
    for (var i = 0; i < n; i++) {
      var parte = b64(buf, i * CHUNK, Math.min(buf.byteLength, (i + 1) * CHUNK)), voluto = id + ':' + i, riuscito = false, tentativi = i === 0 ? 2 : 3;
      for (var tent = 0; tent < tentativi && !riuscito; tent++) {
        stato('② Invio all\'app, pezzo ' + (i + 1) + ' di ' + n + (tent ? ' (nuovo tentativo)' : '') + '…');
        if (!scrivi(id + '|' + i + '|' + n + '|' + nome + '|' + parte)) { riga('punto di invio non trovato nella pagina'); return false; }
        riuscito = await attendiAck(voluto, id, i === 0 ? T.primoAck : T.ack);
      }
      if (!riuscito) { riga('nessuna conferma dall\'app per il pezzo ' + (i + 1)); return false; }
    }
    return true;
  }
  /* CANALE 2: il file viene consegnato al normale campo di caricamento di Streamlit (lo stesso sistema della fotocamera) */
  async function canale2(file) {
    var dest = doc.querySelector('[class*="st-key-fotopdf_cadoc"] input[type="file"]'), a0 = ack();
    if (!dest) { riga('campo di caricamento di riserva non trovato'); return false; }
    try {
      var dt = new w.DataTransfer(); dt.items.add(file); dest.files = dt.files;
      dest.dispatchEvent(new w.Event('change', {bubbles: true}));
    } catch (e) { riga('consegna al campo non riuscita: ' + (e && e.message ? e.message : e)); return false; }
    stato('③ Provo l\'altro canale di invio…');
    var t0 = Date.now();
    while (Date.now() - t0 < T.upl) {
      await pausa(300);
      var a = ack();
      if (a.indexOf('upl:') === 0 && a !== a0) return true;
    }
    return false;
  }
  async function manda(file) {
    if (occupato) return;
    occupato = true;
    try {
      var kb = Math.max(1, Math.round(file.size / 1024));
      riga('SCELTO: «' + (file.name || '?') + '» · ' + file.size + ' byte · tipo «' + (file.type || 'vuoto') + '»');
      if (file.size === 0) { stato('❌ Il telefono dice che il file è VUOTO (0 KB): di solito è un file ancora «in nuvola» o non scaricato del tutto.' + AIUTO, true); return; }
      if (file.size > MAX) { stato('❌ Il file è troppo grande (massimo 8 MB). Per i manuali più grandi usa il link al sito del produttore.', true); return; }
      stato('① Leggo il file «' + (file.name || 'documento') + '» (' + kb + ' KB)…');
      var buf;
      try { buf = await leggiTutto(file); }
      catch (e) { stato('❌ Il telefono non lascia leggere questo file al browser (' + e.message + ').' + AIUTO, true); return; }
      riga('letto: ' + buf.byteLength + ' byte');
      if (await canale1(buf, file)) { stato('✅ File ricevuto: ' + (file.name || 'documento')); return; }
      if (await canale2(file)) { stato('✅ File ricevuto: ' + (file.name || 'documento')); return; }
      stato('❌ Ho letto il file (' + kb + ' KB) ma non riesco a farlo arrivare all\'app, né dal primo né dal secondo canale.' + AIUTO, true);
    } catch (e) {
      stato('❌ Errore imprevisto: ' + (e && e.message ? e.message : e) + '.' + AIUTO, true);
    } finally { occupato = false; }
  }
  async function mandaMolti(files) {
    if (occupato) return;
    occupato = true;
    var riusciti = 0, falliti = [];
    try {
      for (var k = 0; k < files.length; k++) {
        var f = files[k], kb = Math.max(1, Math.round(f.size / 1024));
        stato('📦 File ' + (k + 1) + ' di ' + files.length + ': «' + (f.name || 'documento') + '» (' + kb + ' KB). Non uscire dalla pagina…');
        if (f.size === 0 || f.size > MAX) { falliti.push((f.name || 'file') + (f.size === 0 ? ' (vuoto)' : ' (oltre 8 MB)')); continue; }
        try {
          var buf = await leggiTutto(f);
          if (await canale1(buf, f, 'M' + (k % 90))) { riusciti++; riga('ricevuto ' + (f.name || 'file')); }
          else falliti.push(f.name || 'file');
        } catch (e) { falliti.push((f.name || 'file') + ' (' + (e && e.message ? e.message : e) + ')'); }
      }
      if (!falliti.length) stato('✅ Ricevuti tutti i ' + riusciti + ' file. Li trovi nella «📥 Posta in arrivo» qui sopra: tocca «🚀 Archivia tutti».');
      else stato((riusciti ? '⚠️ Ricevuti ' + riusciti + ' file su ' + files.length + '. ' : '❌ ') + 'Non sono arrivati: ' + falliti.join(', ') + '.' + AIUTO, true);
    } finally { occupato = false; }
  }
  function consegnaMolti(inp) {
    var fl = inp && inp.files ? Array.prototype.slice.call(inp.files) : [];
    if (!fl.length) return;
    var chiave = 'M|' + fl.map(function (f) { return f.name + f.size + f.lastModified; }).join('|');
    if (consegnati[chiave]) return;
    consegnati[chiave] = true;
    mandaMolti(fl);
  }
  function consegna(inp) {
    var f = inp && inp.files && inp.files[0];
    if (!f) return;
    var chiave = f.name + '|' + f.size + '|' + f.lastModified;
    if (consegnati[chiave]) return;
    consegnati[chiave] = true;
    manda(f);
  }
  doc.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('[data-ca-pdf]') : null;
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    consegnati = {};
    var multi = b.getAttribute('data-ca-pdf') === 'multi';
    var inp = doc.createElement('input');
    inp.type = 'file';
    inp.multiple = multi;
    inp.style.display = 'none';                                  /* nessun filtro: il telefono mostra TUTTI i file */
    inp.setAttribute('data-multi', multi ? '1' : '0');
    inp.addEventListener('change', function () { multi ? consegnaMolti(inp) : consegna(inp); });
    inp.addEventListener('input', function () { multi ? consegnaMolti(inp) : consegna(inp); });
    doc.body.appendChild(inp);                                   /* resta nella pagina: se il telefono la sospende durante la scelta, il file si recupera */
    ultimo = inp;
    stato('Scegli il file dal telefono…');
    inp.click();
  }, true);
  function ricontrolla() { if (ultimo) w.setTimeout(function () { ultimo.getAttribute('data-multi') === '1' ? consegnaMolti(ultimo) : consegna(ultimo); }, 700); }
  doc.addEventListener('visibilitychange', function () { if (!doc.hidden) ricontrolla(); });
  w.addEventListener('focus', ricontrolla);
  w.addEventListener('pageshow', ricontrolla);
})();
""".replace("__MAX__", str(8 * 1024 * 1024))


def _ca_avvia_trasferimento():
    """Mette nella pagina il programma che porta il file dal telefono all'app (stesso sistema usato per la fotocamera)."""
    pagina = ("<script>(function(){"
              "function ok(x){try{return !!x.document.querySelector('[data-testid=\"stApp\"],.stApp,[data-testid=\"stAppViewContainer\"]')}catch(e){return false}}"
              "var P=window;if(!ok(P)){var c=window;for(var i=0;i<3&&c.parent&&c.parent!==c;i++){c=c.parent;if(ok(c)){P=c;break}}}"
              "var s=P.document.createElement('script');s.textContent=" + json.dumps(_CA_JS_PDF) + ";P.document.head.appendChild(s);})();</script>")
    if "pn_inietta_una_volta" in globals():
        return pn_inietta_una_volta("trasferimento", "1", pagina)
    if "_vm_html_serve" not in globals() or _vm_html_serve(pagina):                                          # VELOCITÀ (14/12/2026): se st.html toglierebbe lo script, non lo si manda per niente
        try:
            st.html(pagina, unsafe_allow_javascript=True)
        except Exception:
            pass
    try:
        if hasattr(st, "iframe"):
            st.iframe(pagina, height=1)
        else:
            import streamlit.components.v1 as _comp_ca
            _comp_ca.html(pagina, height=0)
    except Exception:
        pass


def _ca_trasf_ricevi():
    """Raccoglie i pezzi del file mandati dalla pagina. Quando sono tutti, il file diventa il documento da leggere. Ritorna (conferma per la pagina, errore)."""
    v = st.session_state.get("ca_trasf_in") or ""
    if v and v != st.session_state.get("ca_trasf_visto"):
        st.session_state["ca_trasf_visto"] = v
        try:
            pid, i, n, nome_u, dati_b64 = v.split("|", 4)
            i, n = int(i), int(n)
            if not (0 <= i < n <= 40) or not re.fullmatch(r"[A-Za-z0-9]{1,16}", pid):
                raise ValueError("pacchetto non valido")
            raccolta = st.session_state.setdefault("ca_trasf_parti", {})
            if raccolta.get("id") != pid:
                raccolta.clear()
                raccolta.update({"id": pid, "parti": {}})
            raccolta["parti"][i] = dati_b64
            st.session_state["ca_trasf_ack"], st.session_state["ca_trasf_err"] = f"{pid}:{i}", ""
            if all(k in raccolta["parti"] for k in range(n)):
                dati = b"".join(base64.b64decode(raccolta["parti"][k]) for k in range(n))                  # ogni pezzo si decodifica da solo: va bene qualsiasi misura
                nome = urllib.parse.unquote(nome_u)[:120] or "documento"
                if pid.startswith("M"):                                                                       # caricamento di PIÙ file: ognuno aspetta nella posta in arrivo
                    _ca_posta_aggiungi(nome, _ca_mime(nome, "", dati), dati)
                else:
                    st.session_state["ca_bozza_in"] = {"nome": nome, "mime": _ca_mime(nome, "", dati), "dati": dati, "link": ""}
                    st.session_state.pop("ca_bozza", None)
                st.session_state["ca_trasf_ack"] = f"{pid}:fine"
                raccolta.clear()
        except Exception as e:
            st.session_state["ca_trasf_err"] = f"Il trasferimento non è andato a buon fine ({e}). Riprova."
    return st.session_state.get("ca_trasf_ack", ""), st.session_state.get("ca_trasf_err", "")


def _ca_url_diretto(url):
    """Trasforma i link di condivisione di Google Drive e Dropbox nel link che scarica davvero il file."""
    m = re.search(r"drive\.google\.com/file/d/([A-Za-z0-9_-]+)", url) or re.search(r"drive\.google\.com/(?:open|uc)\?(?:[^#]*&)?id=([A-Za-z0-9_-]+)", url)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    if "dropbox.com" in url:
        url = url.replace("dl=0", "dl=1")
        if "dl=1" not in url:
            url += ("&" if "?" in url else "?") + "dl=1"
    return url


_CA_CSS_FOTO = """<style>
[class*="st-key-nascosti_cadoc"]{display:none !important}
[class*="st-key-ca_ricezione"]{position:absolute !important;left:-9999px !important;top:0 !important;width:1px !important;height:1px !important;overflow:hidden !important;opacity:0 !important}
[class*="st-key-azioni_foto_cadoc"] [data-testid="stHorizontalBlock"]{flex-direction:row !important;flex-wrap:nowrap !important;gap:10px !important}
[class*="st-key-azioni_foto_cadoc"] [data-testid="stColumn"],[class*="st-key-azioni_foto_cadoc"] [data-testid="column"]{min-width:0 !important;width:auto !important;flex:1 1 0 !important}
[class*="st-key-scatta_cadoc"] button,[class*="st-key-galleria_cadoc"] button{min-height:64px;border-radius:999px !important;font-weight:800 !important;font-size:1.02rem;
 border:2px solid rgba(13,148,136,.45) !important;box-shadow:0 4px 0 rgba(0,100,90,.25);padding-left:6px;padding-right:6px}
[class*="st-key-scatta_cadoc"] button{background:linear-gradient(135deg,#00a98f,#0288d1) !important;color:#fff !important;border:0 !important}
[class*="st-key-scatta_cadoc"] button p{color:#fff !important}
.ca-pdf-btn{display:flex;align-items:center;justify-content:center;gap:8px;min-height:72px;border-radius:999px;background:linear-gradient(135deg,#f59e0b,#ef6c00);color:#fff;
 font-weight:900;font-size:1.1rem;cursor:pointer;box-shadow:0 5px 0 rgba(150,70,0,.35);text-align:center;padding:8px 14px;user-select:none}
.ca-pdf-stato{margin:6px 2px 10px;font-weight:700;color:#0f766e;font-size:.95rem;min-height:1.3em}
</style>"""
_CA_TIPI_FOTO = ["jpg", "jpeg", "png", "webp"]


def _ca_ultimo_file(candidati, chiave):
    """Tra i campi di caricamento vale l'ULTIMO file arrivato (foto scattata, galleria, PDF…)."""
    viste = st.session_state.setdefault(f"{chiave}_viste", {})
    ultima = st.session_state.get(f"{chiave}_ultima")
    for nome, fl in candidati.items():
        if fl is None:
            viste.pop(nome, None)
            continue
        ident = getattr(fl, "file_id", None) or f"{getattr(fl, 'name', '')}{getattr(fl, 'size', '')}"
        if viste.get(nome) != ident:
            viste[nome] = ident
            ultima = nome
    st.session_state[f"{chiave}_ultima"] = ultima
    return candidati.get(ultima) or next((fl for fl in candidati.values() if fl is not None), None)


def _ca_riduci_foto(nome, dati, massimo=None):
    """Una foto più grande del limite (le fotocamere nuove arrivano a 10 MB e oltre) viene ridotta, così si può archiviare. Ritorna (nome, dati) oppure None se non riesce."""
    massimo = massimo or (_CA_MAX_BYTE - 512 * 1024)
    try:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(dati))).convert("RGB")
        for lato in (3200, 2600, 2000, 1600):
            for q in (88, 80, 70):
                x = im.copy()
                x.thumbnail((lato, lato))
                b = io.BytesIO()
                x.save(b, "JPEG", quality=q, optimize=True)
                if b.tell() <= massimo:
                    return re.sub(r"\.[A-Za-z0-9]{2,4}$", "", nome or "foto") + ".jpg", b.getvalue()
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------------------------------------------------
# POSTA IN ARRIVO: i file arrivati per email (inoltrati a «…+casa@gmail.com» o con l'etichetta «Casa») li mette nell'archivio il programma posta.py, ogni poche ore;
# qui si vedono, si leggono e si archiviano come tutti gli altri documenti.
# ---------------------------------------------------------------------------------------------------------------------
def _ca_secret_ovunque(nome):
    """Un Secret di Streamlit, anche se per errore è finito dentro una [sezione] (per esempio sotto [github])."""
    try:
        v = st.secrets.get(nome)
        if v:
            return str(v).strip()
        for chiave in list(st.secrets.keys()):
            sub = st.secrets.get(chiave)
            if hasattr(sub, "get") and not isinstance(sub, str):
                w = sub.get(nome)
                if w:
                    return str(w).strip()
    except Exception:
        pass
    return ""


def _ca_posta_valida(testo):
    """L'indirizzo per la posta: un indirizzo email che contiene «+casa» (il programma della posta riconosce questo)."""
    t = (testo or "").strip().replace("“", "").replace("”", "").replace('"', "").replace("'", "").strip()
    return t if re.fullmatch(r"[^@\s]+\+[^@\s]*casa[^@\s]*@[^@\s]+\.[A-Za-z]{2,}", t, flags=re.I) else ""


def _ca_indirizzo_posta():
    """L'indirizzo a cui si mandano i documenti dalla posta. NON sta nel codice (che è pubblico). Si cerca, in ordine: (1) il Secret POSTA_INDIRIZZO di Streamlit,
    (2) l'indirizzo scritto dentro l'app (Casa → Documenti → Posta in arrivo → «Scrivi qui il tuo indirizzo»), salvato nei tuoi dati privati, (3) un esempio.
    Il programma della posta riconosce qualsiasi indirizzo che contiene «+casa»: conviene un'etichetta difficile da indovinare (per esempio nome+casa-k7x29@gmail.com)."""
    v = _ca_posta_valida(_ca_secret_ovunque("POSTA_INDIRIZZO"))
    if v:
        return v
    try:
        d = carica_dati(crea_archivio(), st.session_state["percorso"])
        v = _ca_posta_valida(((d or {}).get("impostazioni") or {}).get("posta_indirizzo"))
        if v:
            return v
    except Exception:
        pass
    return "il-tuo-indirizzo+casa@gmail.com"


_CA_INDIRIZZO_POSTA = _ca_indirizzo_posta()


def _ca_posta_percorso():
    return f"posta/{st.session_state['sess']['uid']}.json"


def _ca_posta_leggi():
    try:
        d = carica_dati(crea_archivio(), _ca_posta_percorso()) or {}
        return [x for x in d.get("items", []) if isinstance(x, dict) and x.get("file_id")]
    except Exception:
        return []


def _ca_posta_aggiungi(nome, mime, dati, da="caricato dal telefono"):
    """Un file caricato dal telefono (anche più insieme) entra nella posta in arrivo, in attesa di essere archiviato."""
    fid = uuid.uuid4().hex[:12]
    _ca_scrivi_file(fid, nome, mime, dati)
    item = {"id": uuid.uuid4().hex[:10], "file_id": fid, "nome": nome, "mime": mime, "dimensione": len(dati), "da": da, "oggetto": "", "data_mail": _ca_ora()}

    def _fn(d, it=item):
        d.setdefault("items", []).append(it)
    salva_file(_ca_posta_percorso(), _fn, "Posta: file caricato dal telefono")
    return item


def _ca_posta_togli(pid, cancella_file=False):
    """Toglie un elemento dalla posta in arrivo (e, se serve, cancella il file arrivato)."""
    trovato = {}

    def _fn(d):
        resto = []
        for x in d.get("items", []):
            if x.get("id") == pid:
                trovato.update(x)
            else:
                resto.append(x)
        d["items"] = resto
    salva_file(_ca_posta_percorso(), _fn, "Posta: elemento tolto")
    if cancella_file and trovato.get("file_id") and "_fa_cancella_files" in globals():
        _fa_cancella_files([trovato["file_id"]])


def _ca_scorri_a(ancora, ident):
    """Porta la pagina fino all'elemento con quell'id (una volta sola per documento aperto): così non devi cercare il modulo scorrendo."""
    if st.session_state.get("ca_scorso") == ident:
        return
    st.session_state["ca_scorso"] = ident
    codice = ("var a=0;function v(){var P=window;try{var d=window.parent.document;if(d&&d.querySelector('[data-testid=\"stApp\"],.stApp'))P=window.parent}catch(e){}"
              "var e=P.document.getElementById(" + json.dumps(ancora) + ");if(e){e.scrollIntoView({behavior:'smooth',block:'start'});}else if(a++<12){setTimeout(v,300)}}setTimeout(v,350);")
    pagina = "<script>(function(){" + codice + "})();</script>"
    if "_vm_html_serve" not in globals() or _vm_html_serve(pagina):                                          # VELOCITÀ (14/12/2026): se st.html toglierebbe lo script, non lo si manda per niente
        try:
            st.html(pagina, unsafe_allow_javascript=True)
        except Exception:
            pass
    try:
        if hasattr(st, "iframe"):
            st.iframe(pagina, height=1)
        else:
            import streamlit.components.v1 as _comp_sc
            _comp_sc.html(pagina, height=0)
    except Exception:
        pass


def _ca_batch_posta(items):
    """Legge e archivia da solo tutti i file della posta in arrivo. Ricevute: solo se la bolletta è sicura. Doppioni e documenti dubbi restano lì, per decidere tu. Ritorna l'esito."""
    esito = {"archiviati": [], "doppioni": [], "da_rivedere": [], "errori": []}
    c = _ca_dati()
    barra = st.progress(0.0, text="Comincio…")
    for i, it in enumerate(items):
        barra.progress(i / max(1, len(items)), text=f"Documento {i + 1} di {len(items)}: {it.get('nome') or ''}… (non uscire dalla pagina)")
        try:
            car = _fa_inv_allegati([{"id": it["file_id"], "nome": it.get("nome"), "mime": it.get("mime")}])
            if not car:
                esito["errori"].append((it, "file non trovato nell'archivio"))
                continue
            nome, mime, dati = car[0]
            mime = _ca_mime(nome, mime, dati)
            sha = hashlib.sha256(dati).hexdigest()
            testo, info = ca_estrai_testo(nome, mime, dati)
            ric = ca_riconosci(nome, mime, dati, testo, info)
            ca_sistema_posto(ric["campi"], c.get("posti_enti"), testo)
            docs = c.get("documenti", [])
            doppi = [x for x in ca_trova_doppioni(docs, ric, sha) if x[2] >= 2]
            if doppi:
                esito["doppioni"].append((it, doppi[0]))
                continue
            tipo = (ric["campi"].get("tipo") or {}).get("valore", "")
            if "sp_tipo_da_testo" in globals() and testo:
                tipo_s, punti_s = sp_tipo_da_testo(testo)
                if tipo_s != "Altro" and punti_s >= 10 and tipo in ("", "Altro", "Lettera o comunicazione"):
                    esito["da_rivedere"].append((it, f"sembra un documento sanitario ({tipo_s.lower()}): toccalo e scegli «🩺 È un documento sanitario»"))
                    continue
            if not ric.get("testo_ok") or not tipo:
                esito["da_rivedere"].append((it, "non sono riuscito a leggerlo con sicurezza"))
                continue
            if ca_posto_dubbio(ric["campi"]) and not (tipo == "Ricevuta di pagamento" and ca_proponi_bolletta(docs, ric["campi"])[0]):
                esito["da_rivedere"].append((it, "non so con sicurezza che documento è o dove metterlo: toccalo e scegli tu"))
                continue
            if tipo == "Ricevuta di pagamento":
                bid, _m = ca_proponi_bolletta(docs, ric["campi"])
                if not bid:
                    esito["da_rivedere"].append((it, "ricevuta di pagamento: non trovo la bolletta giusta (o ce n'è più di una con lo stesso importo)"))
                    continue
                val = _ca_val_da_ric(ric, collegato_a=bid)
            else:
                bene_id = ca_proponi_bene(c.get("beni", []), ric["campi"])[0] if tipo in _CA_TIPI_MANUALI else ""
                val = _ca_val_da_ric(ric, bene_id=bene_id or "")
            sorgente = {"nome": nome, "mime": mime, "dati": dati, "link": "", "file_id": it["file_id"], "posta_id": it["id"]}
            _ca_archivia(sorgente, sha, ric, {"bene": val.get("bene_id")}, val, st.session_state.get("ca_giro", 0))
            esito["archiviati"].append((it, val))
            c = _ca_dati()
        except Exception as e:
            esito["errori"].append((it, str(e)[:120]))
    barra.progress(1.0, text="Fatto")
    return esito


def _ca_posta_riquadro(c):
    """Il riquadro «📥 Posta in arrivo» in cima alla scheda Documenti."""
    items = _ca_posta_leggi()
    titolo = f"📥 Posta in arrivo: {len(items)} da archiviare" if items else "📥 Posta in arrivo (nessun file nuovo)"
    esito = st.session_state.get("ca_batch_esito")
    with st.expander(titolo, expanded=bool(items) or bool(esito)):
        aperto_ora = st.session_state.get("ca_bozza_in")
        if aperto_ora and aperto_ora.get("posta_id"):
            st.info(f"👇 Hai aperto «{_ca_testo(aperto_ora.get('nome'))}»: il documento con i suoi dati è qui sotto, ci vai in automatico (se non ti porta, scorri la pagina in basso).")
        if esito:
            st.success(f"🚀 Fatto: **{len(esito['archiviati'])}** archiviati" + (f", {len(esito['doppioni'])} già presenti" if esito["doppioni"] else "") + (f", {len(esito['da_rivedere'])} da controllare" if esito["da_rivedere"] else "")
                       + (f", {len(esito['errori'])} con errore" if esito["errori"] else "") + ".")
            for it, val in esito["archiviati"]:
                st.markdown(f"- ✅ {_ca_testo(it.get('nome'))} → «{_ca_testo(val.get('argomento') or 'Altro')}»" + (f" › {_ca_testo(val.get('ente'))}" if val.get("ente") else "") + (" (collegata alla sua bolletta)" if val.get("collegato_a") else ""))
            for it, (dd, motivi_d, _f) in esito["doppioni"]:
                st.markdown(f"- 🟠 {_ca_testo(it.get('nome'))} **sembra già archiviato** ({' · '.join(motivi_d)}): «{_ca_testo(dd.get('titolo'))}». Resta qui sotto: decidi tu.")
            for it, perche in esito["da_rivedere"] + esito["errori"]:
                st.markdown(f"- ⚪ {_ca_testo(it.get('nome'))}: {perche}. Resta qui sotto: toccalo e controlla tu.")
            r1, r2 = st.columns(2, gap="small")
            if esito["doppioni"] and r1.button(f"🗑️ Scarta i {len(esito['doppioni'])} doppioni", key="ca_batch_scarta_dup", width="stretch"):
                for it, _x in esito["doppioni"]:
                    try:
                        _ca_posta_togli(it["id"], cancella_file=True)
                    except Exception:
                        pass
                st.session_state.pop("ca_batch_esito", None)
                st.rerun()
            if r2.button("✔️ Chiudi il riepilogo", key="ca_batch_chiudi", width="stretch"):
                st.session_state.pop("ca_batch_esito", None)
                st.rerun()
        if items:
            if st.session_state.get("ca_batch_conferma"):
                st.warning(f"⏳ **Archivio {len(items)} file in automatico.** Serve tempo (circa 10-20 secondi per file, più se sono foto): **non uscire da questa pagina** e non spegnere lo schermo finché non finisce. "
                           "Ogni file viene controllato per non creare doppioni; quelli dubbi restano qui, per decidere tu.")
                b1, b2 = st.columns(2, gap="small")
                if b1.button("▶️ Sì, parti", key="ca_batch_via", type="primary", width="stretch"):
                    st.session_state["ca_batch_esito"] = _ca_batch_posta(items)
                    st.session_state.pop("ca_batch_conferma", None)
                    st.rerun()
                if b2.button("Annulla", key="ca_batch_no", width="stretch"):
                    st.session_state.pop("ca_batch_conferma", None)
                    st.rerun()
            elif st.button(f"🚀 Archivia tutti in automatico ({len(items)})", key="ca_batch_chiedi", width="stretch"):
                st.session_state["ca_batch_conferma"] = True
                st.rerun()
        for it in items[:15]:
            kb = max(1, int(it.get("dimensione") or 0) // 1024)
            st.markdown(f"<div class='ca-card'><b>📎 {_ca_testo(it.get('nome') or 'file')}</b> · {kb} KB<br><span style='font-size:.85rem'>da {_ca_testo(it.get('da') or '?')}"
                        + (f" · «{_ca_testo(it.get('oggetto'))}»" if it.get("oggetto") else "") + (f" · {_ca_data_it(str(it.get('data_mail') or '')[:10])}" if it.get("data_mail") else "") + "</span></div>", unsafe_allow_html=True)
            vedi_l = st.session_state.setdefault("ca_po_vedi", [])
            aperto_p = it["id"] in vedi_l
            if st.button("🙈 Chiudi" if aperto_p else "👁️ Vedi e scarica", key=f"ca_po_vedi_{it['id']}", width="stretch"):
                if aperto_p:
                    vedi_l.remove(it["id"])
                else:
                    vedi_l.append(it["id"])
                st.rerun()
            if aperto_p:
                car_v = _fa_inv_allegati([{"id": it["file_id"], "nome": it.get("nome"), "mime": it.get("mime")}]) if "_fa_inv_allegati" in globals() else []
                if not car_v:
                    st.warning("Non riesco ad aprire questo file adesso: riprova fra poco.")
                else:
                    nome_v, mime_v, dati_v = car_v[0]
                    mime_v = _ca_mime(nome_v, mime_v, dati_v)
                    _ca_anteprima(nome_v, mime_v, dati_v)
                    st.download_button("⬇ Salva il file nel telefono", dati_v, file_name=nome_v, mime=mime_v, key=f"ca_po_dl_{it['id']}", width="stretch")

            def _apri_bozza(it=it, scelgo_io=False, allega=False):
                car = _fa_inv_allegati([{"id": it["file_id"], "nome": it.get("nome"), "mime": it.get("mime")}]) if "_fa_inv_allegati" in globals() else []
                if not car:
                    st.error("Non riesco ad aprire questo file: toccalo di nuovo fra poco, oppure scartalo.")
                    return
                nome_, mime_, dati_ = car[0]
                st.session_state["ca_bozza_in"] = {"nome": nome_, "mime": _ca_mime(nome_, mime_, dati_), "dati": dati_, "link": "", "file_id": it["file_id"], "posta_id": it["id"]}
                st.session_state.pop("ca_bozza", None)
                g_ = st.session_state.get('ca_giro', 0)
                for k_ in (f"ca_allega_{g_}", f"ca_allega_off_{g_}", f"ca_scelgo_io_{g_}"):          # vale solo il pulsante toccato adesso
                    st.session_state.pop(k_, None)
                st.session_state["ca_fin_resta"] = True                                                # la finestra si riapre anche se questo file era già stato aperto (17/12/2026)
                if allega:
                    st.session_state[f"ca_allega_{st.session_state.get('ca_giro', 0)}"] = True                      # si apre subito la ricerca della fattura a cui allegarlo
                if scelgo_io:
                    st.session_state[f"ca_scelgo_io_{st.session_state.get('ca_giro', 0)}"] = True                  # niente proposte: si apre subito il modulo completo
                st.rerun()
            if st.button("🔗 Allega a una fattura già inserita", key=f"ca_po_all_{it['id']}", width="stretch", type="primary", help="Cerchi la fattura per nome dell'ente e le allegli questo file come ricevuta di pagamento."):
                _apri_bozza(allega=True)
            if st.button("📂 Scelgo io dove metterlo", key=f"ca_po_io_{it['id']}", width="stretch", help="Apre il modulo: scegli tu argomento, azienda, bene, bolletta…"):
                _apri_bozza(scelgo_io=True)
            if "sp_da_posta" in globals() and st.button("🩺 È un documento sanitario", key=f"ca_po_san_{it['id']}", width="stretch",
                                                           help="Referti, esami, ricette, certificati: li leggo e li archivio nella cartella Salute della persona giusta."):
                sp_da_posta(it)
            q1, q2 = st.columns(2, gap="small")
            if q1.button("📖 Leggi e archivia", key=f"ca_po_ok_{it['id']}", width="stretch", help="Leggo io il documento e ti propongo dove metterlo: controlli e confermi."):
                _apri_bozza()
            if q2.button("🗑️ Scarta", key=f"ca_po_no_{it['id']}", width="stretch"):
                _ca_finestra_scarta_posta(it)
        if len(items) > 15:
            st.caption(f"…e altri {len(items) - 15}: archivia questi per vedere i prossimi.")
        if bool((st.session_state.get("sess") or {}).get("admin")):
            with st.expander("✏️ Scrivi qui il tuo indirizzo per la posta"):
                st.caption("È l'indirizzo Gmail con **+casa** dentro, per esempio **nome+casa-k7x29@gmail.com** (al posto di «nome» il tuo, e dopo «+casa» puoi aggiungere lettere e numeri a piacere, per renderlo difficile da indovinare). Resta nei tuoi dati privati, non nel codice pubblico.")
                _att = _ca_indirizzo_posta()
                _nuovo = st.text_input("Il tuo indirizzo per la posta", value="" if _att.startswith("il-tuo-") else _att, key="ca_posta_ind", placeholder="nome+casa-k7x29@gmail.com", label_visibility="collapsed")
                if st.button("💾 Salva l'indirizzo", key="ca_posta_ind_salva", width="stretch"):
                    _ok = _ca_posta_valida(_nuovo)
                    if not _nuovo.strip():
                        salva(lambda d: (d.get("impostazioni") or {}).pop("posta_indirizzo", None), "Posta: indirizzo tolto")
                        st.success("Indirizzo tolto.")
                    elif not _ok:
                        st.error("Non va bene: deve essere un indirizzo email che contiene **+casa**, per esempio nome+casa-k7x29@gmail.com. Controlla di non aver scritto virgolette o spazi.")
                    else:
                        salva(lambda d, v=_ok: d.setdefault("impostazioni", {}).__setitem__("posta_indirizzo", v), "Posta: indirizzo")
                        try:
                            carica_dati.clear()
                        except Exception:
                            pass
                        st.success("✅ Salvato. Ricorda di usare questo stesso indirizzo quando mandi i documenti.")
        st.markdown(f"**Come ci mandi un documento dalla posta:** inoltralo (o scrivi, allegando il file) a **{_ca_indirizzo_posta()}**, oppure dalle app dei fornitori tocca **Condividi → Gmail** e usa quell'indirizzo. "
                    "Anche i messaggi con l'etichetta Gmail **«Casa»** arrivano qui. Il programma controlla la posta alcune volte al giorno.")
        st.link_button("🔄 Controlla la posta adesso", "https://github.com/Leoitalyto/dispensa-dati/actions/workflows/posta.yml", width="stretch")
        st.caption("Si apre GitHub: tocca **Run workflow** e poi **Run workflow**; dopo circa un minuto torna qui e ricarica la pagina.")


# ---------------------------------------------------------------------------------------------------------------------
# GRAFICI: spesa e consumi per stagione e per anno, e quanto sono cambiati da un anno all'altro
# ---------------------------------------------------------------------------------------------------------------------
_CA_STAGIONI = ["Inverno", "Primavera", "Estate", "Autunno"]
_CA_ICONE_STAG = {"Inverno": "❄️", "Primavera": "🌸", "Estate": "☀️", "Autunno": "🍂"}
_CA_MESI_ABBR = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]


def _ca_stagione(mese):
    return "Inverno" if mese in (12, 1, 2) else "Primavera" if mese in (3, 4, 5) else "Estate" if mese in (6, 7, 8) else "Autunno"


def ca_serie_spesa(docs, argomento):
    """I punti per i grafici: [{data, anno, mese, stagione, anno_stagione, importo, consumo, unita, ente}], dal più vecchio. Contano le bollette e le polizze con un importo (non le ricevute)."""
    punti = []
    for d in docs:
        if _ca_argomento_di(d) != argomento or d.get("tipo") not in _CA_TIPI_PAGABILI or not d.get("importo"):
            continue
        try:
            imp = float(d["importo"])
        except ValueError:
            continue
        ref = _data(d.get("periodo_a")) or _data(d.get("data_doc")) or _data(d.get("scadenza_doc")) or _data(str(d.get("creato_il") or "")[:10])
        if not ref:
            continue
        try:
            cons = float(str(d.get("consumo") or "").replace(",", ".")) if d.get("consumo") else None
        except ValueError:
            cons = None
        punti.append({"data": ref, "anno": ref.year, "mese": ref.month, "stagione": _ca_stagione(ref.month), "anno_stagione": ref.year + (1 if ref.month == 12 else 0),
                      "importo": imp, "consumo": cons, "unita": d.get("unita_consumo") or "", "ente": d.get("ente") or ""})
    return sorted(punti, key=lambda x: x["data"])


def ca_riepilogo_anni(punti, campo="importo"):
    """Per anno: totale, numero di bollette, mesi coperti, e la variazione rispetto all'anno prima (in valore e in %), anche «a parità di mesi». Ritorna una lista dal più vecchio."""
    anni = sorted({p["anno"] for p in punti})
    tab = []
    for a in anni:
        pa = [p for p in punti if p["anno"] == a and p.get(campo) is not None]
        if not pa:
            continue
        mesi = {p["mese"] for p in pa}
        riga = {"anno": a, "totale": round(sum(p[campo] for p in pa), 2), "n": len(pa), "mesi": sorted(mesi), "var": None, "var_pct": None, "var_pari": None, "var_pari_pct": None}
        prec = [p for p in punti if p["anno"] == a - 1 and p.get(campo) is not None]
        if prec:
            tot_prec = sum(p[campo] for p in prec)
            riga["var"] = round(riga["totale"] - tot_prec, 2)
            riga["var_pct"] = round(riga["var"] / tot_prec * 100, 1) if tot_prec else None
            pari = [p for p in prec if p["mese"] in mesi]
            if pari and len(mesi) < 12:                                              # anno non completo: si confronta con gli stessi mesi dell'anno prima
                tp = sum(p[campo] for p in pari)
                riga["var_pari"] = round(riga["totale"] - tp, 2)
                riga["var_pari_pct"] = round(riga["var_pari"] / tp * 100, 1) if tp else None
        tab.append(riga)
    return tab


def ca_riepilogo_stagioni(punti, campo="importo"):
    """{(stagione): {anno_stagione: totale}}."""
    out = {s_: {} for s_ in _CA_STAGIONI}
    for p in punti:
        if p.get(campo) is None:
            continue
        out[p["stagione"]][p["anno_stagione"]] = round(out[p["stagione"]].get(p["anno_stagione"], 0) + p[campo], 2)
    return out


def _ca_fmt_var(v, pct, unita="€"):
    if v is None:
        return "—"
    freccia = "🔺" if v > 0 else "🔻" if v < 0 else "▫️"
    segno = "+" if v > 0 else ""
    val = f"{segno}€ {ca_importo_fmt(abs(v)) if v >= 0 else '-' + ca_importo_fmt(abs(v))}" if unita == "€" else f"{segno}{v:g} {unita}"
    return f"{freccia} {val}" + (f" ({segno}{str(pct).replace('.', ',')}%)" if pct is not None else "")


def _ca_grafico_argomento(docs, arg):
    """Il pannello «📈 Andamento» di una sezione di spesa."""
    punti = ca_serie_spesa(docs, arg)
    if len(punti) < 2:
        st.info("Per il grafico servono almeno due bollette con l'importo. Archiviane altre e comparirà.")
        return
    try:
        import pandas as pd
    except Exception:
        st.warning("Il grafico non è disponibile su questo dispositivo.")
        return
    con_cons = [p for p in punti if p["consumo"] is not None]
    unita = (con_cons[0]["unita"] if con_cons else "") or ""
    campo = "importo"
    if len(con_cons) >= 2:
        scelta = st.radio("Cosa vuoi vedere", ["💶 Spesa (€)", f"📊 Consumo ({unita or 'unità'})"], horizontal=True, key=f"ca_gr_c_{arg}")
        campo = "importo" if scelta.startswith("💶") else "consumo"
    et = "€" if campo == "importo" else (unita or "unità")
    st.markdown(f"**{_CA_ICONE_ARG.get(arg, '')} {arg}: {'spesa' if campo == 'importo' else 'consumo'} per stagione e per anno**")
    stag = ca_riepilogo_stagioni(punti, campo)
    anni_s = sorted({a for v in stag.values() for a in v})
    df = pd.DataFrame({str(a): [stag[s_].get(a, 0) for s_ in _CA_STAGIONI] for a in anni_s}, index=[f"{_CA_ICONE_STAG[s_]} {s_}" for s_ in _CA_STAGIONI])
    st.bar_chart(df, stack=False, height=260)
    st.caption("Ogni gruppo è una stagione (l'inverno comprende dicembre dell'anno prima); ogni colore è un anno. " + ("Importi in euro." if campo == "importo" else f"Valori in {et}."))
    mesi_df = pd.DataFrame({str(a): [round(sum(p[campo] for p in punti if p["anno"] == a and p["mese"] == m and p[campo] is not None), 2) for m in range(1, 13)] for a in sorted({p["anno"] for p in punti})}, index=_CA_MESI_ABBR)
    with st.expander("📅 Mese per mese"):
        st.line_chart(mesi_df, height=230)
    with st.expander("🔍 Differenze fra gli anni: quanto è aumentata (o diminuita) la spesa"):
        tab = ca_riepilogo_anni(punti, campo)
        if len(tab) < 2:
            st.info("Serve almeno un secondo anno di bollette per confrontare.")
        for r in reversed(tab):
            tot_txt = f"€ {ca_importo_fmt(r['totale'])}" if campo == "importo" else f"{r['totale']:g} {et}"
            parziale = len(r["mesi"]) < 12
            st.markdown(f"**{r['anno']}** · {tot_txt} · {r['n']} bollett{'a' if r['n'] == 1 else 'e'}" + (f" (mesi: {', '.join(_CA_MESI_ABBR[m - 1] for m in r['mesi'])})" if parziale else ""))
            if r["var"] is not None:
                un = "€" if campo == "importo" else et
                if r["var_pari"] is not None:
                    st.markdown(f"&nbsp;&nbsp;↳ **a parità di mesi** (confrontato con gli stessi mesi del {r['anno'] - 1}): " + _ca_fmt_var(r["var_pari"], r["var_pari_pct"], un))
                    st.caption(f"Sul totale intero del {r['anno'] - 1} la differenza sarebbe " + _ca_fmt_var(r["var"], r["var_pct"], un) + ", ma l'anno non è ancora finito: non è un confronto giusto.")
                else:
                    st.markdown(f"&nbsp;&nbsp;↳ rispetto al {r['anno'] - 1}: " + _ca_fmt_var(r["var"], r["var_pct"], un))
        if len(tab) >= 2:
            st.markdown("**Per stagione**")
            righe = []
            for s_ in _CA_STAGIONI:
                anni_x = sorted(stag[s_])
                for i_, a in enumerate(anni_x):
                    prec = stag[s_].get(a - 1)
                    var = round(stag[s_][a] - prec, 2) if prec is not None else None
                    pct = round(var / prec * 100, 1) if (var is not None and prec) else None
                    righe.append({"Stagione": f"{_CA_ICONE_STAG[s_]} {s_}", "Anno": a, "Totale": (f"€ {ca_importo_fmt(stag[s_][a])}" if campo == "importo" else f"{stag[s_][a]:g} {et}"),
                                  "Rispetto all'anno prima": _ca_fmt_var(var, pct, "€" if campo == "importo" else et)})
            if righe:
                st.dataframe(pd.DataFrame(righe), hide_index=True, width="stretch")


def ca_serie_buste(docs):
    """[{anno, mese, mensilita, netto, extra}] per ogni busta paga con competenza e netto, dalla più vecchia."""
    out = []
    for d in docs:
        if d.get("tipo") != "Busta paga" or not re.fullmatch(r"\d{4}-\d{2}", str(d.get("competenza") or "")):
            continue
        try:
            netto = float(d.get("netto") or 0)
        except ValueError:
            netto = 0.0
        extra = 0.0
        for v_ in (d.get("voci") or []):
            try:
                extra += float((v_ or {}).get("importo") or 0)
            except (ValueError, AttributeError):
                pass
        if not netto and not extra:
            continue
        out.append({"anno": int(d["competenza"][:4]), "mese": int(d["competenza"][5:]), "mensilita": d.get("mensilita") or "Mensile", "netto": netto, "extra": round(extra, 2), "id": d.get("id")})
    return sorted(out, key=lambda x: (x["anno"], x["mese"]))


def ca_riepilogo_buste(punti):
    """Per anno: totale (netto + voci a mano), mensili, 13ª, 14ª, voci, mesi coperti, media mensile; e la differenza con l'anno prima (anche «a parità di mesi», sulle sole mensilità)."""
    out = []
    for a in sorted({p["anno"] for p in punti}):
        pa = [p for p in punti if p["anno"] == a]
        mens = [p for p in pa if p["mensilita"] in ("Mensile", "Altra")]
        t13 = sum(p["netto"] for p in pa if p["mensilita"] == "13ª mensilità")
        t14 = sum(p["netto"] for p in pa if p["mensilita"] == "14ª mensilità")
        tm = sum(p["netto"] for p in mens)
        ex = sum(p["extra"] for p in pa)
        mesi = sorted({p["mese"] for p in mens})
        r = {"anno": a, "totale": round(tm + t13 + t14 + ex, 2), "mensili": round(tm, 2), "t13": round(t13, 2), "t14": round(t14, 2), "extra": round(ex, 2), "mesi": mesi,
             "media": round(tm / len(mesi), 2) if mesi else None, "var": None, "var_pct": None, "var_pari": None, "var_pari_pct": None, "var_media": None, "var_media_pct": None}
        prec = out[-1] if out and out[-1]["anno"] == a - 1 else None
        if prec:
            r["var"] = round(r["totale"] - prec["totale"], 2)
            r["var_pct"] = round(r["var"] / prec["totale"] * 100, 1) if prec["totale"] else None
            if r["media"] is not None and prec["media"]:
                r["var_media"] = round(r["media"] - prec["media"], 2)
                r["var_media_pct"] = round(r["var_media"] / prec["media"] * 100, 1)
            if len(mesi) < 12 and mesi:
                pp = [p for p in punti if p["anno"] == a - 1 and p["mensilita"] in ("Mensile", "Altra") and p["mese"] in mesi]
                tp = sum(p["netto"] for p in pp)
                if pp and tp:
                    r["var_pari"] = round(tm - tp, 2)
                    r["var_pari_pct"] = round(r["var_pari"] / tp * 100, 1)
        out.append(r)
    return out


def _ca_grafico_buste(docs):
    punti = ca_serie_buste(docs)
    if len(punti) < 2:
        st.info("Per il grafico servono almeno due buste paga con mese e netto. Archiviane altre (o inseriscile a mano) e comparirà.")
        return
    try:
        import pandas as pd
    except Exception:
        st.warning("Il grafico non è disponibile su questo dispositivo.")
        return
    st.markdown("**💼 Netto in busta, mese per mese e anno per anno** (compresi 13ª, 14ª e voci aggiunte a mano)")
    anni = sorted({p["anno"] for p in punti})
    mesi_df = pd.DataFrame({str(a): [round(sum(p["netto"] + p["extra"] for p in punti if p["anno"] == a and p["mese"] == m), 2) for m in range(1, 13)] for a in anni}, index=_CA_MESI_ABBR)
    st.bar_chart(mesi_df, stack=False, height=260)
    tab = ca_riepilogo_buste(punti)
    comp = pd.DataFrame({"Mensilità": [r["mensili"] for r in tab], "13ª": [r["t13"] for r in tab], "14ª": [r["t14"] for r in tab], "Voci a mano": [r["extra"] for r in tab]}, index=[str(r["anno"]) for r in tab])
    st.markdown("**Com'è fatto ogni anno**")
    st.bar_chart(comp, height=230)
    with st.expander("🔍 Differenze fra gli anni: quanto è aumentato (o diminuito) lo stipendio"):
        for r in reversed(tab):
            st.markdown(f"**{r['anno']}** · totale netto € {ca_importo_fmt(r['totale'])}" + (f" · media mensile € {ca_importo_fmt(r['media'])}" if r["media"] else "")
                        + (f" (mesi: {', '.join(_CA_MESI_ABBR[m - 1] for m in r['mesi'])})" if 0 < len(r["mesi"]) < 12 else ""))
            st.caption(f"mensilità € {ca_importo_fmt(r['mensili'])}" + (f" · 13ª € {ca_importo_fmt(r['t13'])}" if r["t13"] else "") + (f" · 14ª € {ca_importo_fmt(r['t14'])}" if r["t14"] else "") + (f" · voci a mano € {ca_importo_fmt(r['extra'])}" if r["extra"] else ""))
            if r["var"] is not None:
                if r["var_pari"] is not None:
                    st.markdown(f"&nbsp;&nbsp;↳ **a parità di mesi** (stessi mesi del {r['anno'] - 1}, solo mensilità): " + _ca_fmt_var(r["var_pari"], r["var_pari_pct"]))
                    st.caption("Il totale dell'anno non è confrontabile finché l'anno non è finito.")
                else:
                    st.markdown(f"&nbsp;&nbsp;↳ rispetto al {r['anno'] - 1}: " + _ca_fmt_var(r["var"], r["var_pct"]))
                if r["var_media"] is not None:
                    st.markdown(f"&nbsp;&nbsp;↳ **media mensile** rispetto al {r['anno'] - 1}: " + _ca_fmt_var(r["var_media"], r["var_media_pct"]))


def _ca_sezione_buste(enti, docs, nomi):
    """La cartella «Buste paga»: per anno, mese per mese in ordine cronologico, con il grafico."""
    tutte = [d for lista in enti.values() for d in lista]
    apri_g = st.session_state.get("ca_graf_Buste paga", False)
    if st.button("🙈 Chiudi il grafico" if apri_g else "📈 Andamento", key="ca_grb_Buste paga", width="content"):
        st.session_state["ca_graf_Buste paga"] = not apri_g
        st.rerun()
    if apri_g:
        _ca_grafico_buste(docs)
    def chiave(d):
        return (str(d.get("competenza") or d.get("data_doc") or "")[:7], {"Mensile": 0, "Altra": 1, "13ª mensilità": 2, "14ª mensilità": 3}.get(d.get("mensilita"), 0))
    per_anno = {}
    for d in tutte:
        per_anno.setdefault(chiave(d)[0][:4] or "senza data", []).append(d)
    for anno in sorted(per_anno, reverse=True):
        lista = sorted(per_anno[anno], key=chiave)
        tot = sum((ca_num(x.get("netto")) or 0) + sum(ca_num((v_ or {}).get("importo")) or 0 for v_ in (x.get("voci") or [])) for x in lista)
        with st.expander(f"📅 {anno} · {len(lista)} buste" + (f" · netto € {ca_importo_fmt(round(tot, 2))}" if tot else ""), expanded=(anno == max(per_anno))):
            for d in lista:
                _ca_riga_documento(d, nomi, "bp", docs)


def _ca_busta_a_mano():
    with st.expander("✍️ Inserisci a mano una busta paga o una voce"):
        with st.form("ca_form_busta_mano", border=False):
            c1, c2 = st.columns(2)
            mese = c1.selectbox("Mese di competenza", list(range(1, 13)), index=oggi().month - 1, format_func=lambda m_: _CA_MESI_NOMI_IT[m_ - 1].capitalize())
            anno = c2.number_input("Anno", min_value=1990, max_value=2100, value=oggi().year, step=1)
            mens = st.selectbox("Che busta è", ["Mensile", "13ª mensilità", "14ª mensilità", "Altra"])
            ente = st.text_input("Datore di lavoro (facoltativo)")
            c3, c4, c5 = st.columns(3)
            netto, lordo, tratt = c3.text_input("Netto (€)"), c4.text_input("Lordo (€)"), c5.text_input("Trattenute (€)")
            voci_t = st.text_area("Voci aggiunte (una per riga: descrizione = importo)", height=80, placeholder="Premio produzione = 150,00")
            ok = st.form_submit_button("💾 Salva la busta paga", type="primary", width="stretch")
        if ok:
            if not (_ca_importo_da_testo(netto) or _ca_voci_da_testo(voci_t)):
                st.error("Scrivi almeno il netto o una voce con il suo importo.")
            else:
                val = {"competenza": f"{int(anno):04d}-{int(mese):02d}", "mensilita": mens, "ente": ente, "netto": _ca_importo_da_testo(netto), "lordo": _ca_importo_da_testo(lordo),
                       "trattenute": _ca_importo_da_testo(tratt), "voci": _ca_voci_da_testo(voci_t), "data_doc": date(int(anno), int(mese), 1).isoformat()}
                _ca_salva(lambda cc: ca_aggiungi_busta_a_mano(cc, val, (st.session_state.get("sess") or {}).get("nome", ""), _ca_ora()), "Casa: busta paga inserita a mano")
                st.session_state["messaggio"] = "✅ Busta paga salvata."
                st.rerun()


def _ca_val_da_ric(ric, **extra):
    """I dati di una lettura, nella forma del modulo (per archiviare in un tocco)."""
    # i dati dedotti solo dal NOME DEL FILE (per esempio «pagato.jpg» → azienda «Pagato») non si fidano: si lasciano vuoti, e una ricevuta prende l'azienda dalla sua bolletta
    v = {k: ("" if ((ric["campi"].get(k) or {}).get("fonte") == "nome del file" and (ric["campi"].get(k) or {}).get("affidabilita") == "bassa") else (ric["campi"].get(k) or {}).get("valore", "")) for k in _CAMPI_DOC}
    v.update({"bene_id": "", "link": "", "note": "", "titolo": ""})
    v["tipo"] = v.get("tipo") or "Ricevuta di pagamento"
    v["categoria"] = v.get("categoria") or "Altro"
    v.update(extra)
    return v


def _ca_correggi_bene(cc, v):
    """Toglie da v le correzioni del bene e le applica al bene collegato (solo le caselle scritte)."""
    corr = {k: x for k, x in (v.pop("bene_correzione", None) or {}).items() if x}
    if not corr or not v.get("bene_id") or v["bene_id"] == "__nuovo__":
        return corr
    b_ = next((x for x in cc.get("beni", []) if x.get("id") == v["bene_id"]), None)
    if b_ is not None:
        b_.update(corr)
    return corr


def _ca_archivia(sorgente, sha, ric, bozza, val, n):
    """Archivia il documento (originale intatto + dati letti + classificazione + conferma). Ritorna il messaggio da mostrare. Se il file viene dalla posta è già nell'archivio: non si ricopia."""
    nid = sorgente.get("file_id") or uuid.uuid4().hex[:12]
    if not sorgente.get("file_id"):
        _ca_scrivi_file(nid, sorgente["nome"], sorgente["mime"], sorgente["dati"])                   # 1) l'originale, intatto
    ora, utente = _ca_ora(), (st.session_state.get("sess") or {}).get("nome", "")
    rif = {"id": nid, "nome": sorgente["nome"], "mime": sorgente["mime"], "sha256": sha, "dimensione": len(sorgente["dati"]), **({"ridotta": True} if sorgente.get("ridotta") else {})}
    proposta = {k: (ric["campi"].get(k) or {}).get("valore", "") for k in ("tipo", "categoria", "sottocategoria")}
    proposta["bene_id"] = (bozza or {}).get("bene") or ""

    def _fn(cc, val=val, ora=ora, utente=utente, rif=rif, proposta=proposta, ric=ric, sorg=sorgente):
        v = dict(val)
        if (bozza or {}).get("posto_scelto"):
            v["posto_scelto"] = "si"
        corr = _ca_correggi_bene(cc, v)
        if v.get("bene_id") == "__nuovo__":                                                          # nuovo bene dai dati confermati
            nb = ca_nuovo_bene(cc, {"nome": corr.get("nome") or " ".join(x for x in (v["sottocategoria"], v["marca"], v["modello"]) if x) or v["titolo"] or "Nuovo bene", "categoria": v["categoria"],
                                    "sottocategoria": v["sottocategoria"], "marca": corr.get("marca") or v["marca"], "modello": corr.get("modello") or v["modello"], "seriale": v["seriale"]}, ora)
            v["bene_id"] = nb["id"]
        v["link"] = v.get("link") or sorg.get("link", "")
        ca_aggiungi_documento(cc, rif, ric, proposta, v, utente, ora)
    _ca_salva(_fn, "Casa: documento archiviato")
    if sorgente.get("posta_id") and "_ca_posta_togli" in globals():
        _ca_posta_togli(sorgente["posta_id"], cancella_file=False)
    man_id = st.session_state.pop("ca_per_manutenzione", None)
    if man_id:                                                                    # la fattura dell'intervento: resta dentro il bene e si lega alla manutenzione
        def _lega(cc, man_id=man_id, did=None):
            m_ = next((x for x in cc.get("manutenzioni", []) if x.get("id") == man_id), None)
            d_ = next((x for x in cc.get("documenti", []) if (x.get("file") or {}).get("id") == nid), None)
            if m_ is not None and d_ is not None:
                m_["documento_id"] = d_["id"]
                d_["manutenzione_id"] = man_id
                if m_.get("bene_id"):
                    d_["bene_id"] = m_["bene_id"]
        _ca_salva(_lega, "Casa: fattura collegata alla manutenzione")
    st.session_state.pop("ca_per_bolletta", None)
    st.session_state["ca_giro"] = n + 1
    for k in ("ca_bozza", "ca_bozza_in"):
        st.session_state.pop(k, None)
    return (f"✅ Documento archiviato in «{val.get('argomento') or 'Altro'}»" + (f" › «{val['ente']}»" if val.get("ente") else "")
            + (" e collegato alla sua bolletta" if val.get("collegato_a") else "") + ", con il file originale: lo ritrovi nella scheda Documenti.")


def _ca_pannello_caricamento(n, multi=True):
    """Tutti i modi per portare un file nell'app: 📷 Scatta foto, 🖼️ Dalla galleria, 📚 Più file, 📎 Il PDF o il file (pulsante arancione), 🔗 da un link. Ritorna il file arrivato (o None)."""
    chiave_f = f"cadoc{n}"
    if "_fa_assicura_fotocamera" in globals():                                  # la fotocamera posteriore è la stessa di Salute e della dispensa
        try:
            _fa_assicura_fotocamera()
        except Exception:
            pass
    st.markdown(_CA_CSS_FOTO, unsafe_allow_html=True)
    st.markdown("**📷 Fotografa il documento** — la copertina o la pagina con i dati dell'apparecchio")
    with st.container(key="azioni_foto_" + chiave_f):
        c_cam, c_gal = st.columns(2, gap="small")
        c_cam.button("📷 Scatta foto", key=f"scatta_{chiave_f}", width="stretch")
        c_gal.button("🖼️ Dalla galleria", key=f"galleria_{chiave_f}", width="stretch")
    with st.container(key="nascosti_" + chiave_f):
        f_cam = st.file_uploader("camera", type=_CA_TIPI_FOTO, key=f"fotocam_{chiave_f}")
        f_gal = st.file_uploader("galleria", type=_CA_TIPI_FOTO, key=f"fotogal_{chiave_f}")
        f_pdfx = st.file_uploader("canale2", key=f"fotopdf_{chiave_f}")                    # riserva del pulsante arancione: accetta qualsiasi file
    st.markdown("**📄 Oppure carica un PDF o un file già nel telefono**")
    _ca_avvia_trasferimento()
    ack_t, err_t = _ca_trasf_ricevi()
    if f_pdfx is not None:                                                                     # il file è arrivato dal canale 2: lo si dice alla pagina
        ack_t = _html_ca.escape(f"upl:{f_pdfx.name}:{f_pdfx.size}", quote=True)
    with st.container(key="ca_ricezione"):
        st.text_input("ca-pdf-trasf", key="ca_trasf_in", label_visibility="collapsed")
    if multi:
        st.markdown("<div class='ca-pdf-btn' role='button' tabindex='0' data-ca-pdf='multi' style='background:linear-gradient(135deg,#8e24aa,#5e35b1);box-shadow:0 5px 0 rgba(60,20,110,.35);margin-bottom:8px'>"
                    "📚 Scegli PIÙ file insieme</div>", unsafe_allow_html=True)
    st.markdown("<div class='ca-pdf-btn' role='button' tabindex='0' data-ca-pdf='1'>📎 Scegli il PDF o il file</div>"
                f"<div class='ca-pdf-stato' data-ca-stato='1'>{'⚠️ ' + err_t if err_t else ('✅ File ricevuto.' if (ack_t.endswith(':fine') or ack_t.startswith('upl:')) else 'Tocca il pulsante arancione e scegli il file: lo vedi tutto, anche se ha un nome strano.')}</div>"
                f"<span data-ca-ack='{ack_t}' style='display:none'></span>", unsafe_allow_html=True)
    st.caption("📸 **Metodo sicuro per un PDF:** aprilo, fai uno **screenshot** di una pagina (o fotografalo) e usa **«🖼️ Dalla galleria»**: la foto viene letta come il documento.")
    st.markdown("<pre data-ca-log='1' style='display:none'></pre>", unsafe_allow_html=True)                  # il pulsante arancione ci scrive dentro (nascosto)
    f_soc = up_pdf = None
    up = _ca_ultimo_file({"cam": f_cam, "gal": f_gal, "soc": f_soc, "pdf": up_pdf, "x": f_pdfx}, chiave_f)
    with st.expander("🔗 …oppure prendi il manuale da un link"):
        st.caption("Va bene anche il link di **Google Drive** o **Dropbox**. Attenzione: perché funzioni il file deve essere condiviso con «chiunque abbia il link»: dopo averlo caricato qui, **togli la condivisione**.")
        url = st.text_input("Indirizzo del PDF", key=f"ca_url_{n}", placeholder="https://…/manuale.pdf")
        if st.button("⬇ Scarica e leggi", key=f"ca_url_btn_{n}") and url.strip():
            if "_fa_scarica_pdf" in globals():
                with st.spinner("Scarico il PDF…"):
                    f, errore = _fa_scarica_pdf(_ca_url_diretto(url.strip()), "Manuale")
                if f is None:
                    st.error("Non riesco: " + str(errore))
                else:
                    st.session_state["ca_bozza_in"] = {"nome": f.name, "mime": "application/pdf", "dati": f.getvalue() if hasattr(f, "getvalue") else f.dati, "link": url.strip()}
                    st.rerun()
    return up


def _ca_flusso_documento(c, beni, n, up, bol_att=None, man_att=None, lavoro=False, finestra=False):
    """Il documento aperto. Con finestra=True si apre IN SOVRAIMPRESSIONE (non in fondo alla pagina da andare a cercare); se la chiudi con la X puoi riaprirla dal pulsante."""
    if not finestra:
        return _ca_flusso_documento_corpo(c, beni, n, up, bol_att, man_att, lavoro, False)
    sorgente = None
    if up is not None:
        sorgente = {"nome": up.name, "dati": up.getvalue()}
    elif st.session_state.get("ca_bozza_in"):
        sorgente = st.session_state["ca_bozza_in"]
    if not sorgente:
        st.session_state.pop("ca_fin_chiave", None)
        return
    chiave = f"{n}:{sorgente.get('nome')}:{len(sorgente.get('dati') or b'')}"
    titolo = "💶 Busta paga letta: controlla e conferma" if lavoro else "📖 Documento letto: controlla e conferma"

    def _apri():
        def _finestra():
            _ca_flusso_documento_corpo(c, beni, n, up, bol_att, man_att, lavoro, True)
        try:
            st.dialog(titolo, width="large")(_finestra)()
        except TypeError:
            st.dialog(titolo)(_finestra)()
    resta = st.session_state.pop("ca_fin_resta", False)                                        # un pulsante ha chiesto di (ri)aprirla: «🔗 Allega…», «📖 Leggi e archivia»…
    if st.session_state.get("ca_fin_chiave") != chiave or resta:
        st.session_state["ca_fin_chiave"] = chiave                                              # si apre da sola una volta per ogni file
        _apri()
    else:
        st.info(f"📖 C'è un documento aperto: «{_ca_testo(sorgente.get('nome'))}». Se hai chiuso la finestra, riaprila.")
        r1, r2 = st.columns(2, gap="small")
        if r1.button("📖 Riapri il pannello", key=f"ca_fin_riapri_{n}", type="primary", width="stretch"):
            _apri()
        if r2.button("✖ Scarta il documento", key=f"ca_fin_scarta_{n}", width="stretch"):
            for k_ in ("ca_bozza", "ca_bozza_in"):
                st.session_state.pop(k_, None)
            st.session_state["ca_giro"] = n + 1
            st.rerun()


def _ca_flusso_documento_corpo(c, beni, n, up, bol_att=None, man_att=None, lavoro=False, finestra=False):
    """Il documento aperto: lo leggo, avviso se c'è già, propongo i dati e archivio dopo la tua conferma. lavoro=True: è una busta paga (nessuna proposta di bollette, legge i campi della busta). finestra=True: si disegna dentro una finestra in sovraimpressione."""
    sorgente = None
    if up is not None:
        _dati_up = up.getvalue()
        sorgente = {"nome": up.name, "mime": _ca_mime(up.name, up.type, _dati_up), "dati": _dati_up, "link": ""}
    elif st.session_state.get("ca_bozza_in"):
        sorgente = st.session_state["ca_bozza_in"]
    if sorgente:
        if not finestra:
            st.markdown("<div id='ca-doc-aperto'></div>", unsafe_allow_html=True)
            st.markdown(f"#### 📖 Documento aperto: {_ca_testo(sorgente.get('nome'))}")
            _ca_scorri_a("ca-doc-aperto", f"{sorgente.get('nome')}{len(sorgente.get('dati') or b'')}")
        else:
            st.caption(f"📄 {_ca_testo(sorgente.get('nome'))}")
        if sorgente["mime"] in _CA_MIME and sorgente["mime"].startswith("image/") and len(sorgente["dati"]) > _CA_MAX_BYTE and not sorgente.get("ridotta"):
            rid = _ca_riduci_foto(sorgente["nome"], sorgente["dati"])
            if rid:
                sorgente = dict(sorgente, nome=rid[0], mime="image/jpeg", dati=rid[1], ridotta=True)
                st.info("📷 La foto era molto grande: l'ho **ridotta** per poterla archiviare. Il testo si legge lo stesso.")
        elif sorgente["mime"] in _CA_MIME and sorgente.get("ridotta"):
            st.info("📷 La foto era molto grande: l'ho **ridotta** per poterla archiviare. Il testo si legge lo stesso.")
        if sorgente["mime"] not in _CA_MIME:
            st.error(f"Questo tipo di file non è ammesso: carica un PDF o una foto (JPG, PNG, WebP). Il file «{sorgente['nome']}» risulta di tipo «{sorgente['mime']}».")
        elif len(sorgente["dati"]) > _CA_MAX_BYTE:
            st.error("Il file è troppo grande (massimo 8 MB). Per i manuali più grandi usa il link al sito del produttore.")
        else:
            sha = _ca_sha(sorgente["dati"])
            bozza = st.session_state.get("ca_bozza")
            if not bozza or bozza.get("sha") != sha:
                with st.spinner("Leggo il documento…"):
                    testo, info = ca_estrai_testo(sorgente["nome"], sorgente["mime"], sorgente["dati"])
                    ric = ca_riconosci(sorgente["nome"], sorgente["mime"], sorgente["dati"], testo, info)
                    modo_l = lavoro if isinstance(lavoro, str) else "busta"
                    if lavoro and modo_l == "cu" and testo:                              # sezione Lavoro → Certificazione Unica
                        cu_ = ca_leggi_cu(testo, info.get("testo_p1") or "", "", forza=True, parole=ca_parole_posizionate(sorgente["nome"], sorgente["mime"], sorgente["dati"], pagine=4))
                        for k_, v_ in cu_["campi"].items():
                            ric["campi"][k_] = v_
                        ric["campi"]["tipo"] = {"valore": "Certificazione Unica (CU)", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                        ric["campi"]["argomento"] = {"valore": "Certificazioni Uniche", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                    elif lavoro and modo_l == "inps":                                     # sezione Lavoro → documento dell'INPS
                        ric["campi"]["tipo"] = {"valore": "Documento INPS", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                        ric["campi"]["argomento"] = {"valore": "INPS", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                        ric["campi"]["ente"] = {"valore": "INPS", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                    if lavoro and modo_l == "busta" and testo:                           # sezione Lavoro: è una busta paga
                        bp = ca_leggi_busta(testo, info.get("testo_p1") or "", "", forza=True, parole=ca_parole_posizionate(sorgente["nome"], sorgente["mime"], sorgente["dati"]))
                        for k_, v_ in bp["campi"].items():
                            ric["campi"][k_] = v_
                        ente_r = (ric["campi"].get("ente") or {}).get("valore")
                        if ente_r:                                                           # lo stesso datore di lavoro si scrive sempre allo stesso modo (come nelle buste già archiviate)
                            chiave_e = re.sub(r"[^a-z0-9]", "", _ca_norm(ente_r))
                            for x_ in c.get("documenti", []):
                                k_x = re.sub(r"[^a-z0-9]", "", _ca_norm(x_.get("ente") or ""))
                                if x_.get("tipo") in _CA_TIPI_LAVORO and k_x and (k_x == chiave_e or (min(len(k_x), len(chiave_e)) >= 12 and (k_x.startswith(chiave_e) or chiave_e.startswith(k_x)))):
                                    ric["campi"]["ente"]["valore"] = x_["ente"]
                                    break
                        ric["campi"]["tipo"] = {"valore": "Busta paga", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                        ric["campi"]["argomento"] = {"valore": "Buste paga", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                    elif lavoro and modo_l == "busta":
                        ric["campi"]["tipo"] = {"valore": "Busta paga", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                        ric["campi"]["argomento"] = {"valore": "Buste paga", "affidabilita": "alta", "fonte": "sezione Lavoro"}
                    ai = ca_ai_classifica(testo, ric, sorgente) if not lavoro else None
                    if ai:                                                              # l'IA completa i dati che mancano e corregge quelli poco sicuri
                        fonte_ai = ai.pop("_fonte", "assistente intelligente")
                        for k, v in ai.items():
                            if k not in CA_AI_CAMPI or not v:
                                continue
                            if k == "tipo" and v not in CA_TIPI or k == "argomento" and v not in CA_ARGOMENTI:
                                continue
                            att = ric["campi"].get(k) or {}
                            if not att.get("valore") or att.get("affidabilita") == "bassa":
                                ric["campi"][k] = {"valore": v, "affidabilita": "media", "fonte": fonte_ai}
                            elif str(att.get("valore")).strip().lower() == str(v).strip().lower():
                                ric["campi"][k] = dict(att, affidabilita="alta")      # lettura e IA concordano
                    if not lavoro:
                        ca_sistema_posto(ric["campi"], c.get("posti_enti"), testo)          # regole dell'ente (tue e conosciute) e controllo «fattura senza importo»
                    bene_id, punti, motivi = ca_proponi_bene(beni, ric["campi"])
                    bol_id, motivi_b = ca_proponi_bolletta(c.get("documenti", []), ric["campi"]) if (ric["campi"].get("tipo") or {}).get("valore") == "Ricevuta di pagamento" else (None, [])
                bozza = {"sha": sha, "ric": ric, "bene": bene_id, "motivi": motivi, "bolletta": bol_id, "motivi_b": motivi_b}
                st.session_state["ca_bozza"] = bozza
            ric = bozza["ric"]
            if ric["info"].get("scansione"):
                st.warning("Questo PDF è una **scansione** (immagini senza testo): non riesco a leggerlo da solo. Compila tu i dati qui sotto, oppure carica una foto di una pagina con i dati.")
            elif not ric["testo_ok"]:
                st.info("Non sono riuscito a leggere testo dal file: controlla e completa tu i dati qui sotto.")
            else:
                st.success("Ho letto il documento. I pallini mostrano quanto sono sicuro: 🟢 alta, 🟡 media, 🟠 bassa. **Controlla e correggi** quello che serve.")
                if ric["info"].get("ocr_pdf"):
                    st.caption("📷 Questo PDF era una **scansione**: l'ho letto come una foto (solo le prime pagine). Lettere e numeri possono essere sbagliati, soprattutto **modello e numero di serie**: controllali.")
            if sorgente["mime"].startswith("image/"):
                st.image(sorgente["dati"], width=240)
            # ---- è già stato archiviato? Se sembra di sì, si avvisa PRIMA di salvare
            doppi = ca_trova_doppioni(c.get("documenti", []), ric, sha)
            if doppi and not st.session_state.get(f"ca_dup_ok_{n}"):
                st.warning("⚠️ **Controlla: forse questo documento c'è già.**")
                for dd, motivi_d, forza_d in doppi[:3]:
                    st.markdown(f"<div class='ca-card'><b>📄 {_ca_testo(dd.get('titolo'))}</b><br><span style='font-size:.88rem'>{' · '.join(motivi_d)}"
                                + (f" · archiviato il {_ca_data_it(str(dd.get('creato_il') or '')[:10])}" if dd.get("creato_il") else "") + "</span></div>", unsafe_allow_html=True)
                q1, q2, q3 = st.columns(3, gap="small")
                if q1.button("📥 Archivia lo stesso", key=f"ca_dup_si_{n}", width="stretch"):
                    st.session_state[f"ca_dup_ok_{n}"] = True
                    _ca_ridisegna_finestra()
                if q2.button("✏️ Apri quello già presente", key=f"ca_dup_apri_{n}", width="stretch"):
                    st.session_state["ca_correggi"] = doppi[0][0]["id"]
                    for k_ in ("ca_bozza", "ca_bozza_in"):
                        st.session_state.pop(k_, None)
                    st.session_state["ca_giro"] = n + 1
                    st.rerun()
                if q3.button("✖ Non archiviare", key=f"ca_dup_no_{n}", width="stretch"):
                    if sorgente.get("posta_id") and "_ca_posta_togli" in globals():
                        _ca_posta_togli(sorgente["posta_id"], cancella_file=True)
                    for k_ in ("ca_bozza", "ca_bozza_in"):
                        st.session_state.pop(k_, None)
                    st.session_state["ca_giro"] = n + 1
                    st.rerun()
            # ---- prova di pagamento (ricevuta, bonifico, screenshot dell'app del fornitore): si propone subito a quale bolletta collegarla
            docs_c = c.get("documenti", [])
            tipo_ric = (ric["campi"].get("tipo") or {}).get("valore", "")
            bloccato = bool(doppi) and not st.session_state.get(f"ca_dup_ok_{n}")
            senza_rif = not ((ric["campi"].get("importo") or {}).get("valore") or (ric["campi"].get("numero_doc") or {}).get("valore")
                             or (ric["campi"].get("tipo") or {}).get("valore") not in ("", None, "Altro"))
            allega = (not lavoro) and (bool(st.session_state.get(f"ca_allega_{n}")) or (senza_rif and bool(docs_c) and not st.session_state.get(f"ca_allega_off_{n}") and not man_att)) and not bloccato
            if allega:
                _ca_scelta_allega(sorgente, sha, ric, bozza, n, docs_c)
            elif not bloccato and docs_c and not lavoro:
                if st.button("🔗 Allega a una fattura già inserita", key=f"ca_allega_apri_{n}", width="stretch", help="Cerchi la fattura per nome dell'ente e le allegli questo file come ricevuta di pagamento."):
                    st.session_state[f"ca_allega_{n}"] = True
                    st.session_state.pop(f"ca_allega_off_{n}", None)
                    _ca_ridisegna_finestra()
            cand = ca_candidate_bollette(docs_c, ric["campi"])
            esatte = [x for x in cand if x["esatto"]]
            # ---- non so dove metterlo? Te lo chiedo (17/12/2026: niente più documenti buttati in «Altro» o letti come fattura a caso)
            chiede = ((not lavoro) and (not bloccato) and (not allega) and (not man_att) and not bozza.get("posto_scelto") and ca_posto_dubbio(ric["campi"])
                      and not (tipo_ric == "Ricevuta di pagamento" and (bol_att or esatte)))
            if chiede:
                chiede = not _ca_chiedi_posto(ric, bozza, n)
                tipo_ric = (ric["campi"].get("tipo") or {}).get("valore", "")
            elif st.session_state.get(f"ca_dove_fatto_{n}") and bozza.get("posto_scelto"):
                _sc = st.session_state[f"ca_dove_fatto_{n}"]
                st.success(f"📂 Lo metto in {_CA_ICONE_ARG.get(_sc, '')} **{_sc}**. Controlla e conferma qui sotto.")
            rapido = (not chiede) and (not lavoro) and (not bloccato) and (not allega) and bool(cand or bol_att) and (tipo_ric == "Ricevuta di pagamento" or bool(bol_att) or (bool(esatte) and tipo_ric in ("", "Altro"))) and not st.session_state.get(f"ca_scelgo_io_{n}") and not man_att
            if rapido:
                imp_r = (ric["campi"].get("importo") or {}).get("valore", "")
                dat_r = (ric["campi"].get("data_doc") or {}).get("valore", "")
                st.markdown("#### 💶 Sembra la prova di un pagamento" + (f": € {ca_importo_fmt(imp_r)}" if imp_r else "") + (f", del {_ca_data_it(dat_r)}" if dat_r else ""))
                if esatte:
                    st.success(f"Ho trovato {len(esatte)} {'bolletta' if len(esatte) == 1 else 'bollette'} non pagat{'a' if len(esatte) == 1 else 'e'} con lo stesso importo" + (": è questa?" if len(esatte) == 1 else ": quale è?"))
                else:
                    st.info("Non trovo una bolletta con questo importo. Scegli tu a quale collegarla, oppure archiviala da sola.")
                bmap = {b_["id"]: b_ for b_ in docs_c}
                ordine_o = [x["id"] for x in esatte] + [x["id"] for x in cand if not x["esatto"]][:8]
                if bol_att:                                                                # si sta aggiungendo la ricevuta di QUESTA bolletta: è la prima scelta
                    ordine_o = [bol_att["id"]] + [i for i in ordine_o if i != bol_att["id"]]
                def _et(i):
                    if i == "__nessuna__":
                        return "— Nessuna di queste: la archivio da sola —"
                    b_ = bmap[i]
                    return f"{_CA_ICONE_ARG.get(_ca_argomento_di(b_), '')} {_ca_etichetta_bolletta(b_)}" + (" ✅ stesso importo" if i in [x['id'] for x in esatte] else "") + (" · quella che hai scelto" if bol_att and i == bol_att["id"] else "")
                scelta = st.radio("A quale bolletta la collego?", ordine_o + ["__nessuna__"], format_func=_et, key=f"ca_q_scelta_{n}")
                q1, q2 = st.columns(2, gap="small")
                if q1.button("✅ Collega e archivia" if scelta != "__nessuna__" else "📥 Archivia da sola", key=f"ca_q_ok_{n}", type="primary", width="stretch"):
                    try:
                        st.session_state["messaggio"] = _ca_archivia(sorgente, sha, ric, bozza, _ca_val_da_ric(ric, collegato_a="" if scelta == "__nessuna__" else scelta), n)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Non sono riuscito a salvare: {e}")
                if q2.button("✋ Scelgo io (modulo completo)", key=f"ca_q_io_{n}", width="stretch"):
                    st.session_state[f"ca_scelgo_io_{n}"] = True
                    _ca_ridisegna_finestra()
                if st.button("✖ Scarta", key="ca_scarta_q", width="stretch"):
                    if sorgente.get("posta_id") and "_ca_posta_togli" in globals():
                        _ca_posta_togli(sorgente["posta_id"], cancella_file=True)
                    st.session_state["ca_giro"] = n + 1
                    for k in ("ca_bozza", "ca_bozza_in"):
                        st.session_state.pop(k, None)
                    st.rerun()
            elif not bloccato and not allega and not chiede:
                if lavoro and "_lv_form_documento" in globals():
                    ok, val = _lv_form_documento("ca_form_nuovo", None, ric, lavoro if isinstance(lavoro, str) else "busta")
                else:
                    ok, val = _ca_form_documento("ca_form_nuovo", None, beni, ric, bozza.get("bene"), bozza.get("motivi"), docs_c, bozza.get("bolletta"), bozza.get("motivi_b"))
                c1, c2 = st.columns(2)
                if c2.button("✖ Scarta", key="ca_scarta", width="stretch"):
                    if sorgente.get("posta_id") and "_ca_posta_togli" in globals():
                        _ca_posta_togli(sorgente["posta_id"], cancella_file=True)
                    st.session_state["ca_giro"] = n + 1
                    for k in ("ca_bozza", "ca_bozza_in"):
                        st.session_state.pop(k, None)
                    st.rerun()
                if ok:
                    try:
                        if not lavoro:
                            val["posto_scelto"] = "si"                                   # l'hai visto e confermato tu: resta dove l'hai messo
                        st.session_state["messaggio"] = _ca_archivia(sorgente, sha, ric, bozza, val, n)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Non sono riuscito a salvare: {e}")


def _ca_chiedi_posto(ric, bozza, n):
    """«🤔 Dove lo metto?»: quando la lettura (e l'IA) non sono sicure, scegli tu tipo e posto. Ritorna True appena hai scelto (e il resto continua sotto)."""
    campi = ric["campi"]
    g = lambda k: (campi.get(k) or {}).get("valore", "") if isinstance(campi.get(k), dict) else ""
    st.markdown("#### 🤔 Dove lo metto?")
    capito = " · ".join(x for x in ((f"sembra «{g('tipo')}»" if g("tipo") else ""), (f"emesso da «{g('ente')}»" if g("ente") else ""),
                                    (f"€ {ca_importo_fmt(g('importo'))}" if g("importo") else "")) if x)
    st.warning("Non sono sicuro di che documento sia o di dove vada, quindi **scegli tu**." + (f" Ho capito: {_ca_testo(capito)}." if capito else ""))
    tipi = [t for t in CA_TIPI if t not in _CA_TIPI_LAVORO]
    t0 = g("tipo") if g("tipo") in tipi else "Lettera o comunicazione"
    tipo = st.selectbox("Che documento è", tipi, index=tipi.index(t0), key=f"ca_dove_tipo_{n}")
    ente = g("ente")
    ricorda = st.checkbox(f"📌 Ricorda: i documenti di «{ente}» mettili sempre lì", value=True, key=f"ca_dove_ric_{n}") if ente else False
    st.markdown("**Tocca dove va:**")
    args = [a for a in CA_ARGOMENTI if a != "Buste paga"]
    scelto = None
    with st.container(key=f"ca_dove_griglia_{n}"):
        for i in range(0, len(args), 2):
            cols = st.columns(2, gap="small")
            for col, a in zip(cols, args[i:i + 2]):
                if col.button(f"{_CA_ICONE_ARG.get(a, '')} {a}", key=f"ca_dove_{n}_{args.index(a)}", width="stretch", type="primary" if a == g("argomento") else "secondary"):
                    scelto = a
    if not scelto:
        return False
    campi["argomento"] = {"valore": scelto, "affidabilita": "alta", "fonte": "scelto da te"}
    campi["tipo"] = {"valore": tipo, "affidabilita": "alta", "fonte": "scelto da te"}
    bozza["posto_scelto"] = True
    st.session_state["ca_bozza"] = bozza
    if ricorda and ente:
        _ca_salva(lambda cc, k=ca_chiave_ente(ente), a=scelto: cc.setdefault("posti_enti", {}).__setitem__(k, a), "Casa: ricordato dove vanno i documenti di un ente")
    st.session_state[f"ca_dove_fatto_{n}"] = scelto
    _ca_ridisegna_finestra()                                                    # la domanda sparisce: resta il modulo già compilato con la tua scelta
    return True


def _ca_correzione(c, beni):
    """Il modulo «✏️ Modifica» di un documento (compare quando tocchi Correggi su una scheda). Serve a Casa e a Lavoro."""
    # ---- correzione e cancellazione
    cid = st.session_state.get("ca_correggi")
    if cid:
        _giro_c = st.session_state.get("_tabs_giro", 0)
        if st.session_state.get("_ca_corr_giro") == _giro_c:
            return                                                  # già disegnato in questo ridisegno (due volte darebbe errore: stessi campi)
        st.session_state["_ca_corr_giro"] = _giro_c
    if cid:
        d = next((x for x in c.get("documenti", []) if x["id"] == cid), None)
        if d:
            st.markdown(f"##### ✏️ Modifica: {_ca_testo(d.get('titolo'))}")
            if st.button("🔄 Rileggi il file e completa i dati mancanti", key=f"ca_rileggi_{cid}", width="stretch",
                         help="Rilegge il file con il lettore aggiornato e riempie SOLO i campi ancora vuoti: quello che hai già scritto o corretto non si tocca."):
                f_ = d.get("file") or {}
                car = _ca_leggi_file(f_) if f_.get("id") else []
                if not car:
                    st.warning("Il file originale non è disponibile.")
                else:
                    nome_, mime_, dati_ = car[0]
                    testo_, info_ = ca_estrai_testo(nome_, mime_, dati_)
                    ric_ = ca_riconosci(nome_, mime_, dati_, testo_, info_)
                    nuovi = {k: v["valore"] for k, v in ric_["campi"].items() if k in _CAMPI_CONTROLLATI and v.get("valore") and not d.get(k) and not (k == "argomento" and d.get(k) == "Altro")}
                    def _riempi(cc, nuovi=nuovi, cid=cid):
                        x = next((y for y in cc.get("documenti", []) if y.get("id") == cid), None)
                        if x is not None and nuovi:
                            vecchio_auto = ca_titolo_auto(x)
                            x.update(nuovi)
                            if x.get("titolo") in ("", vecchio_auto):
                                x["titolo"] = ca_titolo_auto(x) or x.get("titolo", "")
                    if nuovi:
                        _ca_salva(_riempi, "Casa: dati completati rileggendo il file")
                    st.session_state["messaggio"] = ("🔄 Ho completato: " + ", ".join(nuovi)) if nuovi else "🔄 Ho riletto il file: non c'era niente da aggiungere."
                    st.session_state.pop("ca_correggi", None)
                    st.rerun()
            if d.get("tipo") in _CA_TIPI_LAVORO and "_lv_form_documento" in globals():
                ok, val = _lv_form_documento(f"ca_form_cor_{cid}", d, None, {"Busta paga": "busta", "Certificazione Unica (CU)": "cu", "Documento INPS": "inps"}[d["tipo"]])
            else:
                ok, val = _ca_form_documento(f"ca_form_cor_{cid}", d, beni, bollette=c.get("documenti", []))
            if st.button("Annulla", key="ca_cor_annulla"):
                st.session_state.pop("ca_correggi", None)
                st.rerun()
            if ok:
                try:
                    def _cor(cc, val=dict(val)):
                        if val.get("tipo") not in _CA_TIPI_LAVORO:
                            val["posto_scelto"] = "si"
                        _ca_correggi_bene(cc, val)
                        ca_correggi_documento(cc, cid, val, (st.session_state.get("sess") or {}).get("nome", ""), _ca_ora())
                    _ca_salva(_cor, "Casa: documento corretto")
                    st.session_state.pop("ca_correggi", None)
                    st.rerun()
                except Exception as e:
                    st.error(f"Non sono riuscito a salvare: {e}")


def _ca_tab_manuali(c):
    beni = c.get("beni", [])
    nomi = {b["id"]: b.get("nome", "") for b in beni}
    st.markdown("#### ➕ Archivia un documento: manuale, bolletta, fattura, polizza…")
    st.caption("Carica un **PDF**, una **foto** o una **scansione** (anche un PDF fatto con lo scanner): leggo il documento e ti propongo tipo, apparecchio, marca, modello e numero di serie, "
               "e lo collego al bene giusto. **Il file resta com'è**, e prima di archiviare controlli e confermi tu.")
    n = st.session_state.get("ca_giro", 0)
    per_b = st.session_state.get("ca_per_bolletta")
    bol_att = next((x for x in c.get("documenti", []) if x.get("id") == per_b), None) if per_b else None
    if per_b and not bol_att:
        st.session_state.pop("ca_per_bolletta", None)
    if bol_att:
        st.info(f"📎 Stai aggiungendo la **ricevuta di pagamento** di: {_CA_ICONE_ARG.get(_ca_argomento_di(bol_att), '')} {_ca_etichetta_bolletta(bol_att)}. Carica qui sotto la foto, il PDF o lo screenshot.")
        if st.button("✖ Annulla", key="ca_per_b_no"):
            st.session_state.pop("ca_per_bolletta", None)
            st.rerun()
    per_m = st.session_state.get("ca_per_manutenzione")
    man_att = next((x for x in c.get("manutenzioni", []) if x.get("id") == per_m), None) if per_m else None
    if per_m and not man_att:
        st.session_state.pop("ca_per_manutenzione", None)
    if man_att:
        st.info(f"🔧 Stai aggiungendo la **fattura dell'intervento**: {_ca_data_it(man_att.get('data'))} · {_ca_testo(man_att.get('tipo'))} · {_ca_testo(man_att.get('descrizione'))}. Carica qui sotto il documento: lo collego alla manutenzione e al bene.")
        if st.button("✖ Annulla", key="ca_per_m_no"):
            st.session_state.pop("ca_per_manutenzione", None)
            st.rerun()
    _ca_posta_riquadro(c)
    up = _ca_pannello_caricamento(n)
    _ca_flusso_documento(c, beni, n, up, bol_att, man_att, finestra=True)

    _ca_correzione(c, beni)

    # ---- l'archivio: per ARGOMENTO (Luce, Gas, Acqua…), dentro per ENTE (la compagnia, il negozio, la marca), dentro per DATA
    docs = c.get("documenti", [])
    st.divider()
    if not docs:
        st.info("Non hai ancora archiviato nessun documento. Carica qui sopra il primo: un manuale, una bolletta, una fattura, una polizza…")
        return
    st.markdown(f"#### 📚 I tuoi documenti ({len(docs)})")
    cerca = st.text_input("Cerca", key="ca_cerca", placeholder="ente, numero, importo, data (es. giugno 2026)…", label_visibility="collapsed")
    presenti = [a_ for a_ in CA_ARGOMENTI if any(_ca_argomento_di(d) == a_ for d in docs)]       # (le ricevute collegate contano dentro la loro bolletta)
    f1, f2 = st.columns(2, gap="small")
    farg = f1.selectbox("Argomento", [""] + presenti, format_func=lambda x: "📂 Tutti gli argomenti" if not x else f"{_CA_ICONE_ARG.get(x, '')} {x} ({sum(1 for d in docs if _ca_argomento_di(d) == x)})", key="ca_farg")
    fbene = f2.selectbox("Bene", ["", "__nessuno__"] + [b["id"] for b in beni], format_func=lambda x: "🏠 Tutti i beni" if not x else "non collegati" if x == "__nessuno__" else nomi.get(x, x), key="ca_fbene")
    anni = sorted({(_ca_ordine(d) or "")[:4] for d in docs if (_ca_ordine(d) or "")[:4].isdigit()}, reverse=True)
    fanno = st.selectbox("Anno", [""] + anni, format_func=lambda x: "📅 Tutti gli anni" if not x else x, key="ca_fanno") if len(anni) > 1 else ""
    q = _ca_norm(cerca)
    gruppi = {}
    nascosti_beni = 0
    buste_altrove = 0
    mostra_beni = st.session_state.get("ca_mostra_beni", False)
    for d in docs:
        if farg and _ca_argomento_di(d) != farg:
            continue
        if fanno and not _ca_ordine(d).startswith(fanno):
            continue
        if fbene == "__nessuno__" and d.get("bene_id"):
            continue
        if fbene and fbene != "__nessuno__" and d.get("bene_id") != fbene:
            continue
        parenti = [d] + ca_ricevute_di(docs, d["id"])
        if q and not any(q in _ca_norm(" ".join(str(x.get(k) or "") for k in ("titolo", "ente", "marca", "modello", "seriale", "tipo", "sottocategoria", "note", "categoria", "argomento", "numero_doc", "importo", "codice_cliente", "codice_fornitura")) + " " + _ca_testo_date(x)) for x in parenti):
            continue
        if d.get("tipo") in _CA_TIPI_LAVORO:                                                       # buste paga, Certificazioni Uniche e documenti INPS stanno nella sezione LAVORO
            buste_altrove += 1
            continue
        if d.get("collegato_a") and any(x.get("id") == d["collegato_a"] for x in docs):          # ricevuta collegata: si vede dentro la sua bolletta
            continue
        if d.get("bene_id") and not (mostra_beni or (fbene and fbene != "__nessuno__")):             # i documenti di un bene stanno dentro il bene (scheda Beni)
            nascosti_beni += 1
            continue
        gruppi.setdefault(_ca_argomento_di(d), {}).setdefault(_ca_ente_di(d), []).append(d)
    if buste_altrove:
        st.caption(f"💼 Le {buste_altrove} buste paga ora stanno nella sezione **Lavoro** (bottone «💼 Lavoro» in alto).")
    if nascosti_beni or mostra_beni:
        st.checkbox(f"🏠 Mostra anche i {nascosti_beni} documenti dei beni" if not mostra_beni else "🏠 Mostra anche i documenti dei beni (tolgo la spunta per nasconderli)", key="ca_mostra_beni",
                    help="I manuali, le garanzie e le fatture collegati a un bene stanno dentro il bene (scheda Beni), dove si leggono e si correggono.")
    if not gruppi:
        st.info("Nessun documento corrisponde alla ricerca" + (f": i {nascosti_beni} documenti collegati a un bene stanno nella scheda Beni." if nascosti_beni else "."))
        return
    for arg in [a_ for a_ in CA_ARGOMENTI if a_ in gruppi]:
        enti = gruppi[arg]
        st.markdown(f"### {_CA_ICONE_ARG.get(arg, '')} {arg} · {sum(len(v) for v in enti.values())}")
        if arg == "Buste paga":
            _ca_sezione_buste(enti, docs, nomi)
            continue
        if arg not in ("Manuali e istruzioni", "Acquisti e garanzie", "Buste paga") and any(x.get("importo") for x in docs if _ca_argomento_di(x) == arg):
            apri_g = st.session_state.get(f"ca_graf_{arg}", False)
            if st.button("🙈 Chiudi il grafico" if apri_g else "📈 Andamento", key=f"ca_grb_{arg}", width="content"):
                st.session_state[f"ca_graf_{arg}"] = not apri_g
                st.rerun()
            if apri_g:
                _ca_grafico_argomento(docs, arg)
        for ente, lista in sorted(enti.items(), key=lambda kv: max(_ca_ordine(x) for x in kv[1]), reverse=True):
            lista.sort(key=_ca_ordine, reverse=True)
            ultimo = _ca_data_it(lista[0].get("data_doc")) if lista[0].get("data_doc") else ""
            etichetta = f"🏢 {ente} · {len(lista)} document{'o' if len(lista) == 1 else 'i'}" + (f" · ultimo {ultimo}" if ultimo else "")
            stati_g = [ca_stato_documento(x, docs, st.session_state.get("_ca_spese_vista"), oggi()) for x in lista]
            n_sc = sum(1 for x in stati_g if x and x[0] == "scaduta")
            n_dp = sum(1 for x in stati_g if x and x[0] == "da_pagare")
            n_ok = sum(1 for x in stati_g if x and x[0] == "pagata")
            if n_sc or n_dp:
                etichetta += (f" · ⚠️ {n_sc} scadut{'o' if n_sc == 1 else 'i'}" if n_sc else "") + (f" · ⏳ {n_dp} da pagare" if n_dp else "")
            elif n_ok:
                etichetta += " · ✅ tutto pagato"
            apri_doc = st.session_state.get("ca_doc_apri") or st.session_state.get("ca_doc_tenere")
            dentro = bool(apri_doc) and any(x.get("id") == apri_doc for x in lista)
            with st.expander(etichetta, expanded=bool(q) or len(enti) == 1 or bool(farg) or dentro, _aperta=dentro):
                chiave_tutti = f"ca_tutti_{arg}_{ente}"
                visibili = lista if (st.session_state.get(chiave_tutti) or dentro) else lista[:12]
                for d in visibili:
                    if dentro and d.get("id") == apri_doc:
                        with st.container(key="ca_doc_qui"):
                            _ca_riga_documento(d, nomi, "m", docs)
                        if st.session_state.pop("ca_doc_apri", None):         # ci si porta sopra una volta; il gruppo resta aperto finché si lavora sul documento
                            st.session_state["ca_doc_tenere"] = d["id"]
                            _ca_scroll_a(".st-key-ca_doc_qui")
                        continue
                    _ca_riga_documento(d, nomi, "m", docs)
                if len(lista) > len(visibili) and st.button(f"Mostra tutti i {len(lista)} documenti", key="b_" + chiave_tutti):
                    st.session_state[chiave_tutti] = True
                    st.rerun()


def _ca_tab_beni(c):
    oggi_ = oggi()
    beni, docs = c.get("beni", []), c.get("documenti", [])
    with st.expander("➕ Aggiungi un bene (caldaia, lavatrice, TV…)", expanded=not beni):
        ok, val = _ca_form_bene("ca_form_bene_nuovo")
        if ok:
            if not val["nome"].strip():
                st.error("Scrivi almeno il nome del bene.")
            else:
                try:
                    _ca_salva(lambda cc: ca_nuovo_bene(cc, val, _ca_ora()), "Casa: bene aggiunto")
                    st.rerun()
                except Exception as e:
                    st.error(f"Non sono riuscito a salvare: {e}")
    if not beni:
        st.info("Qui trovi l'inventario della casa: caldaia, climatizzatori, elettrodomestici, TV, allarmi. Per ognuno puoi collegare manuali, garanzia e manutenzioni.")
        return
    st.markdown(f"**{len(beni)} beni** · {len(docs)} documenti")
    cerca = st.text_input("Cerca", key="ca_cerca_beni", placeholder="nome, marca, modello, stanza…", label_visibility="collapsed")
    cats = sorted({b.get("categoria") for b in beni if b.get("categoria")})
    fcat = st.selectbox("Categoria", [""] + cats, format_func=lambda x: x or "🏷️ Tutte le categorie", key="ca_fcat")
    q = _ca_norm(cerca)
    nomi = {b["id"]: b.get("nome", "") for b in beni}
    for b in sorted(beni, key=lambda x: _ca_norm(x.get("nome"))):
        if fcat and b.get("categoria") != fcat:
            continue
        if q and q not in _ca_norm(" ".join(str(b.get(k) or "") for k in ("nome", "marca", "modello", "stanza", "sottocategoria", "seriale", "categoria"))):
            continue
        stato, g = ca_stato_garanzia(b, oggi_)
        n_doc = sum(1 for d in docs if d.get("bene_id") == b["id"])
        chip_g = {"ok": _ca_chip(f"🛡️ In garanzia fino al {_ca_data_it(b.get('garanzia_fino'))}", "ca-ok"), "presto": _ca_chip(f"⚠️ Garanzia scade tra {g} giorni", "ca-presto"),
                  "scaduta": _ca_chip("Garanzia scaduta", "ca-scaduta"), "nessuna": ""}[stato]
        st.markdown(f"<div class='ca-card'><b>🏠 {_ca_testo(b.get('nome'))}</b><br>" + _ca_chip(_ca_testo(b.get("sottocategoria") or b.get("categoria") or "Bene")) + chip_g
                    + _ca_chip(f"📄 {n_doc} document{'o' if n_doc == 1 else 'i'}") + "<br><span style='font-size:.85rem'>"
                    + " · ".join(x for x in (_ca_testo(b.get("marca")), _ca_testo(b.get("modello")), _ca_testo(b.get("stanza"))) if x) + "</span></div>", unsafe_allow_html=True)
        aperto = st.session_state.get("ca_bene_aperto") == b["id"]
        if st.button("🙈 Chiudi la scheda" if aperto else "📂 Apri la scheda", key=f"ca_apri_{b['id']}", width="stretch"):
            st.session_state["ca_bene_aperto"] = None if aperto else b["id"]
            st.session_state.pop("ca_bene_mod", None)
            st.rerun()
        if aperto:
            _ca_scheda_bene(c, b, nomi)


def _ca_correzione_qui(c, d):
    """Se hai toccato «✏️ Modifica» su QUESTO documento, il modulo di correzione si apre subito sotto di lui: anche dentro la scheda di un bene o fra le manutenzioni
    (prima si apriva solo nella scheda «Documenti»: da un bene, toccando Modifica, non succedeva niente)."""
    if d and st.session_state.get("ca_correggi") == d.get("id"):
        st.markdown("<div id='ca-corr-qui'></div>", unsafe_allow_html=True)
        _ca_correzione(c, c.get("beni", []))


def _ca_scheda_bene(c, b, nomi):
    docs = [d for d in c.get("documenti", []) if d.get("bene_id") == b["id"]]
    dettagli = [("Marca", b.get("marca")), ("Modello", b.get("modello")), ("Numero di serie", b.get("seriale")), ("Dove", b.get("stanza")),
                ("Acquistato il", _ca_data_it(b.get("acquisto"))), ("Garanzia fino al", _ca_data_it(b.get("garanzia_fino"))), ("Note", b.get("note"))]
    st.markdown("<br>".join(f"**{k}:** {_ca_testo(v)}" for k, v in dettagli if v) or "_Nessun dettaglio_", unsafe_allow_html=True)
    st.markdown("**📄 Documenti collegati**")
    if docs:
        for d in docs:
            _ca_riga_documento(d, nomi, "b")
            _ca_correzione_qui(c, d)
    else:
        st.caption("Nessun documento collegato: caricane uno nella scheda «Documenti» e scegli questo bene.")
    liberi = [d for d in c.get("documenti", []) if not d.get("bene_id")]
    if liberi:
        sc = st.selectbox("Collega un documento già archiviato", [""] + [d["id"] for d in liberi], key=f"ca_coll_{b['id']}",
                          format_func=lambda x: "—" if not x else next((d.get("titolo", "") for d in liberi if d["id"] == x), x))
        if sc and st.button("🔗 Collega", key=f"ca_coll_ok_{b['id']}"):
            try:
                def _l(cc, sc=sc, bid=b["id"]):
                    for d in cc["documenti"]:
                        if d["id"] == sc:
                            d["bene_id"] = bid
                _ca_salva(_l, "Casa: documento collegato")
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito: {e}")
    man = sorted([m for m in c.get("manutenzioni", []) if m.get("bene_id") == b["id"]], key=lambda x: x.get("data") or "", reverse=True)
    st.markdown("**🔧 Storico delle manutenzioni**")
    if man:
        for m in man[:12]:
            st.markdown(f"- {_ca_data_it(m.get('data'))} · {_ca_testo(m.get('tipo'))}: {_ca_testo(m.get('descrizione'))}" + (f" · {_ca_testo(m.get('ditta'))}" if m.get("ditta") else "")
                        + (f" · prossima: {_ca_data_it(m.get('prossima'))}" if m.get("prossima") else ""))
    else:
        st.caption("Nessuna manutenzione registrata: aggiungila nella scheda «Manutenzioni».")
    e1, e2 = st.columns(2, gap="small")
    if e1.button("✏️ Modifica i dati", key=f"ca_mod_{b['id']}", width="stretch"):
        st.session_state["ca_bene_mod"] = b["id"]
        st.rerun()
    if e2.button("🗑️ Elimina il bene", key=f"ca_eli_{b['id']}", width="stretch"):
        _ca_finestra_elimina_bene(b, len(docs))
    if st.session_state.get("ca_bene_mod") == b["id"]:
        ok, val = _ca_form_bene(f"ca_form_bene_mod_{b['id']}", b)
        if ok:
            try:
                _ca_salva(lambda cc: ca_aggiorna_bene(cc, b["id"], val), "Casa: bene modificato")
                st.session_state.pop("ca_bene_mod", None)
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito a salvare: {e}")


def ca_gruppi_interventi(c):
    """Gli interventi raggruppati per «genere» (la stessa manutenzione fatta più volte): {chiave: {nome, bene_id, tipo, voci (dal più recente)}}."""
    nomi = {b["id"]: b.get("nome", "") for b in c.get("beni", [])}
    gruppi = {}
    for m in c.get("manutenzioni", []):
        nome = (m.get("intervento") or "").strip() or f"{m.get('tipo') or 'Intervento'} · {nomi.get(m.get('bene_id')) or 'Casa in generale'}"
        chiave = f"{(m.get('bene_id') or '')}|{_ca_norm(nome)}"
        g = gruppi.setdefault(chiave, {"nome": nome, "bene_id": m.get("bene_id") or "", "tipo": m.get("tipo") or "", "voci": []})
        g["voci"].append(m)
    for g in gruppi.values():
        g["voci"].sort(key=lambda x: str(x.get("data") or ""), reverse=True)
    return gruppi


def _ca_costo(x):
    try:
        return float(str(x).replace(".", "").replace(",", ".")) if x not in (None, "") and "," in str(x) else float(str(x)) if x not in (None, "") else 0.0
    except ValueError:
        return 0.0


def ca_html_storico(c):
    e = html.escape
    nomi = {b["id"]: b.get("nome", "") for b in c.get("beni", [])}
    corpo = ""
    for g in sorted(ca_gruppi_interventi(c).values(), key=lambda g: str(g["voci"][0].get("data") or ""), reverse=True):
        tot = sum(_ca_costo(m.get("costo")) for m in g["voci"])
        corpo += (f"<h2>{e(g['nome'])} · {e(nomi.get(g['bene_id']) or 'Casa in generale')} · {len(g['voci'])} volte" + (f" · totale € {ca_importo_fmt(round(tot, 2))}" if tot else "") + "</h2><table><tr><th>Data</th><th>Cosa è stato fatto</th><th>Ditta</th><th>Costo €</th><th>Prossima</th><th>Note</th></tr>"
                  + "".join(f"<tr><td>{e(_ca_data_it(m.get('data')))}</td><td>{e(m.get('descrizione') or m.get('tipo') or '')}</td><td>{e(m.get('ditta') or '')}</td><td>{e(str(m.get('costo') or ''))}</td>"
                            f"<td>{e(_ca_data_it(m.get('prossima')) if m.get('prossima') else '')}</td><td>{e(m.get('note') or '')}</td></tr>" for m in g["voci"]) + "</table>")
    return ("<!doctype html><html lang='it'><head><meta charset='utf-8'><title>Storico degli interventi</title><style>body{font-family:Arial,sans-serif;font-size:10.5pt}h2{font-size:12pt;border-bottom:1px solid #888;margin-top:14pt}"
            "table{border-collapse:collapse;width:100%}td,th{border:1px solid #999;padding:3px 5px;text-align:left}</style></head><body><h1>Storico degli interventi e delle manutenzioni</h1>" + corpo
            + "<p style='font-size:8.5pt;color:#444'>Creato dall'app «VitaMemo».</p></body></html>")


def _ca_storico_per_intervento(c, nomi, docs):
    gruppi = ca_gruppi_interventi(c)
    st.markdown("**📚 I tuoi interventi, raggruppati per genere**")
    st.caption("Ogni volta che registri la stessa manutenzione (per esempio il controllo della caldaia) finisce nello stesso gruppo: vedi quante volte, quando, quanto hai speso, e puoi aggiungerne un'altra.")
    import hashlib as _hl
    for chiave, g in sorted(gruppi.items(), key=lambda kv: str(kv[1]["voci"][0].get("data") or ""), reverse=True):
        voci = g["voci"]
        tot = sum(_ca_costo(m.get("costo")) for m in voci)
        pross = max((str(m.get("prossima")) for m in voci if m.get("prossima")), default="")
        etichetta = (f"🔧 {g['nome']} · {len(voci)} {'volta' if len(voci) == 1 else 'volte'} · ultima {_ca_data_it(voci[0].get('data'))}"
                     + (f" · prossima {_ca_data_it(pross)}" if pross else "") + (f" · totale € {ca_importo_fmt(round(tot, 2))}" if tot else ""))
        k = _hl.md5(chiave.encode("utf-8")).hexdigest()[:8]
        with st.expander(etichetta):
            st.caption(f"Su: {nomi.get(g['bene_id']) or 'Casa in generale'}")
            try:
                import pandas as pd
                st.dataframe(pd.DataFrame([{"Data": _ca_data_it(m.get("data")), "Cosa è stato fatto": m.get("descrizione") or m.get("tipo") or "", "Ditta": m.get("ditta") or "", "Costo €": m.get("costo") or "",
                                            "Prossima": _ca_data_it(m.get("prossima")) if m.get("prossima") else "", "Fattura": "📎" if m.get("documento_id") else ""} for m in voci]), hide_index=True, width="stretch")
                anni = {}
                for m in voci:
                    if m.get("data") and _ca_costo(m.get("costo")):
                        anni[str(m["data"])[:4]] = anni.get(str(m["data"])[:4], 0.0) + _ca_costo(m.get("costo"))
                if len(anni) >= 2:
                    st.markdown("**Quanto hai speso, anno per anno**")
                    st.bar_chart(pd.DataFrame({"Spesa €": [anni[a] for a in sorted(anni)]}, index=sorted(anni)), height=170)
            except Exception:
                for m in voci:
                    st.markdown(f"- {_ca_data_it(m.get('data'))} · {_ca_testo(m.get('descrizione') or m.get('tipo'))}")
            ult = voci[0]
            with st.form(f"ca_gr_{k}", border=False):
                st.markdown("**➕ Registra un'altra volta**")
                f1, f2 = st.columns(2)
                dt = f1.date_input("Data", value=oggi(), format="DD/MM/YYYY", key=f"ca_gr_d_{k}")
                costo_n = f2.text_input("Costo (facoltativo)", key=f"ca_gr_c_{k}")
                ditta_n = st.text_input("Ditta o tecnico", value=ult.get("ditta") or "", key=f"ca_gr_t_{k}")
                pr_n = st.date_input("Prossimo controllo (facoltativo)", value=None, format="DD/MM/YYYY", key=f"ca_gr_p_{k}")
                note_n = st.text_input("Note (facoltative)", key=f"ca_gr_n_{k}")
                ok_n = st.form_submit_button("💾 Registra", type="primary", width="stretch")
            if ok_n:
                val = {"bene_id": ult.get("bene_id") or "", "data": dt, "tipo": ult.get("tipo") or "Manutenzione ordinaria", "descrizione": ult.get("descrizione") or "", "ditta": ditta_n,
                       "costo": costo_n, "prossima": pr_n, "documento_id": "", "note": note_n, "intervento": g["nome"]}
                _ca_salva(lambda cc, val=val: ca_aggiungi_manutenzione(cc, val), "Casa: intervento registrato")
                st.session_state["messaggio"] = f"✅ Registrato un altro «{g['nome']}»."
                st.rerun()
            if "inv_voce" in globals():
                inv_voce(f"ca_gr_inv_{k}", "📤 Invia questo storico", f"Storico: {g['nome']}", "\n".join(f"• {_ca_data_it(m.get('data'))} · {m.get('descrizione') or m.get('tipo') or ''} · {m.get('ditta') or ''} {('€ ' + str(m.get('costo'))) if m.get('costo') else ''}".strip() for m in voci), [])
    h = ca_html_storico(c)
    st.download_button("📄 Scarica tutto lo storico (da stampare o salvare come PDF)", h.encode("utf-8"), file_name=f"storico_interventi_{date.today().isoformat()}.html", mime="text/html", width="stretch", key="ca_storico_dl")


def _ca_tab_manutenzioni(c):
    beni = c.get("beni", [])
    nomi = {b["id"]: b.get("nome", "") for b in beni}
    docs = c.get("documenti", [])
    if not beni:
        st.info("Puoi registrare anche gli interventi sulla casa in generale. Per quelli su un apparecchio (la caldaia, il condizionatore…) aggiungi prima il bene nella scheda «Beni».")
    with st.expander("➕ Registra una manutenzione o un intervento", expanded=not c.get("manutenzioni")):
        with st.form("ca_form_manut", border=False):
            bene = st.selectbox("Su quale bene", [""] + [b["id"] for b in beni], index=1 if beni else 0, format_func=lambda x: "🏠 Casa in generale (nessun bene)" if not x else nomi.get(x, x))
            nomi_int = sorted({m.get("intervento") for m in c.get("manutenzioni", []) if m.get("intervento")})
            sc_int = st.selectbox("È un intervento che hai già registrato?", [""] + nomi_int, format_func=lambda x: "— no, è nuovo —" if not x else x,
                                  help="Scegli il nome: così tutte le volte che lo fai stanno nello stesso gruppo (per esempio «Controllo fumi caldaia»).")
            nuovo_int = st.text_input("Oppure scrivi il nome dell'intervento", placeholder="es. Controllo fumi caldaia")
            c1, c2 = st.columns(2)
            data_m = c1.date_input("Data", value=oggi(), format="DD/MM/YYYY")
            tipo = c2.selectbox("Tipo", CA_TIPI_MANUTENZIONE)
            descr = st.text_input("Cosa è stato fatto", placeholder="es. Controllo fumi e pulizia bruciatore")
            c3, c4 = st.columns(2)
            ditta = c3.text_input("Ditta o tecnico")
            costo = c4.text_input("Costo (facoltativo)", placeholder="es. 90")
            prossima = st.date_input("Prossimo controllo (facoltativo)", value=None, format="DD/MM/YYYY")
            adatti = [d for d in docs if d.get("tipo") in ("Bolletta o fattura", "Documentazione di un intervento", "Fattura o scontrino") or d.get("argomento") == "Interventi e riparazioni"]
            doc = st.selectbox("Fattura o documento dell'intervento (facoltativo)", [""] + [d["id"] for d in adatti],
                               format_func=lambda x: "— nessuno (lo aggiungo dopo) —" if not x else _ca_etichetta_bolletta(next((d for d in adatti if d["id"] == x), {})) or x,
                               help="Se la fattura non c'è ancora, registra la manutenzione e poi tocca «📎 Aggiungi la fattura» nello storico qui sotto.")
            note = st.text_input("Note (facoltative)")
            ok = st.form_submit_button("💾 Registra", type="primary", width="stretch")
        if ok:
            try:
                val = {"bene_id": bene, "data": data_m, "tipo": tipo, "descrizione": descr, "ditta": ditta, "costo": costo, "prossima": prossima, "documento_id": doc, "note": note,
                       "intervento": (nuovo_int.strip() or sc_int or "")}
                _ca_salva(lambda cc: ca_aggiungi_manutenzione(cc, val), "Casa: manutenzione registrata")
                st.rerun()
            except Exception as e:
                st.error(f"Non sono riuscito a salvare: {e}")
    sc = ca_scadenze(c, oggi())
    if sc["manutenzioni"]:
        st.markdown("**⏳ In arrivo o in ritardo**")
        for nome, voce, g in sc["manutenzioni"]:
            st.markdown(f"- {'🔴 in ritardo di ' + str(-g) + ' giorni' if g < 0 else '🟠 tra ' + str(g) + ' giorni' if g > 0 else '🔴 oggi'} · **{_ca_testo(nome)}**: {_ca_testo(voce)}")
    man = sorted(c.get("manutenzioni", []), key=lambda x: x.get("data") or "", reverse=True)
    if man:
        _ca_storico_per_intervento(c, nomi, docs)
        if st.toggle("📋 Mostra la cronologia completa (con le fatture e l'eliminazione)", key="ca_man_cronologia"):
            st.markdown("**📋 Storico**")
            for m in man[:40]:
                st.markdown(f"- {_ca_data_it(m.get('data'))} · **{_ca_testo(nomi.get(m.get('bene_id')) or 'Casa in generale')}** · {_ca_testo(m.get('tipo'))}: {_ca_testo(m.get('descrizione'))}"
                            + (f" · {_ca_testo(m.get('ditta'))}" if m.get("ditta") else "") + (f" · {_ca_testo(m.get('costo'))} €" if m.get("costo") else ""))
                dm = next((d for d in docs if d.get("id") == m.get("documento_id")), None)
                if st.button("🗑️ Elimina questa manutenzione", key=f"ca_mdel_{m['id']}"):
                    _ca_finestra_elimina_manutenzione(m, nomi.get(m.get("bene_id"), "?"))
                with st.expander(("📎 Fattura: " + _ca_etichetta_bolletta(dm)) if dm else "📎 Aggiungi la fattura o il documento dell'intervento", expanded=False):
                    if dm:
                        _ca_riga_documento(dm, nomi, "mm" + m["id"], docs)
                        _ca_correzione_qui(c, dm)
                        if st.button("↩️ Scollega dalla manutenzione", key=f"ca_mscoll_{m['id']}"):
                            _ca_salva(lambda cc, mid=m["id"]: next((x.pop("documento_id", None) for x in cc.get("manutenzioni", []) if x.get("id") == mid), None), "Casa: fattura scollegata")
                            st.rerun()
                    else:
                        adatti_m = [d for d in docs if d.get("tipo") in ("Bolletta o fattura", "Documentazione di un intervento", "Fattura o scontrino") or d.get("argomento") == "Interventi e riparazioni"]
                        if adatti_m:
                            sc_ = st.selectbox("Scegli una fattura già archiviata", [""] + [d["id"] for d in adatti_m], key=f"ca_msel_{m['id']}",
                                               format_func=lambda x: "—" if not x else _ca_etichetta_bolletta(next((d for d in adatti_m if d["id"] == x), {})) or x)
                            if sc_ and st.button("🔗 Collega questa fattura", key=f"ca_mlega_{m['id']}"):
                                def _lega2(cc, mid=m["id"], did=sc_):
                                    m_ = next((x for x in cc.get("manutenzioni", []) if x.get("id") == mid), None)
                                    d_ = next((x for x in cc.get("documenti", []) if x.get("id") == did), None)
                                    if m_ is not None and d_ is not None:
                                        m_["documento_id"], d_["manutenzione_id"] = did, mid
                                        if m_.get("bene_id"):
                                            d_["bene_id"] = m_["bene_id"]                        # la fattura resta dentro il bene
                                _ca_salva(_lega2, "Casa: fattura collegata alla manutenzione")
                                st.rerun()
                        if st.button("📤 Carico una fattura nuova", key=f"ca_mnuova_{m['id']}"):
                            st.session_state["ca_per_manutenzione"] = m["id"]
                            st.session_state["messaggio"] = "🔧 Ora carica la fattura nella scheda Documenti (in cima): la collego a questo intervento e al suo bene."
                            st.rerun()


def schermata_casa():
    """La pagina «Casa»."""
    if "nav_barra" in globals():
        nav_barra("casa")
    st.markdown(_CA_CSS, unsafe_allow_html=True)
    uri = _fa_file_uri("casa.webp") if "_fa_file_uri" in globals() else ""
    st.markdown(f"<div class='ca-hero'>{('<img src=' + chr(34) + uri + chr(34) + '>') if uri else ''}<div><h1>Casa</h1>"
                "<p>I beni della casa, i loro manuali e le manutenzioni, sempre a portata di mano</p></div></div>", unsafe_allow_html=True)
    if "pulsante_info" in globals():
        try:
            pulsante_info("casa")
        except Exception:
            pass
    c = _ca_dati()
    sc = ca_scadenze(c, oggi())
    for nome, g in sc["garanzie"][:3]:
        st.warning(f"🛡️ La garanzia di **{nome}** scade tra {g} giorni.")
    for nome, voce, g in sc["manutenzioni"][:3]:
        st.warning(f"🔧 **{nome}**: {voce} — " + (f"in ritardo di {-g} giorni" if g < 0 else "oggi" if g == 0 else f"tra {g} giorni"))
    voci = [dict(x, _tipo="spesa") for x in (sc.get("spese_x") or [{"nome": n_, "g": g_, "importo": i__} for n_, g_, i__ in sc.get("spese", [])])] \
        + [dict(x, _tipo="bolletta") for x in sc.get("bollette_x", [])]
    if voci:                                                            # tutti gli avvisi insieme, raggruppati per persona (ognuna col suo colore neon)
        ordine = {(x.get("id") or ""): k for k, x in enumerate(ca_case(c))}
        gruppi = {}
        for x in voci:
            gruppi.setdefault(x.get("casa_id") or "", []).append(x)
        with st.container(key="ca_neon_box"):
            for cid in sorted(gruppi, key=lambda t: ordine.get(t, 99)):
                lett, col, chi = ca_neon_chi(c, cid)
                if len(gruppi) > 1:
                    st.markdown(f"<div class='ca-neon-chi' style='color:{col};text-shadow:0 0 8px {col}'>{html.escape(chi)}</div>", unsafe_allow_html=True)
                for i_, x in enumerate(sorted(gruppi[cid], key=lambda t: t["g"])[:6]):
                    g = x["g"]
                    quando = (f"scaduta da {-g} giorni" + (", non risulta pagata" if x["_tipo"] == "bolletta" else "") if g < 0 else "da pagare oggi" if g == 0 else f"da pagare entro {g} giorni")
                    if x["_tipo"] == "spesa":
                        if ca_avviso_neon(f"🏢 {x['nome']} (€ {ca_importo_fmt(x['importo'])}) — {quando} · tocca per aprire", f"ca_sp_{cid}_{i_}_{x.get('rata_id', '')}", g <= 0, lett):
                            ca_vai_a(x.get("casa_id"), "Amministrazione", "spese", [x.get("spesa_id")])
                    elif ca_avviso_neon(f"💶 {x['nome']}" + (f" (€ {ca_importo_fmt(x['importo'])})" if x.get("importo") else "") + f" — {quando} · tocca per aprire",
                                        f"ca_bo_{cid}_{i_}_{x.get('id', '')}", g <= 0, lett):
                        ca_vai_a(x.get("casa_id"), "Documenti", doc=x.get("id"))
    sel_c = ca_selettore_casa(c)
    if sel_c == "__vuota__":                                           # la persona scelta non ha ancora una casa: si vede solo «➕ Aggiungi una casa»
        st.info("Questa persona non ha ancora una casa: toccala qui sopra in «➕ Aggiungi una casa» e dalle un nome.")
        return
    cv = ca_vista_casa(c, sel_c)
    if "cpf_titolo" in globals():
        cpf_titolo(c, sel_c)
    elif len(ca_case(c)) > 1:
        st.markdown(f"##### 🏡 {html.escape(next((x['nome'] for x in ca_case(c) if x['id'] == sel_c), 'Casa principale'))}")
    if "cb_barra_casa" in globals():
        cb_barra_casa(c)
    t5, t1, t2, t3, t4, t6 = st.tabs(["🏢 Amministrazione", "🏠 Beni", "📚 Documenti", "🔧 Manutenzioni", "📇 Riferimenti", "🎛️ Domotica"])      # Amministrazione è la prima scheda
    with t1:
        if getattr(t1, "open", True):                                  # si disegna solo la scheda aperta (più veloce)
            _ca_tab_beni(cv)
    with t2:
        if getattr(t2, "open", True):
            _ca_tab_manuali(cv)
    with t3:
        if getattr(t3, "open", True):
            _ca_tab_manutenzioni(cv)
    with t4:
        if getattr(t4, "open", True):
            if "lv_tab_contatti" in globals():
                lv_tab_contatti(cv, "casa")
            else:
                st.info("La rubrica dei riferimenti non è disponibile.")
    with t6:
        if getattr(t6, "open", True):
            if "dm_tab" in globals():                                      # la centrale domotica (domotica.py)
                dm_tab(c, sel_c)
            else:
                st.info("La domotica non è disponibile adesso.")
    with t5:
        if getattr(t5, "open", True):
            if "ca_amm_tab" in globals():                                  # la scheda Amministrazione (casa_amministrazione.py); se manca, le altre quattro funzionano uguale
                ca_amm_tab(cv)
            else:
                st.info("L'amministrazione della casa non è disponibile adesso.")


# ---------------------------------------------------------------------------------------------------------------------
# Aggancio all'app (senza modificare le funzioni esistenti: le «avvolge»)
# ---------------------------------------------------------------------------------------------------------------------
if "casa" not in SEZIONI_NAV:                                       # la navigazione ← → : Casa sta tra Archivio e Utilità
    SEZIONI_NAV.insert(SEZIONI_NAV.index("archivio") + 1 if "archivio" in SEZIONI_NAV else len(SEZIONI_NAV), "casa")
NOMI_NAV.setdefault("casa", "Casa")

if "_NOMI_SEZIONI" in globals():                                    # la guida della sezione (l'assistente la usa da solo)
    _NOMI_SEZIONI.setdefault("casa", "🏡 Casa")
    _GUIDE.setdefault("casa", [
        ("🏡 Cos'è la sezione Casa",
         """La sezione **Casa** raccoglie **i beni della tua casa** (caldaia, climatizzatori, elettrodomestici, TV, allarmi, impianti), **tutti i documenti di casa** (manuali, garanzie, bollette di luce, gas e acqua, fatture, polizze…) e **le manutenzioni**.
Ha cinque schede: **🏢 Amministrazione** (spese condominiali, contatti, raccolta differenziata), **🏠 Beni**, **📚 Documenti**, **🔧 Manutenzioni** e **📇 Riferimenti**. Se hai più case (**➕ Aggiungi un'altra casa**), in alto scegli quale guardare.
Si apre dall'icona della casa in Home, oppure con le frecce ← → in alto.""",
         "casa abitazione beni inventario caldaia lavatrice manuali manutenzioni sezione"),
        ("📚 Archiviare un documento (manuale, bolletta, fattura…)",
         """1. Apri **Casa** e tocca la scheda **📚 Documenti**.
2. In **Archivia un documento** carica un **PDF**, una **foto** o una **scansione** (massimo 8 MB), oppure usa **🔗 prendi il manuale da un link**.
3. Leggo il documento e capisco **di cosa parla** (Luce, Gas, Acqua, Telefono e Internet, Rifiuti, Condominio, Assicurazioni, Manuali…). Per una **bolletta o fattura** ti propongo **chi l'ha emessa, importo, numero, data, periodo, scadenza e codici** (cliente, POD, PDR…); per un **manuale** categoria, marca, modello e numero di serie. I pallini dicono quanto sono sicuro: 🟢 alta, 🟡 media, 🟠 bassa.
4. **Controlla e correggi** quello che non va. Le bollette di solito **non si collegano a un bene**; i manuali sì (o crei un nuovo bene). Poi tocca **✅ Conferma e archivia**.

**Ricevuta di pagamento:** può essere un PDF, una foto, un bonifico o anche lo **screenshot dell'app del fornitore** («Pagato in data…»). Caricala come gli altri documenti: leggo l'importo e la data e ti chiedo subito **a quale bolletta collegarla** (cerco prima quelle con lo stesso importo, di qualsiasi argomento) con un tocco su **✅ Collega e archivia**; se preferisci, **✋ Scelgo io** apre il modulo completo. Una volta collegata, la ricevuta sta **dentro la sua bolletta** e la bolletta risulta **✅ Pagata**. Se hai pagato senza ricevuta, tocca **«✅ Segna come pagata»**. Le bollette in scadenza o scadute e non pagate compaiono tra gli avvisi in cima a Casa.

**Come ritrovi i documenti:** sono ordinati per **argomento** (💡 Luce, 🔥 Gas, 💧 Acqua…); dentro ogni argomento c'è una **linguetta per ogni azienda o ente** (per esempio «Enel Energia», «SMAT», «TIM»); dentro, i documenti dal **più recente** al più vecchio. Con **⬇ Apri / scarica** apri il file originale, con **👁️ Vedi qui** lo guardi nella pagina. Puoi cercare per nome, numero o importo e filtrare per argomento e anno.

Puoi **scattare una foto** (tasto «📷 Scatta foto», che apre la fotocamera posteriore), prenderla **dalla galleria**, oppure toccare il pulsante arancione **«📎 Scegli il PDF o il file»**: il telefono ti fa scegliere qualsiasi file, anche con un nome strano. Se qualcosa non va, il riquadro **«🔎 Cosa ha ricevuto l'app finora»** dice a che punto si ferma. Un PDF si può anche prendere da un **link** (anche di Google Drive o Dropbox). Il **file originale resta com'è**, identico (una foto enorme viene ridotta, e viene segnato). Un PDF fatto con lo scanner (solo immagini) viene letto come una foto, ma solo le **prime 3 pagine**: lettere e numeri possono essere sbagliati, quindi **controlla soprattutto modello e numero di serie**. Se non riesco a leggerlo, compili tu i dati.""",
         "archiviare manuale manuali caricare pdf foto scansione riconoscimento marca modello numero di serie conferma"),
        ("🏠 Aggiungere e collegare un bene",
         """In **🏠 Beni** tocca **➕ Aggiungi un bene** e compila nome, categoria, marca, modello, numero di serie, dove si trova, data di acquisto e garanzia.
Tocca **📂 Apri la scheda** per vedere **tutti i documenti collegati** (li apri o li scarichi da lì), lo **storico delle manutenzioni** e collegare un documento già archiviato.
Puoi **modificare** o **eliminare** il bene: scegli se tenere o eliminare i suoi documenti.""",
         "bene beni inventario aggiungere collegare garanzia scheda caldaia documenti collegati"),
        ("🔧 Registrare una manutenzione",
         """In **🔧 Manutenzioni** tocca **➕ Registra una manutenzione o un intervento**: scegli il bene, la data, cosa è stato fatto, la ditta, il costo e, se vuoi, il **prossimo controllo**.
In cima alla pagina Casa compaiono gli avvisi di **garanzie** in scadenza e **manutenzioni** in arrivo o in ritardo.

**Avvisi sul telefono (a scelta):** con il tasto **🔔 Avvisi di questa sezione** (qui in Casa) scrivi i recapiti in «📇 I miei recapiti», scegli i canali (**Telegram**, **email**, **SMS** o **WhatsApp**) e lascia acceso «Ricevi gli avvisi di questa sezione» (è lo stesso interruttore di «🏡 Avvisami anche di Casa» in Salute). Le garanzie arrivano a 60, 30, 14, 7, 1 giorno e il giorno stesso; le manutenzioni a 30, 14, 7, 1 giorno e il giorno stesso, e ogni lunedì se sono in ritardo.
**WhatsApp** è gratuito ma serve la tua **chiave personale di CallMeBot**: la spiegazione è nello stesso riquadro. Gli **SMS** sono a pagamento (servizio Twilio configurato dall'amministratore).""",
         "manutenzione intervento controllo caldaia tecnico ditta prossimo controllo scadenza garanzia"),
        ("📥 Mandare documenti dalla posta o dalle app dei fornitori",
         f"""Inoltra un messaggio con un PDF o una foto (o scrivine uno, allegando il file) a **{_CA_INDIRIZZO_POSTA}**: il programma controlla la posta alcune volte al giorno e mette i file nel riquadro **📥 Posta in arrivo** della scheda Documenti. Lì tocchi **📖 Leggi e archivia** e il documento viene classificato come tutti gli altri.
Il tuo indirizzo lo scrivi **una volta sola** in **Documenti → 📥 Posta in arrivo → ✏️ Scrivi qui il tuo indirizzo per la posta** (oppure nei Secrets, come POSTA_INDIRIZZO).
Dalle **app dei fornitori** (luce, gas, telefono…) tocca **Condividi** (o «Invia») sul PDF o sullo screenshot, scegli **Gmail** e come destinatario **{_CA_INDIRIZZO_POSTA}** (salvalo in rubrica come «Casa dispensa»).
Anche i messaggi che metti nell'etichetta Gmail **«Casa»** arrivano qui. I messaggi senza allegati (per esempio «Abbiamo ricevuto il tuo pagamento…») diventano un file di testo, e si leggono lo stesso.
**🔄 Controlla la posta adesso** apre GitHub per far partire subito il controllo (tocca **Run workflow**).""",
         "posta email inoltrare gmail allegato condividere app fornitore bolletta screenshot casa dispensa"),
        ("✏️ Correggere o eliminare un documento",
         """Nell'elenco dei documenti tocca **✏️ Modifica** per cambiare argomento, azienda, importo, date, tipo, marca, modello, bene collegato e il resto: l'originale e i dati letti dal programma restano com'erano. Se un documento è finito nel posto sbagliato tocca **📂 Sposta in un altro posto**: puoi spostare insieme tutti quelli dello stesso ente e far ricordare la scelta (i prossimi andranno lì da soli). Quando non è sicuro, al caricamento l'app ti chiede **🤔 Dove lo metto?**.
Tocca **🗑️ Elimina** per toglierlo (ti chiedo conferma). **📤 Invia** lo manda per email, WhatsApp o Telegram.""",
         "correggere modificare eliminare cancellare documento manuale inviare condividere"),
    ])
    _ID_GUIDA.setdefault("casa", ["c_cosa", "c_manuali", "c_beni", "c_manutenzioni", "c_posta", "c_correggi"])
    if "_CTX_GUIDA" in globals():
        _CTX_GUIDA.setdefault("casa", "c_cosa")

def casa_css():
    """Gli stili dell'icona di Casa e le misure comuni alle quattro icone della Home. Si aggiungono allo stile che icona_farmacia scrive già (un piccolo aggancio):
    così nella colonna di Casa c'è soltanto il pulsante e l'icona sta alla stessa altezza delle altre."""
    uri_c = _fa_file_uri("casa.webp") if "_fa_file_uri" in globals() else ""
    if not uri_c:
        return ""
    return ("@keyframes ca-battito{0%,100%{transform:scale(1);filter:drop-shadow(0 4px 6px rgba(0,0,0,.25))}50%{transform:scale(1.06);filter:drop-shadow(0 0 14px rgba(255,193,7,.95))}}"
            + _css_icona("casa_icona", uri_c, "1/1", "ca-battito", 2.4, 80)
            + ".st-key-azioni_icone .st-key-fa_icona button,.st-key-azioni_icone .st-key-doc_icona button,.st-key-azioni_icone .st-key-ut_icona button,"
              ".st-key-azioni_icone .st-key-casa_icona button{width:80px}"
              ".st-key-azioni_icone div[style*='width:112px']{width:80px !important;font-size:.6rem !important}")


def casa_pulsante():
    """L'icona di Casa nella riga della Home, tra «I miei documenti» e «Utilità» (la chiama un piccolo aggancio in icona_farmacia). Ritorna True se è stata toccata."""
    if not (_fa_file_uri("casa.webp") if "_fa_file_uri" in globals() else ""):
        return False
    sc = ca_scadenze(_ca_dati(), oggi())
    n_av = len(sc["garanzie"]) + len(sc["manutenzioni"]) + len(sc.get("bollette", [])) + len(sc.get("spese", []))
    premuto = st.button("Casa", key="casa_icona", help="Apri Casa: beni, manuali e manutenzioni")
    if n_av:
        st.markdown(f"<div style='width:80px;text-align:center;font-weight:800;font-size:.6rem;color:#e65100'>⚠️ {n_av} da controllare</div>", unsafe_allow_html=True)
    return premuto


if "schermata_farmacia" in globals() and "_casa_schermata_prima" not in globals():
    _casa_schermata_prima = schermata_farmacia

    def schermata_farmacia():                                       # noqa: F811 — lo smistamento delle sezioni: «casa» va alla sua pagina, tutto il resto come prima
        if st.session_state.get("sezione_home") == "casa":
            return schermata_casa()
        return _casa_schermata_prima()
