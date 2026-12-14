# -*- coding: utf-8 -*-
"""SALUTE · «💡 Consigli e informazioni» di una persona (richiesta di Leonardo, 14 dicembre 2026).

Leonardo ha chiesto un pulsante di consigli e informazioni nella sezione Salute, «appoggiato» a LingSante-Pulse (https://github.com/inclusionAI/LingSante-Pulse, licenza MIT):
per vedere la storia medica di una persona, le sue radiografie e tutto quello che può servire.

COSA È LINGSANTE-PULSE: un modello di ricerca (Ant Group / inclusionAI) che trasforma SEGNALI DEL CORPO in numeri: elettrocardiogramma (ECG), elettroencefalogramma (EEG),
fotopletismografia (PPG, la lucina verde degli orologi) e la glicemia continua dei sensori (CGM, per esempio FreeStyle Libre o Dexcom). Non legge radiografie e non dà diagnosi:
produce «impronte» numeriche su cui i ricercatori costruiscono altri modelli. Ha bisogno di PyTorch e di Python 3.11–3.12 (l'app online gira con 3.14 e ha poca memoria), quindi
NON può girare dentro l'app. Qui usiamo la stessa idea con calcoli leggeri e con le misure cliniche riconosciute:
  • glicemia dei sensori → le misure del consenso internazionale (Battelino et al., Diabetes Care 2019): tempo nel range 70–180, sotto 70 e 54, sopra 180 e 250,
    media, GMI (stima dell'emoglobina glicata) e variabilità (CV), con il profilo della giornata tipo;
  • ECG o PPG esportati dall'orologio o dal telefono → battiti al minuto, regolarità del ritmo (SDNN, RMSSD) con un riconoscimento dei battiti semplice (senza librerie pesanti).

LA PAGINA (un pulsante in più sotto i riquadri della persona, accanto a «📋 Tutti i dati e documenti»):
  📖 Storia e consigli   la storia medica in ordine di tempo (visite, documenti sanitari, vaccini, interventi) e i CONSIGLI dell'app, scritti con regole fisse e senza mandare
                         dati fuori: valori fuori dai limiti, controlli in scadenza, screening e vaccini consigliati per età e sesso, dati che mancano.
                         Facoltativo: spiegazione con l'intelligenza artificiale (stesso consenso della «Scheda per il medico», senza nome e dati che identificano).
  🩻 Radiografie e referti  una radiografia, TAC, ecografia, un referto o gli esami del sangue (già salvati o nuovi) spiegati in parole semplici dall'intelligenza artificiale.
  📈 Glicemia e cuore    i grafici dei valori già salvati + i file dei sensori (glicemia continua) e dell'ECG/PPG dell'orologio.
  💬 Chiedi              una domanda sulla salute della persona: risponde l'intelligenza artificiale, con informazioni generali e quando andare dal medico.
Leo ha indicato anche la guida https://guide.fedeinfe.ai/medico-ant-group: LingSante-3.1-flash (testo) e LingSante-3.1-air-VL (immagini, radiografie) sono i modelli medici
di Ant Group. Pesano centinaia di GB (niente dentro l'app), ma su Hugging Face si chiamano come gli altri servizi: scm_ia li prova PER PRIMI (con HF_TOKEN nei Secrets) e, se non
rispondono, passa ai servizi di ia_lettura.py e poi all'assistente.
Tutto è SOLO INFORMAZIONE: non è una diagnosi e non sostituisce il medico. In emergenza: 112.
Prefisso: scm_"""
import base64 as _scm_b64
import hashlib as _scm_hl
import io as _scm_io
import json as _scm_json
import re as _scm_re
from datetime import date as _scm_date, datetime as _scm_dt, timedelta as _scm_td

import streamlit as st

SCM_LINGSANTE = "https://github.com/inclusionAI/LingSante-Pulse"
SCM_FONTI = [("ISSalute (Istituto Superiore di Sanità)", "https://www.issalute.it/"), ("Ministero della Salute", "https://www.salute.gov.it/"),
             ("Banca dati dei farmaci AIFA", "https://medicinali.aifa.gov.it/"), ("Screening oncologici (Osservatorio nazionale)", "https://www.osservatorionazionalescreening.it/")]
_SCM_AVVISO = ("ℹ️ **Sono informazioni, non una diagnosi.** Non sostituiscono il medico: per ogni dubbio chiedi a lui o al farmacista. "
               "Se ti senti male (dolore al petto, fiato corto, debolezza di un lato, svenimento) chiama subito il **112**.")
_SCM_CSS = """<style>
.st-key-sp_a_consigli button{background:linear-gradient(135deg,#ffca28,#ef6c00) !important}
.scm-c{border-radius:14px;padding:9px 13px;margin:6px 0;color:#1b2b2b;background:rgba(255,255,255,.9);border-left:7px solid #90a4ae}
.scm-urgente{border-left-color:#c62828;background:#ffebee}.scm-attenzione{border-left-color:#ef6c00;background:#fff3e0}
.scm-consiglio{border-left-color:#1565c0;background:#e3f2fd}.scm-ok{border-left-color:#2e7d32;background:#e8f5e9}
.scm-t{font-size:.9rem;color:#37474f}
</style>"""


def _scm_e(x):
    import html as _scm_h
    return _scm_h.escape(str(x or ""))


def _scm_num(v):
    try:
        return float(str(v).replace(",", "."))
    except (ValueError, TypeError):
        return None


def _scm_oggi():
    return oggi() if "oggi" in globals() else _scm_date.today()


def _scm_data(iso):
    try:
        return _scm_date.fromisoformat(str(iso)[:10])
    except (ValueError, TypeError):
        return None


def _scm_dit(iso):
    d = _scm_data(iso)
    return d.strftime("%d/%m/%Y") if d else str(iso or "")


# ---------------------------------------------------------------------------------------------------------------------
# 1) CONSIGLI CON REGOLE FISSE (nessun dato esce dall'app). Funzioni pure, provate in prova_consigli_salute.py
# ---------------------------------------------------------------------------------------------------------------------
def scm_valuta_parametro(tipo, v1, v2=None, nota=""):
    """(livello, testo) per un valore misurato, oppure None se è nella norma o non si sa valutare. livello: urgente / attenzione / ok."""
    v1 = _scm_num(v1)
    v2 = _scm_num(v2)
    if v1 is None:
        return None
    t = str(tipo or "")
    if t == "Pressione":
        if v1 >= 180 or (v2 is not None and v2 >= 110):
            return "urgente", "pressione molto alta: se non scende dopo qualche minuto di riposo, chiama il medico (con mal di testa forte, dolore al petto o disturbi della vista: 112)"
        if v1 >= 140 or (v2 is not None and v2 >= 90):
            return "attenzione", "pressione sopra 140/90: se succede spesso, parlane con il medico"
        if v1 < 90 or (v2 is not None and v2 < 60):
            return "attenzione", "pressione bassa: se ci sono capogiri o svenimenti, parlane con il medico"
        return "ok", "pressione nella norma"
    if t == "Glicemia":
        digiuno = "digiun" in str(nota).lower()
        if v1 < 54:
            return "urgente", "glicemia molto bassa: prendi subito zuccheri (succo, zollette) e ricontrolla dopo 15 minuti"
        if v1 < 70:
            return "attenzione", "glicemia bassa (sotto 70)"
        if v1 >= 250:
            return "attenzione", "glicemia molto alta (oltre 250): se resta così, chiama il medico"
        if (digiuno and v1 >= 126) or v1 >= 200:
            return "attenzione", "glicemia alta" + (" a digiuno (126 o più)" if digiuno else " (200 o più)") + ": parlane con il medico"
        if digiuno and v1 >= 100:
            return "attenzione", "glicemia a digiuno tra 100 e 125: un controllo con il medico è utile"
        return "ok", "glicemia nella norma"
    if t == "Frequenza cardiaca":
        if v1 > 120 or v1 < 40:
            return "urgente", "battiti molto " + ("veloci" if v1 > 120 else "lenti") + " a riposo: se ci sono malessere o fiato corto, 112"
        if v1 > 100 or v1 < 50:
            return "attenzione", "battiti " + ("veloci (oltre 100)" if v1 > 100 else "lenti (sotto 50)") + " a riposo: parlane con il medico (negli sportivi i battiti lenti sono normali)"
        return "ok", "battiti nella norma"
    if t == "Saturazione":
        if v1 < 92:
            return "urgente", "ossigeno nel sangue basso (sotto 92%): chiama il medico o il 112 se c'è fiato corto"
        if v1 < 95:
            return "attenzione", "ossigeno un po' basso (sotto 95%): ripeti la misura con la mano calda e ferma"
        return "ok", "ossigeno nella norma"
    if t == "Temperatura":
        if v1 >= 39.5:
            return "attenzione", "febbre alta: se dura più di 2–3 giorni, o con rigidità del collo o macchie sulla pelle, chiama il medico"
        if v1 >= 37.5:
            return "attenzione", "febbre"
        if v1 < 35.5:
            return "attenzione", "temperatura bassa: riscalda la persona e ripeti la misura"
        return "ok", "temperatura nella norma"
    if t == "Colesterolo totale":
        return ("attenzione", "colesterolo totale sopra 200") if v1 >= 200 else ("ok", "colesterolo totale nella norma")
    if t == "Colesterolo LDL":
        return ("attenzione", "colesterolo LDL («cattivo») sopra 115: l'obiettivo dipende dal rischio di ognuno, chiedi al medico") if v1 > 115 else ("ok", "colesterolo LDL nella norma")
    if t == "Colesterolo HDL":
        return ("attenzione", "colesterolo HDL («buono») basso (sotto 40)") if v1 < 40 else ("ok", "colesterolo HDL nella norma")
    if t == "Trigliceridi":
        return ("attenzione", "trigliceridi sopra 150") if v1 >= 150 else ("ok", "trigliceridi nella norma")
    if t == "Emoglobina glicata":
        mmol = v1 if v1 > 15 else (v1 - 2.15) * 10.929                      # se scritta in % la converte in mmol/mol
        if mmol >= 48:
            return "attenzione", "emoglobina glicata nel campo del diabete (48 mmol/mol o 6,5% e oltre): parlane con il medico"
        if mmol >= 39:
            return "attenzione", "emoglobina glicata un po' alta (prediabete: 39–47 mmol/mol, 5,7–6,4%)"
        return "ok", "emoglobina glicata nella norma"
    if t == "Creatinina":
        return ("attenzione", "creatinina sopra 1,2: il medico può controllare i reni") if v1 > 1.2 else ("ok", "creatinina nella norma")
    return None


