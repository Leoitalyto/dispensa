# -*- coding: utf-8 -*-
"""🛡️ RICHIAMI ALIMENTARI & SUPERMERCATI (pagina Dispensa, tra «🔔 Avvisi di questa sezione» e «🔎 Cerca per scadenza").

Cosa fa
- Un pulsante a tutta larghezza (stessa forma della barra degli Avvisi, bagliore verde smeraldo) apre una finestra con:
  1. 🧺 CONTROLLO DELLA TUA DISPENSA: i prodotti che hai in casa confrontati con i richiami ufficiali appena scaricati
     (stesso codice a barre, oppure stessa marca + una parola del nome). Il pulsante mostra il pallino col numero.
  2. 🌍 SELETTORE PAESE / LINGUA (8 paesi con bandiera): link al sito ufficiale (si apre in una nuova scheda) e, dove l'ente
     pubblica i dati in modo leggibile, l'elenco aggiornato con la ricerca per prodotto, marca, catena o lotto.
  3. 🇪🇺 SUPERMERCATI EUROPEI & ALLERTA UE (RASFF): scegli la catena (Lidl, Carrefour, Auchan, Conad, Aldi…) e vedi i richiami
     che la nominano in tutte le fonti scaricate; link al portale RASFF e ricerca sul web.

Da dove arrivano i dati (gratis, senza chiave, letti dal SERVER dell'app: il blocco CORS dei browser qui non esiste)
- 🇬🇧 Food Standards Agency: servizio ufficiale data.food.gov.uk/food-alerts (licenza OGL 3).
- 🇫🇷 RappelConso: dati aperti data.economie.gouv.fr (con codice a barre GTIN e distributori).
- 🇮🇹 Ministero della Salute: feed RSS dei richiami degli operatori (a volte il Ministero lo sospende: allora resta il link).
- Germania, Spagna, Portogallo, Romania, Marocco, RASFF: nessun elenco leggibile in automatico → link diretto al sito ufficiale.
  Nota: il RASFF europeo per regola NON pubblica marche né operatori, quindi le catene si cercano nei richiami nazionali.

Come è fatto
- I download avvengono in un filo separato (non rallentano la pagina) e restano in memoria 3 ore; «🔄 Aggiorna ora» li rifà.
- Ogni fonte che non risponde viene segnalata con un messaggio chiaro; le altre continuano a funzionare.
- Struttura dati unica per ogni richiamo (RIC_CAMPI): facile collegare in futuro altre fonti o un'API.
Prefisso ric_. Caricato dopo avvisi_sezione.py. Se questo file manca, la Dispensa resta com'era."""
import html as _ric_html
import re as _ric_re
import threading as _ric_thr
import time as _ric_time
import unicodedata as _ric_ud
import xml.etree.ElementTree as _ric_ET

import streamlit as st

RIC_ORE_VALIDITA = 3                         # ore: dopo questo tempo i richiami si riscaricano da soli
RIC_TIMEOUT = 12                             # secondi massimi per ogni sito
RIC_CAMPI = ("fonte", "paese", "titolo", "marca", "prodotto", "motivo", "data", "link", "gtin", "distributori", "lotto")

