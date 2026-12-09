# ---------------------------------------------------------------------------------------------------------------------
# UX SEMPLICE — miglioramenti di semplicità e leggibilità, a GRUPPI che si accendono e si spengono.
#
#   A  Orientamento: in ogni sezione, in cima, «Sei in: …» e un pulsante largo «Torna alla Home»;
#      i 12 pulsanti delle sezioni restano tutti, raccolti in «Vai a un'altra sezione»; niente spazio vuoto in cima.
#   B  Parole e cornice: «☰ Menu» con le parole al posto delle due frecce; via le voci inglesi di Streamlit;
#      poche parole tecniche sostituite (lista _UX_PAROLE, approvata da Leonardo).
#   C  Pulsanti e testi leggibili: pulsanti alti almeno 48 px, testi piccoli ingranditi, barra delle schede senza voci
#      nascoste, omino un po' più piccolo.
#   D  Scorciatoie in Salute: in cima, quattro pulsanti grandi che portano subito al punto giusto della pagina (non si sposta niente).
#   E, F  Modalità guidata e «Dimmi che cosa devi fare»: nel file ux_guida.py.
#   G  Conferme ed errori: «✅ Salvato» dopo ogni salvataggio; se un salvataggio non riesce, un messaggio semplice che dice cosa fare.
#
# INTERRUTTORE: nei Secrets dell'app la riga   ux_gruppi = "A,B,C,D,G"   (scrivi solo i gruppi che vuoi; "nessuno" = tutti spenti).
# Senza la riga sono accesi tutti. Dopo aver cambiato i Secrets: Manage app → ⋮ → Reboot app.
# Nessuna funzione viene tolta o cambiata: cambia solo come si vede e come si trova.
# ---------------------------------------------------------------------------------------------------------------------

_UX_TUTTI = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K")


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
        st.session_state.pop("uxj_aperte", None)                     # e le «altre cose» si richiudono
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
    if "ux_striscia_guida" in globals():                              # E: la striscia «Passo 1 di 3», subito sotto «Sei in»
        try:
            ux_striscia_guida(corrente)
        except Exception:
            pass
    if "D" in _UX and corrente in _UX_SCORCIATOIE:
        try:
            ux_scorciatoie(corrente)
        except Exception:
            pass
    if "K" in _UX:                                                   # K: «Dona con PayPal» in fondo alla sezione
        st.markdown(_UX_CSS_K_SEZIONE, unsafe_allow_html=True)
    if "J" in _UX:                                                   # J: «Pagine in ordine»
        try:
            ux_pagina_ordine(corrente)
        except Exception:
            pass


# J — PAGINE IN ORDINE. Solo stile: nessun pezzo della pagina viene tolto o riscritto, cambia solo dove si vede.
# In ogni sezione il grande tasto «Informazioni» e «Cerca nei miei manuali» scendono in fondo, sotto «⚙️ Altre cose…»;
# nella Dispensa anche il pensiero del giorno e «Condividi la mia dispensa». Così, aprendo una sezione, il contenuto si vede prima.
# (In Salute ci pensa già il gruppo H.) In più si tolgono gli spazi vuoti lasciati dai pezzi invisibili.
_UXJ_ALTRE = ("[data-testid='stElementContainer']:has(.pg-card)",
              "[data-testid='stLayoutWrapper']:has(.st-key-pensiero_altro_btn)", "[data-testid='stLayoutWrapper']:has(.st-key-pe_nuove)",
              "[data-testid='stLayoutWrapper']:has([class*='st-key-ginfo_'])", "[data-testid='stElementContainer'][class*='st-key-mr_btn_']",
              "[data-testid='stLayoutWrapper']:has(.st-key-fdc_u1)")
# ogni pezzo invisibile (stili, suoni, programmini) lasciava 16 px di spazio: si segnano e lo spazio si toglie
_UXJ_JS_SPAZI = """<script>(function(){if(window.__uxSpazi)return;window.__uxSpazi=1;
function giro(){try{var m=document.querySelector("[data-testid='stMainBlockContainer'] > [data-testid='stVerticalBlock']");if(!m)return;
 [].forEach.call(m.children,function(c){var vuoto=getComputedStyle(c).display!='none'&&c.offsetHeight<=1;
  if(vuoto&&!c.hasAttribute('data-uxvuoto'))c.setAttribute('data-uxvuoto','1');else if(!vuoto&&c.hasAttribute('data-uxvuoto'))c.removeAttribute('data-uxvuoto');});
}catch(e){}}
setInterval(giro,600);giro();})();</script>"""


