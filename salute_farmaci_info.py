# -*- coding: utf-8 -*-
"""SALUTE · «💊 Farmaci» dentro «💡 Consigli e informazioni» (richiesta di Leonardo, 14 dicembre 2026: «Ok aggiungi» sulle risorse 2 e 3 proposte).

1) INTERAZIONI TRA FARMACI — DDInter 2.0 (https://ddinter2.scbdd.com/, gruppo Computational Biology & Drug Design, Central South University).
   302.516 coppie di farmaci con il livello di rischio (Major / Moderate / Minor), da letteratura e foglietti illustrativi.
   LICENZA: Creative Commons BY-NC-SA 4.0 → uso personale e non commerciale. Va bene per l'app di famiglia; PRIMA di pubblicarla sul Play Store
   (soprattutto se a pagamento o con pubblicità) va tolta o va chiesto il permesso agli autori. Si spegne con DDINTER="no" nei Secrets.
   I file (uno per lettera ATC: A, B, D, H, L, P, R, V; colonne DDInterID_A, Drug_A, DDInterID_B, Drug_B, Level) si scaricano dal loro sito la prima volta
   e restano in una copia sul server per 30 giorni. I nomi sono in inglese: i principi attivi italiani si traducono con regole (amlodipina → amlodipine,
   bisoprololo → bisoprolol, acido … -ico → …-ic acid), un piccolo dizionario e la somiglianza dei nomi; per quelli che restano, facoltativo, l'intelligenza artificiale
   (le vengono mandati SOLO i nomi dei principi attivi, nient'altro).
2) DATI UFFICIALI AIFA (open data, licenza CC BY 4.0, uso libero citando la fonte: https://www.aifa.gov.it/liste-dei-farmaci):
   • elenco dei medicinali CARENTI (temporaneamente introvabili) con i suggerimenti di AIFA;
   • lista di trasparenza dei farmaci EQUIVALENTI con il prezzo di riferimento del Servizio sanitario e il prezzo al pubblico;
   • anagrafica delle confezioni (AIC, principio attivo, ATC), per trovare il principio attivo quando nella scheda del medicinale non è scritto.
   Aggiornati: carenze e anagrafica ogni giorno, equivalenti ogni mese; la copia sul server si rinnova ogni giorno.
Solo informazione: prima di cambiare o sospendere un farmaco si chiede sempre al medico o al farmacista.
Prefisso: sfi_"""
import difflib as _sfi_difflib
import io as _sfi_io
import os as _sfi_os
import re as _sfi_re
import tempfile as _sfi_tmp
import time as _sfi_time

import streamlit as st

SFI_DDINTER_FILE = [f"ddinter_downloads_code_{x}.csv" for x in "ABDHLPRV"]
SFI_DDINTER_BASI = ["https://ddinter2.scbdd.com/static/media/download/", "http://ddinter2.scbdd.com/static/media/download/",
                    "https://ddinter.scbdd.com/static/media/download/", "http://ddinter.scbdd.com/static/media/download/"]
SFI_AIFA = {"carenze": "https://www.aifa.gov.it/documents/20142/847339/elenco_medicinali_carenti.csv",
            "equivalenti": "https://www.aifa.gov.it/documents/20142/825643/Lista_farmaci_equivalenti.csv",
            "confezioni": "https://drive.aifa.gov.it/farmaci/confezioni_fornitura.csv"}
SFI_LIVELLI = {"Major": ("urgente", "🔴 Grave", "Da evitare insieme o solo sotto stretto controllo del medico."),
               "Moderate": ("attenzione", "🟠 Moderata", "Possibile effetto importante: il medico può cambiare dose, orari o controlli."),
               "Minor": ("consiglio", "🟡 Lieve", "Effetto di solito piccolo: basta saperlo."),
               "Unknown": ("consiglio", "⚪ Segnalata", "Interazione descritta ma senza livello di rischio.")}
_SFI_CARTELLA = _sfi_os.path.join(_sfi_tmp.gettempdir(), "vm_farmaci_info")