RIC_PAESI = [   # id, bandiera, paese, lingua, ente, sito ufficiale, fonte automatica (o None)
    ("it", "🇮🇹", "Italia", "Italiano", "Ministero della Salute – Avvisi e richiami di prodotti alimentari",
     "https://www.salute.gov.it/new/it/avvisi/avvisi-e-richiami-di-prodotti-alimentari/", "it"),
    ("fr", "🇫🇷", "Francia", "Francese", "RappelConso (DGCCRF / DGAL)", "https://rappel.conso.gouv.fr/", "fr"),
    ("es", "🇪🇸", "Spagna", "Spagnolo", "AESAN – Red de Alerta Alimentaria", "https://www.aesan.gob.es/es/alertas", None),
    ("pt", "🇵🇹", "Portogallo", "Portoghese", "ASAE – Alertas Alimentares",
     "https://www.asae.gov.pt/espaco-publico/alertas-alimentares.aspx", None),
    ("de", "🇩🇪", "Germania", "Tedesco", "Lebensmittelwarnung.de (BVL e Länder)", "https://www.lebensmittelwarnung.de/", None),
    ("ro", "🇷🇴", "Romania", "Rumeno", "ANSVSA – Retragere produse alimentare",
     "https://www.ansvsa.ro/blog/category/retragere-produse-alimentare/", None),
    ("uk", "🇬🇧", "Regno Unito", "Inglese", "Food Standards Agency (FSA) – Food alerts & recalls",
     "https://www.food.gov.uk/about-us/recalls-and-alerts", "uk"),
    ("ma", "🇲🇦", "Marocco", "Francese / Arabo", "ONSSA – Office National de Sécurité Sanitaire des Produits Alimentaires",
     "https://www.onssa.gov.ma/", None),
]
RIC_LINGUA_PAESE = {"it": "it", "fr": "fr", "es": "es", "pt": "pt", "de": "de", "ro": "ro", "en": "uk", "ar": "ma"}
RIC_RASFF = [("🔎 Cerca nel RASFF Window", "https://webgate.ec.europa.eu/rasff-window/screen/search"),
             ("🇪🇺 Portale RASFF", "https://webgate.ec.europa.eu/rasff-window/portal/")]
RIC_CATENE = {   # nome mostrato → parole cercate nei richiami
    "Lidl": ["lidl"], "Aldi": ["aldi"], "Carrefour": ["carrefour"], "Auchan": ["auchan"], "Conad": ["conad"],
    "Coop": ["coop"], "Esselunga": ["esselunga"], "Eurospin": ["eurospin"], "Penny": ["penny"], "Despar": ["despar", "spar"],
    "Pam": ["pam panorama", "pam "], "MD": ["md spa", "md s.p.a"], "Leclerc": ["leclerc"], "Intermarché": ["intermarche"],
    "Mercadona": ["mercadona"], "Pingo Doce": ["pingo doce"], "Continente": ["continente"], "Rewe": ["rewe"],
    "Edeka": ["edeka"], "Kaufland": ["kaufland"], "Tesco": ["tesco"], "Sainsbury's": ["sainsbury"], "Asda": ["asda"],
    "Profi": ["profi"], "Mega Image": ["mega image"],
}
_RIC_VUOTE = set("di da del della dei delle con per senza al alla allo agli alle il lo la le gli un una uno in su e ed o "
                 "de du des la le les et en au aux avec sans pour the of and with for from to in on gr g kg ml cl l pz "
                 "confezione formato prodotto prodotti bio light".split())


# ------------------------------------------------------------------------------------------------ utilità
def _ric_norm(s):
    s = _ric_ud.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return _ric_re.sub(r"[^a-z0-9]+", " ", s).strip()


def _ric_parole(s):
    return [w for w in _ric_norm(s).split() if len(w) >= 4 and w not in _RIC_VUOTE and not w.isdigit()]


def _ric_voce(**k):
    v = {c: "" for c in RIC_CAMPI}
    v.update({c: (k.get(c) or "") for c in RIC_CAMPI})
    for c in RIC_CAMPI:
        if isinstance(v[c], (list, tuple)):
            v[c] = ", ".join(str(x) for x in v[c] if x)
        v[c] = _ric_re.sub(r"\s+", " ", str(v[c])).strip()
    v["data"] = v["data"][:10]
    v["_testo"] = _ric_norm(" ".join(v[c] for c in RIC_CAMPI if c not in ("link", "fonte")))
    return v


def _ric_get(url, **kw):
    import os
    finto = os.environ.get("VM_RIC_FINTO")                               # solo per le prove: risposte lette da una cartella
    if finto:
        return _ric_finto(finto, url, kw.get("params") or {})
    import requests
    return requests.get(url, timeout=RIC_TIMEOUT, headers={"User-Agent": "VitaMemo/1.0 (app personale; richiami alimentari)",
                                                           "Accept": kw.pop("accetta", "*/*")}, **kw)