def _scm_testo_doc(x):
    return " ".join(str(x.get(k) or "") for k in ("titolo", "esame", "esami_elenco", "tipo", "tipo_prestazione", "conclusioni")).lower()


def _scm_ultima(date_iso):
    dd = [d for d in (_scm_data(x) for x in date_iso) if d]
    return max(dd) if dd else None


def scm_consigli(f, pid, oggi_=None):
    """I consigli dell'app per una persona: [(livello, titolo, testo)] con livello urgente/attenzione/consiglio/ok. Nessun dato esce dall'app."""
    oggi_ = oggi_ or _scm_oggi()
    p = next((x for x in (f.get("profili") or []) if x.get("id") == pid), {"id": pid})
    sp = p.get("sp") or {}
    out = []
    # --- gli ultimi valori misurati
    per_tipo = {}
    for m in sorted(p.get("parametri", []) or [], key=lambda x: x.get("data", "")):
        per_tipo[m.get("tipo") or m.get("nome")] = m
    for tipo, m in per_tipo.items():
        r = scm_valuta_parametro(tipo, m.get("valore"), m.get("valore2"), m.get("nota", ""))
        if r and r[0] != "ok":
            val = str(m.get("valore", "")) + (("/" + str(m["valore2"])) if m.get("valore2") else "")
            out.append((r[0], f"📈 {tipo}: {val} del {_scm_dit(m.get('data'))}", r[1][0].upper() + r[1][1:] + "."))
    # --- età, sesso, peso
    try:
        n = _scm_data(sp.get("nascita"))
        eta = (oggi_.year - n.year - ((oggi_.month, oggi_.day) < (n.month, n.day))) if n else None
    except Exception:
        eta = None
    sesso = str(sp.get("sesso") or "").lower()
    donna, uomo = sesso.startswith(("f", "d")), sesso.startswith("m") or sesso.startswith("u")
    alt = _scm_num(sp.get("altezza"))
    peso = _scm_num((per_tipo.get("Peso") or {}).get("valore")) or _scm_num(sp.get("peso"))
    if alt and peso and alt > 100 and (eta is None or eta >= 18):
        bmi = peso / (alt / 100) ** 2
        if bmi < 18.5:
            out.append(("attenzione", "⚖️ Peso basso (indice di massa corporea " + f"{bmi:.1f}".replace(".", ",") + ")", "Sotto 18,5: chiedi al medico se serve un controllo dell'alimentazione."))
        elif bmi >= 30:
            out.append(("attenzione", "⚖️ Obesità (indice di massa corporea " + f"{bmi:.1f}".replace(".", ",") + ")", "30 o più: alimentazione e movimento aiutano cuore, pressione e glicemia; il medico può consigliarti un percorso."))
        elif bmi >= 25:
            out.append(("consiglio", "⚖️ Sovrappeso (indice di massa corporea " + f"{bmi:.1f}".replace(".", ",") + ")", "Tra 25 e 30: mezz'ora di camminata al giorno è già un buon inizio."))
    # --- allergie
    if not (f.get("allergie") or {}).get(pid) and not sp.get("allergie_altre") and not sp.get("nessuna_allergia"):
        out.append(("consiglio", "🆘 Allergie non indicate", "Scrivi le allergie (o «nessuna allergia nota») in «🆘 Dati per l'emergenza»: in pronto soccorso è la prima domanda."))
    # --- controlli, esenzioni, scorte (dagli altri moduli, se ci sono)
    try:
        for gg, c in (sp_controlli_scadenti(p, oggi_) if "sp_controlli_scadenti" in globals() else []):
            out.append(("attenzione" if gg < 0 else "consiglio", f"⏰ {c.get('nome') or 'Controllo'}", "Scaduto da " + str(-gg) + " giorni." if gg < 0 else f"Da fare entro {gg} giorni."))
    except Exception:
        pass
    try:
        for x in (sp_esenzioni_scadenti(p, oggi_) if "sp_esenzioni_scadenti" in globals() else []):
            e_ = x[1] if isinstance(x, tuple) else x
            out.append(("consiglio", "🪪 Esenzione o invalidità in scadenza", str((e_ or {}).get("nome") or (e_ or {}).get("codice") or "Rinnovala in tempo.") if isinstance(e_, dict) else "Rinnovala in tempo."))
    except Exception:
        pass
    try:
        n_s = scorta_n_esaurimento(f, pid, oggi_) if "scorta_n_esaurimento" in globals() else 0
        if n_s:
            out.append(("attenzione", f"💊 {n_s} medicinal{'e' if n_s == 1 else 'i'} in esaurimento", "Chiedi la ricetta in tempo («💊 Scorte e rinnovo ricette»)."))
    except Exception:
        pass
    # --- screening e vaccini consigliati in Italia (per età e sesso)
    docs = [_scm_testo_doc(x) + " @" + str(x.get("data") or x.get("data_referto") or "") for x in (p.get("docsan", []) or [])]
    docs += [" ".join(str(v.get(k) or "") for k in ("categoria", "prestazione", "esito")).lower() + " @" + str(v.get("data") or "") for v in (f.get("visite", []) or []) if v.get("profilo", "p0") == pid]

    def fatto_da(parole, anni):
        date_ = [t.rsplit(" @", 1)[1] for t in docs if any(w in t for w in parole)]
        u = _scm_ultima(date_)
        return u and (oggi_ - u).days <= anni * 365 + 60
    if eta is not None:
        if donna and 50 <= eta <= 69 and not fatto_da(("mammogra",), 2):
            out.append(("consiglio", "🎗️ Mammografia (screening)", "Per le donne da 50 a 69 anni è gratuita ogni 2 anni (in alcune regioni da 45 a 74). Non ne trovo una negli ultimi 2 anni."))
        if donna and 25 <= eta <= 64 and not fatto_da(("pap", "hpv", "cervico"), 3 if eta < 30 else 5):
            out.append(("consiglio", "🎗️ Pap test o test HPV (screening)", "Gratuito: Pap test ogni 3 anni da 25 a 29 anni, test HPV ogni 5 anni da 30 a 64. Non ne trovo uno recente."))
        if 50 <= eta <= 74 and not fatto_da(("sangue occulto", "colonscop", "colon"), 2):
            out.append(("consiglio", "🎗️ Sangue occulto nelle feci (screening del colon)", "Gratuito ogni 2 anni da 50 a 69 anni (in alcune regioni fino a 74). Non ne trovo uno negli ultimi 2 anni."))
        if uomo and eta >= 50 and not fatto_da(("psa", "prostat"), 2):
            out.append(("consiglio", "🩺 Prostata", "Dopo i 50 anni chiedi al medico se è utile il PSA o una visita urologica."))
        vacc = [(str(v.get("nome") or "").lower(), v.get("data", "")) for v in (f.get("vaccinazioni", []) or []) if v.get("profilo", "p0") == pid]
        if eta >= 60:
            inizio = _scm_date(oggi_.year if oggi_.month >= 9 else oggi_.year - 1, 9, 1)
            if not any("influenz" in n_ and (_scm_data(d_) or _scm_date(1900, 1, 1)) >= inizio for n_, d_ in vacc):
                out.append(("consiglio", "💉 Vaccino antinfluenzale", "Da 60 anni in su è gratuito ogni autunno (da ottobre). Non lo trovo per questa stagione."))
        if eta >= 65:
            if not any("pneumo" in n_ for n_, _d in vacc):
                out.append(("consiglio", "💉 Vaccino contro lo pneumococco", "Consigliato e gratuito dai 65 anni (protegge dalla polmonite)."))
            if not any("zoster" in n_ or "fuoco di sant" in n_ for n_, _d in vacc):
                out.append(("consiglio", "💉 Vaccino contro l'herpes zoster (fuoco di Sant'Antonio)", "Consigliato e gratuito dai 65 anni."))
        tet = _scm_ultima([d_ for n_, d_ in vacc if "teta" in n_ or "dtp" in n_ or "difterite" in n_])
        if eta >= 18 and (tet is None or (oggi_ - tet).days > 3650):
            out.append(("consiglio", "💉 Richiamo del tetano", "Va ripetuto ogni 10 anni. " + ("L'ultimo che trovo è del " + tet.strftime("%d/%m/%Y") + "." if tet else "Non ne trovo nessuno.")))
    else:
        out.append(("consiglio", "🎂 Data di nascita mancante", "Con la data di nascita e il sesso l'app può consigliarti screening e vaccini giusti per l'età («🆘 Dati per l'emergenza» o la scheda sanitaria)."))
    if not p.get("parametri"):
        out.append(("consiglio", "📈 Nessun valore misurato", "Segna pressione, glicemia o peso in «📈 Parametri e valori»: l'app ti avvisa se qualcosa esce dai limiti."))
    ordine = {"urgente": 0, "attenzione": 1, "consiglio": 2, "ok": 3}
    return sorted(out, key=lambda x: ordine.get(x[0], 9))