def ux_pagina_ordine(corrente):
    ss = st.session_state
    sel_main = "[data-testid='stMainBlockContainer'] > [data-testid='stVerticalBlock'] > "
    css = sel_main + "[data-uxvuoto]{margin-bottom:-1rem}"
    if corrente != "salute":
        aperte = bool(ss.get("uxj_aperte", False))
        if corrente == "dispensa":
            testo = "Altre cose della Dispensa: pensiero del giorno, informazioni, manuali, condivisione"
        else:
            testo = "Altre cose di questa sezione: informazioni e manuali"
        st.button(("▲ " + t("Chiudi le altre cose")) if aperte else ("⚙️ " + t(testo)), key="uxj_altre", width="stretch",
                  on_click=lambda: ss.__setitem__("uxj_aperte", not ss.get("uxj_aperte", False)))
        # i blocchi della pagina sono in colonna: con «order» il pulsante e le «altre cose» vanno in fondo, il resto resta com'è
        css += sel_main + ".st-key-uxj_altre{order:90}"
        css += ",".join(sel_main + x for x in _UXJ_ALTRE) + "{order:91" + ("" if aperte else ";display:none !important") + "}"
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)
    st.html(_UXJ_JS_SPAZI, unsafe_allow_javascript=True)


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


def ux_t(testo):
    """Nei testi lunghi: il vecchio nome «📤 Esporta» diventa quello nuovo (solo con il gruppo B acceso)."""
    if "B" not in _UX:
        return testo
    return str(testo).replace("«📤 Esporta»", "«📤 Scarica o manda i dati»").replace("**«📤 Esporta»**", "**«📤 Scarica o manda i dati»**")


def ux_p(x):
    """Parola nuova del gruppo B (se acceso), altrimenti quella di sempre. Usata nei punti dove compaiono quelle scritte."""
    return _ux_parola(x) if "B" in _UX else x


if "B" in _UX:
    try:
        st.markdown(_UX_CSS_B.replace("__MENU__", t("Menu · esci, password, lingua")), unsafe_allow_html=True)
    except Exception:
        pass

# K — «DONA CON PAYPAL» AL SUO POSTO. Il badge stava fisso in alto a sinistra, sopra la scritta «Menu · esci, password, lingua».
# Ora è dentro la pagina, centrato e un po' più grande, con le stesse onde di luce: sulla Home subito sotto i 12 pulsanti,
# nelle sezioni in fondo alla pagina. Solo stile: la donazione funziona come prima. Si spegne con K in ux_gruppi.
_UX_CSS_K = """<style>
html body .st-key-dn_badge{position:relative !important;top:auto !important;left:auto !important;right:auto !important;
 margin:18px auto 22px !important;transform:scale(1.35);transform-origin:center;z-index:1 !important}
html body .st-key-dn_badge::before,html body .st-key-dn_badge::after{left:0 !important}
html body [data-testid='stLayoutWrapper']:has(> .st-key-dn_badge){display:flex !important;justify-content:center !important}
</style>"""
_UX_CSS_K_SEZIONE = ("<style>[data-testid='stMainBlockContainer'] > [data-testid='stVerticalBlock'] > .st-key-dn_badge,"
                     "[data-testid='stMainBlockContainer'] > [data-testid='stVerticalBlock'] > [data-testid='stLayoutWrapper']:has(> .st-key-dn_badge)"
                     "{order:95}</style>")                          # nelle sezioni: in fondo, dopo le «altre cose»
if "K" in _UX:
    try:
        st.markdown(_UX_CSS_K, unsafe_allow_html=True)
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


# =====================================================================================================================
# D — SCORCIATOIE (per ora in Salute): pulsanti grandi che portano al punto giusto della pagina, senza spostare niente
# =====================================================================================================================
_UX_SCORCIATOIE = {
    "salute": [
        ("💊", "Medicinali, terapie, visite e vaccini", "[class*='st-key-tabm_']"),
        ("📋", "Scheda sanitaria, dottore e tessera", ".st-key-azioni_gruppo"),
        ("🆘", "Emergenza, medici, controlli, esenzioni", ".st-key-sp_azioni"),
        ("🔎", "Trova una farmacia aperta", ".st-key-fa_trova"),
    ],
}


