# -*- coding: utf-8 -*-
"""CASA → AMMINISTRAZIONE · 📬 COMUNICAZIONI CON L'AMMINISTRAZIONE (05/12/2026).

Come «📬 Comunicazioni con la dottoressa» in Salute (stesso motore: salute_posta_medico.py), ma per l'amministratore di condominio:
• si cercano nella TUA casella Gmail (sola lettura) le email con: l'email dell'amministratore, la sua PEC (anche quando arriva
  «per conto di»), TUTTI gli indirizzi scritti nelle sue note (es. «le comunicazioni arrivano da: …») e quelli che aggiungi tu;
• conversazioni dalla più recente con la categoria da condominio (💶 Rate e pagamenti, 🗳️ Assemblee e verbali, 📊 Bilanci e rendiconti,
  🛠️ Lavori e interventi, 📄 Documenti e certificazioni, 📢 Comunicati e avvisi, ✉️ Altro), l'immobile, gli allegati;
• gli allegati si vedono in anteprima e con «🗂️ Archivia in Casa» vanno nella «📥 Posta in arrivo» dei Documenti di Casa
  (da lì si archiviano come sempre, con la lettura e la conferma);
• ✏️ Correggi la categoria, ↩️ Rispondi (si apre la posta con «Re: …»), pallino con il numero dei messaggi nuovi.
Solo per l'amministratore dell'app (la casella è la sua). Archivio: posta_amm/<utente>.json. Caricato dopo casa_amministrazione.py e salute_posta_medico.py."""
import hashlib as _cpa_hl
import html as _cpa_html
import re as _cpa_re
import urllib.parse as _cpa_up
from datetime import datetime as _cpa_dt, timedelta as _cpa_td

CPA_CARTELLA = "posta_amm"
CPA_CATEGORIE = [   # (chiave, etichetta, colore, parole) — l'ordine è la priorità
    ("rate", "💶 Rate e pagamenti", "#66bb6a", r"sollecit|pagament|\brat[ae]\b|bonifico|versament|\bquot[ae]\b|saldo|morosit|estratto conto|iban|ricevuta|addebit"),
    ("assemblee", "🗳️ Assemblee e verbali", "#7e57c2", r"assemblea|convocazion|verbale|riunione|delibera|ordine del giorno|\bvotazion"),
    ("bilanci", "📊 Bilanci e rendiconti", "#26c6da", r"bilanci|rendicont|consuntiv|preventiv|ripart|\bgestione (ordinaria|straordinaria)"),
    ("lavori", "🛠️ Lavori e interventi", "#ffa726", r"lavori|intervent|guast|ascensor|riparaz|manutenz|contator|installazion|portone|infiltraz|allagament|sinistr|caldaia|serratur|impiant|ditta|tecnico|facciata|tetto"),
    ("documenti", "📄 Documenti e certificazioni", "#90caf9", r"certificaz|attestazion|detrazion|dichiaraz|\b730\b|privacy|anagrafe condominial|regolamento"),
    ("avvisi", "📢 Comunicati e avvisi", "#ef5350", r"comunicat|avvis|chiave|ritrovament|interruzion|chiusura|disinfestaz|derattizz|pulizi|raccolta|sospension|acqua calda|gas"),
    ("altro", "✉️ Altro", "#90a4ae", r""),
]
CPA_NOMI = {k: e for k, e, _c, _p in CPA_CATEGORIE}
CPA_COLORI = {k: c for k, _e, c, _p in CPA_CATEGORIE}
_CPA_EMAIL = _cpa_re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# programmi di gestione usati da TANTI amministratori (promemoria rate, estratti conto): da qui si prendono solo i messaggi
# che nominano il TUO condominio (la via dell'immobile, es. «Gaglianico»). Altri si aggiungono in «📮 Indirizzi cercati».
CPA_PIATTAFORME = ["no-reply@domustudio.it", "noreply@domustudio.it"]
_CPA_PAROLE_VUOTE = {"via", "viale", "corso", "piazza", "largo", "strada", "vicolo", "condominio", "torino", "milano", "roma", "stabile", "immobile", "civico", "scala", "interno"}