def scm_storia(f, pid):
    """La storia medica in ordine di tempo (la più recente in alto): [(data_iso, icona, testo)]."""
    p = next((x for x in (f.get("profili") or []) if x.get("id") == pid), {"id": pid})
    mio = lambda x: x.get("profilo", "p0") == pid
    r = []
    for x in p.get("docsan", []) or []:
        t = x.get("titolo") or x.get("esame") or x.get("tipo") or "Documento sanitario"
        extra = " · ".join(str(v) for v in (x.get("struttura"), x.get("conclusioni")) if v)
        r.append((str(x.get("data") or x.get("data_referto") or ""), "🗂️", t + (" — " + extra[:220] if extra else "")))
    for v in f.get("visite", []) or []:
        if mio(v):
            r.append((str(v.get("data") or ""), "🩺", " · ".join(str(a) for a in (v.get("categoria") or "Visita", v.get("prestazione"), v.get("medico"), v.get("esito")) if a)))
    for v in f.get("vaccinazioni", []) or []:
        if mio(v):
            r.append((str(v.get("data") or ""), "💉", " · ".join(str(a) for a in (v.get("nome") or "Vaccino", v.get("dose")) if a)))
    for t in f.get("terapie", []) or []:
        if mio(t):
            try:
                nome = _fa_nome_med(f, t.get("med"), t.get("nome_med", "")) if "_fa_nome_med" in globals() else t.get("nome_med", "")
            except Exception:
                nome = t.get("nome_med", "")
            r.append((str(t.get("inizio") or t.get("data") or ""), "📅", f"Terapia: {nome or 'medicinale'}" + (" (in corso)" if t.get("stato", "attiva") == "attiva" else " (finita)")))
    san = p.get("sanitario") or {}
    for riga in [x.strip(" -•\t") for x in str(san.get("interventi") or "").splitlines() if x.strip(" -•\t")]:
        anno = _scm_re.search(r"\b(19|20)\d{2}\b", riga)
        r.append(((anno.group(0) + "-01-01") if anno else "", "🏥", "Intervento: " + riga))
    for riga in [x.strip(" -•\t") for x in str(san.get("patologie") or "").splitlines() if x.strip(" -•\t")]:
        r.append(("", "📌", "Patologia: " + riga))
    return sorted(r, key=lambda x: x[0] or "0000", reverse=True)


