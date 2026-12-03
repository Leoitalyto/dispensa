# -*- coding: utf-8 -*-
"""💶 + 📝 sulla SCHEDA di ogni prodotto della Dispensa (richiesta del 03/12/2026), subito sotto la foto:
· riquadro del PREZZO: ultimo prezzo pagato, prezzo al kg / litro, negozio e data (dall'archivio unico dei prezzi di 🛒 Spesa Smart).
  Toccandolo si apre la finestra per scrivere il prezzo d'acquisto: il prezzo al kg/litro si calcola da solo e il negozio si sceglie o si scrive.
· tasto 📝 LISTA DELLA SPESA affiancato: un tocco e il prodotto va nella lista della spesa (la stessa di Spesa Smart: la usano anche
  «Dove costa meno» e la «Lista ottimizzata»). Se è già in lista lo dice.
I tocchi passano da un campo nascosto (come il pulsante «Volantini»). Prefisso: spz_ / SPZ_."""
import html as _spz_html
import copy as _spz_copy
import streamlit as st

_SPZ_MEMO = {}


def _spz_ss():
    """L'archivio prezzi (letto una volta per versione dei dati, non una volta per scheda)."""
    try:
        d = carica_dati(crea_archivio(), percorso_mio())
    except Exception:
        return None
    if _SPZ_MEMO.get("ss_k") is not d:
        _SPZ_MEMO["ss_k"] = d
        _SPZ_MEMO["ss"] = ss_migra(_spz_copy.deepcopy({"spesa_smart": d.get("spesa_smart") or {}}))
    return _SPZ_MEMO["ss"]


def _spz_disp():
    try:
        return carica_dati(crea_archivio(), st.session_state.get("percorso") or percorso_mio())
    except Exception:
        return {}


def spz_html(r):
    """Il riquadro prezzo + il tasto lista, da mettere nella scheda."""
    rid = _spz_html.escape(str(r.get("id", "")), quote=True)
    ss = _spz_ss()
    info = dp_info_prezzi(ss, r) if ss else {}
    u = info.get("ultimo") if info else None
    if u:
        prezzo = u.get("prezzo_promo") or u.get("prezzo")
        unit = ss_fmt_unitario(u.get("prezzo_unitario"), u.get("unita_base")) if u.get("prezzo_unitario") and u.get("unita_base") not in (None, "pz") else ss_fmt_formato(u)
        dove = info.get("ultimo_negozio") or ""
        quando = ss_data_it(u.get("data")) if u.get("data") else ""
        sotto = " · ".join(x for x in (dove, ("rilevato il " + quando) if quando else "") if x)
        extra = ""
        if info.get("offerta"):
            o = info["offerta"]
            extra = f"<div class='spz-off'>🏷️ {_spz_html.escape(ss_euro(o['corrente']['prezzo']))} da {_spz_html.escape(info.get('offerta_negozio') or '')}</div>"
        elif info.get("risparmio_pct"):
            extra = f"<div class='spz-off'>💡 −{info['risparmio_pct']}% da {_spz_html.escape(info.get('migliore_negozio') or '')}</div>"
        box = (f"<div class='spz-box' data-spz='pz|{rid}' role='button' tabindex='0'>"
               f"<div class='spz-r1'><b class='spz-eur'>{_spz_html.escape(ss_euro(prezzo))}</b>"
               f"<b class='spz-kg'>{_spz_html.escape(unit or '')}</b></div>"
               f"<div class='spz-dove'>🏪 {_spz_html.escape(sotto) or 'negozio non indicato'}</div>{extra}</div>")
    else:
        box = (f"<div class='spz-box spz-vuoto' data-spz='pz|{rid}' role='button' tabindex='0'>"
               f"<div class='spz-r1'><b class='spz-eur'>💶 Prezzo</b></div><div class='spz-dove'>Tocca e scrivi quanto l'hai pagato</div></div>")
    gia = False
    try:
        gia = dp_in_lista(_spz_disp(), dp_chiave(r))
    except Exception:
        pass
    ls = (f"<div class='spz-ls{' spz-gia' if gia else ''}' data-spz='ls|{rid}' role='button' tabindex='0'>"
          f"{'✅ In lista' if gia else '📝 Lista della spesa'}</div>")
    return f"<div class='spz-riga'>{box}{ls}</div>"


# ---- nella scheda: subito sotto la foto, prima del nome
if "scheda_html" in globals() and "_spz_scheda_prima" not in globals():
    _spz_scheda_prima = scheda_html

    def scheda_html(r, data_oggi, mie):                                   # noqa: F811
        h = _spz_scheda_prima(r, data_oggi, mie)
        try:
            pezzo = spz_html(r)
        except Exception:
            return h
        if "<div class='corpo'>" in h:
            return h.replace("<div class='corpo'>", "<div class='corpo'>" + pezzo, 1)
        return h

