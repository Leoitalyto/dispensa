# -*- coding: utf-8 -*-
"""CASA · 🏢 Amministrazione · 📜 VISURE CATASTALI.

Un posto per tenere le visure catastali della casa scelta: se ne carica una o più insieme (PDF o foto). Ogni visura ha un titolo, l'immobile
(foglio, particella, subalterno o indirizzo), la data della visura, le note e i suoi file. I dati stanno nell'elenco «visure» della casa
(separato per ogni casa, come il resto dell'Amministrazione); i file nell'archivio dei documenti (_fa_salva_files), quindi vanno anche nel Cestino
e nello scambio con un altro utente.
NB: tutti i file dell'app condividono gli stessi nomi globali: qui tutto ha il prefisso «vcs_» / «_vcs_».
"""
import base64 as _vcs_b64
import html as _vcs_h
import uuid as _vcs_uuid
from datetime import date as _vcs_date

import streamlit as st

VCS_TIPI = ["pdf", "jpg", "jpeg", "png", "webp"]

_VCS_CSS = """<style>
[class*="st-key-vcs_box_"]{border:1px solid rgba(161,136,127,.6) !important;border-radius:18px !important;padding:6px 10px !important;
  box-shadow:0 0 14px rgba(161,136,127,.3), inset 0 0 18px rgba(0,229,255,.05) !important}
.vcs-testa{font-weight:800;font-size:1.06rem}
.vcs-riga{opacity:.88;font-size:.92rem;margin:2px 0}
</style>"""


def _vcs_titolo_da_nome(nome):
    t = str(nome or "").rsplit(".", 1)[0].replace("_", " ").strip()
    return (t or "Visura catastale")[:120]


def vcs_nuove(file_refs, titolo="", immobile="", data_iso="", note="", insieme=False):
    """I record da aggiungere: uno per file, oppure uno solo con tutti i file («sono le pagine di una sola visura»)."""
    oggi_ = _vcs_date.today().isoformat()
    base = {"immobile": immobile.strip(), "data": data_iso or "", "note": note.strip(), "aggiunta_il": oggi_}
    refs = [r for r in (file_refs or []) if isinstance(r, dict) and r.get("id")]
    if insieme or len(refs) <= 1:
        tit = titolo.strip() or (_vcs_titolo_da_nome(refs[0].get("nome")) if refs else "Visura catastale")
        return [dict(base, id=_vcs_uuid.uuid4().hex[:12], titolo=tit[:120], file=refs)]
    out = []
    for r in refs:
        tit = (titolo.strip() + " · " if titolo.strip() else "") + _vcs_titolo_da_nome(r.get("nome"))
        out.append(dict(base, id=_vcs_uuid.uuid4().hex[:12], titolo=tit[:120], file=[r]))
    return out


def _vcs_campi(k, v=None):
    """I campi comuni di «Aggiungi» e «Modifica». Ritorna (titolo, immobile, data_iso, note)."""
    v = v or {}
    tit = st.text_input("Titolo (facoltativo)", value=v.get("titolo", ""), key=k + "_t", placeholder="es. Visura appartamento")
    imm = st.text_input("Immobile (facoltativo)", value=v.get("immobile", ""), key=k + "_i", placeholder="es. Foglio 12, Particella 345, Sub 6 · Via …")
    try:
        d0 = _vcs_date.fromisoformat(v["data"]) if v.get("data") else None
    except Exception:
        d0 = None
    dt = st.date_input("Data della visura (facoltativa)", value=d0, key=k + "_d", format="DD/MM/YYYY")
    note = st.text_area("Note (facoltative)", value=v.get("note", ""), key=k + "_n", height=90)
    return tit, imm, (dt.isoformat() if dt else ""), note


def _vcs_dlg_aggiungi(c):
    def _finestra():
        st.caption("Scegli **una o più visure** (PDF o foto) dal telefono o dal computer. Puoi selezionarne tante insieme.")
        ups = st.file_uploader("Visure catastali", type=VCS_TIPI, accept_multiple_files=True, key="vcs_up", label_visibility="collapsed")
        insieme = False
        if ups and len(ups) > 1:
            insieme = st.checkbox("Sono le pagine di UNA sola visura (altrimenti ogni file diventa una visura a sé)", key="vcs_insieme")
        tit, imm, dt, note = _vcs_campi("vcs_new")
        c1, c2 = st.columns(2, gap="small")
        if c1.button("💾 Salva", key="vcs_salva", type="primary", width="stretch", disabled=not ups):
            try:
                refs = _fa_salva_files(list(ups)) if "_fa_salva_files" in globals() else []
            except ValueError as ex:
                st.error(str(ex))
                return
            nuove = vcs_nuove(refs, tit, imm, dt, note, insieme)

            def _fn(cc):
                cc.setdefault("visure", []).extend(nuove)
            _amm_salva(_fn, f"Visure catastali: aggiunte {len(nuove)}")
            st.session_state["vcs_msg"] = f"✅ {'Aggiunta 1 visura' if len(nuove) == 1 else f'Aggiunte {len(nuove)} visure'}."
            st.rerun()
        if c2.button("Annulla", key="vcs_annulla", width="stretch"):
            st.rerun()
    st.dialog("📜 Aggiungi visure catastali")(_finestra)()


