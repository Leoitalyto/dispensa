# -*- coding: utf-8 -*-
"""NAVIGAZIONE tra le sezioni e pulizia dell'interfaccia.
Le sezioni dell'app, nell'ordine: Dispensa → Salute → I miei documenti → Archivio → Utilità.
Ogni sezione ha in alto, nello stesso posto, due pulsanti: «← precedente» e «successiva →».
In più c'è un piccolo controllo che nasconde la linguetta nera «Manage app» di Streamlit, che copre i pulsanti in basso a destra.
(La linguetta la vede solo chi ha fatto l'accesso a Streamlit come proprietario dell'app: gli altri utenti non l'hanno mai.)
Caricato da app_dispensa.py prima di farmacia.py."""
import json

import streamlit as st

SEZIONI_NAV = ["dispensa", "salute", "documenti", "archivio", "utilita"]
NOMI_NAV = {"dispensa": "Dispensa", "salute": "Salute", "documenti": "I miei documenti", "archivio": "Archivio", "utilita": "Utilità"}
_STATI_DA_CHIUDERE = ("lm_invia", "fa_modulo_med", "fa_modulo_evita", "fa_modulo_foglio", "fa_modulo_dottore", "fa_modulo_sanitario", "fa_modulo_tessera", "doc_modulo",
                      "fa_famiglia", "fa_apri_presc", "doc_aperto", "fa_tessera_aperta")

_JS_PULIZIA = r"""
(function () {
  var w = window;
  try {
    if (w.__navPulizia) return;
    w.__navPulizia = true;
    var giri = 0, osservati = [], nascosti = [], spenta = false;
    function documenti() {                                   // la pagina dell'app e, se si può, quella che la contiene (dove Streamlit Cloud mette «Manage app»)
      var lista = [];
      [w, w.parent, w.top].forEach(function (x) {
        try { if (x && x.document && x.document.body && lista.indexOf(x.document) < 0) lista.push(x.document); } catch (e) { /* pagina di un altro sito: non si tocca */ }
      });
      return lista;
    }
    function radiceApp(d) {                                  // l'app: nella sua pagina è .stApp; in quella esterna è il riquadro (iframe) che la contiene
      try {
        if (d === w.document) return d.querySelector('.stApp, [data-testid="stApp"]');
        var f = d.querySelectorAll('iframe');
        for (var i = 0; i < f.length; i++) { try { if (f[i].contentWindow === w) return f[i]; } catch (e) {} }
        return f[0] || null;
      } catch (e) { return null; }
    }
    function contiene(a, b) { try { return !!(a && b && (a === b || a.contains(b))); } catch (e) { return true; } }
    function piccolo(x, fin) {                               // un elemento è «piccolo» se occupa poco schermo: la linguetta sì, la pagina intera no
      try {
        var r = x.getBoundingClientRect();
        return r.width <= 0.8 * (fin.innerWidth || 1000) && r.height <= 0.25 * (fin.innerHeight || 1000);
      } catch (e) { return false; }
    }
    function nascondi(d, fin) {
      var radice = radiceApp(d);
      var els = d.querySelectorAll('a, button, div, span, p');
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        if (el.childElementCount > 0) continue;               // solo gli elementi «foglia»: costa pochissimo e non confonde i contenitori con la scritta
        var t = (el.textContent || '').replace(/\s+/g, ' ').trim();
        if (t !== 'Manage app') continue;
        if (contiene(el, radice)) continue;
        var scelto = null, x = el;                            // salgo fino alla linguetta intera, ma mi fermo prima di tutto ciò che è grande o che contiene l'app
        for (var k = 0; k < 8 && x && x !== d.body && x !== d.documentElement; k++) {
          if (contiene(x, radice) || !piccolo(x, fin)) break;
          scelto = x;
          var pos = '';
          try { pos = fin.getComputedStyle(x).position; } catch (e) {}
          if (pos === 'fixed' || pos === 'sticky') break;
          x = x.parentElement;
        }
        if (!scelto) scelto = el;
        if (nascosti.indexOf(scelto) < 0) {
          scelto.style.setProperty('display', 'none', 'important');
          nascosti.push(scelto);
          w.__navNascosta = (w.__navNascosta || 0) + 1;
          try { w.document.documentElement.setAttribute('data-nav-ok', '1'); } catch (e) {}
        }
      }
    }
    function controllo() {                                   // rete di sicurezza: se l'app sparisce dopo aver nascosto qualcosa, rimetto tutto a posto e mi fermo per sempre
      var guasto = false;
      documenti().forEach(function (d) {
        try {
          var r = radiceApp(d);
          if (r) { var q = r.getBoundingClientRect(); if (q.height < 40 && nascosti.length) guasto = true; }
        } catch (e) {}
      });
      if (guasto) {
        spenta = true;
        nascosti.forEach(function (x) { try { x.style.removeProperty('display'); } catch (e) {} });
        try { w.document.documentElement.removeAttribute('data-nav-ok'); } catch (e) {}
        w.__navSpenta = true;
      }
    }
    function tutti() {
      if (spenta) return;
      documenti().forEach(function (d) {
        var fin = d.defaultView || w;
        try { nascondi(d, fin); } catch (e) {}
        if (osservati.indexOf(d) < 0) {                       // controllo anche le pagine che compaiono dopo
          osservati.push(d);
          var attesa = null;
          try {
            new fin.MutationObserver(function () {
              if (attesa || spenta) return;
              attesa = fin.setTimeout(function () { attesa = null; if (giri++ < 400) { try { nascondi(d, fin); } catch (e) {} } }, 1200);
            }).observe(d.body, {childList: true, subtree: true});
          } catch (e) {}
        }
      });
      w.setTimeout(controllo, 400);
    }
    tutti();
    w.setInterval(function () { if (!spenta && giri++ < 400) tutti(); }, 4000);   // in più, un controllo ogni tanto (la linguetta può comparire a caricamento finito)
  } catch (err) { /* se non si può, resta com'è */ }
})();
"""