def cpa_parola_chiave(a):
    """La parola che riconosce il condominio nei messaggi delle piattaforme: la via dell'immobile («Via Gaglianico 13, Torino» → «gaglianico»)."""
    for campo in (a.get("immobile"), a.get("condominio"), a.get("banca")):
        parole = [w for w in _cpa_re.findall(r"[A-Za-zÀ-ÿ']{4,}", str(campo or "").lower()) if w not in _CPA_PAROLE_VUOTE]
        if parole:
            return max(parole, key=len)
    return ""


def cpa_nome(a):
    return " ".join(x for x in (a.get("nome"), a.get("cognome")) if x) or a.get("studio") or "Amministratore"


def cpa_indirizzi(a, arch=None):
    """(diretti, aggiunti): email, PEC e gli indirizzi scritti nelle NOTE dell'amministratore; più quelli aggiunti da te."""
    diretti = []
    for x in [a.get("email"), a.get("pec")] + _CPA_EMAIL.findall(str(a.get("note") or "")) + _CPA_EMAIL.findall(str(a.get("sito") or "")):
        x = str(x or "").strip().lower().rstrip(".,;")
        if x and "@" in x and x not in diretti:
            diretti.append(x)
    agg = []
    if arch is not None:
        agg = [x for x in ((arch.get("altri_indirizzi") or {}).get(str(a.get("id"))) or []) if x not in diretti]
    return diretti, agg


def cpa_piattaforme(a, diretti=()):
    return [x for x in CPA_PIATTAFORME if x not in diretti] if cpa_parola_chiave(a) else []


def cpa_nuovi(a):
    try:
        with fpm_archivio_di(CPA_CARTELLA):
            arch = fpm_archivio()
    except Exception:
        return 0
    if not arch.get("messaggi"):
        return 0
    dir_, agg = cpa_indirizzi(a, arch)
    ind, piat, chiave = set(dir_ + agg), set(cpa_piattaforme(a, dir_ + agg)), cpa_parola_chiave(a)
    visto = (arch.get("visti") or {}).get(str(a.get("id"))) or ""
    miei = {_fpm_mio_indirizzo()} if "_fpm_mio_indirizzo" in globals() else set()
    return sum(1 for m in arch["messaggi"] if fpm_del_medico(m, ind, piat, chiave) and not m.get("inviato") and m.get("da") not in miei
               and (m.get("data") or "") > visto[:16])


def cpa_pulsante(a):
    """Il pulsante sotto la scheda dell'amministratore (solo per chi gestisce l'app: la casella Gmail è la sua)."""
    if "fpm_admin" not in globals() or not fpm_admin():
        return
    if not cpa_indirizzi(a)[0]:
        st.caption("📬 Scrivi l'email dell'amministratore (✏️ Modifica) per vedere qui le sue comunicazioni.")
        return
    n = 0
    try:
        n = cpa_nuovi(a)
    except Exception:
        pass
    numero = vg_numero(n) if "vg_numero" in globals() else (f" 🔔{n}" if n else "")
    if st.button("📬 Comunicazioni con l'amministrazione" + numero, key=f"cpa_apri_{a['id']}", type="primary", width="stretch",
                 help="Tutte le email con l'amministratore, cercate nella tua posta e messe in ordine"):
        st.session_state["cpa_vista"] = a["id"]
        st.rerun()


def _cpa_salva(fn, msg):
    with fpm_archivio_di(CPA_CARTELLA):
        salva_file(_fpm_percorso(), fn, msg)