class _RicRisposta:
    def __init__(self, codice, dati):
        self.status_code, self.content = codice, dati

    def raise_for_status(self):
        if self.status_code != 200:
            raise RuntimeError(f"risposta {self.status_code}")

    def json(self):
        import json
        return json.loads(self.content)


def _ric_finto(cartella, url, params):
    import os
    nome = "uk.json" if "food.gov.uk" in url else "it.xml" if "salute.gov.it" in url else "fr.json" if "economie.gouv.fr" in url else ""
    if nome == "fr.json" and "order_by" in params and os.path.exists(os.path.join(cartella, "fr_no_order")):
        return _RicRisposta(400, b"{}")
    f = os.path.join(cartella, nome)
    if not nome or not os.path.exists(f):
        raise RuntimeError("sito non raggiungibile (prova)")
    return _RicRisposta(200, open(f, "rb").read())


def _ric_campo(d, *pezzi):
    """Il primo campo del dizionario il cui nome contiene uno dei pezzi (i dati aperti cambiano nome ai campi: così si regge)."""
    for p in pezzi:
        for k, v in d.items():
            if p in k.lower() and v not in (None, "", []):
                return v
    return ""


# ------------------------------------------------------------------------------------------------ le fonti automatiche
def _ric_uk():
    r = _ric_get("https://data.food.gov.uk/food-alerts/id?_limit=60&_sort=-created", accetta="application/json")
    r.raise_for_status()
    out = []
    for it in (r.json().get("items") or []):
        prod = it.get("productDetails") or []
        prod = prod if isinstance(prod, list) else [prod]
        nomi = [p.get("productName", "") for p in prod if isinstance(p, dict)]
        lotti = []
        for p in prod:
            b = (p or {}).get("batchDescription") if isinstance(p, dict) else None
            for x in (b if isinstance(b, list) else [b] if b else []):
                if isinstance(x, dict):
                    lotti.append(x.get("batchCode") or x.get("bestBefore") or x.get("useBy") or "")
        prob = it.get("problem") or []
        prob = prob if isinstance(prob, list) else [prob]
        motivo = "; ".join((p.get("riskStatement") or "") for p in prob if isinstance(p, dict))
        rb = it.get("reportingBusiness") or {}
        out.append(_ric_voce(fonte="FSA", paese="uk", titolo=it.get("title"), marca=(rb.get("commonName") if isinstance(rb, dict) else ""),
                             prodotto=nomi, motivo=motivo, data=it.get("created"), lotto=lotti,
                             link=it.get("alertURL") or ("https://www.food.gov.uk/news-alerts/alert/" + str(it.get("notation", "")).lower())))
    return out


def _ric_fr():
    base = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/{ds}/records"
    prove = [("rappelconso-v2-gtin-espaces", {"limit": 100, "order_by": "date_publication desc"}),
             ("rappelconso-v2-gtin-trie", {"limit": 100, "order_by": "date_publication desc"}),
             ("rappelconso-v2-gtin-espaces", {"limit": 100}),
             ("rappelconso-v2-gtin-trie", {"limit": 100})]
    ultimo = None
    for ds, par in prove:
        try:
            r = _ric_get(base.format(ds=ds), params=par, accetta="application/json")
            if r.status_code != 200:
                ultimo = f"{ds}: risposta {r.status_code}"
                continue
            righe = r.json().get("results") or []
            if righe:
                break
        except Exception as e:                                           # noqa: BLE001
            ultimo = str(e)
    else:
        raise RuntimeError(ultimo or "nessun dato")
    out, visti = [], set()
    for d in righe:
        cat = _ric_norm(_ric_campo(d, "categorie"))
        if cat and "aliment" not in cat:                                 # solo cibo (RappelConso ha anche giocattoli, auto…)
            continue
        chiave = str(_ric_campo(d, "numero_fiche", "reference_fiche", "rappel_guid", "rappelguid")) + str(_ric_campo(d, "gtin"))
        if chiave in visti:
            continue
        visti.add(chiave)
        out.append(_ric_voce(fonte="RappelConso", paese="fr",
                             titolo=_ric_campo(d, "libelle", "titre", "nom_de_la_marque"),
                             marca=_ric_campo(d, "marque_produit", "nom_de_la_marque", "marque"), prodotto=_ric_campo(d, "libelle", "modeles"),
                             motivo=_ric_campo(d, "motif", "risques"), data=_ric_campo(d, "date_publication", "date"),
                             link=_ric_campo(d, "lien_vers_la_fiche", "lien"), gtin=_ric_campo(d, "gtin"),
                             distributori=_ric_campo(d, "distributeur"), lotto=_ric_campo(d, "identification", "lot")))
    return out