def ux_scorciatoie(corrente):
    import html as _h
    voci = "".join(
        f"<button type='button' class='ux-sc' data-dove=\"{_h.escape(sel)}\"><span class='ux-sc-i'>{ic}</span>{_h.escape(t(txt))}</button>"
        for ic, txt, sel in _UX_SCORCIATOIE[corrente])
    st.html(
        "<style>.ux-scorc{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:2px 0 6px}"
        ".ux-scorc-t{grid-column:1/-1;color:#cfe8ff;font-weight:800;font-size:15px;margin:0 0 2px}"
        ".ux-sc{min-height:64px;border-radius:14px;border:2px solid #4fc3f7;background:#0f1830;color:#fff;font-weight:800;font-size:15px;"
        "line-height:1.2;padding:8px 8px;display:flex;align-items:center;gap:8px;text-align:left;cursor:pointer}"
        ".ux-sc:active{transform:scale(.97)}.ux-sc-i{font-size:24px;flex:0 0 auto}</style>"
        f"<div class='ux-scorc'><div class='ux-scorc-t'>{_h.escape(t('Vai subito a:'))}</div>{voci}</div>"
        "<script>(function(){document.querySelectorAll('.ux-sc').forEach(function(b){if(b._ux)return;b._ux=1;"
        "b.addEventListener('click',function(){var e=document.querySelector(b.getAttribute('data-dove'));"
        "if(e){e.scrollIntoView({behavior:'auto',block:'start'});var m=document.querySelector('[data-testid=stMain]');"
        "try{if(m)m.scrollBy(0,-70)}catch(x){}}});});})();</script>",
        unsafe_allow_javascript=True)


# =====================================================================================================================
# G — CONFERME ED ERRORI CHIARI
# =====================================================================================================================
import time as _ux_time


def ux_testo_errore(e):
    """La spiegazione semplice di un salvataggio non riuscito (senza codici tecnici), con cosa fare."""
    nome, testo = type(e).__name__, str(e)
    if nome == "ChiaveDocumentiErrata":
        spiega = testo
    elif nome == "Conflitto":
        spiega = t("qualcun altro stava salvando nello stesso momento. Riprova.")
    elif "Timeout" in nome or "Connection" in nome or "timed out" in testo.lower() or "Max retries" in testo:
        spiega = t("la connessione internet è lenta o assente. Controlla il Wi-Fi o i dati del telefono e riprova.")
    elif "permission" in testo.lower() or "not permitted" in testo.lower() or "403" in testo or "401" in testo:
        spiega = t("l'archivio dei dati non accetta il salvataggio in questo momento. Riprova tra qualche minuto; se succede ancora, avvisa chi gestisce l'app.")
    else:
        spiega = t("riprova tra qualche secondo. Se succede ancora, avvisa chi gestisce l'app.")
    return spiega + " " + t("Quello che hai scritto è ancora sulla pagina.")


def _ux_errore_semplice(e):
    """Lo stesso errore (stesso tipo e stessi dati), ma con il testo semplice: così gli avvisi già presenti nell'app
    («Non sono riuscito a salvare: …») mostrano la frase comprensibile invece del codice tecnico."""
    if type(e).__name__ in ("ChiaveDocumentiErrata", "Conflitto"):
        return e
    try:
        nuovo = type(e)(ux_testo_errore(e))
        nuovo.__dict__.update(getattr(e, "__dict__", {}))                # stessi dati (per esempio la risposta del server)
        return nuovo
    except Exception:
        return e


if "G" in _UX and "salva_file" in globals() and "_ux_salva_prima" not in globals():
    _ux_salva_prima = salva_file

    def salva_file(nome, fn, messaggio):                             # noqa: F811
        try:
            r = _ux_salva_prima(nome, fn, messaggio)
        except Exception as e:
            if type(e).__name__ in ("RerunException", "StopException"):
                raise
            semplice = _ux_errore_semplice(e)                        # stesso errore, testo semplice: chi lo mostrava ora mostra la frase chiara
            if semplice is e:
                raise
            raise semplice from e
        try:
            st.session_state["ux_salvato"] = _ux_time.time()
            st.toast("✅ " + t("Salvato"))                          # se la pagina non si ridisegna, si vede subito…
        except Exception:
            pass
        return r

if "G" in _UX:                                                         # …se invece si ridisegna subito dopo, si vede qui, all'inizio del giro dopo
    try:
        _ux_s = st.session_state.get("ux_salvato")
        if _ux_s and _ux_time.time() - _ux_s < 6:
            st.toast("✅ " + t("Salvato"))
        if _ux_s:
            st.session_state.pop("ux_salvato", None)
    except Exception:
        pass