if "CSS" in globals() and ".spz-riga" not in CSS:
    CSS = CSS.replace("</style>", """
.spz-riga{display:flex;gap:8px;align-items:stretch;margin:2px 0 4px}
.spz-box{flex:1 1 auto;min-width:0;background:#fff;color:#123;border-radius:14px;padding:7px 10px;border-left:5px solid #2e9e4f;cursor:pointer;
 box-shadow:0 2px 8px rgba(0,0,0,.18);user-select:none;-webkit-tap-highlight-color:transparent}
.spz-box:active,.spz-ls:active{transform:translateY(2px)}
.spz-box.spz-vuoto{border-left-color:#90a4ae;background:#f4f7fa}
.spz-r1{display:flex;justify-content:space-between;align-items:baseline;gap:6px;flex-wrap:wrap}
.spz-eur{font-size:1rem;color:#0d3b66}.spz-kg{font-size:1.02rem;color:#1b7a3a}
.spz-dove{font-size:.72rem;color:#4a5a6a;line-height:1.25;margin-top:2px}
.spz-off{font-size:.74rem;font-weight:700;color:#b34700;margin-top:2px}
.spz-ls{flex:0 0 auto;display:flex;align-items:center;justify-content:center;text-align:center;max-width:42%;padding:6px 10px;border-radius:14px;cursor:pointer;
 font-weight:800;font-size:.86rem;line-height:1.2;color:#e8fff1;background:linear-gradient(135deg,#0b3d2a,#14532d);border:2px solid #2ecc71;
 box-shadow:0 0 10px rgba(46,204,113,.35);user-select:none;-webkit-tap-highlight-color:transparent}
.spz-ls.spz-gia{background:linear-gradient(135deg,#1b3a1f,#245c2c);border-color:#a5d6a7;color:#c8f7cf}
</style>""")


_SPZ_JS = r"""(function(){var w=window,doc=document;if(w.__spzAttivo)return;w.__spzAttivo=true;
doc.addEventListener('click',function(e){var el=e.target&&e.target.closest?e.target.closest('[data-spz]'):null;if(!el)return;
 var inp=doc.querySelector('input[aria-label="spz-trigger"]');if(!inp)return;e.preventDefault();e.stopPropagation();
 var setter=Object.getOwnPropertyDescriptor(w.HTMLInputElement.prototype,'value').set;setter.call(inp,el.getAttribute('data-spz')+'|'+Date.now());
 inp.dispatchEvent(new w.Event('input',{bubbles:true}));
 inp.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
 inp.dispatchEvent(new w.FocusEvent('focusout',{bubbles:true}));},true);})();"""


def _spz_articolo(rid):
    return next((a for a in (_spz_disp().get("articoli") or []) if str(a.get("id")) == str(rid)), None)


def _spz_finestra_prezzo(r):
    def _corpo():
        st.markdown(f"**{_spz_html.escape(r.get('nome', ''))}**" + (f" · {_spz_html.escape(r['marca'])}" if r.get("marca") else ""))
        ss = _spz_ss()
        info = dp_info_prezzi(ss, r) if ss else {}
        righe = dp_testi_prezzo(info) if info else []
        for x in righe:
            st.markdown(x)
        if len(info.get("storico") or []) > 1:
            st.caption("📈 Ultimi prezzi: " + " → ".join(f"{ss_euro(p_)}" for _d, p_, _u, _b in info["storico"] if p_))
        st.markdown("##### ✍️ Scrivi il prezzo d'acquisto")
        st.caption("Il prezzo al kg o al litro si calcola da solo. Va nell'archivio di 🛒 Spesa Smart: lo usano «Dove costa meno», le offerte e la «Lista ottimizzata».")
        _dp_pannello_prezzo(r, _spz_ss_scrivibile(), aperto=True)
    st.dialog("💶 Prezzo d'acquisto", width="large")(_corpo)()


def _spz_ss_scrivibile():
    try:
        return _ss_leggi()[0]
    except Exception:
        return _spz_ss()


def spz_gestisci():
    """Il campo nascosto che riceve i tocchi e l'azione da fare."""
    st.markdown("<style>[class*='st-key-nascosti_spz']{display:none !important}</style>", unsafe_allow_html=True)
    with st.container(key="nascosti_spz"):
        val = st.text_input("spz-trigger", key="spz_trigger", label_visibility="collapsed")
        if "_inietta" in globals():
            _inietta(_SPZ_JS)
    if not val or val == st.session_state.get("spz_gestito"):
        return
    st.session_state["spz_gestito"] = val
    try:
        tipo, rid = val.split("|")[:2]
    except ValueError:
        return
    r = _spz_articolo(rid)
    if not r:
        return
    if tipo == "pz":
        _spz_finestra_prezzo(r)
    elif tipo == "ls":
        esito = {}
        try:
            def _fn(dd):
                if dp_in_lista(dd, dp_chiave(r)):
                    esito["e"] = "gia"
                else:
                    esito["e"] = dp_metti_in_lista(dd, r, 1)
            salva(_fn, "In lista dalla scheda · " + r.get("nome", ""))
        except Exception as e:
            st.session_state["messaggio"] = f"⚠️ Non sono riuscito a metterlo in lista ({type(e).__name__})."
            st.rerun()
        st.session_state["messaggio"] = (f"✅ {r.get('nome')} è già nella lista della spesa." if esito.get("e") == "gia"
                                         else f"🛒 {r.get('nome')}: messo nella lista della spesa (anche in Spesa Smart).")
        st.rerun()
