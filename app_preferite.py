# -*- coding: utf-8 -*-
"""UTILITÀ · «⭐ App preferite»: i link ai servizi online preferiti di chi usa l'app, ognuno con una breve descrizione.
Si aggiungono, si modificano e si tolgono dall'app; si salvano nel file personale (impostazioni → app_preferite).
Si aprono SEMPRE in italiano: se il sito ha la sua versione italiana si usa quella (o il parametro della lingua, es. hl=it),
altrimenti la pagina passa da Google Traduttore. Dal link si tolgono i parametri di tracciamento (fbclid, utm_…).
Prefisso dei nomi: apf_ / APF_ (tutti i file condividono gli stessi nomi globali)."""
import html as _apf_html
import uuid as _apf_uuid
from urllib.parse import urlsplit as _apf_split, urlunsplit as _apf_unsplit, parse_qsl as _apf_qsl, urlencode as _apf_enc
import streamlit as st

# Le voci di partenza: si usano finché la persona non salva il suo elenco (poi conta solo il suo, anche se vuoto).
APF_INIZIALI = [
    {"id": "pdfgrapa", "icona": "🧰", "nome": "PDFGrapa", "url": "https://pdfgrapa.com/", "lingua": "traduci",
     "descrizione": "Oltre 160 strumenti online gratuiti, senza registrazione e senza filigrane: PDF (comprimere, unire, "
                    "convertire in Word, firmare), immagini (togliere lo sfondo, comprimere, convertire), testi, calcolatrici, "
                    "audio e video (trascrivere, estrarre l'MP3), fatture, codici QR, curriculum e un editor di documenti, "
                    "fogli e presentazioni. Il sito dice che i PDF si lavorano nel browser, senza caricarli sui suoi server. "
                    "Il sito è in spagnolo: si apre tradotto in italiano."},
]

APF_LINGUE = {
    "auto": "Automatico (consigliato)",
    "gia_it": "Il link è già in italiano: aprilo così",
    "hl": "Aggiungi la lingua al link (hl=it, lang=it)",
    "traduci": "Traduci sempre con Google Traduttore",
}

# parametri di tracciamento da togliere sempre
APF_TRACCIA = {"fbclid", "gclid", "dclid", "msclkid", "yclid", "igshid", "mc_cid", "mc_eid", "_ga", "_gl", "ref_src", "si"}
# siti che capiscono il parametro hl=it
APF_SITI_HL = ("google.", "youtube.com", "blogger.com")


def apf_pulisci(url):
    """Aggiunge https:// se manca e toglie i parametri di tracciamento (fbclid, utm_…)."""
    u = (url or "").strip()
    if not u:
        return ""
    if "://" not in u:
        u = "https://" + u
    p = _apf_split(u)
    q = [(k, v) for k, v in _apf_qsl(p.query, keep_blank_values=True) if k.lower() not in APF_TRACCIA and not k.lower().startswith("utm_")]
    return _apf_unsplit((p.scheme, p.netloc, p.path or "/", _apf_enc(q), p.fragment))


def _apf_gia_italiano(p):
    q = {k.lower(): v.lower() for k, v in _apf_qsl(p.query)}
    host = p.netloc.lower().split(":")[0]
    prima = (p.path or "/").strip("/").split("/")[0].lower()
    return (host.endswith(".it") or host.startswith("it.") or prima in ("it", "it-it", "it_it")
            or any(q.get(k, "").startswith("it") for k in ("hl", "lang", "lng", "language", "locale")))


def _apf_con_parametri(p, coppie):
    q = [(k, v) for k, v in _apf_qsl(p.query, keep_blank_values=True) if k.lower() not in {c[0] for c in coppie}]
    return _apf_unsplit((p.scheme, p.netloc, p.path, _apf_enc(q + list(coppie)), p.fragment))