# ---------------------------------------------------------------------------------------------------------------------
# 2) GLICEMIA DEI SENSORI (CGM) — le misure del consenso internazionale. Lettura dei file di LibreView, Dexcom Clarity e simili
# ---------------------------------------------------------------------------------------------------------------------
def scm_leggi_sensore(nome, dati):
    """Il file esportato (CSV, TXT o Excel) → [(datetime, mg/dl)] ordinato. Riconosce da solo colonne, separatore, righe in testa e mmol/l."""
    import pandas as _scm_pd
    tabelle = []
    nome = str(nome or "").lower()
    if nome.endswith((".xlsx", ".xls")):
        for salta in range(0, 4):
            try:
                tabelle.append(_scm_pd.read_excel(_scm_io.BytesIO(dati), skiprows=salta))
            except Exception:
                pass
    else:
        testo = dati.decode("utf-8-sig", errors="replace") if isinstance(dati, bytes) else str(dati)
        for salta in range(0, 4):
            try:
                tabelle.append(_scm_pd.read_csv(_scm_io.StringIO(testo), sep=None, engine="python", skiprows=salta))
            except Exception:
                pass
    migliore = []
    for df in tabelle:
        cols = [str(c) for c in df.columns]
        c_ora = [c for c in cols if _scm_re.search(r"timestamp|data|date|ora|time|orario", c, _scm_re.I)]
        c_gl = [c for c in cols if _scm_re.search(r"glic|gluc|mg/dl|mmol|valore|value|sg\b", c, _scm_re.I) and not _scm_re.search(r"timestamp|tipo|type|chetoni|ketone|insulin|carbo", c, _scm_re.I)]
        if not c_ora or not c_gl:
            continue
        ora = None
        for c in c_ora:
            prova = _scm_pd.to_datetime(df[c], errors="coerce", dayfirst=not _scm_re.search(r"YYYY-MM|\bISO", c, _scm_re.I), format="mixed")
            if prova.notna().sum() > len(df) * 0.5:
                ora = prova
                break
        if ora is None:
            continue
        valori = None
        for c in c_gl:                                                     # LibreView: «Storico» ogni 15 minuti + «Scansione»: si uniscono
            v = _scm_pd.to_numeric(df[c].astype(str).str.replace(",", ".", regex=False).str.extract(r"(\d+(?:\.\d+)?)")[0], errors="coerce")
            valori = v if valori is None else valori.fillna(v)
        coppie = [(o.to_pydatetime(), float(g)) for o, g in zip(ora, valori) if _scm_pd.notna(o) and _scm_pd.notna(g)]
        if len(coppie) > len(migliore):
            migliore = coppie
    if not migliore:
        return []
    mediana = sorted(g for _, g in migliore)[len(migliore) // 2]
    if mediana < 35:                                                         # mmol/l → mg/dl
        migliore = [(o, g * 18.016) for o, g in migliore]
    migliore = [(o.replace(tzinfo=None), g) for o, g in migliore if 20 <= g <= 600]
    return sorted(set(migliore))


def scm_metriche_glicemia(serie):
    """Le misure del consenso internazionale sul tempo nel range (Battelino 2019). serie = [(datetime, mg/dl)]."""
    if not serie:
        return {}
    v = [g for _, g in serie]
    n = len(v)
    media = sum(v) / n
    ds = (sum((x - media) ** 2 for x in v) / max(n - 1, 1)) ** 0.5
    giorni = max((serie[-1][0] - serie[0][0]).total_seconds() / 86400, 1 / 96)
    passi = sorted((b[0] - a[0]).total_seconds() / 60 for a, b in zip(serie, serie[1:]) if (b[0] - a[0]).total_seconds() > 0)
    passo = passi[len(passi) // 2] if passi else 15
    attesi = giorni * 1440 / max(passo, 1)
    pc = lambda cond: round(100 * sum(1 for x in v if cond(x)) / n, 1)
    return {"n": n, "giorni": round(giorni, 1), "dati_pc": round(min(100.0, 100 * n / max(attesi, 1)), 0), "media": round(media), "ds": round(ds),
            "cv": round(100 * ds / media, 1) if media else 0.0, "gmi": round(3.31 + 0.02392 * media, 1), "gmi_mmol": round((3.31 + 0.02392 * media - 2.15) * 10.929),
            "molto_basso": pc(lambda x: x < 54), "basso": pc(lambda x: 54 <= x < 70), "range": pc(lambda x: 70 <= x <= 180), "alto": pc(lambda x: 180 < x <= 250), "molto_alto": pc(lambda x: x > 250),
            "da": serie[0][0], "a": serie[-1][0]}


def scm_giudizio_glicemia(m, anziano_o_fragile=False):
    """Confronto con gli obiettivi del consenso: [(ok?, testo)]."""
    if not m:
        return []
    obiettivo_range = 50 if anziano_o_fragile else 70
    basso_tot = m["molto_basso"] + m["basso"]
    alto_tot = m["alto"] + m["molto_alto"]
    return [(m["range"] >= obiettivo_range, f"Tempo nel range 70–180: {m['range']:g}% (obiettivo: più del {obiettivo_range}%)"),
            (basso_tot < (1 if anziano_o_fragile else 4), f"Sotto 70: {basso_tot:g}% (obiettivo: meno del {'1' if anziano_o_fragile else '4'}%)"),
            (m["molto_basso"] < 1, f"Sotto 54: {m['molto_basso']:g}% (obiettivo: meno dell'1%)"),
            (alto_tot < (50 if anziano_o_fragile else 25), f"Sopra 180: {alto_tot:g}% (obiettivo: meno del {'50' if anziano_o_fragile else '25'}%)"),
            (m["molto_alto"] < (10 if anziano_o_fragile else 5), f"Sopra 250: {m['molto_alto']:g}% (obiettivo: meno del {'10' if anziano_o_fragile else '5'}%)"),
            (m["cv"] <= 36, f"Variabilità (CV): {m['cv']:g}% (obiettivo: 36% o meno)"),
            (m["dati_pc"] >= 70 and m["giorni"] >= 10, f"Dati: {m['giorni']:g} giorni, {m['dati_pc']:g}% delle letture attese (per un giudizio affidabile servono 14 giorni e il 70%)")]


def scm_profilo_giorno(serie):
    """La «giornata tipo» (profilo ambulatoriale): per ogni ora mediana e percentili 25–75 e 5–95."""
    per_ora = {}
    for o, g in serie:
        per_ora.setdefault(o.hour, []).append(g)

    def q(lst, x):
        s = sorted(lst)
        return s[min(len(s) - 1, max(0, int(round(x * (len(s) - 1)))))]
    return [{"ora": h, "p5": q(l, .05), "p25": q(l, .25), "mediana": q(l, .5), "p75": q(l, .75), "p95": q(l, .95)} for h, l in sorted(per_ora.items())]


# ---------------------------------------------------------------------------------------------------------------------
# 3) ECG / PPG dell'orologio o del telefono → battiti e regolarità (riconoscimento dei battiti semplice, solo numpy)
# ---------------------------------------------------------------------------------------------------------------------
def scm_leggi_tracciato(dati):
    """(campioni, frequenza_di_campionamento o None). Va bene per l'esportazione ECG di Apple Salute, Samsung, Withings e per un CSV con una colonna di numeri."""
    testo = dati.decode("utf-8-sig", errors="replace") if isinstance(dati, bytes) else str(dati)
    fs = None
    m = _scm_re.search(r"(?:sample\s*rate|frequenza[^,\n]*campion\w*|sampling[^,\n]*)[^0-9\n]{0,20}(\d+(?:[.,]\d+)?)", testo, _scm_re.I) or _scm_re.search(r"(\d+(?:[.,]\d+)?)\s*(?:hertz|hz)\b", testo, _scm_re.I)
    if m:
        fs = float(m.group(1).replace(",", "."))
    campioni = []
    for riga in testo.splitlines():
        parti = [x.strip() for x in _scm_re.split(r"[;,\t]", riga) if x.strip()]
        if not parti:
            continue
        nums = []
        for x in parti:
            try:
                nums.append(float(x))
            except ValueError:
                nums = None
                break
        if nums:
            campioni.append(nums[-1] if len(nums) <= 2 else nums[1])       # «tempo, valore» → il valore
    return campioni, fs


def scm_battiti(campioni, fs):
    """{"bpm", "n", "sdnn_ms", "rmssd_ms", "cv", "irregolare", "secondi", "picchi"} oppure {} se il tracciato è troppo corto o illeggibile."""
    import numpy as _scm_np
    x = _scm_np.asarray(campioni, dtype=float)
    if fs is None or fs <= 0 or len(x) < fs * 5:
        return {}
    x = x - _scm_np.mean(x)

    def media_mobile(a, w):
        w = max(int(w), 1)
        return _scm_np.convolve(a, _scm_np.ones(w) / w, mode="same")
    x = x - media_mobile(x, fs * 0.6)                                      # toglie la linea di base che ondeggia
    d = _scm_np.diff(x, prepend=x[0]) ** 2
    e = media_mobile(media_mobile(d, fs * 0.06), fs * 0.06)                 # energia (Pan-Tompkins semplificato); due passate = punta al centro del battito, non un altopiano
    soglia = 0.3 * _scm_np.percentile(e, 99)
    refr = int(fs * 0.3)
    cand = _scm_np.where((e[1:-1] > soglia) & (e[1:-1] >= e[:-2]) & (e[1:-1] > e[2:]))[0] + 1
    picchi = []
    for i in cand:                                                         # un battito = il massimo dell'energia entro ±0,3 s
        if e[i] >= e[max(0, i - refr): i + refr + 1].max() and (not picchi or i - picchi[-1] > refr):
            picchi.append(int(i))
    if len(picchi) < 4:
        return {}
    rr = _scm_np.diff(picchi) / fs
    rr = rr[(rr > 0.27) & (rr < 2.5)]
    if len(rr) < 3:
        return {}
    bpm = 60 / float(_scm_np.median(rr))
    sdnn = float(_scm_np.std(rr, ddof=1)) * 1000
    rmssd = float(_scm_np.sqrt(_scm_np.mean(_scm_np.diff(rr) ** 2))) * 1000 if len(rr) > 2 else 0.0
    cv = float(_scm_np.std(rr) / _scm_np.mean(rr))
    return {"bpm": round(bpm), "n": int(len(rr) + 1), "sdnn_ms": round(sdnn), "rmssd_ms": round(rmssd), "cv": round(cv, 3), "irregolare": bool(cv > 0.15 and len(rr) >= 8),
            "secondi": round(len(x) / fs, 1), "picchi": picchi}


# ---------------------------------------------------------------------------------------------------------------------
# 4) INTELLIGENZA ARTIFICIALE (facoltativa): prima i servizi gratuiti di ia_lettura.py, poi l'assistente (Anthropic) se c'è la chiave
# ---------------------------------------------------------------------------------------------------------------------
_SCM_IA_REGOLE = ("Sei un assistente sanitario informativo per una famiglia italiana. Rispondi in italiano semplice, frasi brevi, tono gentile. "
                  "NON fare diagnosi certe, NON prescrivere farmaci né dosi, NON cambiare terapie: puoi spiegare, dare informazioni generali, dire cosa chiedere al medico e quando andarci. "
                  "Se ci sono segni di urgenza (dolore al petto, fiato corto, debolezza di un lato, confusione, sangue, febbre altissima in un bambino piccolo) scrivi SUBITO di chiamare il 112. "
                  "Usa solo i dati forniti; se qualcosa manca dillo. Chiudi sempre con una riga: «Sono informazioni generali: confrontale con il tuo medico.» Niente markdown con #, al massimo elenchi con •.")


def scm_ia_attiva():
    if _scm_secret("MEDGEMMA_URL") and not _scm_spento("MEDGEMMA"):
        return True
    try:
        if "il_disponibili" in globals() and il_disponibili(IL_ORDINE_VISTA):
            return True
    except Exception:
        pass
    return "ai_attivo" in globals() and bool(ai_attivo())


SCM_LINGSANTE_TESTO = "inclusionAI/LingSante-3.1-flash"          # il modello medico di Ant Group (pesi MIT, 560 miliardi di parametri, novembre 2026)
SCM_LINGSANTE_VISTA = "inclusionAI/LingSante-3.1-air-VL"         # il «fratello» che legge le immagini (radiografie)
SCM_LINGSANTE_GUIDA = "https://guide.fedeinfe.ai/medico-ant-group"
SCM_LINGSANTE_CHAT = "https://huggingface.co/chat/models/inclusionAI/LingSante-3.1-air-VL"


def _scm_secret(nome, predef=""):
    try:
        return str(st.secrets.get(nome, "") or "").strip() or predef
    except Exception:
        return predef


SCM_MEDGEMMA_VISTA = ["google/medgemma-2-E4B-it", "google/medgemma-2-26B-A4B-it", "google/medgemma-1.5-4b-it", "google/medgemma-27b-it", "google/medgemma-4b-it"]    # Google, licenza Health AI Developer Foundations
SCM_MEDGEMMA_TESTO = ["google/medgemma-2-26B-A4B-it", "google/medgemma-27b-text-it", "google/medgemma-27b-it", "google/medgemma-2-E4B-it"]
SCM_MEDGEMMA_PAGINA = "https://developers.google.com/health-ai-developer-foundations/medgemma"

# CHI RISPONDE A COSA — scelto in automatico secondo la preparazione di ognuno (Leo, 14/12/2026: «stabilisci in automatico quali utilità rispondono a che cosa»).
#   immagine   radiografie, TAC, risonanze, ecografie, pelle, ECG in foto: MedGemma è addestrato proprio su immagini mediche (radiologia, dermatologia,
#              oculistica, istologia); poi LingSante air-VL (legge e referta radiografie del torace); poi i servizi generali con la vista; poi Claude.
#   documento  referti scritti, esami del sangue, ricette in foto: prima si deve LEGGERE bene il testo: LingSante air-VL, poi i lettori generali (DeepSeek, Gemini…,
#              ottimi a leggere anche a mano), poi MedGemma, poi Claude.
#   clinico    storia medica, consigli, domande: LingSante-3.1-flash (il migliore nelle conversazioni cliniche, HealthBench Professional 65,7), poi MedGemma testo,
#              poi Claude, poi i servizi gratuiti.
#   generale   traduzioni dei nomi dei farmaci e lavori semplici: i servizi gratuiti più veloci, poi Claude.
#   Interazioni tra farmaci (DDInter), carenze ed equivalenti (AIFA), glicemia ed ECG: NON li fa l'IA, sono banche dati e calcoli (risposte sempre uguali e verificabili).
SCM_PERCORSI = {"immagine": ["medgemma", "lingsante", "generali", "claude"], "documento": ["lingsante", "generali", "medgemma", "claude"],
                "clinico": ["lingsante", "medgemma", "claude", "generali"], "generale": ["generali", "claude"]}
SCM_NOMI_SERVIZI = {"medgemma": "MedGemma (Google)", "lingsante": "LingSante (Ant Group)", "generali": "servizi gratuiti (DeepSeek, Gemini, Mistral, Groq…)", "claude": "Claude (Anthropic)"}
SCM_COMPITI = {"immagine": "🩻 Radiografie, TAC, risonanze, ecografie, foto della pelle, ECG", "documento": "📄 Referti scritti, esami del sangue, ricette",
               "clinico": "📖 Storia medica, consigli e domande", "generale": "💊 Nomi dei farmaci e lavori semplici"}


def _scm_secret(nome, predef=""):
    try:
        return str(st.secrets.get(nome, "") or "").strip() or predef
    except Exception:
        return predef


def _scm_spento(nome):
    return _scm_secret(nome, "si").lower() in ("no", "off", "0", "spento", "false")


def _scm_openai(base, chiave, modello, istruzioni, testo, immagini=(), timeout=90):
    """Una domanda a un servizio «compatibile OpenAI». Testo oppure "" (mai errori)."""
    try:
        import requests as _scm_req
        cont = [{"type": "text", "text": testo}] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + _scm_b64.b64encode(im).decode()}} for im in list(immagini)[:4]]
        r = _scm_req.post(base.rstrip("/") + "/chat/completions", timeout=(5, timeout), headers={"Authorization": "Bearer " + chiave, "Content-Type": "application/json"},
                          json={"model": modello, "temperature": 0.2, "max_tokens": 1600,
                                "messages": [{"role": "system", "content": istruzioni}, {"role": "user", "content": cont if immagini else testo}]})
        if r.status_code != 200:
            return ""
        t = ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        if isinstance(t, list):
            t = " ".join(str(x.get("text", "")) for x in t if isinstance(x, dict))
        t = _scm_re.sub(r"(?s)<think>.*?</think>", "", str(t))                   # i modelli «che ragionano» scrivono prima il ragionamento
        if "<unused95>" in t:                                                    # MedGemma 27B: «<unused94>thought … <unused95>» prima della risposta
            t = t.split("<unused95>", 1)[1]
        return t.strip()
    except Exception:
        return ""


