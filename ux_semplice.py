# ---------------------------------------------------------------------------------------------------------------------
# UX SEMPLICE — miglioramenti di semplicità e leggibilità, a GRUPPI che si accendono e si spengono.
#
#   A  Orientamento: in ogni sezione, in cima, «Sei in: …» e un pulsante largo «Torna alla Home»;
#      i 12 pulsanti delle sezioni restano tutti, raccolti in «Vai a un'altra sezione»; niente spazio vuoto in cima.
#   B  Parole e cornice: «☰ Menu» con le parole al posto delle due frecce; via le voci inglesi di Streamlit;
#      poche parole tecniche sostituite (lista _UX_PAROLE, approvata da Leonardo).
#   C  Pulsanti e testi leggibili: pulsanti alti almeno 48 px, testi piccoli ingranditi, barra in basso senza voci
#      nascoste, omino un po' più piccolo.
#
# INTERRUTTORE: nei Secrets dell'app la riga   ux_gruppi = "A,B,C"   (scrivi solo i gruppi che vuoi; "nessuno" = tutti spenti).
# Senza la riga sono accesi tutti e tre. Dopo aver cambiato i Secrets: Manage app → ⋮ → Reboot app.
# Nessuna funzione viene tolta o cambiata: cambia solo come si vede e come si trova.
# ---------------------------------------------------------------------------------------------------------------------

_UX_TUTTI = ("A", "B", "C")


def ux_gruppi():
    try:
        v = segreto("ux_gruppi")
    except Exception:
        v = None
    if v is None:
        return set(_UX_TUTTI)
    if isinstance(v, (list, tuple)):
        v = ",".join(str(x) for x in v)
    v = str(v).upper().replace(" ", "")
    if v in ("", "NESSUNO", "NO", "SPENTO"):
        return set()
    return {g for g in v.split(",") if g in _UX_TUTTI}


_UX = ux_gruppi()


# =====================================================================================================================
# A — ORIENTAMENTO
# =====================================================================================================================
_UX_CSS_A = """<style>
/* niente mezza schermata vuota in cima: il contenuto parte subito sotto la riga di Streamlit */
[data-testid="stMainBlockContainer"]{padding-top:3.6rem !important}
/* gli elementi invisibili prima dei 12 pulsanti (stili e piccoli programmi, alti 0 px) non lasciano più 16 px di spazio ciascuno */
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]>*:has(~ * .st-key-nav_pagine):not(:has(.st-key-ux_barra)):not(:has([data-testid="stAlert"],[data-testid="stAlertContainer"],[data-testid="stButton"],img,p,h1,h2,h3)){margin-bottom:-1rem !important}
/* i contenitori vuoti dei piccoli programmi (st.html senza niente da mostrare) non lasciano spazio */
[data-testid="stVerticalBlock"]>[data-testid="stElementContainer"]:has(> [data-testid="stHtml"]:empty){margin-bottom:-1rem !important}
/* il vecchio «VitaMemo · Home» è sostituito dalla barra «Sei in» (stessa funzione, più chiaro) */
.st-key-vm_torna{display:none !important}
.st-key-ux_barra{background:linear-gradient(135deg,#04060d 0%,#0b1f4a 60%,#123a8a 100%);border:2px solid #4fc3f7;border-radius:18px;
  padding:10px 12px 12px;margin:0 0 10px;box-shadow:0 0 12px rgba(79,195,247,.45)}
.ux-dove{color:#cfe8ff;font-size:15px;font-weight:700;margin:0 0 2px}
.ux-dove b{display:block;color:#fff;font-size:26px;font-weight:900;line-height:1.15;text-shadow:0 0 8px rgba(79,195,247,.8)}
.st-key-ux_home button{min-height:52px !important;border-radius:14px !important;background:#4fc3f7 !important;border:0 !important}
.st-key-ux_home button p{color:#04060d !important;font-weight:900 !important;font-size:17px !important}
.st-key-ux_altre button{min-height:48px !important;border-radius:14px !important;background:transparent !important;border:2px solid #4fc3f7 !important}
.st-key-ux_altre button p{color:#fff !important;font-weight:800 !important;font-size:16px !important}
</style>"""
_UX_CSS_NAV_CHIUSO = ("<style>[data-testid='stLayoutWrapper']:has(> .st-key-nav_pagine),.st-key-nav_pagine,"
                      ".st-key-nav_pagine[data-testid='stVerticalBlock']{display:none !important}</style>")


def _ux_nome_sezione(corrente):
    for voce in globals().get("_PN_VOCI", []) or []:
        try:
            if voce[0] == corrente:
                return str(voce[1])
        except Exception:
            pass
    return str(globals().get("_VM_NOMI", {}).get(corrente) or corrente).capitalize()


def _ux_alterna_altre():
    st.session_state["ux_altre"] = not st.session_state.get("ux_altre", False)


def _ux_a_casa():
    st.session_state["ux_altre"] = False
    if "vm_vai_home" in globals():
        vm_vai_home()


def ux_barra_sezione(corrente):
    if st.session_state.get("ux_ultima") != corrente:              # arrivato in un'altra sezione: l'elenco delle sezioni si richiude
        st.session_state["ux_ultima"] = corrente
        st.session_state["ux_altre"] = False
    aperte = bool(st.session_state.get("ux_altre", False))
    st.markdown(_UX_CSS_A + ("" if aperte else _UX_CSS_NAV_CHIUSO), unsafe_allow_html=True)
    with st.container(key="ux_barra"):
        st.markdown(f"<div class='ux-dove'>{t('📍 Sei in:')}<b>{_ux_nome_sezione(corrente)}</b></div>", unsafe_allow_html=True)
        with st.container(key="ux_home"):
            st.button("🏠 " + t("Torna alla Home"), key="ux_home_btn", width="stretch", on_click=_ux_a_casa,
                      help=t("Torna alla schermata iniziale con i 12 pulsanti"))
        with st.container(key="ux_altre"):
            st.button(("✖ " + t("Chiudi l'elenco delle sezioni")) if aperte else ("🔀 " + t("Vai a un'altra sezione")),
                      key="ux_altre_btn", width="stretch", on_click=_ux_alterna_altre)


