# -*- coding: utf-8 -*-
"""CASA · 🏢 Amministrazione · 🛋️ RITIRO INGOMBRANTI · 📄 «Leggi un PDF con l'IA».

Si carica il PDF del Comune o dell'azienda dei rifiuti (volantino, regolamento, calendario dei ritiri): l'IA lo legge e scrive un testo chiaro per la pagina
(date e giorni, come prenotare, numeri, cosa si ritira e cosa no, regole, costi). Il testo si salva nella casa scelta («ingombranti_pdf»), insieme al PDF originale,
si può correggere a mano e, se l'IA trova i contatti, con un tocco si crea la scheda del servizio.

Lettura: prima il testo del PDF (ca_estrai_testo, casa.py); se è una scansione (poco testo) le pagine vanno all'IA come immagini (il_immagini, ia_lettura.py).
Si usano i servizi IA dell'app nell'ordine solito, passando al successivo se uno non risponde (il_disponibili / il_chiama).
NB: tutti i file dell'app condividono gli stessi nomi globali: qui tutto ha il prefisso «igp_» / «_igp_».
"""
import html as _igp_h
import re as _igp_re
import uuid as _igp_uuid
from datetime import date as _igp_date

import streamlit as st

IGP_MAX_PAGINE_TESTO = 12
IGP_MAX_PAGINE_IMMAGINI = 4

_IGP_ISTR = """Sei un assistente che legge documenti sul RITIRO DEI RIFIUTI INGOMBRANTI (mobili, materassi, elettrodomestici, RAEE…) di un Comune o di un'azienda dei rifiuti.
Leggi tutto il documento con attenzione ed estrai SOLO i dati importanti per chi deve far ritirare qualcosa. Scrivi in italiano semplice.

Rispondi in DUE PARTI, esattamente così:
1) Un testo in Markdown per la pagina dell'app, con queste sezioni (usa i titoli «### » con l'emoji; OMETTI le sezioni di cui il documento non dice niente):
### 📅 Date e giorni di ritiro
### 📞 Come prenotare
### ☎️ Contatti (telefoni, numero verde, WhatsApp, email, sito, indirizzi e orari degli uffici o dell'ecocentro)
### ✅ Cosa si ritira
### 🚫 Cosa NON si ritira
### 📏 Regole (quantità massime, dove e quando lasciare gli oggetti, smontaggio, chi può chiedere…)
### 💶 Costi
### ⚠️ Da ricordare
Usa elenchi puntati brevi, scrivi in **grassetto** date, numeri di telefono e scadenze. Riporta numeri, date e indirizzi ESATTAMENTE come nel documento.
NON inventare nulla: se un dato non c'è, non scriverlo. Se una parte non si legge bene scrivi «(non leggibile nel documento)».
2) Poi una riga con solo ---DATI--- e sotto un oggetto JSON (niente altro dopo) con queste chiavi (stringa vuota se il dato non c'è):
{"titolo": "titolo breve del documento", "nome": "nome del servizio o dell'azienda (es. AMIAT ritiro ingombranti)", "telefono": "telefono o numero verde",
 "cellulare": "cellulare o WhatsApp", "email": "email", "sito": "sito o pagina per prenotare", "come": "come si prenota, in una o due frasi",
 "orari": "giorni e orari del ritiro", "costo": "costo in breve", "date": ["date di ritiro citate, formato AAAA-MM-GG"]}"""


def _igp_dividi(risposta):
    """La risposta dell'IA → (testo Markdown, dati dict)."""
    r = str(risposta or "").strip()
    r = _igp_re.sub(r"^```(?:markdown|md)?\s*", "", r)
    testo, dati = r, {}
    m = _igp_re.search(r"^\s*-{2,}\s*DATI\s*-{2,}\s*$", r, _igp_re.M | _igp_re.I)
    if m:
        testo, coda = r[:m.start()], r[m.end():]
        j = il_json(coda) if "il_json" in globals() else None
        dati = j if isinstance(j, dict) else {}
    testo = _igp_re.sub(r"```\s*$", "", testo.strip()).strip()
    return testo, dati