def _scm_hf_ok():
    try:
        return "il_disponibili" in globals() and "huggingface" in il_disponibili(["huggingface"])
    except Exception:
        return False


@st.cache_data(ttl=86400, show_spinner=False)
def scm_servito(modello):
    """Vero se almeno un servizio di Hugging Face offre davvero questo modello (inferenceProviderMapping non vuoto). Controllo una volta al giorno.
    14/12/2026: NESSUN MedGemma è servito (tutti «[]»); di LingSante solo air-VL (DeepInfra). Se Hugging Face non risponde: si prova lo stesso."""
    try:
        import requests as _scm_req
        r = _scm_req.get(f"https://huggingface.co/api/models/{modello}", params={"expand[]": "inferenceProviderMapping"}, timeout=(5, 15))
        if r.status_code != 200:
            return r.status_code >= 500
        m = r.json().get("inferenceProviderMapping")
        if isinstance(m, dict):
            m = list(m.values())
        return any(str((x or {}).get("status", "live")) == "live" for x in (m or []))
    except Exception:
        return True


def _scm_modelli_serviti(elenco):
    return [m for m in elenco if m and scm_servito(m)]


def scm_lingsante(istruzioni, testo, immagini=()):
    """LingSante (Ant Group) attraverso Hugging Face, se nei Secrets c'è HF_TOKEN. Nomi dei modelli: LINGSANTE_MODELLO / LINGSANTE_MODELLO_VISTA; spento con LINGSANTE="no"."""
    if _scm_spento("LINGSANTE") or not _scm_hf_ok():
        return ""
    elenco = [_scm_secret("LINGSANTE_MODELLO_VISTA", SCM_LINGSANTE_VISTA)] if immagini else [_scm_secret("LINGSANTE_MODELLO", SCM_LINGSANTE_TESTO), SCM_LINGSANTE_VISTA]
    for modello in _scm_modelli_serviti(elenco):                          # flash (solo testo) oggi non è servito: risponde air-VL, che sa anche il testo
        r = _scm_openai(il_base("huggingface"), il_chiave("huggingface"), modello, istruzioni, testo, immagini)
        if r:
            return r
    return ""


def scm_medgemma(istruzioni, testo, immagini=()):
    """MedGemma (Google). Due strade: 1) un servizio proprio, se nei Secrets ci sono MEDGEMMA_URL (+ MEDGEMMA_KEY, MEDGEMMA_MODELLO), per esempio
    un Inference Endpoint di Hugging Face o Google Cloud Model Garden; 2) il router di Hugging Face con HF_TOKEN (dopo aver accettato le condizioni di Google
    sulla pagina del modello). Spento con MEDGEMMA="no"."""
    if _scm_spento("MEDGEMMA"):
        return ""
    url = _scm_secret("MEDGEMMA_URL")
    if url:
        r = _scm_openai(url, _scm_secret("MEDGEMMA_KEY", "x"), _scm_secret("MEDGEMMA_MODELLO", "tgi"), istruzioni, testo, immagini, timeout=120)
        if r:
            return r
    if not _scm_hf_ok():
        return ""
    for modello in _scm_modelli_serviti(([_scm_secret("MEDGEMMA_MODELLO")] if _scm_secret("MEDGEMMA_MODELLO") and not url else []) + (SCM_MEDGEMMA_VISTA if immagini else SCM_MEDGEMMA_TESTO))[:2]:
        r = _scm_openai(il_base("huggingface"), il_chiave("huggingface"), modello, istruzioni, testo, immagini)
        if r:
            return r
    return ""


def _scm_generali(istruzioni, testo, immagini=()):
    try:
        if "il_disponibili" in globals():
            for prov in il_disponibili(IL_ORDINE_VISTA if immagini else IL_ORDINE_TESTO):
                r, _err = il_chiama(prov, istruzioni, testo, immagini=list(immagini), max_tokens=1600, timeout=90, modelli_max=3)
                if r:
                    return r.strip(), IL_FORNITORI.get(prov, {}).get("nome", prov)
    except Exception:
        pass
    return "", ""


def _scm_claude(istruzioni, testo, immagini=()):
    try:
        if "_ai_chiave" in globals() and _ai_chiave():
            import requests as _scm_req
            cont = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _scm_b64.b64encode(im).decode()}} for im in list(immagini)[:3]] + [{"type": "text", "text": testo}]
            r = _scm_req.post(AI_URL, timeout=(5, 60), headers={"x-api-key": _ai_chiave(), "anthropic-version": "2023-06-01", "content-type": "application/json"},
                              json={"model": AI_MODELLO, "max_tokens": 1600, "system": istruzioni, "messages": [{"role": "user", "content": cont}]})
            if r.status_code == 200:
                return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip()
    except Exception:
        pass
    return ""


def scm_ia(istruzioni, testo, immagini=(), compito=None):
    """(risposta, servizio) oppure ("", ""). Le immagini sono JPEG (byte). Non fa mai fallire l'app.
    Il servizio si sceglie da solo secondo il compito (SCM_PERCORSI): se il primo non risponde, si passa al successivo."""
    compito = compito or ("immagine" if immagini else "clinico")
    for servizio in SCM_PERCORSI.get(compito, SCM_PERCORSI["clinico"]):
        if servizio == "medgemma":
            r = scm_medgemma(istruzioni, testo, immagini)
            if r:
                return r, "MedGemma (Google)"
        elif servizio == "lingsante":
            r = scm_lingsante(istruzioni, testo, immagini)
            if r:
                return r, "LingSante (Ant Group) · Hugging Face"
        elif servizio == "generali":
            r, nome = _scm_generali(istruzioni, testo, immagini)
            if r:
                return r, nome
        elif servizio == "claude":
            r = _scm_claude(istruzioni, testo, immagini)
            if r:
                return r, "Claude (Anthropic)"
    return "", ""


def scm_servizi_pronti():
    """Quali servizi possono rispondere adesso (per la tabella «Chi risponde a cosa»)."""
    hf = _scm_hf_ok()
    gen = False
    try:
        gen = "il_disponibili" in globals() and bool(il_disponibili(IL_ORDINE_VISTA))
    except Exception:
        pass
    mg = bool(_scm_secret("MEDGEMMA_URL")) or (hf and bool(_scm_modelli_serviti(SCM_MEDGEMMA_VISTA + SCM_MEDGEMMA_TESTO)))
    ls = hf and bool(_scm_modelli_serviti([SCM_LINGSANTE_TESTO, SCM_LINGSANTE_VISTA]))
    return {"medgemma": not _scm_spento("MEDGEMMA") and mg, "lingsante": not _scm_spento("LINGSANTE") and ls,
            "generali": gen, "claude": "_ai_chiave" in globals() and bool(_ai_chiave())}