def apf_traduttore(url):
    """Lo stesso indirizzo passato da Google Traduttore in italiano (es. pdfgrapa.com → pdfgrapa-com.translate.goog)."""
    p = _apf_split(url)
    host = p.netloc.split(":")[0]
    if not host or host.endswith(".translate.goog"):
        return url
    proxy = host.replace("-", "--").replace(".", "-") + ".translate.goog"
    q = _apf_qsl(p.query, keep_blank_values=True) + [("_x_tr_sl", "auto"), ("_x_tr_tl", "it"), ("_x_tr_hl", "it"), ("_x_tr_pto", "wapp")]
    return _apf_unsplit(("https", proxy, p.path or "/", _apf_enc(q), p.fragment))


def apf_link_italiano(url, lingua="auto"):
    """L'indirizzo da aprire perché il sito si veda in italiano."""
    u = apf_pulisci(url)
    if not u:
        return ""
    p = _apf_split(u)
    host = p.netloc.lower()
    if lingua == "gia_it":
        return u
    if lingua == "hl":
        return _apf_con_parametri(p, [("hl", "it"), ("lang", "it")])
    if lingua == "traduci":
        return apf_traduttore(u)
    if _apf_gia_italiano(p):                                        # automatico
        return u
    if any(s in host for s in APF_SITI_HL):
        return _apf_con_parametri(p, [("hl", "it")])
    return apf_traduttore(u)


def _apf_elenco():
    try:
        imp = carica_dati(crea_archivio(), percorso_mio()).get("impostazioni") or {}
    except Exception:
        imp = {}
    v = imp.get("app_preferite")
    return [dict(x) for x in (APF_INIZIALI if v is None else v)]


def _apf_salva(elenco, messaggio):
    def _fn(d, e=[dict(x) for x in elenco]):
        d.setdefault("impostazioni", {})["app_preferite"] = e
    salva_file(percorso_mio(), _fn, messaggio)


def _apf_modulo(voce, elenco):
    """Il modulo per aggiungere (voce vuota) o modificare una app preferita."""
    k = voce.get("id") or "nuova"
    with st.container(border=True, key=f"apf_mod_{k}"):
        st.markdown("**" + ("✏️ Modifica " + _apf_html.escape(voce.get("nome", "")) if voce.get("id") else "➕ Nuova app preferita") + "**")
        nome = st.text_input("Nome", value=voce.get("nome", ""), key=f"apf_nome_{k}", placeholder="es. PDFGrapa")
        url = st.text_input("Indirizzo (URL)", value=voce.get("url", ""), key=f"apf_url_{k}", placeholder="es. https://pdfgrapa.com")
        descr = st.text_area("Breve descrizione: cosa trovi dentro", value=voce.get("descrizione", ""), key=f"apf_descr_{k}", height=100)
        icona = st.text_input("Icona (un emoji, se vuoi)", value=voce.get("icona", "🔗"), key=f"apf_icona_{k}", max_chars=4)
        chiavi = list(APF_LINGUE)
        lingua = st.selectbox("Come aprirla in italiano", chiavi, index=chiavi.index(voce.get("lingua", "auto")) if voce.get("lingua", "auto") in chiavi else 0,
                              format_func=lambda c: APF_LINGUE[c], key=f"apf_lingua_{k}",
                              help="Automatico: se il sito è già in italiano lo apre così, altrimenti lo traduce con Google Traduttore.")
        if url.strip():
            st.caption("Si aprirà: " + apf_link_italiano(url, lingua))
        c1, c2 = st.columns(2)
        if c1.button("💾 Salva", key=f"apf_salva_{k}", type="primary", width="stretch"):
            if not nome.strip() or not apf_pulisci(url).startswith(("http://", "https://")) or "." not in apf_pulisci(url):
                st.warning("Scrivi il nome e un indirizzo valido (es. https://sito.com).")
                return
            nuova = {"id": voce.get("id") or _apf_uuid.uuid4().hex[:10], "icona": (icona or "🔗").strip() or "🔗", "nome": nome.strip(),
                     "url": apf_pulisci(url), "descrizione": descr.strip(), "lingua": lingua}
            if voce.get("id"):
                elenco = [nuova if x.get("id") == voce["id"] else x for x in elenco]
            else:
                elenco = elenco + [nuova]
            _apf_salva(elenco, "App preferita: " + nuova["nome"])
            st.session_state.pop("apf_modulo", None)
            st.session_state["apf_msg"] = "Salvata ✅"
            st.rerun()
        if c2.button("✖ Chiudi", key=f"apf_chiudi_{k}", width="stretch"):
            st.session_state.pop("apf_modulo", None)
            st.rerun()


