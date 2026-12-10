# =====================================================================================================================
# AUTO — «🪪 LA MIA PATENTE» IN CIMA ALLA SEZIONE, E IL PORTALE DELL'AUTOMOBILISTA (iPatente). Richiesta di Leonardo del 10/12/2026:
# «Nella sezione auto deve apparire il documento patente, nel documento va anche specificata la scadenza del CQC.
#  Sempre nella sezione auto deve potersi integrare la pagina "Il portale dell'Automobilista - iPatente" o meglio ancora l'applicazione».
#  - Il riquadro si vede SUBITO aprendo Auto (con o senza veicoli): patente, CQC (codice 95), visita medica, punti, e il file
#    della patente (foto o PDF) preso da «🪪 I miei documenti». Legge i dati che già esistono (patente_sync.py, documenti_cqc.py):
#    non scrive niente e non cambia nessun dato. Se la CQC non è indicata, lo dice e porta dove si scrive.
#  - iPatente: l'app del Ministero non si può mettere «dentro» un'altra app, e il Portale chiede l'accesso con SPID/CIE e non si
#    lascia mostrare dentro altri siti. Allora: un pulsante apre l'app iPatente sul telefono (se manca, apre Google Play per
#    scaricarla, gratis) e uno apre il sito del Portale. Nessuna chiave, nessun costo.
# =====================================================================================================================
import html as _ap_html
import base64 as _ap_b64

_AP_TIPO = "Patente di guida"
_AP_PKG = "it.iwikiphone.portaleautomobilista2"                     # l'app ufficiale «iPatente» su Google Play
_AP_PLAY = "https://play.google.com/store/apps/details?id=" + _AP_PKG
_AP_APP = ("intent://#Intent;package=" + _AP_PKG + ";S.browser_fallback_url="
           + "https%3A%2F%2Fplay.google.com%2Fstore%2Fapps%2Fdetails%3Fid%3D" + _AP_PKG + ";end")
_AP_SITO = "https://www.ilportaledellautomobilista.it"

_AP_CSS = """<style>
.ap-riga{display:flex;align-items:center;gap:8px;margin:5px 0;font-size:1.02rem}
.ap-pill{display:inline-block;padding:2px 10px;border-radius:999px;font-weight:800;font-size:.9rem;white-space:nowrap}
.ap-v{background:#1b5e20;color:#fff}.ap-g{background:#f9a825;color:#000}.ap-r{background:#c62828;color:#fff}.ap-n{background:#546e7a;color:#fff}
</style>"""


def _ap_stato(iso):
    """(testo, classe) per una data di scadenza: verde, gialla entro 90 giorni, rossa se scaduta."""
    d_ = _au_d(iso) if "_au_d" in globals() else None                                                     # noqa: F821
    if not d_:
        return None
    g = (d_ - _au_oggi()).days                                                                            # noqa: F821
    if g < 0:
        return f"scaduta il {_au_it(iso)}", "ap-r"                                                        # noqa: F821
    if g <= 90:
        return f"scade il {_au_it(iso)} (tra {g} giorn{'o' if g == 1 else 'i'})", "ap-g"                  # noqa: F821
    return f"valida fino al {_au_it(iso)}", "ap-v"                                                        # noqa: F821


def _ap_patenti():
    """Le patenti da mostrare: quelle di «I miei documenti» (con file e CQC) unite a quelle di «Auto → Patente e multe»."""
    try:
        f = _fa_dati()                                                                                    # noqa: F821
    except Exception:
        f = {}
    nomi = {p.get("id"): p.get("nome") or "" for p in (f.get("profili") or [])}
    try:
        auto_pat = list(_au_cond().get("patenti") or [])                                                  # noqa: F821
    except Exception:
        auto_pat = []
    per_id = {p.get("id"): p for p in auto_pat if p.get("id")}
    usate, out = set(), []
    for x in f.get("documenti") or []:
        if x.get("tipo") != _AP_TIPO:
            continue
        p = per_id.get(x.get("auto_pat_id")) or {}
        usate.add(p.get("id"))
        out.append({"nome": nomi.get(x.get("profilo", "p0")) or p.get("nome") or "", "numero": x.get("numero") or p.get("numero") or "",
                    "categorie": p.get("categorie") or "", "scadenza": x.get("scadenza") or p.get("scadenza") or "",
                    "cqc": x.get("scadenza_cqc") or p.get("cqc") or "", "visita": p.get("visita_medica") or "", "punti": p.get("punti") or "",
                    "allegati": [a for a in (x.get("allegati") or []) if a.get("id")], "id": x.get("id")})
    for p in auto_pat:
        if p.get("id") in usate:
            continue
        out.append({"nome": p.get("nome") or "", "numero": p.get("numero") or "", "categorie": p.get("categorie") or "", "scadenza": p.get("scadenza") or "",
                    "cqc": p.get("cqc") or "", "visita": p.get("visita_medica") or "", "punti": p.get("punti") or "", "allegati": [], "id": p.get("id")})
    return out