def _ric_it():
    r = _ric_get("https://www.salute.gov.it/new/rss/RSS_avvisi_richiami_osa.xml", accetta="application/rss+xml, application/xml, text/xml")
    r.raise_for_status()
    radice = _ric_ET.fromstring(r.content)
    out = []
    for it in radice.iter("item"):
        tit = (it.findtext("title") or "").strip()
        tit = _ric_re.sub(r"^Richiami di prodotti alimentari da parte degli operatori\s*-\s*", "", tit, flags=_ric_re.I)
        parti = [p.strip() for p in tit.split(" - ") if p.strip()]
        desc = _ric_re.sub(r"<[^>]+>", " ", _ric_html.unescape(it.findtext("description") or ""))
        motivo = (_ric_re.search(r"Motivo della segnalazione:\s*(.+?)(?:Data di|$)", desc, _ric_re.S) or [None, ""])[1]
        data = (_ric_re.search(r"Data di (?:ricezione|pubblicazione):\s*(\d{2}/\d{2}/\d{4})", desc) or [None, ""])[1]
        if data:
            g, m, a = data.split("/")
            data = f"{a}-{m}-{g}"
        out.append(_ric_voce(fonte="Ministero della Salute", paese="it", titolo=tit,
                             marca=parti[0] if len(parti) > 1 else "", prodotto=parti[-1] if parti else tit,
                             motivo=motivo, data=data or it.findtext("pubDate") or "", link=it.findtext("link") or ""))
    if not out:
        raise RuntimeError("il feed del Ministero è vuoto")
    return out


RIC_FONTI = {"it": ("🇮🇹 Ministero della Salute", _ric_it), "fr": ("🇫🇷 RappelConso", _ric_fr), "uk": ("🇬🇧 Food Standards Agency", _ric_uk)}


# ------------------------------------------------------------------------------------------------ memoria condivisa e download in un filo a parte
@st.cache_resource(show_spinner=False)
def _ric_memoria():
    return {"voci": {}, "errori": {}, "ora": 0.0, "in_corso": False, "lucchetto": _ric_thr.Lock()}


def _ric_scarica_tutto(mem):
    voci, errori = {}, {}
    for k, (_n, f) in RIC_FONTI.items():
        try:
            voci[k] = f()
        except Exception as e:                                           # noqa: BLE001
            errori[k] = str(e)[:200]
            voci[k] = mem["voci"].get(k, [])                               # si tengono i dati vecchi, se c'erano
    with mem["lucchetto"]:
        mem["voci"], mem["errori"], mem["ora"], mem["in_corso"] = voci, errori, _ric_time.time(), False


def ric_aggiorna(forza=False, attendi=False):
    """Fa partire il download se i dati sono vecchi (o se forza). Con attendi=True aspetta la fine (max ~40 s)."""
    mem = _ric_memoria()
    with mem["lucchetto"]:
        vecchi = _ric_time.time() - mem["ora"] > RIC_ORE_VALIDITA * 3600
        if (forza or vecchi) and not mem["in_corso"]:
            mem["in_corso"] = True
            _ric_thr.Thread(target=_ric_scarica_tutto, args=(mem,), daemon=True).start()
    if attendi:
        for _ in range(80):
            if not mem["in_corso"]:
                break
            _ric_time.sleep(0.5)
    return mem


def ric_tutte(mem=None):
    mem = mem or _ric_memoria()
    return [v for k in RIC_FONTI for v in (mem["voci"].get(k) or [])]