def _apf_scheda(v, elenco, i):
    vid = v.get("id") or str(i)
    st.markdown("<div style='border:1px solid rgba(255,179,0,.6);border-radius:14px;padding:10px 12px;margin:8px 0 4px;background:rgba(255,179,0,.08)'>"
                f"<div style='font-weight:800;font-size:1.08rem'>{_apf_html.escape(v.get('icona') or '🔗')} {_apf_html.escape(v.get('nome', ''))}</div>"
                f"<div style='font-size:.92rem;margin:4px 0'>{_apf_html.escape(v.get('descrizione', ''))}</div>"
                f"<div style='font-size:.78rem;opacity:.75;word-break:break-all'>🔗 {_apf_html.escape(v.get('url', ''))}</div></div>",
                unsafe_allow_html=True)
    st.link_button("🇮🇹 Apri in italiano", apf_link_italiano(v.get("url", ""), v.get("lingua", "auto")), type="primary", width="stretch", key=f"apf_apri_{vid}")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.link_button("🌐 Originale", apf_pulisci(v.get("url", "")), width="stretch", key=f"apf_orig_{vid}",
                       help="Il sito così com'è, senza traduzione (utile se la versione tradotta non funziona bene).")
    if c2.button("✏️ Modifica", key=f"apf_mod_b_{vid}", width="stretch"):
        st.session_state["apf_modulo"] = vid
        st.rerun()
    if c3.button("🗑️ Togli", key=f"apf_togli_{vid}", width="stretch"):
        st.session_state["apf_conferma"] = vid
        st.rerun()
    if st.session_state.get("apf_conferma") == vid:
        st.warning(f"Togliere «{v.get('nome', '')}» dalle app preferite?")
        s1, s2 = st.columns(2)
        if s1.button("Sì, togli", key=f"apf_si_{vid}", type="primary", width="stretch"):
            _apf_salva([x for x in elenco if (x.get("id") or "") != v.get("id")], "App preferita tolta: " + v.get("nome", ""))
            st.session_state.pop("apf_conferma", None)
            st.session_state["apf_msg"] = "Tolta ✅"
            st.rerun()
        if s2.button("No", key=f"apf_no_{vid}", width="stretch"):
            st.session_state.pop("apf_conferma", None)
            st.rerun()
    if st.session_state.get("apf_modulo") == vid:
        _apf_modulo(v, elenco)


def apf_blocco_utilita():
    """Il contenuto del riquadro «⭐ App preferite» della pagina Utilità."""
    elenco = _apf_elenco()
    if st.session_state.get("apf_msg"):
        st.success(st.session_state.pop("apf_msg"))
    st.caption("I tuoi siti e servizi online preferiti. Si aprono in una nuova scheda, **sempre in italiano**: "
               "se il sito non ha la versione italiana passa da Google Traduttore. L'app non manda loro i tuoi dati.")
    if not elenco:
        st.info("Non hai ancora app preferite: aggiungine una con il pulsante qui sotto.")
    for i, v in enumerate(elenco):
        _apf_scheda(v, elenco, i)
    if st.button("➕ Aggiungi un'app preferita", key="apf_nuova", width="stretch"):
        st.session_state["apf_modulo"] = "__nuova__"
        st.rerun()
    if st.session_state.get("apf_modulo") == "__nuova__":
        _apf_modulo({}, elenco)