def igp_leggi_pdf(nome, dati_pdf):
    """Legge il PDF con l'IA. Ritorna {"testo", "dati", "fonte", "scansione", "pagine"} oppure {"errore": "..."}."""
    if "il_disponibili" not in globals() or not il_disponibili(IL_ORDINE_VISTA):
        return {"errore": "Nessun servizio di intelligenza artificiale è attivo (servono le chiavi nei segreti dell'app, vedi Utilità → 🤖 IA)."}
    testo, info = ("", {})
    if "ca_estrai_testo" in globals():
        try:
            testo, info = ca_estrai_testo(nome, "application/pdf", dati_pdf, max_pagine=IGP_MAX_PAGINE_TESTO, max_car=30000)
        except Exception:
            testo, info = "", {}
    info = info or {}
    scansione = len((testo or "").strip()) < 300 or bool(info.get("scansione"))
    immagini = il_immagini(nome, "application/pdf", dati_pdf, max_pagine=IGP_MAX_PAGINE_IMMAGINI) if scansione else []
    if not (testo or "").strip() and not immagini:
        return {"errore": "Non riesco ad aprire il PDF: forse è danneggiato o protetto da password."}
    utente = (("TESTO DEL DOCUMENTO (letto dal PDF" + (", può contenere errori" if scansione else "") + "):\n" + testo[:28000]) if (testo or "").strip()
              else "Il documento è nelle immagini (pagine scansionate).")
    ordine = IL_ORDINE_VISTA if immagini else IL_ORDINE_TESTO
    errori = []
    for prov in il_disponibili(ordine):
        try:
            r, err = il_chiama(prov, _IGP_ISTR, utente, immagini, max_tokens=3500, timeout=120)
        except Exception as ex:
            r, err = "", str(ex)[:80]
        if r and r.strip():
            t, d = _igp_dividi(r)
            if len(t) >= 40:
                nome_srv = IL_FORNITORI.get(prov, {}).get("nome", prov) if "IL_FORNITORI" in globals() else prov
                return {"testo": t, "dati": d, "fonte": nome_srv, "scansione": scansione, "pagine": info.get("pagine")}
        errori.append(f"{prov}: {err or 'risposta vuota'}")
    return {"errore": "Nessun servizio IA è riuscito a leggere il PDF adesso. Riprova tra qualche minuto." + (f" ({'; '.join(errori[:4])})" if errori else "")}


_IGP_CSS = """<style>
[class*="st-key-igp_box_"]{border:1px solid rgba(144,164,174,.55) !important;border-radius:18px !important;padding:6px 10px !important;
  box-shadow:0 0 14px rgba(144,164,174,.28), inset 0 0 18px rgba(0,229,255,.05) !important}
[class*="st-key-igp_box_"] h3{font-size:1.02rem !important;margin:.55rem 0 .2rem 0 !important}
.igp-testa{font-weight:700;font-size:1.05rem}
.igp-fonte{opacity:.7;font-size:.82rem}
</style>"""


def _igp_salva_lettura(nome, rif_file, esito):
    rec = {"id": _igp_uuid.uuid4().hex[:12], "titolo": (str(esito["dati"].get("titolo") or "").strip() or nome.rsplit(".", 1)[0])[:120],
           "testo": esito["testo"], "fonte": esito.get("fonte", ""), "letto_il": _igp_date.today().isoformat(), "nome_file": nome,
           "dati": {k: v for k, v in (esito.get("dati") or {}).items() if k != "titolo"}}
    if rif_file:
        rec["file"] = rif_file

    def _fn(cc):
        cc.setdefault("ingombranti_pdf", []).append(rec)
    _amm_salva(_fn, "Ingombranti: letto il PDF " + nome[:40])
    return rec["id"]


def _igp_dlg_carica(c):
    def _finestra():
        st.caption("Carica il PDF del Comune o dell'azienda dei rifiuti (volantino, regolamento, calendario dei ritiri). L'IA lo legge e scrive per te "
                   "**date, come prenotare, numeri, cosa si ritira e le regole**. Va bene anche un PDF scansionato.")
        up = st.file_uploader("PDF del ritiro ingombranti", type=["pdf"], key="igp_up", label_visibility="collapsed")
        c1, c2 = st.columns(2, gap="small")
        if c1.button("🤖 Leggi con l'IA", key="igp_leggi", type="primary", width="stretch", disabled=up is None):
            dati_pdf = up.getvalue()
            if len(dati_pdf) > 8 * 1024 * 1024:
                st.error("Il PDF è troppo grande (massimo 8 MB).")
                return
            with st.spinner("L'IA sta leggendo il PDF… (può volerci fino a un minuto)"):
                esito = igp_leggi_pdf(up.name, dati_pdf)
            if esito.get("errore"):
                st.error(esito["errore"])
                return
            rif = None
            try:
                rif = (_fa_salva_files([up]) or [None])[0] if "_fa_salva_files" in globals() else None
            except Exception:
                rif = None                                                     # il testo si salva lo stesso, anche senza l'originale
            nid = _igp_salva_lettura(up.name, rif, esito)
            st.session_state["igp_aperto"] = nid
            st.session_state["igp_msg"] = f"✅ Letto da {esito.get('fonte') or 'IA'}" + (" (era una scansione)" if esito.get("scansione") else "") + ". Controlla il testo qui sotto: puoi correggerlo con ✏️."
            st.rerun()
        if c2.button("Annulla", key="igp_annulla", width="stretch"):
            st.rerun()
    st.dialog("📄 Leggi un PDF con l'IA")(_finestra)()