def _vcs_dlg_modifica(c, v):
    def _finestra():
        k = "vcs_mod_" + v["id"]
        tit, imm, dt, note = _vcs_campi(k, v)
        ups = st.file_uploader("➕ Aggiungi altri file a questa visura (facoltativo)", type=VCS_TIPI, accept_multiple_files=True, key=k + "_up")
        togli = []
        if len(v.get("file") or []) > 0:
            togli = st.multiselect("Togli dei file da questa visura", [f.get("nome") or f.get("id") for f in v.get("file") or []], key=k + "_tg")
        c1, c2 = st.columns(2, gap="small")
        if c1.button("💾 Salva", key=k + "_ok", type="primary", width="stretch"):
            nuovi = []
            if ups:
                try:
                    nuovi = _fa_salva_files(list(ups), v.get("file") or []) if "_fa_salva_files" in globals() else []
                except ValueError as ex:
                    st.error(str(ex))
                    return

            def _fn(cc):
                for x in cc.get("visure", []):
                    if isinstance(x, dict) and x.get("id") == v["id"]:
                        x["titolo"] = tit.strip() or x.get("titolo") or "Visura catastale"
                        x["immobile"], x["data"], x["note"] = imm.strip(), dt, note.strip()
                        x["file"] = [f for f in (x.get("file") or []) if (f.get("nome") or f.get("id")) not in togli] + nuovi
            _amm_salva(_fn, "Visure catastali: modificata")
            st.rerun()
        if c2.button("Annulla", key=k + "_no", width="stretch"):
            st.rerun()
    st.dialog("✏️ Modifica la visura")(_finestra)()


def _vcs_scheda(c, v):
    with st.container(key="vcs_box_" + v["id"]):
        st.markdown(f"<div class='vcs-testa'>📜 {_vcs_h.escape(v.get('titolo') or 'Visura catastale')}</div>", unsafe_allow_html=True)
        righe = []
        if v.get("immobile"):
            righe.append("🏠 " + _vcs_h.escape(v["immobile"]))
        if v.get("data"):
            righe.append("📅 Visura del " + data_it(v["data"]))
        if v.get("note"):
            righe.append("📝 " + _vcs_h.escape(v["note"]).replace("\n", "<br>"))
        files = [f for f in (v.get("file") or []) if isinstance(f, dict) and f.get("id")]
        righe.append(f"📎 {len(files)} file" if files else "📎 nessun file")
        st.markdown("".join(f"<div class='vcs-riga'>{r}</div>" for r in righe), unsafe_allow_html=True)
        for j, rif in enumerate(files):
            f = _sc_leggi_file(rif["id"]) if "_sc_leggi_file" in globals() else None
            if not f:
                st.caption(f"⚠️ «{rif.get('nome') or 'file'}» non si trova nell'archivio.")
                continue
            dati = _vcs_b64.b64decode(f["b64"])
            mime = f.get("mime") or rif.get("mime") or ""
            if mime.startswith("image/"):
                with st.expander("🖼️ " + (f.get("nome") or rif.get("nome") or "foto")):
                    st.image(dati, width="stretch")
            st.download_button("📥 " + (f.get("nome") or rif.get("nome") or "visura"), dati, file_name=f.get("nome") or rif.get("nome") or "visura.pdf",
                               mime=mime or "application/octet-stream", key=f"vcs_dl_{v['id']}_{j}", width="stretch")
    b1, b2 = st.columns(2, gap="small")
    if b1.button("✏️ Modifica", key="vcs_mod_" + v["id"], width="stretch"):
        _vcs_dlg_modifica(c, v)
    if b2.button("🗑️ Elimina", key="vcs_el_" + v["id"], width="stretch"):
        _amm_dlg_elimina(c, "visure", v["id"], v.get("titolo") or "la visura", "La visura e i suoi file vanno nel Cestino.")


def vcs_schermata(c):
    """La schermata «📜 Visure catastali» (Casa → Amministrazione)."""
    st.markdown(_VCS_CSS, unsafe_allow_html=True)
    st.subheader("📜 Visure catastali")
    st.caption("Tieni qui le visure catastali di questa casa: puoi caricarne **una o più insieme**, in PDF o in foto.")
    if st.session_state.get("vcs_msg"):
        st.success(st.session_state.pop("vcs_msg"))
    if st.button("➕ Aggiungi visure (una o più)", key="vcs_nuova", type="primary", width="stretch"):
        _vcs_dlg_aggiungi(c)
    visure = [x for x in c.get("visure", []) if isinstance(x, dict) and x.get("id")]
    if not visure:
        st.info("Non hai ancora inserito visure. Tocca **➕ Aggiungi visure** e scegli i file.")
        return
    if len(visure) > 4:
        cerca = st.text_input("🔎 Cerca", key="vcs_cerca", placeholder="titolo, immobile, note…").strip().lower()
        if cerca:
            visure = [x for x in visure if cerca in " ".join(str(x.get(k) or "") for k in ("titolo", "immobile", "note")).lower()]
    for v in sorted(visure, key=lambda x: (x.get("data") or x.get("aggiunta_il") or ""), reverse=True):
        _vcs_scheda(c, v)
