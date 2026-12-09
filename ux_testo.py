# -*- coding: utf-8 -*-
"""I — GRANDEZZA DEL TESTO (semplicità e accessibilità, fase di prova del 9/12/2026).
Ogni persona sceglie «Normale», «Grande» o «Molto grande»: tutta la pagina (scritte, pulsanti, caselle) diventa più grande
in proporzione, senza cambiare niente di quello che c'è. La scelta resta nel file della persona (vale anche al prossimo accesso).
Dove si sceglie: in fondo alla Home e in cima al menu a sinistra.
Si spegne con il gruppo I nell'interruttore ux_gruppi dei Secrets: con I spento l'app è come prima.
Nomi con prefisso «uxt_» per non scontrarsi con gli altri moduli."""
import streamlit as st

_UXT_ON = "I" in (ux_gruppi() if "ux_gruppi" in globals() else set())
_UXT_LIVELLI = {"normale": ("Normale", 1.0), "grande": ("Grande", 1.15), "molto": ("Molto grande", 1.3)}


def uxt_livello():
    ss = st.session_state
    pm = None
    try:
        pm = percorso_mio()
    except Exception:
        pm = None
    if pm and ss.get("uxt_di") != pm:                                # prima volta per questa persona: si legge la sua scelta
        try:
            v = (carica_dati(crea_archivio(), pm) or {}).get("ux_testo", "normale")
        except Exception:
            v = ss.get("uxt_livello", "normale")
        ss["uxt_livello"] = v if v in _UXT_LIVELLI else "normale"
        ss["uxt_di"] = pm
    return ss.get("uxt_livello", "normale") if ss.get("uxt_livello") in _UXT_LIVELLI else "normale"


def _uxt_scegli(chiave):
    ss = st.session_state
    v = ss.get(chiave)
    if v not in _UXT_LIVELLI:                                         # toccata di nuovo la scelta già attiva: resta com'era
        ss[chiave] = ss.get("uxt_livello", "normale")
        return
    ss["uxt_livello"] = v
    for k in ("uxt_sb", "uxt_home"):                                  # le due pulsantiere mostrano la stessa scelta
        if k != chiave:
            ss.pop(k, None)
    try:
        pm = percorso_mio()
        if pm:
            salva_file(pm, lambda d: d.__setitem__("ux_testo", v), "Grandezza del testo: " + _UXT_LIVELLI[v][0])
    except Exception:
        pass                                                          # vale comunque per questa volta


def uxt_scelta(chiave):
    """La pulsantiera «🔠 Grandezza del testo: Normale · Grande · Molto grande»."""
    ss = st.session_state
    if ss.get(chiave) not in _UXT_LIVELLI:
        ss[chiave] = uxt_livello()
    st.segmented_control("🔠 " + t("Grandezza del testo"), list(_UXT_LIVELLI), key=chiave,
                         format_func=lambda k: ("A" if k == "normale" else "A+" if k == "grande" else "A++") + "  " + t(_UXT_LIVELLI[k][0]),
                         on_change=_uxt_scegli, args=(chiave,), width="stretch")


if _UXT_ON:
    try:
        _uxt_z = _UXT_LIVELLI[uxt_livello()][1]
        if _uxt_z != 1.0:
            # «zoom» ingrandisce tutto insieme (anche ciò che ha misure fisse); la pagina va a capo da sola sul telefono
            st.markdown("<style>[data-testid='stMainBlockContainer'],[data-testid='stSidebarUserContent']{zoom:" + str(_uxt_z) + "}"
                        # i titoloni delle sezioni restano della loro misura, così le parole lunghe («dispensa») non si spezzano
                        "[data-testid='stMainBlockContainer'] h1{font-size:" + str(round(1.75 / _uxt_z, 2)) + "rem !important;"
                        "line-height:1.15 !important;word-break:normal !important;overflow-wrap:normal !important}</style>",
                        unsafe_allow_html=True)
        with st.sidebar:
            with st.container(key="uxt_menu"):
                uxt_scelta("uxt_sb")
    except Exception:
        pass

if _UXT_ON and "vm_schermata_home" in globals() and "_uxt_home_prima" not in globals():
    _uxt_home_prima = vm_schermata_home

    def vm_schermata_home():                                         # noqa: F811
        r = _uxt_home_prima()
        try:
            with st.container(key="uxt_home_box", border=True):
                uxt_scelta("uxt_home")
                st.caption(t("Se le scritte sono piccole, tocca «Grande» o «Molto grande»: vale per te anche le prossime volte."))
        except Exception:
            pass
        return r