def _igp_dlg_modifica(m):
    def _finestra():
        k = "igp_mod_" + m["id"]
        tit = st.text_input("Titolo", value=m.get("titolo", ""), key=k + "_t")
        testo = st.text_area("Testo (puoi usare ### per i titoli e - per gli elenchi)", value=m.get("testo", ""), key=k + "_x", height=380)
        c1, c2 = st.columns(2, gap="small")
        if c1.button("💾 Salva", key=k + "_ok", type="primary", width="stretch"):
            def _fn(cc):
                for x in cc.get("ingombranti_pdf", []):
                    if isinstance(x, dict) and x.get("id") == m["id"]:
                        x["titolo"], x["testo"], x["corretto_a_mano"] = tit.strip() or x.get("titolo", ""), testo.strip(), True
            _amm_salva(_fn, "Ingombranti: testo corretto")
            st.rerun()
        if c2.button("Annulla", key=k + "_no", width="stretch"):
            st.rerun()
    st.dialog("✏️ Correggi il testo")(_finestra)()


def _igp_crea_servizio(c, m):
    """Dalla lettura → una scheda in «Servizi» (la stessa finestra di ➕ Aggiungi, già compilata: si controlla e si salva)."""
    d = m.get("dati") or {}
    pre = {"id": None, "nome": str(d.get("nome") or m.get("titolo") or "").strip()}
    for k in ("telefono", "cellulare", "email", "sito", "come", "orari", "costo"):
        pre[k] = str(d.get(k) or "").strip()
    date_ok = sorted(x for x in (d.get("date") or []) if isinstance(x, str) and _igp_re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) and x >= _igp_date.today().isoformat())
    pre["note"] = "Dal PDF «" + str(m.get("nome_file") or m.get("titolo") or "") + "»" + (" · prossime date di ritiro: " + ", ".join(data_it(x) for x in date_ok[:6]) if date_ok else "")
    return pre


def igp_sezione(c):
    """Il riquadro «📄 Dai PDF» nella schermata Ritiro ingombranti (chiamato da _amm_schermata_ingombranti)."""
    st.markdown(_IGP_CSS, unsafe_allow_html=True)
    if st.session_state.get("igp_msg"):
        st.success(st.session_state.pop("igp_msg"))
    letture = [x for x in c.get("ingombranti_pdf", []) if isinstance(x, dict)]
    if st.button("📄 Leggi un PDF con l'IA (date, prenotazione, numeri, regole)", key="igp_nuovo", width="stretch"):
        _igp_dlg_carica(c)
    ordinate = sorted(letture, key=lambda x: (x.get("letto_il", ""), x["id"] == st.session_state.get("igp_aperto")), reverse=True)
    for i, m in enumerate(ordinate):
        if i == 0:                                                   # l'ultimo PDF letto si vede subito, per intero
            _igp_scheda(c, m)
        else:
            with st.expander(f"📄 {m.get('titolo') or 'Documento'} (letto il {data_it(m.get('letto_il'))})"):
                _igp_scheda(c, m)


def _igp_scheda(c, m):
    with st.container(key="igp_box_" + m["id"]):
        st.markdown(f"<div class='igp-testa'>📄 {_igp_h.escape(m.get('titolo') or 'Documento')}</div>", unsafe_allow_html=True)
        st.markdown(m.get("testo") or "_(testo vuoto)_")
        righe = ["Letto il " + data_it(m.get("letto_il")) + (f" da {_igp_h.escape(m['fonte'])}" if m.get("fonte") else ""),
                 ("corretto a mano" if m.get("corretto_a_mano") else "controlla sempre sul documento originale")]
        st.markdown(f"<div class='igp-fonte'>🤖 {' · '.join(righe)}</div>", unsafe_allow_html=True)
    rif = m.get("file") or {}
    a1, a2 = st.columns(2, gap="small")
    if rif.get("id") and "_sc_leggi_file" in globals():
        f = _sc_leggi_file(rif["id"])
        if f:
            import base64 as _igp_b64
            a1.download_button("📥 PDF originale", _igp_b64.b64decode(f["b64"]), file_name=f.get("nome") or rif.get("nome") or "ingombranti.pdf",
                               mime="application/pdf", key="igp_dl_" + m["id"], width="stretch")
    d = m.get("dati") or {}
    if any(str(d.get(k) or "").strip() for k in ("nome", "telefono", "cellulare", "email", "sito")):
        if a2.button("➕ Crea la scheda del servizio", key="igp_srv_" + m["id"], width="stretch", help="Apre la scheda del servizio già compilata con i dati del PDF: controlli e salvi."):
            _amm_dlg_ingombranti(c, None, _igp_crea_servizio(c, m))
    b1, b2 = st.columns(2, gap="small")
    if b1.button("✏️ Correggi il testo", key="igp_mod_" + m["id"], width="stretch"):
        _igp_dlg_modifica(m)
    if b2.button("🗑️ Elimina", key="igp_el_" + m["id"], width="stretch"):
        _amm_dlg_elimina(c, "ingombranti_pdf", m["id"], m.get("titolo") or "il documento", "Il testo letto dal PDF va nel Cestino.")