# principi attivi comuni il cui nome inglese non si ricava con le regole
_SFI_DIZ = {"paracetamolo": "acetaminophen", "acido acetilsalicilico": "aspirin", "acetilsalicilico": "aspirin", "ibuprofene": "ibuprofen", "ketoprofene": "ketoprofen",
            "naprossene": "naproxen", "diclofenac": "diclofenac", "nimesulide": "nimesulide", "levotiroxina": "levothyroxine", "levotiroxina sodica": "levothyroxine",
            "furosemide": "furosemide", "idroclorotiazide": "hydrochlorothiazide", "clortalidone": "chlorthalidone", "warfarin": "warfarin", "warfarin sodico": "warfarin",
            "acenocumarolo": "acenocoumarol", "eparina": "heparin", "enoxaparina": "enoxaparin", "insulina": "insulin", "metformina": "metformin",
            "omeprazolo": "omeprazole", "pantoprazolo": "pantoprazole", "lansoprazolo": "lansoprazole", "esomeprazolo": "esomeprazole", "rabeprazolo": "rabeprazole",
            "simvastatina": "simvastatin", "atorvastatina": "atorvastatin", "rosuvastatina": "rosuvastatin", "pravastatina": "pravastatin", "ezetimibe": "ezetimibe",
            "amoxicillina": "amoxicillin", "acido clavulanico": "clavulanic acid", "claritromicina": "clarithromycin", "eritromicina": "erythromycin", "azitromicina": "azithromycin",
            "ciprofloxacina": "ciprofloxacin", "levofloxacina": "levofloxacin", "fluconazolo": "fluconazole", "itraconazolo": "itraconazole", "metronidazolo": "metronidazole",
            "fenitoina": "phenytoin", "fenobarbital": "phenobarbital", "carbamazepina": "carbamazepine", "acido valproico": "valproic acid", "valproato": "valproic acid",
            "litio": "lithium", "litio carbonato": "lithium carbonate", "digossina": "digoxin", "amiodarone": "amiodarone", "teofillina": "theophylline",
            "prednisone": "prednisone", "prednisolone": "prednisolone", "metilprednisolone": "methylprednisolone", "desametasone": "dexamethasone", "betametasone": "betamethasone",
            "colecalciferolo": "cholecalciferol", "vitamina d": "cholecalciferol", "vitamina d3": "cholecalciferol", "acido folico": "folic acid", "ferro": "iron",
            "solfato ferroso": "ferrous sulfate", "potassio cloruro": "potassium chloride", "cloruro di potassio": "potassium chloride", "magnesio": "magnesium",
            "calcio carbonato": "calcium carbonate", "carbonato di calcio": "calcium carbonate", "iperico": "st. john's wort", "erba di san giovanni": "st. john's wort",
            "tramadolo": "tramadol", "codeina": "codeine", "morfina": "morphine", "ossicodone": "oxycodone", "fentanil": "fentanyl", "tapentadolo": "tapentadol",
            "sertralina": "sertraline", "citalopram": "citalopram", "escitalopram": "escitalopram", "paroxetina": "paroxetine", "fluoxetina": "fluoxetine",
            "trazodone": "trazodone", "mirtazapina": "mirtazapine", "duloxetina": "duloxetine", "venlafaxina": "venlafaxine", "amitriptilina": "amitriptyline",
            "alprazolam": "alprazolam", "lorazepam": "lorazepam", "diazepam": "diazepam", "lormetazepam": "lormetazepam", "zolpidem": "zolpidem", "delorazepam": "delorazepam",
            "quetiapina": "quetiapine", "aloperidolo": "haloperidol", "olanzapina": "olanzapine", "risperidone": "risperidone", "donepezil": "donepezil", "memantina": "memantine",
            "levodopa": "levodopa", "carbidopa": "carbidopa", "clopidogrel": "clopidogrel", "ticagrelor": "ticagrelor", "apixaban": "apixaban", "rivaroxaban": "rivaroxaban",
            "dabigatran": "dabigatran", "edoxaban": "edoxaban", "ramipril": "ramipril", "enalapril": "enalapril", "lisinopril": "lisinopril", "perindopril": "perindopril",
            "valsartan": "valsartan", "losartan": "losartan", "olmesartan": "olmesartan", "irbesartan": "irbesartan", "telmisartan": "telmisartan", "candesartan": "candesartan",
            "doxazosina": "doxazosin", "tamsulosina": "tamsulosin", "finasteride": "finasteride", "dutasteride": "dutasteride", "spironolattone": "spironolactone",
            "canrenone": "canrenone", "allopurinolo": "allopurinol", "febuxostat": "febuxostat", "colchicina": "colchicine", "salbutamolo": "albuterol",
            "beclometasone": "beclomethasone", "budesonide": "budesonide", "fluticasone": "fluticasone", "tiotropio": "tiotropium", "montelukast": "montelukast",
            "cetirizina": "cetirizine", "loratadina": "loratadine", "desloratadina": "desloratadine", "bilastina": "bilastine", "domperidone": "domperidone",
            "metoclopramide": "metoclopramide", "ondansetron": "ondansetron", "loperamide": "loperamide", "lattulosio": "lactulose", "macrogol": "polyethylene glycol",
            "sildenafil": "sildenafil", "tadalafil": "tadalafil", "estradiolo": "estradiol", "etinilestradiolo": "ethinylestradiol", "progesterone": "progesterone",
            "metotrexato": "methotrexate", "idrossiclorochina": "hydroxychloroquine", "ciclosporina": "cyclosporine", "tacrolimus": "tacrolimus", "acido alendronico": "alendronic acid",
            "alendronato": "alendronic acid", "nitroglicerina": "nitroglycerin", "isosorbide mononitrato": "isosorbide mononitrate", "ivabradina": "ivabradine", "ranolazina": "ranolazine",
            "sacubitril": "sacubitril", "dapagliflozin": "dapagliflozin", "empagliflozin": "empagliflozin", "semaglutide": "semaglutide", "sitagliptin": "sitagliptin",
            "gliclazide": "gliclazide", "glimepiride": "glimepiride", "repaglinide": "repaglinide", "pioglitazone": "pioglitazone", "pregabalin": "pregabalin",
            "gabapentin": "gabapentin", "levetiracetam": "levetiracetam", "lamotrigina": "lamotrigine", "topiramato": "topiramate", "pompelmo": "grapefruit"}