def _ap_file(a):
    try:
        d = carica_dati(crea_archivio(), _fa_percorso_doc(a["id"]))                                      # noqa: F821
        return _ap_b64.b64decode(d["b64"]) if d.get("b64") else None
    except Exception:
        return None


def _ap_apri_patente():
    """Porta a «Auto → 🪪 Patente e multe», dove si scrivono patente, CQC, visita medica e punti."""
    try:
        con_veicoli = bool(_au_dati().get("veicoli")) and "_au_vai" in globals()                          # noqa: F821
    except Exception:
        con_veicoli = False
    if con_veicoli:
        _au_vai(_AU_SEZ[6])                                                                               # noqa: F821
    st.session_state["au_cond_libero"] = True
    st.rerun()


def ap_riquadro_patente():
    """Il riquadro «🪪 La mia patente» e i pulsanti di iPatente, in cima alla sezione Auto."""
    try:
        pats = _ap_patenti()
    except Exception:
        pats = []
    st.markdown(_AP_CSS, unsafe_allow_html=True)
    e = _ap_html.escape
    with st.container(border=True, key="ap_patente"):
        st.markdown("#### 🪪 La mia patente")
        if not pats:
            st.info("Non c'è ancora nessuna patente. Inseriscila una volta sola: compare qui e in «🪪 I miei documenti», con la scadenza della patente e della CQC.")
        for i, p in enumerate(pats):
            titolo = "Patente" + (f" {p['categorie']}" if p["categorie"] else "") + (f" di {p['nome']}" if p["nome"] else "")
            righe = [f"<div style='font-weight:800;font-size:1.08rem;margin-bottom:2px'>{e(titolo)}</div>"]
            for et, iso in (("🪪 Patente", p["scadenza"]), ("🚚 CQC (codice 95)", p["cqc"]), ("🩺 Visita medica", p["visita"])):
                s_ = _ap_stato(iso) if iso else None
                if s_:
                    righe.append(f"<div class='ap-riga'>{e(et)}: <span class='ap-pill {s_[1]}'>{e(s_[0])}</span></div>")
                elif et.startswith("🚚"):
                    righe.append(f"<div class='ap-riga'>{e(et)}: <span class='ap-pill ap-n'>scadenza non indicata</span></div>")
            if p["punti"]:
                righe.append(f"<div class='ap-riga'>⭐ Saldo punti: <b>{e(str(p['punti']))}</b></div>")
            if p["numero"]:
                righe.append(f"<div class='ap-riga' style='opacity:.85'>N. {e(p['numero'])}</div>")
            st.markdown("".join(righe), unsafe_allow_html=True)
            if not p["cqc"]:
                st.caption("Se hai la CQC, la sua scadenza è sul retro della patente, al codice 95 (colonna 12): tocca «✏️ Patente e CQC» per scriverla.")
            if p["allegati"]:
                k = f"ap_vedi_{p['id']}_{i}"
                if st.toggle("👁️ Vedi il documento della patente", key=k):
                    for j, a in enumerate(p["allegati"][:4]):
                        dati = _ap_file(a)
                        if dati is None:
                            st.caption("Non riesco ad aprire questo file: lo trovi in «🪪 I miei documenti».")
                            continue
                        mime = a.get("mime") or ("application/pdf" if str(a.get("nome", "")).lower().endswith(".pdf") else "image/webp")
                        if mime.startswith("image/"):
                            st.image(dati, width="stretch")
                        st.download_button("⬇️ Scarica " + str(a.get("nome") or "patente")[:40], dati, file_name=a.get("nome") or "patente", mime=mime,
                                           key=f"ap_dl_{p['id']}_{i}_{j}", width="stretch")
            else:
                st.caption("La foto della patente non c'è ancora: puoi aggiungerla in «🪪 I miei documenti».")
        c1, c2 = st.columns(2, gap="small")
        if c1.button("✏️ Patente e CQC", key="ap_modifica", width="stretch"):
            _ap_apri_patente()
        if "nav_vai" in globals():
            c2.button("🪪 I miei documenti", key="ap_documenti", width="stretch", on_click=nav_vai, args=("documenti",))   # noqa: F821
    with st.container(border=True, key="ap_portale"):
        st.markdown("#### 🏛️ Portale dell'Automobilista · iPatente")
        st.caption("Punti della patente, scadenze, veicoli intestati e revisioni, direttamente dal Ministero dei Trasporti. "
                   "Si entra con i propri dati (SPID, CIE o la registrazione al Portale). Gratis.")
        st.link_button("📱 Apri l'app iPatente", _AP_APP, width="stretch", type="primary")
        st.link_button("🌐 Apri il sito del Portale dell'Automobilista", _AP_SITO, width="stretch")
        st.caption("Se l'app iPatente non è sul telefono, si apre Google Play per scaricarla (è gratuita).")
