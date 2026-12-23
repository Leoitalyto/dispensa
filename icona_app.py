# -*- coding: utf-8 -*-
"""ICONA DELL'APP INSTALLATA (richiesta di Leo, 23/12/2026: «va bene quella del mondo presente in Home»).
Quando si installa l'app o la si aggiunge alla schermata Home, il telefono legge nome e icona dalla pagina PRINCIPALE. Online quella pagina è di
Streamlit Cloud (l'app sta dentro una sua finestra) e dichiara nome e icona di Streamlit: qui si mettono al loro posto quelli di VitaMemo.
I file stanno in static/icona: manifest.json (Android e PC), vitamemo-luna-*.png (mondo, scritta e Luna; apple = iPhone).
Le altre vitamemo-*.png (solo il mondo) sono l'icona di prima, tenute di proposito.
NOME SOTTO L'ICONA: «VITAMEMO» in maiuscolo (Leo, 23/12/2026).
SCHERMATA DI AVVIO (Leo, 23/12/2026: «ci fosse anche la scritta e lo sfondo del paesaggio lunare»): non accetta immagini a tutto schermo. Provato sul
telefono di Leo: all'avvio Android mostra la STESSA icona che sta fra le app (non quella più grande del manifest). Per questo mondo, scritta e Luna
stanno nell'icona, in tutte le misure (scelta di Leo). Il disegno sta nel cerchio centrale (80%), il resto lo taglia il telefono.
Lo usa parte3.py. Se questo file manca, tutto resta com'era. Prefisso dei nomi: ica_ / ICA_."""

ICA_JS = r"""try{(function(){
var d;try{d=window.top.document;d.head.nodeName}catch(e){d=document}
var b=new URL('app/static/icona/',document.baseURI).href;
function metti(sel,tag,att){var v=d.querySelectorAll(sel),n=v[0]||d.createElement(tag);
 for(var i=v.length-1;i>0;i--)v[i].remove();
 for(var k in att)if(n.getAttribute(k)!==att[k])n.setAttribute(k,att[k]);
 if(!n.parentNode)d.head.appendChild(n)}
metti('link[rel=manifest]','link',{rel:'manifest',href:b+'manifest.json'});
metti('link[rel=apple-touch-icon]','link',{rel:'apple-touch-icon',href:b+'vitamemo-luna-apple-180.png'});
metti('meta[name=apple-mobile-web-app-title]','meta',{name:'apple-mobile-web-app-title',content:'VITAMEMO'});
metti('meta[name=application-name]','meta',{name:'application-name',content:'VITAMEMO'});
metti('meta[name=theme-color]','meta',{name:'theme-color',content:'#04060d'});
})()}catch(e){}"""
