# -*- coding: utf-8 -*-
"""VITAMEMO · SISTEMA GRAFICO «VETRO 3D» (design system unico, 04/12/2026).

Stesso linguaggio dei pulsanti della schermata iniziale: vetro lucido con riflesso in alto, doppio bordo luminoso,
rilievo 3D, bagliore al neon del colore della sezione, pressione al tocco, pallino giallo-verde con il numero degli avvisi.
SOLO GRAFICA: nessuna funzione, nessun dato, nessun collegamento cambia. Le scritte restano testi veri (traducibili).

COME SI USA (per ogni gruppo di pulsanti, sempre lo stesso modo):
  1. i pulsanti stanno in un contenitore con una chiave (st.container(key=...)) registrato in VG_GRUPPI_3D;
  2. ogni pulsante riceve il suo colore con vg_colori({chiave_pulsante: (colore_chiaro, colore_scuro)}) → variabili --vg1/--vg2;
  3. il numero degli avvisi si scrive nella scritta con vg_numero(n) (diventa il pallino luminoso nell'angolo);
  4. il pulsante della pagina in cui sei ha la chiave che comincia con il prefisso «attivo» (anello bianco).
Componenti pronti: pulsante 3D (principale), pulsante di navigazione (barra «VitaMemo · Home»), pallino del numero,
pulsazione «ci sono avvisi», scheda vetro (vg_scheda_html). Variabili comuni in :root (--vg-*).

DOVE VALE: in TUTTA l'app (05/12/2026). Tre livelli, tutti automatici:
  • gruppi colorati (VG_GRUPPI_3D): vetro 3D pieno, ognuno coi suoi colori letti dal suo stile;
  • tutti gli altri pulsanti, campi, riquadri apribili, moduli, schede, finestre, menu, tabelle, avvisi, numeri, barre:
    vetro col colore della SEZIONE in cui sei (variabili --vgs1/--vgs2, scritte dalla pulsantiera);
  • riquadri chiari fatti a mano (VG_SCHEDE_CHIARE): vetro scuro col loro bordo colorato.
Le funzioni NUOVE prendono lo stesso aspetto da sole (st.button, st.expander, st.dialog… non serve fare niente).
Esclusi apposta: i pulsanti trasparenti sopra le immagini (schermata iniziale, fotocamera) e la firma.
Se questo file manca, l'app funziona come prima.
Caricato dopo vitamemo_tema.py."""

# gruppi di pulsanti colorati che usano il vetro 3D PIENO (come la schermata iniziale). Una chiave che finisce con «_» vale come prefisso.
# Il colore di ogni pulsante si legge da solo dal suo stile (vg_colori_letti); senza colore prende quello della sezione.
VG_GRUPPI_3D = ["nav_pagine", "amm_hub", "lv_hub", "au_hub", "dg_hub", "sp_azioni", "ss_hub", "sz_tiles", "an_top", "an_tools_",
                "fa_dottore_btn2", "fa_gruppo_btn2", "fa_ts_btn2"]


def _vg_g(g):
    return f"[class*='st-key-{g}']" if g.endswith("_") else f".st-key-{g}"

# colori delle sezioni (gli stessi della schermata iniziale): (chiaro, scuro)
VG_COLORI_SEZIONI = {
    "dispensa": ("#2ec4a6", "#00695c"), "salute": ("#ff6f60", "#b71c1c"), "documenti": ("#42b0ff", "#01579b"),
    "archivio": ("#7986cb", "#283593"), "casa": ("#ffb74d", "#d84315"), "lavoro": ("#90a4ae", "#37474f"),
    "auto": ("#4dd0e1", "#006064"), "animali": ("#e8b43c", "#8a5a00"), "chat": ("#26c6da", "#00838f"),
    "utilita": ("#c46bdc", "#4a148c"),
}