# ------------------------------------------------------------------------------------------------ confronto con la dispensa
def _ric_articoli():
    try:
        return carica_dati(crea_archivio(), st.session_state["percorso"]).get("articoli", []) or []   # noqa: F821
    except Exception:
        return []


def ric_in_dispensa(articoli, voci):
    """[(articolo, richiamo, perché)]: stesso codice a barre, oppure marca + una parola del nome (≥4 lettere) nel richiamo."""
    trovati = []
    for a in articoli:
        cod = _ric_re.sub(r"\D", "", str(a.get("barcode") or a.get("ean") or ""))
        marca = _ric_norm(a.get("marca"))
        parole = _ric_parole(a.get("nome"))
        for v in voci:
            if cod and len(cod) >= 8 and cod in _ric_re.sub(r"[^\d ]", " ", v["gtin"]).split():
                trovati.append((a, v, "stesso codice a barre"))
                continue
            if marca and len(marca) >= 3 and f" {marca} " in f" {v['_testo']} " and any(f" {w} " in f" {v['_testo']} " for w in parole):
                trovati.append((a, v, "stessa marca e nome simile"))
    return trovati


def ric_di_oggi(voci):
    """Quanti richiami hanno la data di oggi (gli «avvisi importanti della giornata»)."""
    try:
        o = oggi()                                                         # noqa: F821  (data dell'app, fuso italiano)
    except Exception:
        import datetime
        o = datetime.date.today()
    o = o.isoformat() if hasattr(o, "isoformat") else str(o)[:10]
    return sum(1 for v in voci if v["data"][:10] == o)


# ------------------------------------------------------------------------------------------------ grafica
_RIC_CSS_SPAZI = """
/* tra questo pulsante e «Cerca per scadenza» ci sono solo elementi invisibili (stili, freccia «torna su», radio): niente spazi vuoti.
   Dopo «Cerca per scadenza» tutto torna normale (seconda regola). Si usa solo quando quel riquadro c'è. */
[data-testid='stVerticalBlock']>*:has(.st-key-ric_barra)~[data-testid='stElementContainer']:not(:has(.ric-sotto)){margin-bottom:-1rem !important}
[data-testid='stVerticalBlock']>*:has(.st-key-ric_barra)~*:has(.st-key-csd_box)~[data-testid='stElementContainer']{margin-bottom:0 !important}
"""

# il pulsante PULSA con il contorno a luce neon intermittente quando oggi c'è un avviso importante
_RIC_CSS_PULSA = """
@keyframes ricNeonV{0%,100%{opacity:.25;box-shadow:0 0 4px rgba(46,230,170,.4),inset 0 0 4px rgba(46,230,170,.2)}
 45%,55%{opacity:1;box-shadow:0 0 8px #7dffd4,0 0 22px #2ee6aa,0 0 46px rgba(46,230,170,.8),inset 0 0 16px rgba(125,255,212,.55)}}
@keyframes ricNeonR{0%,100%{opacity:.25;box-shadow:0 0 4px rgba(255,90,70,.4),inset 0 0 4px rgba(255,90,70,.2)}
 45%,55%{opacity:1;box-shadow:0 0 8px #ff8a70,0 0 22px #ff4d3a,0 0 48px rgba(255,60,40,.85),inset 0 0 16px rgba(255,140,110,.55)}}
@keyframes ricBattito{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}
.st-key-ric_barra{animation:ricBattito 1.15s ease-in-out infinite}
.st-key-ric_barra button{position:relative !important;overflow:visible !important}
.st-key-ric_barra button::before{content:"";position:absolute;inset:-4px;border-radius:999px;pointer-events:none;
  border:2.5px solid @@C;animation:ricNeon@@ 1.15s ease-in-out infinite}
.ric-sotto.forte{opacity:1;font-weight:700;color:@@C}
"""