def _cpa_altri_ui(a, diretti, agg, piat=(), chiave=""):
    with st.expander(f"📮 Indirizzi cercati ({len(diretti) + len(agg) + len(piat)})"):
        st.caption("Cerco le email da e per questi indirizzi. Quelli scritti nella scheda dell'amministratore (email, PEC e anche gli indirizzi "
                   "nelle **note**, come «le comunicazioni arrivano da …») ci sono sempre. Qui puoi aggiungerne altri (segreteria, studio, ditta del condominio).")
        for x in diretti:
            st.markdown(f"• {_cpa_html.escape(x)} · _dalla scheda_")
        for x in piat:
            st.markdown(f"• {_cpa_html.escape(x)} · _programma di gestione: solo i messaggi che parlano di «{_cpa_html.escape(chiave.capitalize())}»_")
        for x in agg:
            c1, c2 = st.columns([5, 1], gap="small", vertical_alignment="center")
            c1.markdown(f"• {_cpa_html.escape(x)}")
            if c2.button("🗑️", key="cpa_tog_" + _cpa_hl.md5(x.encode()).hexdigest()[:8], help="Togli questo indirizzo"):
                def _fn(d, x=x):
                    lst = d.setdefault("altri_indirizzi", {}).setdefault(str(a["id"]), [])
                    if x in lst:
                        lst.remove(x)
                _cpa_salva(_fn, "Casa: indirizzo dell'amministrazione tolto")
                st.rerun()
        nuovo = st.text_input("Aggiungi un indirizzo email", key="cpa_nuovo_ind", placeholder="es. segreteria@studio.it")
        if st.button("➕ Aggiungi e cerca", key="cpa_agg_ind", width="stretch"):
            n_ = nuovo.strip().lower()
            if not _cpa_re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", n_):
                st.error("Non sembra un indirizzo email: controlla.")
            elif n_ in diretti or n_ in agg:
                st.session_state["cpa_cerca_ora"] = True
                st.session_state["cpa_esito_pre"] = f"«{n_}» c'era già: ho rifatto la ricerca."
                st.rerun()
            else:
                def _fn(d, n_=n_):
                    d.setdefault("altri_indirizzi", {}).setdefault(str(a["id"]), []).append(n_)
                _cpa_salva(_fn, "Casa: indirizzo dell'amministrazione aggiunto")
                st.session_state["cpa_cerca_ora"] = True
                st.rerun()