def vg_numero(n):
    """Il numero degli avvisi dentro la scritta di un pulsante: diventa il pallino luminoso nell'angolo (la logica del conteggio non cambia)."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    return f" :orange-badge[{n}]" if n > 0 else ""


def vg_colori(colori):
    """{chiave_pulsante: (chiaro, scuro)} → regole CSS con le variabili di colore del vetro 3D."""
    return "".join(f"html body .st-key-{k}.st-key-{k}{{--vg1:{c1};--vg2:{c2}}}" for k, (c1, c2) in colori.items())     # vale anche sopra la riserva del gruppo


def vg_scheda_html(contenuto_html, colore="#4fc3f7"):
    """Scheda/riquadro informativo in vetro con bordo luminoso del colore dato (componente riutilizzabile)."""
    return f"<div class='vg-scheda' style='--vg1:{colore}'>{contenuto_html}</div>"


def _vg_sel(*parti):
    """Selettori per tutti i gruppi 3D (alta precisione, così valgono sopra gli stili vecchi delle singole pagine)."""
    return ",".join(f"html body {_vg_g(g)} .stButton button{p}" for g in VG_GRUPPI_3D for p in parti)


def vg_css():
    B, P = _vg_sel(""), _vg_sel(" p")
    return (
        ":root{--vgs1:#4fc3f7;--vgs2:#0b3a8a;--vg-sfondo:#04060d;--vg-notte:#0b1f4a;--vg-neon:#ccff00;--vg-ciano:#4fc3f7;--vg-raggio:22px;--vg-testo:#ffffff}"
        # ---------- PULSANTE 3D (principale) ----------
        + ",".join(f"html body {_vg_g(g)}" for g in VG_GRUPPI_3D) + "{--vg1:var(--vgs1);--vg2:var(--vgs2)}"     # riserva: il colore della sezione (ogni pulsante ha il suo)
        + B + "{position:relative !important;overflow:visible !important;isolation:isolate;"
        "width:100% !important;min-height:64px !important;padding:8px 12px !important;border-radius:var(--vg-raggio) !important;"
        "border:2.5px solid var(--vg1) !important;color:var(--vg-testo) !important;"
        "background:"
        "linear-gradient(180deg,rgba(255,255,255,.42) 0%,rgba(255,255,255,.14) 38%,rgba(255,255,255,0) 50%),"
        "radial-gradient(130% 85% at 50% 118%,color-mix(in srgb,var(--vg1) 85%,#fff 15%) 0%,transparent 62%),"
        "linear-gradient(160deg,color-mix(in srgb,var(--vg1) 92%,#fff 8%) 0%,var(--vg2) 78%,color-mix(in srgb,var(--vg2) 70%,#000 30%) 100%) !important;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.42),inset 0 0 0 5px color-mix(in srgb,var(--vg2) 60%,transparent),"
        "inset 0 -10px 16px rgba(0,0,0,.38),inset 0 8px 12px rgba(255,255,255,.22),"
        "0 0 16px 2px color-mix(in srgb,var(--vg1) 60%,transparent),0 5px 0 color-mix(in srgb,var(--vg2) 75%,#000 25%),0 10px 18px rgba(0,0,0,.55) !important;"
        "transition:transform .12s ease,box-shadow .12s ease,filter .12s ease !important;-webkit-tap-highlight-color:transparent}"
        # riflesso che scorre piano sul vetro (leggero)
        + _vg_sel("::before") + "{content:'';position:absolute;inset:3px;border-radius:calc(var(--vg-raggio) - 4px);pointer-events:none;z-index:-1;"
        "background:linear-gradient(105deg,transparent 35%,rgba(255,255,255,.28) 48%,transparent 60%) no-repeat;background-size:260% 100%;"
        "background-position:130% 0;animation:vg-riflesso 7s ease-in-out infinite}"
        + P + "{color:#fff !important;font-weight:900 !important;font-size:1.05rem !important;line-height:1.18 !important;margin:0 !important;"
        "text-shadow:0 2px 3px rgba(0,0,0,.6),0 0 10px color-mix(in srgb,var(--vg2) 80%,transparent) !important;overflow-wrap:anywhere}"
        # icona (la prima lettera è l'emoji) più grande e in rilievo
        + _vg_sel(" p::first-letter") + "{font-size:1.45em;filter:drop-shadow(0 2px 2px rgba(0,0,0,.45))}"
        + _vg_sel(":hover") + "{filter:brightness(1.08) saturate(1.06)}"
        + _vg_sel(":active") + "{transform:translateY(3px) scale(.985) !important;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.42),inset 0 -6px 12px rgba(0,0,0,.42),0 0 22px 4px color-mix(in srgb,var(--vg1) 70%,transparent),"
        "0 2px 0 color-mix(in srgb,var(--vg2) 75%,#000 25%),0 4px 10px rgba(0,0,0,.5) !important}"
        + _vg_sel(":focus-visible") + "{outline:3px solid #fff !important;outline-offset:2px}"
        # ---------- PALLINO DEL NUMERO (come nella schermata iniziale) ----------
        + _vg_sel(" .stMarkdownBadge") + "{position:absolute !important;top:-12px;right:-8px;z-index:3;min-width:32px;height:32px;padding:0 7px !important;"
        "display:inline-flex !important;align-items:center;justify-content:center;border-radius:999px !important;"
        "background:radial-gradient(circle at 35% 30%,#f4ff9a 0%,var(--vg-neon) 45%,#8fbf00 100%) !important;color:#0d1a00 !important;"
        "-webkit-text-fill-color:#0d1a00 !important;font-size:1.05rem !important;font-weight:900 !important;text-shadow:none !important;"
        "border:2px solid rgba(255,255,255,.85);box-shadow:0 0 8px 2px rgba(204,255,0,.9),0 0 20px 6px rgba(204,255,0,.45);animation:vg-numero 1.6s ease-in-out infinite}"
        # ---------- PULSAZIONE «CI SONO AVVISI» ----------
        + _vg_sel(":has(.stMarkdownBadge)") + "{padding-right:30px !important;animation:vg-pulsa 1.6s ease-in-out infinite !important;outline:none !important}"
        # ---------- PULSANTE DELLA PAGINA IN CUI SEI ----------
        + ",".join(f"html body {_vg_g(g)} [class*='st-key-navpa_'] .stButton button,html body {_vg_g(g)} .stButton button[kind='primary']" for g in VG_GRUPPI_3D)
        + "{outline:3px solid #fff !important;outline-offset:-8px !important}"
        # ---------- BARRA DI NAVIGAZIONE «🌐 VitaMemo · Home» ----------
        "html body .st-key-vm_torna .stButton button{position:relative !important;overflow:hidden !important;min-height:54px !important;border-radius:18px !important;"
        "border:2.5px solid var(--vg-ciano) !important;"
        "background:linear-gradient(180deg,rgba(255,255,255,.30) 0%,rgba(255,255,255,.08) 40%,rgba(255,255,255,0) 52%),"
        "linear-gradient(135deg,#04060d 0%,var(--vg-notte) 55%,#1550b8 100%) !important;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.28),inset 0 -8px 14px rgba(0,0,0,.45),0 0 18px 2px rgba(79,195,247,.55),0 5px 0 #061433,0 9px 16px rgba(0,0,0,.5) !important}"
        "html body .st-key-vm_torna .stButton button p{color:#fff !important;font-weight:900 !important;font-size:1.1rem !important;"
        "text-shadow:0 0 10px rgba(79,195,247,.95),0 2px 3px rgba(0,0,0,.6) !important}"
        "html body .st-key-vm_torna .stButton button p::first-letter{font-size:1.35em}"
        "html body .st-key-vm_torna .stButton button:active{transform:translateY(3px) !important}"
        # ---------- SCHEDA VETRO ----------
        ".vg-scheda{--vg1:#4fc3f7;position:relative;border-radius:18px;padding:12px 14px;margin:8px 0;color:#eaf2ff;"
        "background:linear-gradient(180deg,rgba(255,255,255,.10),rgba(255,255,255,0) 45%),rgba(14,24,50,.82);border:2px solid color-mix(in srgb,var(--vg1) 80%,transparent);"
        "box-shadow:inset 0 0 0 1px rgba(255,255,255,.12),0 0 14px color-mix(in srgb,var(--vg1) 40%,transparent),0 6px 16px rgba(0,0,0,.45)}"
        # ---------- ANIMAZIONI ----------
        "@keyframes vg-riflesso{0%,70%{background-position:130% 0}100%{background-position:-130% 0}}"
        "@keyframes vg-pulsa{0%,100%{filter:brightness(1)}50%{filter:brightness(1.22) saturate(1.15);"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.5),inset 0 -10px 16px rgba(0,0,0,.35),0 0 24px 7px rgba(204,255,0,.75),0 5px 0 rgba(0,0,0,.45),0 10px 18px rgba(0,0,0,.55)}}"
        "@keyframes vg-numero{0%,100%{transform:scale(1)}50%{transform:scale(1.13)}}"
        # ---------- TELEFONO / ACCESSIBILITÀ ----------
        "@media (max-width:380px){" + P + "{font-size:.97rem !important}" + B + "{padding:8px 8px !important}}"
        "@media (prefers-reduced-motion:reduce){" + _vg_sel("", "::before", " .stMarkdownBadge") + "{animation:none !important;transition:none !important}}"
    )


# =====================================================================================================================
# TUTTA L'APP: tutti gli altri pulsanti, campi, riquadri, finestre, schede, tabelle, menu, avvisi.
# • Gli SFONDI sono scritti con precisione zero (:where): dove una pagina ha già un colore suo (un pulsante rosso «Elimina»,
#   una scheda colorata) quello resta; tutto il resto prende il vetro col colore della sezione in cui sei.
# • Il RILIEVO (riflesso in alto e bordo interno luminoso) è un velo sopra il pulsante: vale anche sui colori propri.
# • Vale da solo anche per le funzioni future: nessuna pagina deve fare niente.
# =====================================================================================================================
_VG_FUORI = "[class*='st-key-vmh_'],.st-key-vm_home,[class*='st-key-fotocam_'],.st-key-vm_torna," + ",".join(_vg_g(g) for g in VG_GRUPPI_3D)


def _vg_tutti(parte=""):
    """Tutti i pulsanti dell'app, tranne quelli sopra un'immagine (schermata iniziale, fotocamera) e i gruppi 3D pieni."""
    basi = (".stButton>button", ".stDownloadButton>button", ".stFormSubmitButton>button", ".stLinkButton>a", "[data-testid='stPopover']>div>button")
    return ",".join(f"html body {b}:not(:is({_VG_FUORI}) *){parte}" for b in basi)


def vg_css_tutti():
    T = _vg_tutti
    sez_bordo = "color-mix(in srgb,var(--vgs1) 70%,#ffffff 10%)"
    return (
        # ---------- PULSANTI NORMALI: vetro scuro col bordo e il bagliore della sezione ----------
        ":where(.stButton,.stDownloadButton,.stFormSubmitButton,[data-testid='stPopover']>div)>button:where(:not([kind='primary']):not([kind='primaryFormSubmit'])),:where(.stLinkButton)>a"
        "{background:linear-gradient(180deg,rgba(255,255,255,.10) 0%,rgba(255,255,255,0) 55%),linear-gradient(160deg,color-mix(in srgb,var(--vgs2) 30%,#0e1a38) 0%,#0a1430 100%) !important;"
        f"border:2px solid {sez_bordo} !important;border-radius:16px !important;"
        "box-shadow:0 0 12px color-mix(in srgb,var(--vgs1) 35%,transparent),0 4px 0 #050b1c,0 7px 14px rgba(0,0,0,.45) !important}"
        # ---------- PULSANTI PRINCIPALI: vetro pieno col colore della sezione ----------
        ":where(.stButton,.stDownloadButton,.stFormSubmitButton)>button:where([kind='primary'],[kind='primaryFormSubmit'])"
        "{background:linear-gradient(180deg,rgba(255,255,255,.34) 0%,rgba(255,255,255,.10) 40%,rgba(255,255,255,0) 52%),"
        "linear-gradient(160deg,color-mix(in srgb,var(--vgs1) 92%,#fff 8%) 0%,var(--vgs2) 85%) !important;border:2px solid var(--vgs1) !important;border-radius:16px !important;"
        "box-shadow:0 0 16px color-mix(in srgb,var(--vgs1) 55%,transparent),0 4px 0 color-mix(in srgb,var(--vgs2) 70%,#000 30%),0 8px 16px rgba(0,0,0,.5) !important}"
        ":where(.stButton,.stDownloadButton,.stFormSubmitButton)>button:where([kind='primary'],[kind='primaryFormSubmit']) p{color:#fff !important;text-shadow:0 1px 3px rgba(0,0,0,.55)}"
        # ---------- RILIEVO su TUTTI i pulsanti (anche quelli coi colori propri) ----------
        + T("") + "{position:relative;isolation:isolate;transition:transform .12s ease,filter .12s ease;-webkit-tap-highlight-color:transparent}"
        + T("::before") + "{content:'';position:absolute;inset:0;border-radius:inherit;pointer-events:none;z-index:-1;"
        "background:linear-gradient(180deg,rgba(255,255,255,.26) 0%,rgba(255,255,255,.07) 40%,rgba(255,255,255,0) 52%)}"
        + T("::after") + "{content:'';position:absolute;inset:0;border-radius:inherit;pointer-events:none;z-index:-1;"
        "box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.22),inset 0 -6px 10px rgba(0,0,0,.30),inset 0 4px 6px rgba(255,255,255,.10)}"
        + T(":active") + "{transform:translateY(2px) scale(.99)}"
        + T(":hover") + "{filter:brightness(1.08)}"
        + T(":disabled") + "{filter:grayscale(.5) brightness(.8)}"
        + T(" .stMarkdownBadge") + "{position:absolute !important;top:-10px;right:-6px;z-index:3;min-width:28px;height:28px;padding:0 6px !important;display:inline-flex !important;"
        "align-items:center;justify-content:center;border-radius:999px !important;background:radial-gradient(circle at 35% 30%,#f4ff9a 0%,var(--vg-neon) 45%,#8fbf00 100%) !important;"
        "color:#0d1a00 !important;-webkit-text-fill-color:#0d1a00 !important;font-weight:900 !important;border:2px solid rgba(255,255,255,.85);"
        "box-shadow:0 0 8px 2px rgba(204,255,0,.9),0 0 18px 5px rgba(204,255,0,.4);animation:vg-numero 1.6s ease-in-out infinite}"
        # ---------- CAMPI (testo, numeri, date, scelte) ----------
        "html body div[data-baseweb='input'],html body div[data-baseweb='textarea'],html body div[data-baseweb='select']>div,html body div[data-testid='stNumberInputContainer']"
        "{border-radius:14px !important;border:1.5px solid color-mix(in srgb,var(--vgs1) 45%,#2a3d6b) !important;"
        "box-shadow:inset 0 2px 6px rgba(0,0,0,.55),inset 0 -1px 0 rgba(255,255,255,.06) !important;transition:box-shadow .15s ease,border-color .15s ease}"
        "html body div[data-baseweb='input']:focus-within,html body div[data-baseweb='textarea']:focus-within,html body div[data-baseweb='select']>div:focus-within"
        "{border-color:var(--vgs1) !important;box-shadow:inset 0 2px 6px rgba(0,0,0,.5),0 0 0 2px color-mix(in srgb,var(--vgs1) 35%,transparent),0 0 14px color-mix(in srgb,var(--vgs1) 45%,transparent) !important}"
        "html body [data-testid='stWidgetLabel'] p{font-weight:700}"
        # ---------- RIQUADRI APRIBILI, CONTENITORI, MODULI ----------
        "html body div[data-testid='stExpander']>details,html body div[data-testid='stForm'],html body div[data-testid='stVerticalBlockBorderWrapper']"
        "{border-radius:18px !important}"
        "html body div[data-testid='stExpander'],html body div[data-testid='stForm']"
        "{border-radius:18px !important;border:1.5px solid color-mix(in srgb,var(--vgs1) 45%,transparent) !important;"
        "background:linear-gradient(180deg,rgba(255,255,255,.07) 0%,rgba(255,255,255,0) 38%),rgba(14,24,50,.80) !important;"
        "box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 0 14px color-mix(in srgb,var(--vgs1) 18%,transparent),0 6px 16px rgba(0,0,0,.4) !important}"
        "html body div[data-testid='stExpander'] summary{border-radius:16px !important;font-weight:800}"
        "html body div[data-testid='stExpander'] summary:hover{background:color-mix(in srgb,var(--vgs1) 10%,transparent) !important}"
        "html body div[data-testid='stExpander'] details[open]>summary{border-bottom:1px solid color-mix(in srgb,var(--vgs1) 30%,transparent)}"
        # ---------- SCHEDE (tab) ----------
        "html body [role='tablist']{border-radius:999px !important}"
        "html body button[role='tab'][aria-selected='true']{background:linear-gradient(180deg,rgba(255,255,255,.32) 0%,rgba(255,255,255,.08) 42%,rgba(255,255,255,0) 52%),"
        "linear-gradient(160deg,var(--vgs1),var(--vgs2)) !important;box-shadow:0 0 14px color-mix(in srgb,var(--vgs1) 60%,transparent),inset 0 0 0 1.5px rgba(255,255,255,.35) !important}"
        # ---------- FINESTRE E POPUP ----------
        "html body div[data-testid='stDialog'] div[role='dialog']{border-radius:22px !important;border:2px solid color-mix(in srgb,var(--vgs1) 75%,transparent) !important;"
        "background:linear-gradient(180deg,rgba(255,255,255,.08) 0%,rgba(255,255,255,0) 22%),#081022 !important;"
        "box-shadow:inset 0 0 0 1px rgba(255,255,255,.10),0 0 30px color-mix(in srgb,var(--vgs1) 40%,transparent),0 18px 40px rgba(0,0,0,.6) !important}"
        "html body div[data-testid='stPopoverBody'],html body div[data-baseweb='popover'] ul[role='listbox']{border-radius:16px !important;"
        "border:1.5px solid color-mix(in srgb,var(--vgs1) 55%,transparent) !important;box-shadow:0 0 18px color-mix(in srgb,var(--vgs1) 30%,transparent),0 10px 24px rgba(0,0,0,.55) !important}"
        "html body div[data-baseweb='popover'] li[role='option'][aria-selected='true']{background:color-mix(in srgb,var(--vgs1) 25%,transparent) !important}"
        # ---------- TABELLE ----------
        "html body div[data-testid='stDataFrame'],html body div[data-testid='stTable'],html body [data-testid='stMarkdownContainer'] table"
        "{border-radius:14px !important;overflow:hidden;border:1.5px solid color-mix(in srgb,var(--vgs1) 45%,transparent) !important;"
        "box-shadow:0 0 12px color-mix(in srgb,var(--vgs1) 18%,transparent),0 5px 14px rgba(0,0,0,.4) !important}"
        "html body [data-testid='stMarkdownContainer'] table th{background:linear-gradient(180deg,color-mix(in srgb,var(--vgs1) 35%,#0e1a38),#0e1a38) !important}"
        # ---------- AVVISI, NOTIFICHE, NUMERI, BARRE ----------
        "html body div[data-testid='stAlertContainer']{border-radius:16px !important;box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 4px 12px rgba(0,0,0,.35) !important}"
        "html body div[data-testid='stToast']{border-radius:16px !important;border:1.5px solid color-mix(in srgb,var(--vgs1) 60%,transparent) !important;"
        "background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 40%),#0c1630 !important;box-shadow:0 0 18px color-mix(in srgb,var(--vgs1) 40%,transparent) !important}"
        "html body div[data-testid='stMetric']{border-radius:16px;padding:10px 12px;border:1.5px solid color-mix(in srgb,var(--vgs1) 45%,transparent);"
        "background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 45%),rgba(14,24,50,.8);box-shadow:inset 0 1px 0 rgba(255,255,255,.1),0 5px 14px rgba(0,0,0,.4)}"
        "html body div[data-testid='stProgress'] div[role='progressbar']>div>div>div{background:linear-gradient(90deg,var(--vgs2),var(--vgs1)) !important;box-shadow:0 0 10px var(--vgs1)}"
        # ---------- INTESTAZIONI ----------
        "html body [data-testid='stHeadingWithActionElements'] h1,html body [data-testid='stHeadingWithActionElements'] h2,html body [data-testid='stHeadingWithActionElements'] h3"
        "{text-shadow:0 0 14px color-mix(in srgb,var(--vgs1) 45%,transparent),0 2px 3px rgba(0,0,0,.5)}"
        # ---------- RIQUADRI FATTI A MANO (schede delle sezioni): da chiari a vetro scuro, il bordo colorato resta ----------
        + ",".join(f"html body {c}" for c in VG_SCHEDE_CHIARE)
        + "{background:linear-gradient(180deg,rgba(255,255,255,.09) 0%,rgba(255,255,255,0) 40%),rgba(16,28,58,.90) !important;color:#eaf2ff !important;"
        "box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 0 12px color-mix(in srgb,var(--c,var(--vgs1)) 28%,transparent),0 5px 14px rgba(0,0,0,.42) !important}"
        "html body div[data-testid='stDialog'] div[data-testid='stHorizontalBlock']:has(.chip-info){background:linear-gradient(180deg,rgba(255,255,255,.09),rgba(255,255,255,0) 40%),rgba(16,28,58,.9) !important;"
        "border:1.5px solid color-mix(in srgb,var(--vgs1) 45%,transparent);box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 5px 14px rgba(0,0,0,.4)}"
        "html body div[data-testid='stDialog'] div[data-testid='stHorizontalBlock']:has(.chip-info) p{color:#eaf2ff !important}"
        "@media (prefers-reduced-motion:reduce){" + T(" .stMarkdownBadge") + "{animation:none !important}}"
    )


# i riquadri chiari scritti a mano nelle sezioni (trovati esaminando tutto il codice): diventano vetro scuro.
# NON in elenco, apposta: la firma (deve restare bianca per firmare), le foto dei prodotti, i piccoli bollini colorati.
VG_SCHEDE_CHIARE = [".chip-info", ".sz-card", ".amm-card", ".au-card", ".ca-card", ".ca-evid", ".ca-presto", ".dm-card", ".dm-rc", ".lv-card", ".sco-card",
                    ".sp-card", ".sp-alert", ".ss-card", ".ss-promo", ".ss-ver", ".spz-box", ".box", ".allergeni-box", ".allerg-pannello", ".avviso",
                    ".doc-urg", ".comp-lista", ".comp-ingr", ".dg-el", ".dg-ass-r", ".dr-vol", ".al"]


@st.cache_resource(show_spinner=False)
def _vg_colori_dai_file(cartella):
    """Legge UNA volta per avvio del server i colori dei pulsanti colorati dagli stili dei file: {chiave: (chiaro, scuro)}."""
    import os
    import re as _re_vg
    out = {}
    pat_g = _re_vg.compile(r"\{\s*background\s*:\s*linear-gradient\(\s*(?:-?\d+deg\s*,\s*)?(#[0-9a-fA-F]{3,8})[^,()]{0,40},\s*(#[0-9a-fA-F]{3,8})")
    pat_k = _re_vg.compile(r"\.st-key-([A-Za-z0-9_]+)\s+button\b(?!\[kind)")

    def lum(h):
        h = h.lstrip("#")
        h = "".join(c * 2 for c in h[:3]) if len(h) in (3, 4) else h[:6]
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return 0.299 * r + 0.587 * g + 0.114 * b
    for nome in sorted(os.listdir(cartella)):
        if not nome.endswith(".py") or nome.startswith(("prova", "test")):
            continue
        try:
            testo = open(os.path.join(cartella, nome), encoding="utf-8").read()
        except Exception:
            continue
        if "linear-gradient" not in testo or "st-key-" not in testo:
            continue
        for m in pat_g.finditer(testo):
            inizio = max(testo.rfind("}", 0, m.start()), testo.rfind("\n", 0, m.start()), m.start() - 600)
            sel = testo[inizio + 1:m.start()]
            if " button" not in sel:
                continue
            a_, b_ = m.group(1), m.group(2)
            c1, c2 = (a_, b_) if lum(a_) >= lum(b_) else (b_, a_)
            for k in pat_k.findall(sel):
                out.setdefault(k, (c1, c2))
    return out


def vg_colori_letti():
    """I colori dei pulsanti dei gruppi colorati, letti dai loro stili: così ogni gruppo, anche futuro, entra nel vetro 3D con i SUOI colori."""
    import os
    try:
        return _vg_colori_dai_file(os.getcwd())
    except Exception:
        return {}


def vg_colore_sezione(sezione):
    """(chiaro, scuro) della sezione: dalla pulsantiera (che conosce anche Spesa Smart, Scadenziario, Chat…), poi dalla tabella qui sopra."""
    try:
        for s_, _e, a_, b_ in (_PN_VOCI if "_PN_VOCI" in globals() else []):
            if s_ == sezione:
                return a_, b_
    except Exception:
        pass
    return VG_COLORI_SEZIONI.get(sezione, ("#4fc3f7", "#0b3a8a"))


if "nav_pagine" in globals() and "_vg_nav_prima" not in globals():
    _vg_nav_prima = nav_pagine                                                                  # noqa: F821

    def nav_pagine(corrente):                                                                   # noqa: F811
        """Prima della pulsantiera: il colore della sezione in cui sei (per tutti i pulsanti, campi e riquadri) e i colori dei gruppi colorati."""
        try:
            c1, c2 = vg_colore_sezione(corrente)
            st.markdown(f"<style>:root{{--vgs1:{c1};--vgs2:{c2}}}" + vg_colori(vg_colori_letti()) + "</style>", unsafe_allow_html=True)
        except Exception:
            pass
        return _vg_nav_prima(corrente)


if "CSS" in globals():
    CSS = CSS + "<style>" + vg_css() + vg_css_tutti() + "</style>"                            # noqa: F821