if "A" in _UX and "nav_pagine" in globals() and "_ux_nav_prima" not in globals():
    _ux_nav_prima = nav_pagine

    def nav_pagine(corrente):                                        # noqa: F811
        try:
            ux_barra_sezione(corrente)
        except Exception:
            pass
        return _ux_nav_prima(corrente)

if "A" in _UX and "nav_vai" in globals() and "_ux_vai_prima" not in globals():
    _ux_vai_prima = nav_vai

    def nav_vai(sezione):                                            # noqa: F811
        st.session_state["ux_altre"] = False                        # scelta un'altra sezione: l'elenco si richiude
        return _ux_vai_prima(sezione)


# =====================================================================================================================
# B — PAROLE E CORNICE
# =====================================================================================================================
_UX_CSS_B = """<style>
/* le voci inglesi di Streamlit (Deploy, menu ⋮, Share…) non servono a chi usa l'app */
[data-testid="stAppDeployButton"],[data-testid="stMainMenu"],[data-testid="stToolbarActions"]{display:none !important}
/* la riga in cima ha uno sfondo: scorrendo, il contenuto passa sotto e non si sovrappone al pulsante «Menu» */
header.stAppHeader,header[data-testid="stHeader"]{background:rgba(4,6,13,.96) !important}
/* le due frecce del menu laterale diventano un pulsante con le parole */
[data-testid="stExpandSidebarButton"]{width:auto !important;height:44px !important;padding:0 14px 0 10px !important;border-radius:22px !important;
  background:#0f1830 !important;border:2px solid #4fc3f7 !important;display:flex !important;align-items:center !important;gap:6px}
[data-testid="stExpandSidebarButton"]::after{content:"__MENU__";color:#fff;font-weight:800;font-size:15px;white-space:nowrap}
</style>"""

# parole da sostituire (proposte nella relazione del 9/12/2026, da approvare). Chiave = testo di oggi, valore = testo nuovo.
_UX_PAROLE = {
    "📤 Esporta: scarica o invia i dati (PDF, ZIP, email, WhatsApp…)": "📤 Scarica o manda i dati (documento da stampare, email, WhatsApp)",
    "🕘 Storico delle modifiche di questa sezione": "🕘 Cosa è stato cambiato e quando, in questa sezione",
    "🕘 Storico delle modifiche": "🕘 Cosa è stato cambiato e quando",
    "Schede": "Vista a riquadri",
    "Tabella": "Vista a elenco",
}


def _ux_parola(x):
    try:
        s = str(x)
    except Exception:
        return x
    if s in _UX_PAROLE:
        return _UX_PAROLE[s]
    if s.startswith("🛟 Backup, ripristino e spazio"):                 # anche con «· ⚠️ backup da fare» dopo
        return s.replace("🛟 Backup, ripristino e spazio", "🛟 Copia di sicurezza, ripristino e spazio", 1)
    return x


def ux_p(x):
    """Parola nuova del gruppo B (se acceso), altrimenti quella di sempre. Usata nei punti dove compaiono quelle scritte."""
    return _ux_parola(x) if "B" in _UX else x


if "B" in _UX:
    try:
        st.markdown(_UX_CSS_B.replace("__MENU__", t("Menu · esci, password, lingua")), unsafe_allow_html=True)
    except Exception:
        pass


# =====================================================================================================================
# C — PULSANTI E TESTI LEGGIBILI
# =====================================================================================================================
_UX_CSS_C = """<style>
/* pulsanti comodi per il dito (48 px è la misura consigliata) */
.stButton>button,.stDownloadButton>button,.stLinkButton>a,[data-testid="stFormSubmitButton"]>button,.stPopover>div>button{min-height:48px !important}
/* testi piccoli: almeno 15 px */
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{font-size:15px !important;line-height:1.4 !important}
[data-testid="stWidgetLabel"] p{font-size:15px !important}
[data-testid="stExpander"] summary p{font-size:16px !important}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{font-size:16px !important}
/* la barra delle schede (Medicinali, Terapie… / Dispensa, Aggiungi…): non galleggia più sul fondo coprendo il contenuto,
   sta al suo posto nella pagina, a tutta larghezza, con TUTTE le voci in vista (su più righe se servono, niente da far scorrere) */
html body div[role="tablist"][role="tablist"]{position:static !important;left:auto !important;right:auto !important;bottom:auto !important;top:auto !important;
  transform:none !important;width:100% !important;max-width:100% !important;flex-wrap:wrap !important;overflow:visible !important;
  border-radius:20px !important;justify-content:flex-start !important;row-gap:4px !important;margin:4px 0 10px !important}
html body div[role="tablist"] [role="tab"]{flex:1 0 30% !important;min-width:0 !important;padding:6px 2px !important}
html body div[role="tablist"] [role="tab"] p{font-size:.8rem !important;white-space:nowrap !important;text-align:center !important}
/* l'omino un po' più piccolo, così copre meno le scritte (si può sempre spostare col dito) */
#asst-btn{width:54px !important;height:54px !important}
</style>"""

if "C" in _UX:
    try:
        st.markdown(_UX_CSS_C, unsafe_allow_html=True)
    except Exception:
        pass