def sfi_attivo():
    try:
        return str(st.secrets.get("DDINTER", "si")).strip().lower() not in ("no", "off", "0", "spento")
    except Exception:
        return True


# ---------------------------------------------------------------------------------------------------------------------
# scaricare e tenere una copia (i file non entrano nel repository: si prendono dalle fonti)
# ---------------------------------------------------------------------------------------------------------------------
def _sfi_scarica(urls, nome, giorni=1):
    """bytes del file: dalla copia sul server se è recente, altrimenti dalla rete (prima fonte che risponde); se la rete non va, la copia vecchia. None se niente."""
    urls = [urls] if isinstance(urls, str) else list(urls)
    _sfi_os.makedirs(_SFI_CARTELLA, exist_ok=True)
    perc = _sfi_os.path.join(_SFI_CARTELLA, nome)
    if _sfi_os.path.exists(perc) and _sfi_time.time() - _sfi_os.path.getmtime(perc) < giorni * 86400:
        with open(perc, "rb") as fh:
            return fh.read()
    import requests as _sfi_req
    for u in urls:
        try:
            r = _sfi_req.get(u, timeout=(8, 60), headers={"User-Agent": "Mozilla/5.0 (VitaMemo app personale)"})
            if r.status_code == 200 and len(r.content) > 200 and not r.content[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
                with open(perc + ".tmp", "wb") as fh:
                    fh.write(r.content)
                _sfi_os.replace(perc + ".tmp", perc)
                return r.content
        except Exception:
            continue
    if _sfi_os.path.exists(perc):
        with open(perc, "rb") as fh:
            return fh.read()
    return None


def _sfi_testo(dati):
    for cod in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return dati.decode(cod)
        except Exception:
            continue
    return dati.decode("utf-8", errors="replace")


def sfi_leggi_csv_aifa(dati, parole_testata):
    """CSV di AIFA (separatore «;», righe di titolo prima della testata) → DataFrame. parole_testata: parole che devono stare nella riga di testata."""
    import pandas as _sfi_pd
    testo = _sfi_testo(dati) if isinstance(dati, bytes) else str(dati)
    righe = testo.splitlines()
    inizio = next((i for i, r in enumerate(righe[:15]) if all(p.lower() in r.lower() for p in parole_testata)), 0)
    sep = ";" if righe[inizio].count(";") >= righe[inizio].count(",") else ","
    df = _sfi_pd.read_csv(_sfi_io.StringIO("\n".join(righe[inizio:])), sep=sep, dtype=str, on_bad_lines="skip", engine="python").fillna("")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _sfi_col(df, *modelli):
    for m in modelli:
        for c in df.columns:
            if _sfi_re.search(m, c, _sfi_re.I):
                return c
    return None


# ---------------------------------------------------------------------------------------------------------------------
# DDInter
# ---------------------------------------------------------------------------------------------------------------------
def sfi_ddinter_da_file(elenco_bytes):
    """[bytes dei CSV] → {"nomi": {nome minuscolo: id}, "per_id": {id: nome}, "coppie": DataFrame(a, b, livello)} con a < b."""
    import pandas as _sfi_pd
    parti = []
    for b in elenco_bytes:
        if not b:
            continue
        try:
            df = _sfi_pd.read_csv(_sfi_io.BytesIO(b), dtype=str, usecols=lambda c: c in ("DDInterID_A", "Drug_A", "DDInterID_B", "Drug_B", "Level"))
            parti.append(df.dropna(subset=["DDInterID_A", "DDInterID_B"]))
        except Exception:
            continue
    if not parti:
        return None
    df = _sfi_pd.concat(parti, ignore_index=True)
    a = df["DDInterID_A"].str.extract(r"(\d+)")[0].astype("int32")
    b = df["DDInterID_B"].str.extract(r"(\d+)")[0].astype("int32")
    per_id = {}
    for i_, n_ in zip(a, df["Drug_A"]):
        per_id.setdefault(int(i_), str(n_))
    for i_, n_ in zip(b, df["Drug_B"]):
        per_id.setdefault(int(i_), str(n_))
    coppie = _sfi_pd.DataFrame({"a": _sfi_pd.concat([a, b], axis=1).min(axis=1).astype("int32"), "b": _sfi_pd.concat([a, b], axis=1).max(axis=1).astype("int32"),
                                "livello": df["Level"].fillna("Unknown").astype("category")}).drop_duplicates()
    return {"nomi": {n_.strip().lower(): i_ for i_, n_ in per_id.items()}, "per_id": per_id, "coppie": coppie}


@st.cache_resource(ttl=86400, show_spinner=False)
def sfi_ddinter():
    base = _sfi_secret("DDINTER_URL", "")
    basi = ([base.rstrip("/") + "/"] if base else []) + SFI_DDINTER_BASI
    return sfi_ddinter_da_file([_sfi_scarica([b_ + n_ for b_ in basi], n_, giorni=30) for n_ in SFI_DDINTER_FILE])


def _sfi_secret(nome, predef=""):
    try:
        return str(st.secrets.get(nome, "") or "").strip() or predef
    except Exception:
        return predef


def _sfi_pulisci(nome):
    n = str(nome or "").lower().strip()
    n = _sfi_re.sub(r"\(.*?\)", " ", n)
    n = _sfi_re.sub(r"\b\d+([.,]\d+)?\s*(mg|mcg|µg|g|ml|ui|u\.i\.|%|unità)\b.*$", " ", n)           # toglie dosaggi e quello che segue
    n = _sfi_re.sub(r"\b(cloridrato|idrocloruro|dicloridrato|maleato|besilato|mesilato|sodico|sodica|potassico|potassica|calcico|calcica|monoidrato|diidrato|triidrato|"
                    r"emiidrato|sesquiidrato|succinato|tartrato|fumarato|citrato|bromidrato|solfato|fosfato|acetato|dipropionato|propionato|furoato|magnesio(?= triidrato)|"
                    r"medoxomil|cilexetil|axetil|pivoxil|anidro|anidra|sale|di|del|della)\b", " ", n)
    return _sfi_re.sub(r"\s+", " ", n).strip(" ,.-")


def sfi_varianti_inglesi(nome_it):
    """Le possibili forme inglesi di un principio attivo italiano (la prima è la più probabile)."""
    n = _sfi_pulisci(nome_it)
    if not n:
        return []
    out = []
    if n in _SFI_DIZ:
        out.append(_SFI_DIZ[n])
    m = _sfi_re.match(r"acido ([a-z]+)ico$", n)
    if m:
        out.append(m.group(1) + "ic acid")
    p = n
    for a, b in ((r"ina$", "ine"), (r"olo$", "ol"), (r"ene$", "en"), (r"one$", "one"), (r"ato$", "ate"), (r"ide$", "ide"), (r"ile$", "il"), (r"ilo$", "yl"), (r"io$", "ium"),
                 (r"azolo$", "azole"), (r"oxacina$", "oxacin"), (r"micina$", "mycin"), (r"ciclina$", "cycline"), (r"cillina$", "cillin"), (r"sartan$", "sartan"), (r"pril$", "pril")):
        if _sfi_re.search(a, p):
            out.append(_sfi_re.sub(a, b, p))
    out.append(n)
    piu = []
    for x in out:                                                                                   # grafie: f→ph, i→y, cc→c, tt→t…
        for a, b in (("f", "ph"), ("zz", "z"), ("cc", "c"), ("tt", "t"), ("ll", "l"), ("ss", "x"), ("i", "y")):
            if a in x:
                piu.append(x.replace(a, b))
    visti, ris = set(), []
    for x in out + piu:
        if x not in visti:
            visti.add(x)
            ris.append(x)
    return ris


def sfi_trova_id(nome_it, db, extra=None):
    """(id, nome inglese) del principio attivo in DDInter, oppure (None, ""). extra = {nome it: nome en} (traduzioni dell'IA già fatte)."""
    if not db or not nome_it:
        return None, ""
    nomi = db["nomi"]
    cand = ([str(extra[_sfi_pulisci(nome_it)]).lower()] if extra and extra.get(_sfi_pulisci(nome_it)) else []) + sfi_varianti_inglesi(nome_it)
    for c in cand:
        if c in nomi:
            return nomi[c], db["per_id"][nomi[c]]
    prima = _sfi_pulisci(nome_it).split(" ")[0]                                                   # «clopidogrel idrogenosolfato» → «clopidogrel» (sali e forme)
    if prima and prima != _sfi_pulisci(nome_it) and len(prima) > 4:
        for c in sfi_varianti_inglesi(prima):
            if c in nomi:
                return nomi[c], db["per_id"][nomi[c]]
    chiavi = list(nomi)
    for c in cand[:4]:
        vicini = _sfi_difflib.get_close_matches(c, chiavi, n=1, cutoff=0.86)
        if vicini:
            return nomi[vicini[0]], db["per_id"][nomi[vicini[0]]]
    return None, ""


def sfi_principi(testo):
    """«amlodipina + valsartan», «paracetamolo/codeina», «metformina, sitagliptin» → più principi attivi."""
    return [x.strip() for x in _sfi_re.split(r"\s*(?:\+|/|,|;|\be\b|\band\b)\s*", str(testo or "")) if x.strip() and len(x.strip()) > 2]


def sfi_interazioni(voci, db, extra=None):
    """voci = [(etichetta del medicinale, principio attivo italiano)]. → (interazioni, non_trovati)
    interazioni = [{"livello", "med1", "med2", "pa1", "pa2"}] dalla più grave; non_trovati = [(etichetta, principio)]."""
    if not db:
        return [], []
    mappa, non = [], []
    for etich, pa in voci:
        trovati = False
        for p_ in sfi_principi(pa):
            i_, en = sfi_trova_id(p_, db, extra)
            if i_ is not None:
                mappa.append((etich, en, i_))
                trovati = True
            else:
                non.append((etich, p_))
        if not sfi_principi(pa) and not trovati:
            non.append((etich, ""))
    ids = sorted({i_ for _e, _n, i_ in mappa})
    if len(ids) < 2:
        return [], non
    c = db["coppie"]
    sel = c[c["a"].isin(ids) & c["b"].isin(ids)]
    ordine = {"Major": 0, "Doppione": 0.5, "Moderate": 1, "Minor": 2, "Unknown": 3}
    out, visti = [], set()
    for a, b, liv in zip(sel["a"], sel["b"], sel["livello"]):
        for e1, n1, i1 in mappa:
            for e2, n2, i2 in mappa:
                if e1 != e2 and {int(a), int(b)} == {i1, i2} and (min(e1, e2), max(e1, e2), n1, n2) not in visti and (min(e1, e2), max(e1, e2), n2, n1) not in visti:
                    visti.add((min(e1, e2), max(e1, e2), n1, n2))
                    out.append({"livello": str(liv), "med1": e1, "med2": e2, "pa1": n1, "pa2": n2})
    # stesso principio attivo in due medicinali diversi = doppione (es. due paracetamolo)
    for k, (e1, n1, i1) in enumerate(mappa):
        for e2, n2, i2 in mappa[k + 1:]:
            if i1 == i2 and e1 != e2:
                out.append({"livello": "Doppione", "med1": e1, "med2": e2, "pa1": n1, "pa2": n2})
    return sorted(out, key=lambda x: ordine.get(x["livello"], 3)), non


# ---------------------------------------------------------------------------------------------------------------------
# AIFA
# ---------------------------------------------------------------------------------------------------------------------
@st.cache_resource(ttl=86400, show_spinner=False)
def sfi_aifa(quale):
    dati = _sfi_scarica(SFI_AIFA[quale], f"aifa_{quale}.csv", giorni=1)
    if not dati:
        return None
    try:
        df = sfi_leggi_csv_aifa(dati, {"carenze": ["AIC"], "equivalenti": ["Principio attivo", "AIC"], "confezioni": ["AIC"]}[quale])
    except Exception:
        return None
    if quale == "confezioni":                                                       # l'anagrafica è grande: in memoria restano solo le tre colonne che servono
        tieni = [c for c in (_sfi_col(df, r"\baic\b", r"codice.*aic", r"aic"), _sfi_col(df, r"denominazione", r"farmaco", r"nome"),
                             _sfi_col(df, r"principi?o?.?attiv", r"pa_?assoc", r"\bpa\b", r"sostanz")) if c]
        df = df[list(dict.fromkeys(tieni))].copy() if tieni else df
    return df


def _sfi_parola(nome):
    """La parola che identifica il medicinale (la prima di almeno 4 lettere), in maiuscolo."""
    for w in _sfi_re.findall(r"[A-Za-zÀ-ÿ]+", str(nome or "")):
        if len(w) >= 4:
            return w.upper()
    return ""


def sfi_righe_med(df, m, col_nome_modelli, col_aic_modelli=(r"\baic\b", r"codice.*aic", r"aic")):
    """Le righe di un CSV AIFA che riguardano il medicinale m (per codice AIC se c'è, altrimenti per nome)."""
    if df is None or not len(df):
        return df.iloc[0:0] if df is not None else None
    c_aic = _sfi_col(df, *col_aic_modelli)
    aic = _sfi_re.sub(r"\D", "", str(m.get("aic") or ""))
    if c_aic and len(aic) >= 6:
        col = df[c_aic].astype(str).str.replace(r"\D", "", regex=True).str.zfill(9)
        r = df[col.str[:6] == aic.zfill(6)] if len(aic) <= 6 else df[col == aic.zfill(9)]
        if len(r):
            return r
    c_nome = _sfi_col(df, *col_nome_modelli)
    w = _sfi_parola(m.get("nome")) or _sfi_parola(m.get("marca"))
    if not c_nome or not w:
        return df.iloc[0:0]
    return df[df[c_nome].astype(str).str.upper().str.contains(r"\b" + _sfi_re.escape(w) + r"\b", regex=True, na=False)]


def sfi_principio_da_aifa(m, conf):
    """Il principio attivo dall'anagrafica AIFA, se nella scheda del medicinale non c'è."""
    r = sfi_righe_med(conf, m, (r"denominazione", r"farmaco", r"nome"))
    if r is None or not len(r):
        return ""
    c_pa = _sfi_col(r, r"principi?o?.?attiv", r"pa_?assoc", r"\bpa\b", r"sostanz")
    return str(r.iloc[0][c_pa]).strip().lower() if c_pa else ""


def sfi_carenze(meds, df):
    """[(medicinale, riga della carenza come dict)]."""
    out = []
    for m in meds:
        r = sfi_righe_med(df, m, (r"nome.*medicinal", r"denominazione", r"medicinale", r"farmaco"))
        if r is not None and len(r):
            out.append((m, r.iloc[0].to_dict()))
    return out


def sfi_equivalenti(m, df):
    """(riga del medicinale, [alternative più economiche]) dalla lista di trasparenza, oppure (None, [])."""
    r = sfi_righe_med(df, m, (r"^farmaco$", r"farmaco", r"denominazione"))
    if r is None or not len(r):
        return None, []
    riga = r.iloc[0]
    c_gr = _sfi_col(df, r"gruppo.*equival", r"codice.*gruppo")
    c_prezzo = _sfi_col(df, r"prezzo.*pubblic")
    if not c_gr or not c_prezzo:
        return riga.to_dict(), []
    num = lambda x: float(str(x).replace("€", "").replace(".", "").replace(",", ".").strip() or "nan") if str(x).strip() else float("nan")
    gruppo = df[df[c_gr] == riga[c_gr]].copy()
    try:
        gruppo["_p"] = gruppo[c_prezzo].map(num)
        mio = num(riga[c_prezzo])
    except Exception:
        return riga.to_dict(), []
    alt = gruppo[gruppo["_p"] < mio - 0.009].sort_values("_p")
    return riga.to_dict(), [x.to_dict() for _i, x in alt.head(5).iterrows()]


# ---------------------------------------------------------------------------------------------------------------------
# la scheda «💊 Farmaci»
# ---------------------------------------------------------------------------------------------------------------------
def sfi_medicinali_persona(f, pid):
    """I medicinali della persona (suoi e quelli delle sue terapie in corso), senza doppioni."""
    meds = {m.get("id") or m.get("nome"): m for m in (f.get("medicinali") or []) if m.get("profilo", "p0") == pid and (m.get("categoria") or "Farmaco") in ("Farmaco", "Prodotto erboristico", "Integratore", "Preparato galenico")}
    per_id = {m.get("id"): m for m in (f.get("medicinali") or []) if m.get("id")}
    for t in f.get("terapie") or []:
        if t.get("profilo", "p0") == pid and t.get("stato", "attiva") == "attiva":
            m = per_id.get(t.get("med"))
            if m:
                meds.setdefault(m.get("id"), m)
            elif t.get("nome_med"):
                meds.setdefault("t:" + str(t.get("nome_med")), {"nome": t.get("nome_med"), "principio": t.get("principio", "")})
    return list(meds.values())


def _sfi_scheda(livello, titolo, testo):
    if "_scm_scheda" in globals():
        _scm_scheda(livello, titolo, testo)
    else:
        st.markdown(f"**{titolo}**  \n{testo}")


def sfi_tab(f, p, pid):
    meds = sfi_medicinali_persona(f, pid)
    st.markdown("#### 💊 I medicinali presi insieme")
    st.caption("L'app confronta i principi attivi dei medicinali di questa persona (e quello che scrivi qui sotto) con **DDInter 2.0**, una banca dati di oltre 300.000 interazioni. "
               "**Prima di cambiare o sospendere un farmaco chiedi sempre al medico o al farmacista.**")
    k_via = f"sfi_via_{pid}"
    if not st.session_state.get(k_via):                                             # le banche dati si caricano solo quando servono (la pagina resta veloce)
        st.markdown("Controllo: **interazioni** fra i suoi medicinali · **carenze** in farmacia · **equivalenti** che costano meno.")
        if st.button(f"🔎 Controlla i medicinali di {p.get('nome') or 'questa persona'}", key=f"sfi_go_{pid}", type="primary", width="stretch"):
            st.session_state[k_via] = True
            st.rerun()
        return
    altro = st.text_input("Vuoi controllare anche un altro medicinale o principio attivo prima di prenderlo? (facoltativo)", key=f"sfi_altro_{pid}",
                          placeholder="es. ibuprofene, iperico, pompelmo")
    if not sfi_attivo():
        st.info("Il controllo delle interazioni è spento (DDINTER = \"no\" nei Secrets).")
    elif not meds and not altro.strip():
        st.info("Questa persona non ha medicinali: aggiungili in «Medicinali, terapie, visite e vaccini».")
    else:
        conf = None
        voci = []
        for m in meds:
            pa = str(m.get("principio") or "").strip()
            if not pa:
                if conf is None:
                    with st.spinner("Cerco i principi attivi nell'anagrafica AIFA…"):
                        conf = sfi_aifa("confezioni")
                pa = sfi_principio_da_aifa(m, conf) if conf is not None else ""
            voci.append((str(m.get("nome") or "?"), pa))
        for x in sfi_principi(altro):
            voci.append(("➕ " + x, x))
        with st.spinner("Preparo la banca dati delle interazioni (la prima volta anche un minuto)…"):
            db = sfi_ddinter()
        if not db:
            st.warning("Adesso non riesco a scaricare la banca dati DDInter (il loro sito non risponde): riprova più tardi.")
        else:
            extra = (p.get("sp") or {}).get("ddinter_nomi") or {}
            inter, non = sfi_interazioni(voci, db, extra)
            if not inter:
                _sfi_scheda("ok", "✅ Nessuna interazione nota fra i medicinali riconosciuti", f"Controllati: {', '.join(e for e, pa in voci if pa and (e, pa) not in non) or 'nessuno'}.")
            for x in inter:
                if x["livello"] == "Doppione":
                    _sfi_scheda("attenzione", f"⚠️ Stesso principio attivo: {x['med1']} + {x['med2']}", f"Entrambi contengono {x['pa1']}: attenzione a non superare la dose (chiedi al farmacista).")
                    continue
                liv, et, spieg = SFI_LIVELLI.get(x["livello"], SFI_LIVELLI["Unknown"])
                _sfi_scheda(liv, f"{et}: {x['med1']} + {x['med2']}", f"{x['pa1']} con {x['pa2']}. {spieg}")
            if non:
                st.caption("Non ho riconosciuto: " + ", ".join(f"{e}" + (f" ({pa})" if pa else " (manca il principio attivo nella scheda)") for e, pa in non))
                ignoti = sorted({_sfi_pulisci(pa) for _e, pa in non if pa})
                if ignoti and "scm_ia_attiva" in globals() and scm_ia_attiva() and st.button("🤖 Riconosci i nomi che mancano (manda all'IA solo i nomi dei principi attivi)",
                                                                                             key=f"sfi_ia_{pid}", width="stretch"):
                    with st.spinner("Traduco i nomi…"):
                        r, _s = scm_ia("Traduci in inglese i nomi dei principi attivi (denominazione comune internazionale, INN). Rispondi SOLO con un oggetto JSON {\"nome italiano\": \"english name\"}.",
                                       "\n".join(ignoti), compito="generale")
                    try:
                        import json as _sfi_json
                        nuovi = _sfi_json.loads(_sfi_re.search(r"\{.*\}", r, _sfi_re.S).group(0))
                        nuovi = {_sfi_pulisci(k): str(v).strip().lower() for k, v in nuovi.items() if isinstance(v, str)}
                    except Exception:
                        nuovi = {}
                    if nuovi and "_sp_salva_profilo" in globals():
                        _sp_salva_profilo(pid, lambda pr, n_=nuovi: pr.__setitem__("sp", dict(pr.get("sp") or {}, ddinter_nomi=dict((pr.get("sp") or {}).get("ddinter_nomi") or {}, **n_))), "Salute: nomi dei farmaci")
                        st.rerun()
                    elif not nuovi:
                        st.warning("Adesso non ci riesco: riprova più tardi.")
            st.caption("Fonte: DDInter 2.0 (Xiong et al., Nucleic Acids Research 2025), licenza CC BY-NC-SA 4.0, uso personale e non commerciale. "
                       "L'elenco non è completo: l'assenza di un avviso non vuol dire che due farmaci vadano sempre bene insieme.")
    if not meds:
        return
    st.markdown("#### 🚫 Medicinali che mancano in farmacia (AIFA)")
    with st.spinner("Controllo l'elenco ufficiale delle carenze…"):
        car_df = sfi_aifa("carenze")
    if car_df is None:
        st.caption("Adesso non riesco a leggere l'elenco delle carenze di AIFA: riprova più tardi.")
    else:
        car = sfi_carenze(meds, car_df)
        if not car:
            _sfi_scheda("ok", "✅ Nessuno dei suoi medicinali è nell'elenco delle carenze", "Elenco ufficiale AIFA dei medicinali temporaneamente introvabili.")
        for m, r in car:
            g = lambda *mod: next((str(v) for k, v in r.items() if any(_sfi_re.search(x, k, _sfi_re.I) for x in mod) and str(v).strip()), "")
            testo = " · ".join(x for x in (g(r"forma|confezione|dosaggio"), ("dal " + g(r"inizio")) if g(r"inizio") else "", ("fine prevista " + g(r"fine")) if g(r"fine") else "",
                                           ("Equivalente: " + g(r"equivalent")) if g(r"equivalent") else "", g(r"suggeriment"), g(r"motiv")) if x)
            _sfi_scheda("attenzione", f"🚫 {m.get('nome')}: in carenza", testo or "È nell'elenco AIFA dei medicinali carenti: chiedi al farmacista o al medico un'alternativa.")
    st.markdown("#### 💶 Equivalenti che costano meno (lista di trasparenza AIFA)")
    st.caption("Stesso principio attivo, stessa dose e stessa forma: il Servizio sanitario paga il **prezzo di riferimento**; se scegli un farmaco che costa di più, paghi tu la differenza.")
    with st.spinner("Leggo la lista dei farmaci equivalenti…"):
        eq_df = sfi_aifa("equivalenti")
    if eq_df is None:
        st.caption("Adesso non riesco a leggere la lista di AIFA: riprova più tardi.")
        return
    trovati = 0
    for m in meds:
        riga, alt = sfi_equivalenti(m, eq_df)
        if not riga:
            continue
        trovati += 1
        prezzo = next((v for k, v in riga.items() if _sfi_re.search(r"prezzo.*pubblic", k, _sfi_re.I)), "")
        rif = next((v for k, v in riga.items() if _sfi_re.search(r"riferimento", k, _sfi_re.I) and _sfi_re.search(r"prezzo", k, _sfi_re.I)), "")
        conf_ = next((v for k, v in riga.items() if k.lower() == "confezione"), "")
        if alt:
            elenco = "; ".join(f"{a.get('Farmaco', '') or next((v for k, v in a.items() if 'farmaco' in k.lower()), '')} ({next((v for k, v in a.items() if _sfi_re.search(r'ditta', k, _sfi_re.I)), '')}) "
                               f"€ {next((v for k, v in a.items() if _sfi_re.search(r'prezzo.*pubblic', k, _sfi_re.I)), '')}" for a in alt[:3])
            _sfi_scheda("consiglio", f"💶 {m.get('nome')} {conf_}: € {prezzo} (riferimento SSN € {rif})", "Equivalenti che costano meno: " + elenco + ". Chiedi al medico o al farmacista se puoi passare a uno di questi.")
        else:
            _sfi_scheda("ok", f"💶 {m.get('nome')} {conf_}: € {prezzo}", f"È già tra i più economici del suo gruppo (riferimento SSN € {rif}).")
    if not trovati:
        st.caption("Nessuno dei suoi medicinali è nella lista dei farmaci equivalenti (o il nome non corrisponde: aggiungi il codice AIC nella scheda del medicinale).")
    st.caption("Fonte: AIFA, open data (licenza CC BY 4.0): elenco dei medicinali carenti, lista di trasparenza, anagrafica delle confezioni.")
