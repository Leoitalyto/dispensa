# -*- coding: utf-8 -*-
"""OMINO SPOSTABILE: il robottino dell'assistente (#asst-btn) si può trascinare con il dito (o col mouse) in qualunque punto dello schermo.
- Un tocco breve lo apre come sempre; se il dito si muove di più di qualche pixel, invece, lo sposta (e non si apre).
- La posizione resta salvata nel telefono (localStorage), uguale in tutte le pagine e in tutte le lingue, anche dopo aver chiuso l'app.
- Non esce mai dallo schermo: se il telefono gira o la finestra cambia, torna dentro da solo.
- Due tocchi veloci mentre lo tieni (doppio tocco) lo riportano al suo posto di sempre, in basso a destra.
Funziona con qualunque versione dello script dell'assistente (assistente.py o assistente_giro.py), anche se lo ricreano cambiando lingua.
Caricato dopo assistente.py. Se questo file manca, l'omino resta fermo dov'era."""
import streamlit as st

_OM_JS = r"""(function(){
var w=window,d=w.document;if(w.__vmOmino)return;w.__vmOmino=1;
var K='vm_omino_pos',SOGLIA=8,MARGINE=4,ALTO=64,BASSO=8,blocca=0,ultimoTocco=0;
function leggi(){try{var p=JSON.parse(w.localStorage.getItem(K)||'null');return (p&&isFinite(p.x)&&isFinite(p.y))?p:null}catch(e){return null}}
function salva(p){try{if(p)w.localStorage.setItem(K,JSON.stringify(p));else w.localStorage.removeItem(K)}catch(e){}}
function lim(v,a,b){return Math.min(Math.max(v,a),Math.max(a,b))}
function posa(b,x,y){var s=b.offsetWidth||62,h=b.offsetHeight||62;
 x=lim(x,MARGINE,w.innerWidth-s-MARGINE);y=lim(y,ALTO,w.innerHeight-h-BASSO);
 b.style.setProperty('left',x+'px','important');b.style.setProperty('top',y+'px','important');
 b.style.setProperty('right','auto','important');b.style.setProperty('bottom','auto','important');return [x,y]}
function applica(b){var p=leggi();if(!p){['left','top','right','bottom'].forEach(function(k){b.style.removeProperty(k)});return}
 posa(b,p.x*w.innerWidth,p.y*w.innerHeight)}
function aggancia(b){if(!b||b.__vmDrag)return;b.__vmDrag=1;
 b.style.setProperty('touch-action','none','important');b.style.setProperty('-webkit-user-select','none');b.style.setProperty('user-select','none');
 b.style.setProperty('-webkit-touch-callout','none');b.setAttribute('title','Tocca per aprire · tieni premuto e trascina per spostare');
 Array.prototype.forEach.call(b.querySelectorAll('img'),function(i){i.draggable=false;i.style.pointerEvents='none'});
 applica(b);
 var p0=null,mosso=false;
 b.addEventListener('pointerdown',function(e){if(e.button>0)return;var r=b.getBoundingClientRect();p0={x:e.clientX,y:e.clientY,l:r.left,t:r.top,id:e.pointerId};mosso=false},true);
 w.addEventListener('pointermove',function(e){if(!p0||e.pointerId!==p0.id)return;var dx=e.clientX-p0.x,dy=e.clientY-p0.y;
  if(!mosso){if(Math.abs(dx)+Math.abs(dy)<SOGLIA)return;mosso=true;try{b.setPointerCapture(p0.id)}catch(x){}
   b.style.setProperty('animation','none','important');b.style.setProperty('transition','none','important');
   b.style.setProperty('box-shadow','0 0 0 4px rgba(255,214,0,.85),0 10px 22px rgba(0,0,0,.45)','important');b.style.setProperty('transform','scale(1.12)','important')}
  posa(b,p0.l+dx,p0.t+dy);e.preventDefault()},{capture:true,passive:false});
 function fine(e){if(!p0)return;if(mosso){['animation','transition','box-shadow','transform'].forEach(function(k){b.style.removeProperty(k)});
   salva({x:(parseFloat(b.style.left)||0)/w.innerWidth,y:(parseFloat(b.style.top)||0)/w.innerHeight});blocca=Date.now()}
  else{var ora=Date.now();if(ora-ultimoTocco<350){salva(null);applica(b);blocca=ora}ultimoTocco=ora}
  p0=null;mosso=false}
 w.addEventListener('pointerup',function(e){if(p0&&e.pointerId===p0.id)fine(e)},true);w.addEventListener('pointercancel',function(e){if(p0&&e.pointerId===p0.id)fine(e)},true);
 b.addEventListener('contextmenu',function(e){e.preventDefault()},true)}
d.addEventListener('click',function(e){var b=e.target&&e.target.closest?e.target.closest('#asst-btn'):null;
 if(b&&Date.now()-blocca<450){e.stopImmediatePropagation();e.preventDefault()}},true);
function cerca(){var b=d.getElementById('asst-btn');if(b)aggancia(b)}
cerca();new MutationObserver(cerca).observe(d.body,{childList:true});
w.addEventListener('resize',function(){var b=d.getElementById('asst-btn');if(b)applica(b)});
w.__vmOminoCentra=function(){salva(null);var b=d.getElementById('asst-btn');if(b)applica(b)};
})();"""


def om_inietta():
    """Manda lo script una volta per sessione (la pagina del telefono lo tiene finché non si ricarica)."""
    if st.session_state.get("_inj_om") or "_inietta" not in globals():
        return
    st.session_state["_inj_om"] = True
    try:
        _inietta(_OM_JS)                                                 # noqa: F821
    except Exception:
        st.session_state.pop("_inj_om", None)


if "assistente" in globals() and "_om_asst_prima" not in globals():
    _om_asst_prima = assistente                                          # noqa: F821

    def assistente(contesto):                                            # noqa: F811
        r = _om_asst_prima(contesto)
        om_inietta()
        return r