def scm_chi_risponde():
    """Righe (compito, ordine dei servizi con ✅ se pronti)."""
    pronti = scm_servizi_pronti()
    return [(SCM_COMPITI[c], " → ".join(("✅ " if pronti.get(s) else "▫️ ") + SCM_NOMI_SERVIZI[s] for s in ordine)) for c, ordine in SCM_PERCORSI.items()]


def _scm_anonimo(testo, nome):
    testo = _scm_re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]", str(testo))
    testo = _scm_re.sub(r"(?<!\d)(\+?\d[\d\s/.-]{7,}\d)(?!\d)", "[numero]", testo)
    testo = _scm_re.sub(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", "[codice]", testo, flags=_scm_re.I)
    for parte in str(nome or "").split():
        if len(parte) > 2:
            testo = _scm_re.sub(_scm_re.escape(parte), "[nome]", testo, flags=_scm_re.I)
    return testo


def scm_contesto_anonimo(f, pid):
    """I fatti clinici senza nome e dati che identificano: quelli della «Scheda per il medico» + storia, ultimi valori e conclusioni dei referti."""
    p = next((x for x in (f.get("profili") or []) if x.get("id") == pid), {"id": pid})
    base = ""
    try:
        if "sp_raccogli" in globals() and "sp_dati_anonimi" in globals():
            base = sp_dati_anonimi(sp_raccogli(f, pid))
    except Exception:
        base = ""
    storia = [f"{d_[:10]} {t}" for d_, _i, t in scm_storia(f, pid)[:40]]
    valori = [f"{m.get('data', '')} {m.get('tipo') or m.get('nome')}: {m.get('valore', '')}{('/' + str(m['valore2'])) if m.get('valore2') else ''} {m.get('unita', '')} {m.get('nota', '')}".strip()
              for m in sorted(p.get("parametri", []) or [], key=lambda x: x.get("data", ""))[-30:]]
    testo = "DATI CLINICI (riferiti dalla famiglia, non certificati):\n" + base + "\n\nSTORIA:\n" + "\n".join(storia) + "\n\nVALORI MISURATI:\n" + "\n".join(valori)
    return _scm_anonimo(testo, p.get("nome", ""))[:9000]


def _scm_impronta(testo):
    return _scm_hl.sha256(testo.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------------------------------------------------
# 5) LA PAGINA
# ---------------------------------------------------------------------------------------------------------------------
def _scm_scheda(livello, titolo, testo):
    st.markdown(f"<div class='scm-c scm-{livello}'><b>{_scm_e(titolo)}</b><br><span class='scm-t'>{_scm_e(testo)}</span></div>", unsafe_allow_html=True)


def _scm_consenso(pid, p, dove):
    """La stessa spunta della «Scheda per il medico»: per questa persona si possono mandare i dati clinici (senza nome) all'intelligenza artificiale.
    Compare in tre schede: ognuna ha la sua chiave (due uguali = errore StreamlitDuplicateElementKey, 14/12/2026) e tutte leggono il valore salvato."""
    k = f"scm_cons_{dove}_{pid}"
    salvato = bool((p.get("sp") or {}).get("ai_consenso"))
    st.session_state[k] = salvato

    def _cambia():
        c_ = bool(st.session_state.get(k))
        if "_sp_salva_profilo" in globals():
            _sp_salva_profilo(pid, lambda pr: pr.__setitem__("sp", dict(pr.get("sp") or {}, ai_consenso=c_)), "Salute: consenso all'intelligenza artificiale")
    return st.checkbox("Per questa persona consento l'invio dei dati clinici all'intelligenza artificiale (senza nome, codice fiscale, telefoni, email e indirizzi)",
                       key=k, on_change=_cambia)


def _scm_tab_storia(f, p, pid):
    st.markdown("#### 💡 I consigli dell'app")
    st.caption("Scritti dall'app con regole fisse (limiti dei valori, screening e vaccini del Servizio sanitario per età e sesso): **nessun dato esce dall'app**.")
    cons = scm_consigli(f, pid)
    if not cons:
        _scm_scheda("ok", "✅ Nessun avviso", "Non vedo valori fuori posto né controlli in sospeso.")
    for liv, tit, txt in cons:
        _scm_scheda(liv, tit, txt)
    st.markdown("#### 📖 La storia medica")
    storia = scm_storia(f, pid)
    if not storia:
        st.info("Non c'è ancora niente: aggiungi visite, referti («🗂️ Documenti sanitari»), vaccini e la scheda sanitaria, e qui comparirà la storia in ordine di tempo.")
    else:
        anno = None
        for d_, ic, t in storia[:80]:
            a_ = d_[:4] if d_ else "Senza data"
            if a_ != anno:
                st.markdown(f"**{a_}**")
                anno = a_
            st.markdown(f"{ic} {_scm_dit(d_) + ' · ' if d_ else ''}{_scm_e(t)}")
        if len(storia) > 80:
            st.caption(f"…e altre {len(storia) - 80} voci più vecchie (le vedi tutte in «📋 Tutti i dati e documenti»).")
    with st.expander("🤖 Spiegami la storia e dammi consigli (intelligenza artificiale, facoltativa)"):
        if not scm_ia_attiva():
            st.info("Non è attiva: nei Secrets dell'app manca una chiave di intelligenza artificiale. I consigli qui sopra funzionano anche senza.")
            return
        if not _scm_consenso(pid, p, "storia"):
            return
        sp = p.get("sp") or {}
        salvato = sp.get("consigli_ai") or {}
        ctx = scm_contesto_anonimo(f, pid)
        if salvato.get("testo"):
            vecchio = salvato.get("hash") != _scm_impronta(ctx)
            st.markdown(f"<div class='scm-c scm-consiglio'><b>🤖 Del {_scm_dit(salvato.get('il'))}</b> · {_scm_e(salvato.get('servizio', ''))}"
                        + (" · <span style='color:#b71c1c'>i dati sono cambiati dopo: aggiornala</span>" if vecchio else "")
                        + f"<br><span class='scm-t'>{_scm_e(salvato['testo']).replace(chr(10), '<br>')}</span></div>", unsafe_allow_html=True)
        if st.button("🔄 Spiegami la storia e i consigli", key=f"scm_ia_storia_{pid}", type="primary", width="stretch"):
            with st.spinner("Leggo la storia…"):
                r, serv = scm_ia(_SCM_IA_REGOLE + " Struttura: 1) La storia in breve (5-8 righe) 2) Cosa tenere d'occhio 3) Controlli e domande da fare al medico 4) Abitudini utili.",
                                 ctx, compito="clinico")
            if r and "_sp_salva_profilo" in globals():
                _sp_salva_profilo(pid, lambda pr, t=r, s=serv, h=_scm_impronta(ctx): pr.__setitem__("sp", dict(pr.get("sp") or {}, consigli_ai={"testo": t, "servizio": s, "il": _scm_oggi().isoformat(), "hash": h})), "Salute: consigli")
                st.rerun()
            elif r:
                st.markdown(r)
            else:
                st.warning("Adesso non ci riesco (rete o limiti del servizio): riprova più tardi.")


_SCM_TIPI_IMG = {"🩻 Radiografia, TAC, risonanza o ecografia (le immagini)": "un'immagine diagnostica (radiografia, TAC, risonanza o ecografia)",
                 "📄 Referto scritto (radiologo, visita, dimissione…)": "un referto medico scritto", "🧪 Esami del sangue o delle urine": "gli esiti di esami di laboratorio",
                 "❤️ Elettrocardiogramma (foto o PDF del tracciato)": "un elettrocardiogramma", "💊 Ricetta o foglio di terapia": "una ricetta o un foglio di terapia"}


_SCM_COMPITO_IMG = {k: ("immagine" if k.startswith(("🩻", "❤️")) else "documento") for k in _SCM_TIPI_IMG}


def _scm_tab_immagini(f, p, pid):
    st.markdown("#### 🩻 Radiografie, referti ed esami spiegati in parole semplici")
    st.caption("Scegli un documento già salvato o caricane uno nuovo: l'intelligenza artificiale spiega cosa c'è scritto o cosa si vede, i termini difficili e cosa chiedere al medico. "
               "**Per le immagini conta sempre il referto del radiologo**: la spiegazione dell'IA può sbagliare.")
    if not scm_ia_attiva():
        st.info("Non è attiva: nei Secrets dell'app manca una chiave di intelligenza artificiale (vedi «🤖» in Impostazioni).")
        return
    voci = []
    try:
        voci = [v for v in stt_inventario(f, pid) if v.get("files")] if "stt_inventario" in globals() else []
    except Exception:
        voci = []
    fonte = st.radio("Da dove", ["📂 Un documento già salvato", "📤 Carico un file nuovo (foto o PDF)"], horizontal=True, key=f"scm_img_fonte_{pid}", index=0 if voci else 1)
    nome = mime = dati = None
    if fonte.startswith("📂"):
        if not voci:
            st.caption("Questa persona non ha ancora documenti con file: carica una foto o un PDF qui sotto.")
        else:
            scelte = {f"{_scm_dit(v['data']) + ' · ' if v['data'] else ''}{v['titolo']} · {rif['nome']}": rif for v in voci for rif in v["files"]}
            k = st.selectbox("Il documento", list(scelte), key=f"scm_img_sel_{pid}")
            rif = scelte.get(k)
            if rif and st.session_state.get(f"scm_img_car_{pid}", {}).get("id") != rif["id"]:
                try:
                    car = _fa_inv_allegati([rif]) if "_fa_inv_allegati" in globals() else []
                except Exception:
                    car = []
                st.session_state[f"scm_img_car_{pid}"] = {"id": rif["id"], "file": car[0] if car else None}
            fl = (st.session_state.get(f"scm_img_car_{pid}") or {}).get("file")
            if fl:
                nome, mime, dati = fl
    else:
        up = st.file_uploader("Foto o PDF", type=["jpg", "jpeg", "png", "webp", "pdf", "heic"], key=f"scm_img_up_{pid}")
        if up is not None:
            nome, mime, dati = up.name, up.type or "", up.getvalue()
    tipo = st.selectbox("Che cos'è", list(_SCM_TIPI_IMG), key=f"scm_img_tipo_{pid}")
    domanda = st.text_input("Vuoi sapere qualcosa in particolare? (facoltativo)", key=f"scm_img_dom_{pid}", placeholder="es. cosa vuol dire «lieve spondiloartrosi»?")
    if not dati:
        return
    if (mime or "").startswith("image/"):
        st.image(dati, width=320)
    st.caption("⚠️ Se sull'immagine sono stampati nome, data di nascita o codice fiscale, vengono letti anche quelli: ritaglia la foto se non vuoi mandarli.")
    if not _scm_consenso(pid, p, "referti"):
        return
    if st.button("🔎 Spiegami questo documento", key=f"scm_img_go_{pid}", type="primary", width="stretch"):
        with st.spinner("Guardo il documento… (anche un minuto)"):
            imm = il_immagini(nome, mime, dati, max_pagine=4) if "il_immagini" in globals() else []
            if not imm:
                st.warning("Non riesco ad aprire il file (formato non letto). Prova con una foto JPG o un PDF.")
                return
            istr = (_SCM_IA_REGOLE + f" Ti viene mostrato {_SCM_TIPI_IMG[tipo]}. Struttura: 1) Che cos'è (esame, parte del corpo, data se leggibile) 2) Cosa dice o cosa si vede, in parole semplici "
                    "(per un'immagine senza referto: descrivi solo ciò che si vede con certezza e di' chiaramente che la lettura spetta al radiologo) 3) Le parole difficili spiegate "
                    "4) I valori fuori dai limiti, se ci sono 5) Cosa chiedere al medico. Non scrivere nomi, codici fiscali o indirizzi che vedi nel documento.")
            r, serv = scm_ia(istr, ("Domanda della famiglia: " + domanda.strip()) if domanda.strip() else "Spiegami questo documento.", imm[:4], compito=_SCM_COMPITO_IMG.get(tipo, "documento"))
        if r:
            st.session_state[f"scm_img_ris_{pid}"] = {"testo": r, "servizio": serv, "file": nome}
        else:
            st.warning("Adesso non ci riesco (rete o limiti del servizio): riprova più tardi.")
    ris = st.session_state.get(f"scm_img_ris_{pid}")
    if ris and ris.get("file") == nome:
        st.markdown(f"<div class='scm-c scm-consiglio'><b>🤖 Spiegazione</b> · {_scm_e(ris['servizio'])}<br><span class='scm-t'>{_scm_e(ris['testo']).replace(chr(10), '<br>')}</span></div>", unsafe_allow_html=True)
        st.download_button("⬇ Scarica la spiegazione (testo)", ris["testo"].encode("utf-8"), file_name="spiegazione_" + _scm_re.sub(r"\W+", "_", str(nome))[:40] + ".txt", mime="text/plain", key=f"scm_img_dl_{pid}")


def _scm_grafico_parametri(p):
    import pandas as _scm_pd
    righe = []
    for m in p.get("parametri", []) or []:
        d_ = _scm_data(m.get("data"))
        v = _scm_num(m.get("valore"))
        if d_ and v is not None:
            tipo = m.get("tipo") or m.get("nome") or "Valore"
            righe.append({"data": d_, "tipo": tipo + (" (massima)" if tipo == "Pressione" else ""), "valore": v})
            if tipo == "Pressione" and _scm_num(m.get("valore2")) is not None:
                righe.append({"data": d_, "tipo": "Pressione (minima)", "valore": _scm_num(m.get("valore2"))})
    if not righe:
        st.caption("Nessun valore salvato: aggiungili in «📈 Parametri e valori».")
        return
    st.caption("Un grafico per ogni valore misurato in almeno due giorni diversi.")
    df = _scm_pd.DataFrame(righe)
    gruppi = {"Pressione": ["Pressione (massima)", "Pressione (minima)"]}
    tipi = sorted(set(df["tipo"]))
    visti = set()
    for t in tipi:
        if t in visti:
            continue
        nomi = next((g for g in gruppi.values() if t in g), [t])
        visti.update(nomi)
        sotto = df[df["tipo"].isin(nomi)]
        if sotto["data"].nunique() < 2:                                  # con un giorno solo il grafico non dice niente
            continue
        st.markdown(f"**{nomi[0].split(' (')[0]}**")
        st.line_chart(sotto.pivot_table(index="data", columns="tipo", values="valore", aggfunc="last"), height=180)


def _scm_tab_segnali(f, p, pid):
    st.markdown("#### 📈 I valori salvati")
    _scm_grafico_parametri(p)
    st.markdown("#### 🩸 Glicemia del sensore (FreeStyle Libre, Dexcom…)")
    st.caption("Carica il file esportato (LibreView: «Scarica dati glicemici»; Dexcom Clarity: «Esporta»; CSV o Excel). L'app calcola le misure del **consenso internazionale "
               "sul tempo nel range**, come fanno i diabetologi, e la giornata tipo. Il file non viene salvato e non esce dall'app.")
    up = st.file_uploader("File del sensore", type=["csv", "txt", "xlsx", "xls"], key=f"scm_cgm_{pid}")
    if up is not None:
        serie = scm_leggi_sensore(up.name, up.getvalue())
        if len(serie) < 12:
            st.warning("Non trovo abbastanza letture nel file (servono una colonna con data e ora e una con i valori della glicemia).")
        else:
            m = scm_metriche_glicemia(serie)
            fragile = st.checkbox("Persona anziana o fragile (obiettivi meno stretti)", key=f"scm_cgm_fr_{pid}")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Media", f"{m['media']} mg/dl")
            c2.metric("Nel range 70–180", f"{m['range']:g}%")
            c3.metric("GMI (≈ glicata)", f"{m['gmi']:g}%", help=f"Glucose Management Indicator: {m['gmi_mmol']} mmol/mol. Stima la glicata dalla media; può differire da quella del laboratorio.")
            c4.metric("Variabilità", f"{m['cv']:g}%")
            st.caption(f"Dal {m['da'].strftime('%d/%m/%Y %H:%M')} al {m['a'].strftime('%d/%m/%Y %H:%M')} · {m['n']} letture")
            for ok, txt in scm_giudizio_glicemia(m, fragile):
                _scm_scheda("ok" if ok else "attenzione", ("✅ " if ok else "⚠️ ") + txt, "")
            import pandas as _scm_pd
            barre = _scm_pd.DataFrame({"%": [m["molto_alto"], m["alto"], m["range"], m["basso"], m["molto_basso"]]},
                                      index=["1 · sopra 250", "2 · 181–250", "3 · 70–180", "4 · 54–69", "5 · sotto 54"])
            st.bar_chart(barre, horizontal=True, height=200)
            prof = scm_profilo_giorno(serie)
            if prof:
                st.markdown("**La giornata tipo** (mediana e fasce per ora)")
                st.line_chart(_scm_pd.DataFrame(prof).set_index("ora")[["p5", "p25", "mediana", "p75", "p95"]], height=220)
            st.caption("Le misure e gli obiettivi sono quelli del consenso internazionale (Battelino et al., Diabetes Care 2019). Gli obiettivi giusti per ognuno li decide il diabetologo.")
    st.markdown("#### ❤️ Elettrocardiogramma o battito dall'orologio (ECG, PPG)")
    st.caption("Carica il tracciato esportato (Apple Salute: «Esporta tutti i dati» → cartella electrocardiograms; Samsung, Withings, Kardia…: CSV). L'app conta i battiti e guarda "
               "se il ritmo è regolare. **Non sostituisce l'ECG letto dal cardiologo.**")
    up2 = st.file_uploader("File del tracciato (CSV o TXT)", type=["csv", "txt"], key=f"scm_ecg_{pid}")
    if up2 is not None:
        campioni, fs = scm_leggi_tracciato(up2.getvalue())
        fs = st.number_input("Campioni al secondo (Hz)", min_value=10.0, max_value=5000.0, value=float(fs or 250.0), step=1.0, key=f"scm_ecg_fs_{pid}",
                             help="Di solito è scritto nel file (Apple: 512 Hz). Se non lo trovo, metti quello del tuo dispositivo.")
        r = scm_battiti(campioni, fs)
        if not r:
            st.warning(f"Non riesco a riconoscere i battiti ({len(campioni)} numeri letti): servono almeno 5 secondi di tracciato e la frequenza giusta.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Battiti al minuto", r["bpm"])
            c2.metric("Battiti contati", r["n"], help=f"in {r['secondi']:g} secondi")
            c3.metric("Variabilità (RMSSD)", f"{r['rmssd_ms']} ms", help=f"SDNN {r['sdnn_ms']} ms")
            liv = scm_valuta_parametro("Frequenza cardiaca", r["bpm"])
            if liv and liv[0] != "ok":
                _scm_scheda(liv[0], "❤️ Battiti", liv[1])
            if r["irregolare"]:
                _scm_scheda("attenzione", "❤️ Il ritmo sembra irregolare", "Gli intervalli tra i battiti cambiano molto. Può essere un disturbo del tracciato, ma anche un'aritmia "
                            "(per esempio la fibrillazione atriale): mostra il tracciato al medico.")
            else:
                _scm_scheda("ok", "❤️ Ritmo regolare", "Gli intervalli tra i battiti sono simili tra loro.")
            import numpy as _scm_np
            passo = max(1, len(campioni) // 3000)
            st.line_chart(_scm_np.asarray(campioni[: int(fs * 10)])[::passo] if len(campioni) > fs * 10 else _scm_np.asarray(campioni)[::passo], height=160)
            if st.button("💾 Salva i battiti nei valori", key=f"scm_ecg_salva_{pid}", width="stretch") and "_sp_salva_profilo" in globals():
                import uuid as _scm_uuid
                nv = {"id": _scm_uuid.uuid4().hex[:8], "tipo": "Frequenza cardiaca", "nome": "Frequenza cardiaca", "data": _scm_oggi().isoformat(), "valore": str(r["bpm"]), "valore2": "",
                      "unita": "", "nota": "da tracciato " + ("(ritmo irregolare)" if r["irregolare"] else "")}
                _sp_salva_profilo(pid, lambda pr, v=nv: pr.__setitem__("parametri", list(pr.get("parametri", []) or []) + [v]), "Salute: battiti dal tracciato")
                st.session_state["fa_msg"] = "✅ Battiti salvati in «Parametri e valori»."
                st.rerun()
    with st.expander("🔬 Da dove viene questa parte (LingSante-Pulse)"):
        st.markdown(f"Questa pagina si ispira a **[LingSante-Pulse]({SCM_LINGSANTE})** (inclusionAI, licenza MIT): un modello di ricerca che impara dai segnali del corpo — "
                    "**ECG, EEG, PPG e glicemia continua** — per riconoscere andamenti nel tempo. Il modello vero ha bisogno di un computer con PyTorch e non può girare dentro l'app "
                    "(che sta online con poca memoria); qui l'app usa gli stessi tipi di segnale con calcoli leggeri e con le **misure cliniche riconosciute** "
                    "(tempo nel range della glicemia, battiti e regolarità del ritmo). LingSante-Pulse non legge le radiografie: per quelle l'app usa l'intelligenza artificiale "
                    "della scheda «🩻 Radiografie e referti».")
        st.markdown(f"Per le spiegazioni scritte e le radiografie l'app sceglie da sola fra **MedGemma** (Google, per le immagini mediche) e **LingSante**, il modello medico di Ant Group ([guida]({SCM_LINGSANTE_GUIDA})): "
                    "**LingSante-3.1-flash** per il testo e **LingSante-3.1-air-VL** per le immagini, attraverso Hugging Face (serve `HF_TOKEN` nei Secrets). "
                    f"Vedi «🧭 Chi risponde a cosa» in fondo alla pagina. Puoi anche provare LingSante a mano su [HuggingChat]({SCM_LINGSANTE_CHAT}), **solo con casi inventati**.")


def _scm_tab_chiedi(f, p, pid):
    st.markdown("#### 💬 Fai una domanda sulla salute di questa persona")
    st.caption("Per esempio: «con questi valori di pressione cosa devo fare?», «quali esami dovrebbe fare alla sua età?», «posso dare l'ibuprofene se prende già…?». "
               "Risponde l'intelligenza artificiale con le informazioni dell'app (senza nome e dati che identificano).")
    if not scm_ia_attiva():
        st.info("Non è attiva: nei Secrets dell'app manca una chiave di intelligenza artificiale.")
    else:
        dom = st.text_area("La domanda", key=f"scm_dom_{pid}", height=90)
        usa = _scm_consenso(pid, p, "chiedi")
        if st.button("💬 Chiedi", key=f"scm_dom_go_{pid}", type="primary", width="stretch", disabled=not dom.strip()):
            ctx = scm_contesto_anonimo(f, pid) if usa else "(La famiglia non ha dato il consenso a usare i dati della persona: rispondi in generale.)"
            with st.spinner("Ci penso…"):
                r, serv = scm_ia(_SCM_IA_REGOLE, ctx + "\n\nDOMANDA: " + _scm_anonimo(dom.strip(), p.get("nome", "")), compito="clinico")
            st.session_state[f"scm_dom_ris_{pid}"] = {"d": dom.strip(), "r": r, "s": serv}
        ris = st.session_state.get(f"scm_dom_ris_{pid}")
        if ris:
            if ris["r"]:
                st.markdown(f"<div class='scm-c scm-consiglio'><b>❓ {_scm_e(ris['d'])}</b><br><span class='scm-t'>{_scm_e(ris['r']).replace(chr(10), '<br>')}</span><br>"
                            f"<span style='font-size:.75rem;color:#607d8b'>{_scm_e(ris['s'])}</span></div>", unsafe_allow_html=True)
            else:
                st.warning("Adesso non ci riesco (rete o limiti del servizio): riprova più tardi.")
    st.markdown("#### 📚 Fonti affidabili")
    for n_, u_ in SCM_FONTI:
        st.markdown(f"- [{n_}]({u_})")
    st.markdown("#### 📞 Numeri utili")
    st.markdown("- **112** emergenze · **116117** guardia medica (dove attivo) · **1500** numero di pubblica utilità del Ministero della Salute · **800 883 300** Centro antiveleni di Milano (Niguarda)")


def scm_pagina(pid):
    f, p = _sp_intestazione("💡 Consigli e informazioni", pid)
    st.markdown(_SCM_CSS, unsafe_allow_html=True)
    st.markdown(_SCM_AVVISO)
    nomi = ["📖 Storia", "🩻 Referti"] + (["💊 Farmaci"] if "sfi_tab" in globals() else []) + ["📈 Glicemia", "💬 Chiedi"]
    schede = dict(zip(nomi, st.tabs(nomi)))
    with schede["📖 Storia"]:
        _scm_tab_storia(f, p, pid)
    with schede["🩻 Referti"]:
        _scm_tab_immagini(f, p, pid)
    if "💊 Farmaci" in schede:
        with schede["💊 Farmaci"]:
            try:
                sfi_tab(f, p, pid)
            except Exception as e_:
                st.warning(f"Questa parte adesso non funziona ({type(e_).__name__}): le altre schede sì.")
    with schede["📈 Glicemia"]:
        _scm_tab_segnali(f, p, pid)
    with schede["💬 Chiedi"]:
        _scm_tab_chiedi(f, p, pid)
    with st.expander("🧭 Chi risponde a cosa (scelto in automatico)"):
        st.caption("Per ogni domanda l'app sceglie il servizio più preparato; se non risponde passa al successivo. ✅ = pronto adesso, ▫️ = manca la chiave o nessuno lo offre ancora "
                   "(MedGemma oggi non lo offre nessun servizio pronto: l'app lo salta da sola e lo userà appena qualcuno lo offrirà, oppure con MEDGEMMA_URL).")
        for compito, ordine in scm_chi_risponde():
            st.markdown(f"**{compito}**  \n{ordine}")
        st.markdown("**💊 Interazioni, carenze, equivalenti** · banche dati DDInter 2.0 e AIFA (non l'IA)  \n**📈 Glicemia ed ECG** · calcoli dell'app (non l'IA)")
        st.caption(f"MedGemma ([Google]({SCM_MEDGEMMA_PAGINA})) e LingSante ([guida]({SCM_LINGSANTE_GUIDA})) passano da Hugging Face con HF_TOKEN nei Secrets; "
                   "per MedGemma si può anche indicare un servizio proprio con MEDGEMMA_URL, MEDGEMMA_KEY e MEDGEMMA_MODELLO.")