def cpa_pagina(c, a):
    """La pagina 📬 Comunicazioni con l'amministrazione."""
    if "fpm_admin" not in globals() or not fpm_admin():
        st.session_state.pop("cpa_vista", None)
        st.warning("Questa pagina è disponibile solo per chi gestisce l'app (la ricerca usa la sua casella Gmail).")
        return
    nome = cpa_nome(a)
    if st.button("← Torna ai dati dell'amministrazione", key="cpa_indietro"):
        st.session_state.pop("cpa_vista", None)
        st.rerun()
    st.subheader("📬 Comunicazioni con l'amministrazione · " + nome)
    st.markdown(_FPM_CSS, unsafe_allow_html=True)
    with fpm_archivio_di(CPA_CARTELLA):
        arch = fpm_archivio()
        diretti, agg = cpa_indirizzi(a, arch)
        indirizzi = diretti + agg
        piat, chiave = cpa_piattaforme(a, indirizzi), cpa_parola_chiave(a)
        st.caption("Le email scambiate con l'amministrazione (" + ", ".join(indirizzi + piat) + "), cercate nella tua casella Gmail in **sola lettura**: "
                   "nella posta non si cancella e non si sposta niente.")
        _cpa_altri_ui(a, diretti, agg, piat, chiave)
        try:
            ultimo = _cpa_dt.fromisoformat(arch.get("ultimo_controllo") or "2000-01-01")
        except Exception:
            ultimo = _cpa_dt(2000, 1, 1)
        c1, c2 = st.columns([3, 2], gap="small", vertical_alignment="center")
        cerca = c1.button("🔄 Cerca nuovi messaggi nella mia posta", key="cpa_cerca", width="stretch")
        c2.caption("Ultima ricerca: " + (_fpm_quando(arch["ultimo_controllo"]) if arch.get("ultimo_controllo") else "mai"))
        k_ses = f"cpa_cercato_{a['id']}"
        nuovi_ind = bool(set(indirizzi + piat) - set(arch.get("indirizzi_cercati") or [])) and not st.session_state.get(f"cpa_tentato_{a['id']}")
        if nuovi_ind:
            st.session_state[f"cpa_tentato_{a['id']}"] = True
        if cerca or nuovi_ind or st.session_state.pop("cpa_cerca_ora", False) or (
                not st.session_state.get(k_ses) and _cpa_dt.now() - ultimo > _cpa_td(minutes=FPM_RICERCA_OGNI)):
            st.session_state[k_ses] = True
            def _suoi():                                         # i messaggi che si VEDONO per questo amministratore (piattaforme: solo col suo condominio)
                return {m.get("id") for m in fpm_archivio().get("messaggi") or [] if fpm_del_medico(m, set(indirizzi), set(piat), chiave)}
            prima_ = _suoi()
            with st.spinner("Cerco nella tua posta le email con l'amministrazione…"):
                n, err = fpm_aggiorna(indirizzi + piat)           # le piattaforme si tengono TUTTE (l'archivio è di tutti gli amministratori): si scelgono mostrandole
            if n:
                n = len(_suoi() - prima_)
            if err and not n:
                st.session_state.pop("cpa_esito_pre", None)
                st.warning(err)
            else:
                st.session_state["cpa_esito"] = (st.session_state.pop("cpa_esito_pre", "") + " " + (f"✅ {n} messaggi nuovi trovati." if n else "Nessun messaggio nuovo.")
                                                 + (f" {err}" if err else "")).strip()
                st.rerun()
        if st.session_state.get("cpa_esito"):
            st.success(st.session_state.pop("cpa_esito"))
        arch = fpm_archivio()
        miei = [_fpm_mio_indirizzo()]
        try:
            dd = carica_dati(crea_archivio(), st.session_state["percorso"])
            miei += [dd.get("avviso_email")] + [((p.get("dottore") or {}).get("mia_email")) for p in ((dd.get("farmacia") or {}).get("profili") or [])]
        except Exception:
            pass
        conv = fpm_conversazioni(arch, indirizzi, [], None, miei, piat, chiave, CPA_CATEGORIE)
        if not conv:
            st.info("Ancora nessuna email con l'amministrazione nella tua posta (con questi indirizzi). Se ti scrive da un altro indirizzo, aggiungilo in «📮 Indirizzi cercati».")
            return
        conta = {}
        for cv in conv:
            conta[cv["categoria"]] = conta.get(cv["categoria"], 0) + 1
        st.markdown("".join(f"<span class='fpm-chip' style='--c:{CPA_COLORI[k]}'>{CPA_NOMI[k]} · {conta[k]}</span>" for k, *_r in CPA_CATEGORIE if k in conta),
                    unsafe_allow_html=True)
        with st.container(border=True):
            cat = st.selectbox("Categoria", ["tutte"] + [k for k, *_r in CPA_CATEGORIE if k in conta], key=f"cpa_f_cat_{a['id']}",
                               format_func=lambda k: "Tutte" if k == "tutte" else f"{CPA_NOMI[k]} ({conta[k]})")
            cerca_t = st.text_input("🔎 Cerca nelle email", key=f"cpa_f_txt_{a['id']}", placeholder="es. riscaldamento, assemblea, contatore, verbale…")
        sel = []
        for cv in conv:
            if cat != "tutte" and cv["categoria"] != cat:
                continue
            if cerca_t.strip():
                q = cerca_t.strip().lower()
                if not any(q in (m.get("testo") or "").lower() or q in (m.get("oggetto") or "").lower() or q in (m.get("testo_allegati") or "").lower()
                           or any(q in (x.get("nome") or "").lower() for x in m.get("allegati") or []) for m in cv["messaggi"]):
                    continue
            sel.append(cv)
        st.caption(f"**{len(sel)}** conversazioni" + (f" su {len(conv)}" if len(sel) != len(conv) else "") + " · dalla più recente")
        ultimo_loro = max((m.get("data") or "" for cv in conv for m in cv["messaggi"] if not m.get("inviato")), default="")
        if ultimo_loro and ultimo_loro > ((arch.get("visti") or {}).get(str(a["id"])) or "")[:16]:
            def _fn(d):
                d.setdefault("visti", {})[str(a["id"])] = _cpa_dt.now().isoformat(timespec="seconds")
            try:
                _cpa_salva(_fn, "Casa: comunicazioni dell'amministrazione viste")
            except Exception:
                pass
        for cv in sel[:60]:
            _cpa_conversazione(cv, a, nome, diretti)
        if len(sel) > 60:
            st.caption(f"…e altre {len(sel) - 60}: usa i filtri o la ricerca.")