_RIC_CSS = """<style>
.st-key-ric_barra{margin-top:-.35rem}
.st-key-ric_barra button{min-height:3.25rem !important;border-radius:999px !important;
  background:linear-gradient(180deg,rgba(6,58,52,.92),rgba(3,30,34,.96)) !important;
  border:2px solid rgba(46,230,170,.85) !important;color:#eafff6 !important;
  box-shadow:0 0 10px rgba(46,230,170,.55),0 0 22px rgba(20,200,150,.32),inset 0 1px 0 rgba(255,255,255,.18),inset 0 0 14px rgba(46,230,170,.18) !important}
.st-key-ric_barra button:hover,.st-key-ric_barra button:active{border-color:#7dffd4 !important;
  box-shadow:0 0 14px rgba(46,230,170,.8),0 0 30px rgba(20,200,150,.45),inset 0 0 18px rgba(46,230,170,.25) !important}
.st-key-ric_barra button p{font-size:clamp(.82rem,3.9vw,1.02rem) !important;font-weight:700 !important;letter-spacing:.1px;white-space:nowrap}
.ric-sotto{font-size:.78rem;opacity:.75;text-align:center;margin:-.35rem 0 .2rem}
.ric-card{border:1px solid rgba(46,230,170,.35);border-radius:14px;padding:.6rem .8rem;margin:.45rem 0;
  background:rgba(4,30,32,.55);box-shadow:0 0 10px rgba(46,230,170,.12)}
.ric-card.att{border-color:rgba(255,120,90,.85);background:rgba(60,12,10,.55);box-shadow:0 0 12px rgba(255,110,80,.35)}
.ric-card b{color:#f2fffa}.ric-card .m{font-size:.86rem;opacity:.9;margin-top:.15rem}
.ric-card .d{font-size:.76rem;opacity:.7;margin-top:.2rem}.ric-card a{color:#7dffd4 !important}
.ric-tit{font-weight:800;font-size:1.05rem;margin:.6rem 0 .2rem;color:#bfffe9}
</style>"""


def _ric_card(v, attenzione="", perche=""):
    e = _ric_html.escape
    righe = [f"<b>{e(v['titolo'] or v['prodotto'] or 'Richiamo')}</b>"]
    if v["marca"] and v["marca"].lower() not in (v["titolo"] or "").lower():
        righe.append(f"<div class='m'>🏷️ {e(v['marca'])}</div>")
    if attenzione:
        righe.insert(0, f"<div class='m'>⚠️ <b>{e(attenzione)}</b>" + (f" · {e(perche)}" if perche else "") + "</div>")
    if v["motivo"]:
        righe.append(f"<div class='m'>❗ {e(v['motivo'][:260])}</div>")
    if v["distributori"]:
        righe.append(f"<div class='m'>🛒 {e(v['distributori'][:200])}</div>")
    if v["lotto"]:
        righe.append(f"<div class='m'>🔢 Lotto / date: {e(v['lotto'][:160])}</div>")
    dt = v["data"]
    if _ric_re.match(r"\d{4}-\d{2}-\d{2}$", dt):
        dt = f"{dt[8:10]}/{dt[5:7]}/{dt[:4]}"                            # 2026-12-03 → 03/12/2026
    piede = " · ".join(x for x in [e(v["fonte"]), e(dt)] if x)
    if v["link"].startswith("http"):
        piede += f" · <a href='{e(v['link'])}' target='_blank' rel='noopener noreferrer'>Apri la scheda ufficiale ↗</a>"
    righe.append(f"<div class='d'>{piede}</div>")
    return f"<div class='ric-card{' att' if attenzione else ''}'>" + "".join(righe) + "</div>"


def _ric_filtra(voci, testo):
    parole = _ric_norm(testo).split()
    return [v for v in voci if all(p in v["_testo"] for p in parole)] if parole else voci


def _ric_quando(mem):
    if not mem["ora"]:
        return "mai"
    return _ric_time.strftime("%d/%m alle %H:%M", _ric_time.localtime(mem["ora"]))


