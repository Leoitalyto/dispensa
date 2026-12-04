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

PROVA PILOTA: pulsantiera delle sezioni (nav_pagine), tasto «🌐 VitaMemo · Home» (vm_torna), Casa → Amministrazione (amm_hub).
Le altre pagine NON cambiano finché la prova non è approvata. Se questo file manca, l'app funziona come prima.
Caricato dopo vitamemo_tema.py."""

# gruppi di pulsanti che usano il vetro 3D (prova pilota). Si allarga aggiungendo qui le chiavi dei contenitori.
VG_GRUPPI_3D = ["nav_pagine", "amm_hub"]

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
    return "".join(f".st-key-{k}{{--vg1:{c1};--vg2:{c2}}}" for k, (c1, c2) in colori.items())


def vg_scheda_html(contenuto_html, colore="#4fc3f7"):
    """Scheda/riquadro informativo in vetro con bordo luminoso del colore dato (componente riutilizzabile)."""
    return f"<div class='vg-scheda' style='--vg1:{colore}'>{contenuto_html}</div>"


def _vg_sel(*parti):
    """Selettori per tutti i gruppi 3D (alta precisione, così valgono sopra gli stili vecchi delle singole pagine)."""
    return ",".join(f"html body .st-key-{g} .stButton button{p}" for g in VG_GRUPPI_3D for p in parti)


def vg_css():
    B, P = _vg_sel(""), _vg_sel(" p")
    return (
        ":root{--vg-sfondo:#04060d;--vg-notte:#0b1f4a;--vg-neon:#ccff00;--vg-ciano:#4fc3f7;--vg-raggio:22px;--vg-testo:#ffffff}"
        # ---------- PULSANTE 3D (principale) ----------
        + ",".join(f"html body .st-key-{g}" for g in VG_GRUPPI_3D) + "{--vg1:#4fc3f7;--vg2:#0b3a8a}"     # colore di riserva (ogni pulsante ha il suo)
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
        + ",".join(f"html body .st-key-{g} [class*='st-key-navpa_'] .stButton button" for g in VG_GRUPPI_3D)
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


if "CSS" in globals():
    CSS = CSS + "<style>" + vg_css() + "</style>"                                              # noqa: F821