def _cpa_conversazione(cv, a, nome, diretti):
    i = _cpa_hl.md5(cv["chiave"].encode()).hexdigest()[:10]
    col = CPA_COLORI[cv["categoria"]]
    immobile = a.get("immobile") or a.get("condominio") or ""
    st.markdown(f"<div class='fpm-conv' style='--c:{col}'><div class='t'>{_cpa_html.escape(cv['oggetto'])}</div>"
                f"<span class='fpm-chip' style='--c:{col}'>{CPA_NOMI[cv['categoria']]}{' ✏️' if cv['corretta'] else ''}</span>"
                + (f"<span class='fpm-chip' style='--c:#ffb74d'>🏠 {_cpa_html.escape(immobile)}</span>" if immobile else "")
                + f"<div class='fpm-sub'>✉️ {len(cv['messaggi'])} messaggi" + (f" · 📎 {cv['allegati']} allegati" if cv["allegati"] else "")
                + f" · ultimo {_fpm_quando(cv['ultima'])}</div></div>", unsafe_allow_html=True)
    with st.expander("Leggi la conversazione", expanded=False):
        for m in cv["messaggi"]:
            classe = "io" if m.get("inviato") else "lei"
            chi = "Tu" if classe == "io" else (m.get("nome_da") or m.get("da") or nome)
            if m.get("per_conto"):
                chi = f"PEC per conto di {m['per_conto']}"
            st.markdown(f"<div class='fpm-msg {classe}'><div class='h'>{_cpa_html.escape(chi)} · {_fpm_quando(m.get('data'))}</div>"
                        f"{_cpa_html.escape(m.get('testo') or '(nessun testo)')}</div>", unsafe_allow_html=True)
            for x in m.get("allegati") or []:
                _cpa_allegato(m, x, f"{i}_{x.get('file_id') or _cpa_hl.md5(str(x.get('nome')).encode()).hexdigest()[:6]}", cv)
        r1, r2 = st.columns(2, gap="small")
        with r1.popover("✏️ Correggi", width="stretch"):
            cats = [k for k, *_r in CPA_CATEGORIE]
            nc = st.selectbox("Categoria", cats, index=cats.index(cv["categoria"]), format_func=lambda k: CPA_NOMI[k], key=f"cpa_cc_{i}")
            if st.button("💾 Salva la correzione", key=f"cpa_cs_{i}", type="primary", width="stretch"):
                _fpm_salva_correzione(cv["chiave"], nc, None)
                st.rerun()
        dest = next((m.get("per_conto") or m.get("da") for m in reversed(cv["messaggi"]) if not m.get("inviato") and (m.get("da") or m.get("per_conto"))), None) \
            or (diretti[0] if diretti else "")
        if dest:
            r2.link_button("↩️ Rispondi", f"mailto:{dest}?subject={_cpa_up.quote('Re: ' + cv['oggetto'])}", width="stretch",
                           help="Si apre la tua posta con l'oggetto «Re: …»")