def _ric_corpo():
    mem = ric_aggiorna(attendi=True)
    st.markdown(_RIC_CSS, unsafe_allow_html=True)
    st.caption("Richiami, ritiri e allerte alimentari ufficiali. I dati si scaricano dai siti degli enti e si aggiornano da soli ogni "
               f"{RIC_ORE_VALIDITA} ore. Ultimo aggiornamento: {_ric_quando(mem)}.")
    if st.button("🔄 Aggiorna ora", key="ric_agg"):
        with st.spinner("Scarico i richiami dagli enti ufficiali…"):
            mem = ric_aggiorna(forza=True, attendi=True)
    voci = ric_tutte(mem)

    # 1) la tua dispensa
    st.markdown("<div class='ric-tit'>🧺 Controllo della tua dispensa</div>", unsafe_allow_html=True)
    trovati = ric_in_dispensa(_ric_articoli(), voci)
    if trovati:
        st.error(f"⚠️ {len(trovati)} possibil{'e' if len(trovati) == 1 else 'i'} corrispondenz{'a' if len(trovati) == 1 else 'e'} con prodotti che hai in casa. "
                 "Controlla marca, lotto e scadenza sulla confezione prima di consumarli.")
        st.markdown("".join(_ric_card(v, f"Hai in dispensa: {a.get('nome', '')}" + (f" ({a['marca']})" if a.get("marca") else ""), p)
                            for a, v, p in trovati[:20]), unsafe_allow_html=True)
    elif voci:
        st.success(f"✅ Nessun prodotto della tua dispensa compare nei {len(voci)} richiami recenti scaricati.")
    else:
        st.info("Non sono ancora riuscito a scaricare i richiami: usa i link ai siti ufficiali qui sotto.")

    # 2) paese / lingua
    st.markdown("<div class='ric-tit'>🌍 Paese e lingua</div>", unsafe_allow_html=True)
    lg = _vmi_lg() if "_vmi_lg" in globals() else "it"                    # noqa: F821
    ids = [p[0] for p in RIC_PAESI]
    pred = RIC_LINGUA_PAESE.get(lg, "it")
    if st.session_state.get("ric_paese") not in ids:
        st.session_state["ric_paese"] = pred
    pid = st.selectbox("Paese", ids, key="ric_paese", label_visibility="collapsed",
                       format_func=lambda i: next(f"{b}  {n} · {l}" for x, b, n, l, *_r in RIC_PAESI if x == i))
    _x, band, nome, lingua, ente, url, fonte = next(p for p in RIC_PAESI if p[0] == pid)
    st.markdown(f"**{band} {_ric_html.escape(ente)}**")
    st.link_button(f"Apri il sito ufficiale ({nome}) ↗", url, width="stretch")
    if fonte:
        elenco = mem["voci"].get(fonte) or []
        if mem["errori"].get(fonte) and not elenco:
            st.warning(f"Il sito {RIC_FONTI[fonte][0]} in questo momento non risponde: apri il sito ufficiale con il pulsante qui sopra. "
                       "Riprovo da solo al prossimo aggiornamento.")
        elif elenco:
            q = st.text_input("Cerca", key=f"ric_q_{pid}", placeholder="Cerca: prodotto, marca, catena, lotto…", label_visibility="collapsed")
            ris = _ric_filtra(elenco, q)
            st.caption(f"{len(ris)} richiam{'o' if len(ris) == 1 else 'i'}" + (f" per «{q}»" if q else " recenti"))
            st.markdown("".join(_ric_card(v) for v in ris[:40]), unsafe_allow_html=True)
    else:
        st.caption("Questo ente non pubblica un elenco che l'app possa leggere da sola: il pulsante qui sopra apre la sua pagina ufficiale dei richiami.")

    # 3) supermercati europei e RASFF
    st.markdown("<div class='ric-tit'>🇪🇺 Supermercati europei & allerta UE (RASFF)</div>", unsafe_allow_html=True)
    catena = st.pills("Catena", list(RIC_CATENE), key="ric_catena", label_visibility="collapsed")
    q2 = st.text_input("Cerca in tutte le fonti", key="ric_q_tutte", placeholder="…oppure scrivi prodotto, marca o lotto",
                       label_visibility="collapsed")
    if catena or q2:
        sel = voci
        if catena:
            sel = [v for v in sel if any(_ric_norm(c) in v["_testo"] for c in RIC_CATENE[catena])]
        sel = _ric_filtra(sel, q2)
        st.caption(f"{len(sel)} richiam{'o trovato' if len(sel) == 1 else 'i trovati'} in Italia, Francia e Regno Unito"
                   + (f" che citano {catena}" if catena else ""))
        st.markdown("".join(_ric_card(v) for v in sel[:40]), unsafe_allow_html=True)
        cerca = " ".join(x for x in [catena or "", q2 or "", "richiamo alimentare"] if x)
        st.link_button(f"🔎 Cerca «{cerca}» sul web ↗", "https://www.google.com/search?q=" + _ric_re.sub(r"\s+", "+", cerca.strip()),
                       width="stretch")
    c1, c2 = st.columns(2)
    for col, (et, u) in zip((c1, c2), RIC_RASFF):
        col.link_button(et + " ↗", u, width="stretch")
    st.caption("Il RASFF è il sistema di allerta dell'Unione Europea: per regola non pubblica marche né nomi dei supermercati. "
               "Per questo le catene si cercano nei richiami nazionali (che riportano marca e distributore).")
    errs = [RIC_FONTI[k][0] for k in mem["errori"] if not mem["voci"].get(k)]
    if errs:
        st.caption("Non raggiungibili ora: " + ", ".join(errs) + ".")


