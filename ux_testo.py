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


# La scelta è la STESSA di «🧰 Utilità → ⚙️ Aspetto dell'app → 🔤 Grandezza dei testi» (pagine_nav.py): un solo valore,
# salvato nel file della persona in impostazioni.testo («normale», «grande», «molto grande»), che si cambia da tre posti.
_UXT_DA_PN = {"normale": "normale", "grande": "grande", "molto grande": "molto"}
_UXT_A_PN = {v: k for k, v in _UXT_DA_PN.items()}


def uxt_livello():
    ss = st.session_state
    try:
        if "pn_testo" not in ss and "pn_testo" in globals():
            pn_testo()                                                # legge dal file della persona (impostazioni.testo)
    except Exception:
        pass
    if "pn_testo" not in ss:
        try:
            d = carica_dati(crea_archivio(), percorso_mio()) or {}
            ss["pn_testo"] = (d.get("impostazioni") or {}).get("testo") or {"molto": "molto grande"}.get(d.get("ux_testo"), d.get("ux_testo")) or "normale"
        except Exception:
            return "normale"
    return _UXT_DA_PN.get(ss.get("pn_testo"), "normale")


def _uxt_scegli(chiave):
    ss = st.session_state
    v = ss.get(chiave)
    if v not in _UXT_LIVELLI:                                         # toccata di nuovo la scelta già attiva: resta com'era
        ss[chiave] = uxt_livello()
        return
    pn = _UXT_A_PN[v]
    ss["pn_testo"] = pn
    ss["pn_testo_scelta"] = pn                                        # così anche la scelta in Utilità → Aspetto dell'app è allineata
    for k in ("uxt_sb", "uxt_home"):
        if k != chiave:
            ss.pop(k, None)
    try:
        pm = percorso_mio()
        if pm:
            salva_file(pm, lambda d: d.setdefault("impostazioni", {}).__setitem__("testo", pn), "Aspetto: grandezza dei testi")
    except Exception:
        pass                                                          # vale comunque per questa volta


def uxt_scelta(chiave):
    """La pulsantiera «🔠 Grandezza del testo: Normale · Grande · Molto grande»."""
    ss = st.session_state
    ss[chiave] = uxt_livello()                                        # sempre allineata (anche se cambiata da Utilità)
    st.segmented_control("🔠 " + t("Grandezza del testo"), list(_UXT_LIVELLI), key=chiave,
                         format_func=lambda k: ("A" if k == "normale" else "A+" if k == "grande" else "A++") + "  " + t(_UXT_LIVELLI[k][0]),
                         on_change=_uxt_scegli, args=(chiave,), width="stretch")


if _UXT_ON:
    try:
        _uxt_z = _UXT_LIVELLI[uxt_livello()][1]
        if _uxt_z != 1.0:
            # «zoom» ingrandisce tutto insieme (anche ciò che ha misure fisse); la pagina va a capo da sola sul telefono
            st.markdown("<style>[data-testid='stMainBlockContainer'],[data-testid='stSidebarUserContent']{zoom:" + str(_uxt_z) + "}"
                        # la vecchia grandezza dei testi (pagine_nav.py) ingrandiva solo le scritte: qui ingrandisce già lo zoom, non due volte
                        "html:root{font-size:100% !important}"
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