def _cpa_allegato(m, x, k, cv):
    nome = x.get("nome") or "allegato"
    icona = "🖼️" if str(x.get("mime", "")).startswith("image/") else "📄"
    if x.get("troppo_grande") or x.get("errore") or not x.get("file_id"):
        st.caption(f"{icona} {nome} · " + ("troppo grande: aprilo da Gmail" if x.get("troppo_grande") else "non salvato: aprilo da Gmail"))
        return
    st.markdown(f"<div style='font-size:.88rem;font-weight:700;margin-top:4px'>{icona} {_cpa_html.escape(nome)} · {max(1, int(x.get('dimensione', 0)) // 1024)} KB"
                + (" · ✅ mandato nella Posta in arrivo di Casa" if x.get("archiviato") else "") + "</div>", unsafe_allow_html=True)
    chiave_dl = "cpa_dl_" + x["file_id"]
    if st.session_state.get(chiave_dl):
        car = _fa_inv_allegati([{"id": x["file_id"], "nome": nome, "mime": x.get("mime")}]) if "_fa_inv_allegati" in globals() else []
        if not car:
            st.warning("Non riesco ad aprirlo adesso: riprova fra poco.")
        else:
            with st.container(border=True):
                fpm_anteprima(*car[0])
                d1, d2 = st.columns(2, gap="small")
                d1.download_button("⬇️ Salva sul telefono", car[0][2], file_name=car[0][0], mime=car[0][1], key="cpa_dlb_" + k, width="stretch")
                if d2.button("✖ Chiudi anteprima", key="cpa_chiudi_" + k, width="stretch"):
                    st.session_state.pop(chiave_dl, None)
                    st.rerun()
    b1, b2 = st.columns(2, gap="small")
    if not st.session_state.get(chiave_dl) and b1.button("👁️ Apri", key="cpa_ap_" + k, width="stretch", help="Lo vedi qui, prima di archiviarlo"):
        st.session_state[chiave_dl] = True
        st.rerun()
    if not x.get("archiviato") and b2.button("🗂️ Archivia in Casa", key="cpa_ar_" + k, width="stretch",
                                             help="Va nella «📥 Posta in arrivo» dei Documenti di Casa: da lì lo archivi come sempre (lettura e conferma)"):
        car = _fa_inv_allegati([{"id": x["file_id"], "nome": nome, "mime": x.get("mime")}]) if "_fa_inv_allegati" in globals() else []
        if not car or "_ca_posta_aggiungi" not in globals():
            st.error("Non riesco ad aprire il file: riprova fra poco.")
            return
        try:
            _ca_posta_aggiungi(car[0][0], car[0][1], car[0][2], da="email dell'amministrazione: " + cv["oggetto"][:80])
        except Exception as e_:
            st.error(f"Non sono riuscito a metterlo nella Posta in arrivo ({type(e_).__name__}): riprova.")
            return
        _fpm_segna_archiviato(m.get("id"), x["file_id"], "casa")
        st.session_state["cpa_esito"] = f"✅ «{car[0][0]}» è nella 📥 Posta in arrivo di Casa → 📚 Documenti: tocca «🚀 Archivia» lì per leggerlo e confermarlo."
        st.rerun()


# ---------------------------------------------------------------------------------------------------------------------
# aggancio alla schermata «🏢 Dati dell'amministrazione»
# ---------------------------------------------------------------------------------------------------------------------
if "_amm_schermata_dati" in globals() and "_cpa_dati_prima" not in globals():
    _cpa_dati_prima = _amm_schermata_dati                                                       # noqa: F821

    def _amm_schermata_dati(c):                                                                 # noqa: F811
        vista = st.session_state.get("cpa_vista")
        if vista:
            a = next((x for x in _amm_lista(c, "amministratori") if x.get("id") == vista), None)
            if a:
                return cpa_pagina(c, a)          # (l'assistente l'ha già avviato la pagina di Casa: un secondo avvio darebbe l'errore «chiave doppia»)
            st.session_state.pop("cpa_vista", None)
        return _cpa_dati_prima(c)