def ric_apri():
    st.dialog("🛡️ Richiami alimentari & Supermercati", width="large")(_ric_corpo)()


def ric_bottone():
    """Il pulsante nella pagina Dispensa (il pallino conta i possibili prodotti richiamati che hai in casa)."""
    mem = ric_aggiorna()                                                   # parte da solo in un filo a parte, la pagina non aspetta
    n = len(ric_in_dispensa(_ric_articoli(), ric_tutte(mem))) if mem["ora"] else 0      # (i prodotti si rileggono sotto: è in memoria, è veloce)
    numero = (vg_numero(n) if "vg_numero" in globals() else (f" ⚠️{n}" if n else ""))   # noqa: F821
    articoli = _ric_articoli()
    oggi_n = ric_di_oggi(ric_tutte(mem)) if mem["ora"] else 0
    extra = _RIC_CSS_SPAZI if articoli and "csd_box" in globals() else ""        # «Cerca per scadenza» c'è solo con prodotti
    if n:                                                                          # prodotto di casa richiamato: neon ROSSO intermittente
        extra += _RIC_CSS_PULSA.replace("@@C", "#ffb199").replace("@@", "R")
        sotto = f"⚠️ {n} prodott{'o' if n == 1 else 'i'} di casa da controllare: tocca per vedere"
    elif oggi_n:                                                                   # richiami nuovi pubblicati oggi: neon VERDE intermittente
        extra += _RIC_CSS_PULSA.replace("@@C", "#8dffe0").replace("@@", "V")
        sotto = f"🆕 {oggi_n} nuov{'o richiamo pubblicato' if oggi_n == 1 else 'i richiami pubblicati'} oggi"
    else:
        sotto = ""
    st.markdown(_RIC_CSS.replace("</style>", extra + "</style>"), unsafe_allow_html=True)   # UN solo blocco di stile (due verrebbero scritti come testo)
    with st.container(key="ric_barra"):
        if st.button("🛡️ Richiami Alimentari & Supermercati" + numero, key="ric_apri", width="stretch"):
            ric_apri()
    st.markdown(f"<div class='ric-sotto{' forte' if sotto else ''}'>" + _ric_html.escape(sotto or "Allerte ufficiali in 8 paesi · catene europee · controllo della tua dispensa")
                + "</div>", unsafe_allow_html=True)


# ---- aggancio: subito dopo «🔔 Avvisi di questa sezione», solo nella Dispensa (quindi prima di «🔎 Cerca per scadenza»)
if "avs_bottone" in globals() and "_ric_avs_prima" not in globals():
    _ric_avs_prima = avs_bottone                                         # noqa: F821

    def avs_bottone(corrente):                                           # noqa: F811
        r = _ric_avs_prima(corrente)
        if corrente == "dispensa":
            try:
                ric_bottone()
            except Exception:
                pass
        return r