def _nav_pagina_js(codice):
    pagina = ("<script>(function(){"
              "function ok(x){try{return !!x.document.querySelector('[data-testid=\\\"stApp\\\"],.stApp,[data-testid=\\\"stAppViewContainer\\\"]')}catch(e){return false}}"
              "var P=window;if(!ok(P)){var c=window;for(var i=0;i<3&&c.parent&&c.parent!==c;i++){c=c.parent;if(ok(c)){P=c;break}}}"
              "var s=P.document.createElement('script');s.textContent=" + json.dumps(codice) + ";P.document.head.appendChild(s);})();</script>")
    if "_vm_html_serve" not in globals() or _vm_html_serve(pagina):                                          # VELOCITÀ (14/12/2026): se st.html toglierebbe lo script, non lo si manda per niente
        try:
            st.html(pagina, unsafe_allow_javascript=True)
        except Exception:
            pass
    try:
        if hasattr(st, "iframe"):
            st.iframe(pagina, height=1)
        else:
            import streamlit.components.v1 as _comp_nav
            _comp_nav.html(pagina, height=0)
    except Exception:
        pass


_CSS_ANGOLO_LIBERO = """<style>
@media (max-width: 700px){
  html:not([data-nav-ok]) [role="tablist"]{left:12px !important;transform:none !important;width:calc(100vw - 24px - 150px) !important}
}
</style>"""


def nav_pulisci_interfaccia():
    """Nasconde la linguetta «Manage app» (una volta per sessione). Finché non ci riesce, per l'amministratore (l'unico che la vede) la barra delle schede
    in basso resta più stretta e lascia libero l'angolo a destra, così nessuna scheda è coperta."""
    try:                                                       # interruttore di emergenza: NAV_PULIZIA = "no" nei Secrets spegne tutto senza caricare file
        if str(st.secrets.get("NAV_PULIZIA", "")).strip().lower() in ("no", "off", "0", "false", "spento"):
            return
    except Exception:
        pass
    if (st.session_state.get("sess") or {}).get("admin"):
        st.markdown(_CSS_ANGOLO_LIBERO, unsafe_allow_html=True)
    if st.session_state.get("_nav_js"):
        return
    st.session_state["_nav_js"] = True
    _nav_pagina_js(_JS_PULIZIA)


def nav_vai(sezione):
    """Porta alla sezione indicata (lo stesso effetto delle icone della Home). Si usa come on_click di un pulsante."""
    for k in _STATI_DA_CHIUDERE:
        st.session_state.pop(k, None)
    if sezione == "dispensa":
        st.session_state.pop("sezione_home", None)
        st.session_state["farmacia_aperta"] = False
    elif sezione == "salute":
        st.session_state.pop("sezione_home", None)
        st.session_state["farmacia_aperta"] = True
    else:
        st.session_state["sezione_home"] = sezione
        st.session_state["farmacia_aperta"] = True


def nav_barra(sezione):
    """I due pulsanti in alto: sezione precedente a sinistra, successiva a destra (solo se ci sono)."""
    nav_pulisci_interfaccia()
    i = SEZIONI_NAV.index(sezione)
    prec = SEZIONI_NAV[i - 1] if i > 0 else None
    succ = SEZIONI_NAV[i + 1] if i < len(SEZIONI_NAV) - 1 else None
    c1, c2 = st.columns(2, gap="small")
    if prec:
        c1.button(f"← {NOMI_NAV[prec]}", key=f"nav_prec_{sezione}", width="stretch", on_click=nav_vai, args=(prec,))
    if succ:
        c2.button(f"{NOMI_NAV[succ]} →", key=f"nav_succ_{sezione}", width="stretch", on_click=nav_vai, args=(succ,))
