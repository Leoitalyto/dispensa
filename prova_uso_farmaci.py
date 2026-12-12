"""Prova di «🔔 Come lo usi?» nel modulo del medicinale (farmacia.py): terapia regolare (conto delle pastiglie, avviso prima che finisca, bozza per il medico)
oppure solo all'occorrenza (solo avviso di scadenza); più il «⏳ Primo avviso di scadenza» letto dal programma automatico (promemoria.py di dispensa-dati).
Prima: copiare il codice in /tmp/prod_sim (cp -r . /tmp/prod_sim). Poi: python3 prova_uso_farmaci.py [percorso di promemoria.py]"""
import os, sys, json, shutil
from datetime import date, timedelta
os.environ["DISPENSA_DATI"] = "/tmp/integ_uso/dati"
from streamlit.testing.v1 import AppTest
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
def prepara():
    shutil.rmtree("/tmp/integ_uso/dati", ignore_errors=True)
    for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"/tmp/integ_uso/dati/{d}")
    json.dump({"articoli": [], "versione": 1}, open("/tmp/integ_uso/dati/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open("/tmp/integ_uso/dati/utenti.json", "w"))
    vecchio = {"id": "vecchio1", "nome": "Vecchio", "categoria": "Farmaco", "quantita": 20, "unita": "pz", "profilo": "p0",
               "scorta": {"attiva": True, "avvio": date.today().isoformat(), "pastiglie": 20, "per_giorno": 1, "preavviso": 5, "rinnovo_richiesto": "2026-12-01", "storico": [{"quando": "x", "testo": "y"}]}}
    json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [vecchio], "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": []}},
              open("/tmp/integ_uso/dati/dispense/admin.json", "w"))
def meds(): return json.load(open("/tmp/integ_uso/dati/dispense/admin.json"))["farmacia"]["medicinali"]
CODICE = """
import streamlit as st, json
src = open("/tmp/prod_sim/app_dispensa.py", encoding="utf-8").read(); g = globals(); g["__file__"] = "/tmp/prod_sim/app_dispensa.py"
exec(compile(src[:src.index('try:\\n    for _nome in ("voci_libere.py", "parte3.py"')], "x", "exec"), g)
for _n in ("salute_scorte.py",):
    exec(compile(open("/tmp/prod_sim/" + _n, encoding="utf-8").read(), _n, "exec"), g)
st.session_state["sess"] = {"uid": "admin", "nome": "Leonardo", "admin": True, "h": ""}; st.session_state["percorso"] = "dispense/admin.json"
st.cache_data.clear()
_fa_modulo_medicinale("p0", st.session_state.get("_mid"))
_f = _fa_dati()
st.session_state["_carte"] = [_fa_card(m, oggi()) for m in _f.get("medicinali", [])]
"""
def nuovo_at(mid=None):
    at = AppTest.from_string(CODICE, default_timeout=250); at.secrets["admin_password"] = "x"
    if mid: at.session_state["_mid"] = mid
    at.run(); return at
def per_etichetta(lista, inizio):
    return next(w for w in lista if w.label.startswith(inizio))

prepara()
# 1) terapia regolare: 30 pastiglie, 2 al giorno → 15 giorni
at = nuovo_at()
v(not at.exception, "il modulo del nuovo medicinale si apre " + str([str(e.value)[:300] for e in at.exception]))
at.radio(key="fa_uso_nuovo").set_value("regolare")
v(any(w.label.startswith("Quante ne prendi al giorno") for w in at.number_input), "«Come lo usi?» e la dose al giorno stanno nel modulo, visibili subito")
per_etichetta(at.text_input, "Nome del medicinale").set_value("Cardioaspirina")
per_etichetta(at.number_input, "Quantità").set_value(30.0)
per_etichetta(at.number_input, "Quante ne prendi al giorno").set_value(2.0)
per_etichetta(at.selectbox, "Avvisami prima che finisca").set_value(7)
per_etichetta(at.selectbox, "⏳ Primo avviso di scadenza").set_value(90)
next(b for b in at.button if b.label == "Salva").click().run()
v(not at.exception, "salvataggio senza errori " + str([str(e.value)[:300] for e in at.exception]))
m = next((x for x in meds() if x["nome"] == "Cardioaspirina"), None)
v(m is not None, "il medicinale è salvato")
sc = (m or {}).get("scorta") or {}
v(m and m.get("uso") == "regolare" and m.get("avviso_scadenza") == 90, f"uso regolare e primo avviso a 90 giorni: {m and (m.get('uso'), m.get('avviso_scadenza'))}")
v(sc.get("attiva") and sc.get("pastiglie") == 30 and sc.get("per_giorno") == 2 and sc.get("preavviso") == 7, f"la scorta è attiva con 30 pastiglie, 2 al giorno, preavviso 7: {sc}")
msg = at.session_state["fa_msg"] if "fa_msg" in at.session_state else ""
fino = (date.today() + timedelta(days=14)).strftime("%d/%m/%Y")
v(fino in msg and "bozza" in msg, f"il messaggio dice fino a quando basta ({fino}) e della bozza: {msg}")
# 2) la pagina Scorte la mette nella bozza quando sta per finire (fra 8 giorni = dentro i 7 giorni? no; simulo 10 giorni dopo)
SC2 = CODICE.replace('_fa_modulo_medicinale("p0", st.session_state.get("_mid"))', 'oggi = lambda: __import__("datetime").date.today() + __import__("datetime").timedelta(days=10)\nscorta_pagina("p0")')
at2 = AppTest.from_string(SC2, default_timeout=250); at2.secrets["admin_password"] = "x"; at2.run()
v(not at2.exception, "pagina Scorte e rinnovo ricette senza errori " + str([str(e.value)[:300] for e in at2.exception]))
bozza = next((t.value for t in at2.text_area if t.label == "Testo della richiesta"), "")
v("Cardioaspirina" in bozza and "ricetta" in bozza, "fra 10 giorni la Cardioaspirina è già nella bozza per il medico")
# 3) all'occorrenza: solo avviso di scadenza, niente conto
at = nuovo_at()
per_etichetta(at.text_input, "Nome del medicinale").set_value("Tachipirina")
next(b for b in at.button if b.label == "Salva").click().run()
m = next((x for x in meds() if x["nome"] == "Tachipirina"), {})
v(m.get("uso") == "occorrenza" and not (m.get("scorta") or {}).get("attiva"), f"all'occorrenza: niente conto delle pastiglie: {m.get('uso')}, {m.get('scorta')}")
v("solo prima della scadenza" in (at.session_state["fa_msg"] if "fa_msg" in at.session_state else ""), "il messaggio dice: solo avviso di scadenza")
# 4) un medicinale di prima con la scorta attiva: modificandolo senza cambiare niente non perde storico né la ricetta già chiesta
at = nuovo_at("vecchio1")
v(at.radio(key="fa_uso_vecchio1").value == "regolare", "un medicinale di prima con il conto attivo risulta «regolare»")
next(b for b in at.button if b.label == "Salva").click().run()
mv = next(x for x in meds() if x["id"] == "vecchio1")
v(mv["scorta"].get("rinnovo_richiesto") == "2026-12-01" and len(mv["scorta"].get("storico", [])) == 1 and mv["scorta"].get("per_giorno") == 1 and mv["scorta"].get("preavviso") == 5,
  f"modificato senza cambiare niente: scorta intatta {mv['scorta']}")
# 5) passarlo ad «all'occorrenza» spegne il conto ma non cancella i dati
at = nuovo_at("vecchio1")
at.radio(key="fa_uso_vecchio1").set_value("occorrenza")
next(b for b in at.button if b.label == "Salva").click().run()
mv = next(x for x in meds() if x["id"] == "vecchio1")
v(mv["scorta"].get("attiva") is False and mv["scorta"].get("pastiglie") == 20, f"passato ad all'occorrenza: conto spento, dati tenuti {mv['scorta']}")
carte = " ".join(at.session_state["_carte"])
v("Terapia regolare · basta fino al" in carte and ("All&#x27;occorrenza" in carte or "All'occorrenza" in carte), "le schede mostrano 🔁 Terapia regolare e 🧰 All'occorrenza")
# 5b) come Leo: un integratore già salvato senza conto (all'occorrenza) → Modifica → «Lo prendo regolarmente», 60 compresse, 2 al giorno
d_ = json.load(open("/tmp/integ_uso/dati/dispense/admin.json"))
d_["farmacia"]["medicinali"].append({"id": "flebo1", "nome": "Flebo-up 500", "categoria": "Integratore", "quantita": 60, "unita": "pz", "profilo": "p0", "scadenza": "2028-12-31"})
json.dump(d_, open("/tmp/integ_uso/dati/dispense/admin.json", "w"))
at = nuovo_at("flebo1")
v(at.radio(key="fa_uso_flebo1").value == "occorrenza", "l'integratore di prima parte da «all'occorrenza»")
at.radio(key="fa_uso_flebo1").set_value("regolare")
per_etichetta(at.number_input, "Quante ne prendi al giorno").set_value(2.0)
next(b for b in at.button if b.label == "Salva").click().run()
mf = next(x for x in meds() if x["id"] == "flebo1")
v(mf.get("uso") == "regolare" and mf["scorta"].get("attiva") and mf["scorta"].get("pastiglie") == 60 and mf["scorta"].get("per_giorno") == 2, f"modificato in terapia regolare: {mf.get('scorta')}")
# 6) categoria «Altro»
at = nuovo_at()
cat = per_etichetta(at.selectbox, "Categoria")
v(any("Altro" in o for o in cat.options), f"c'è la categoria «📦 Altro»: {cat.options}")
# 7) programma automatico: primo avviso a 90 giorni
if len(sys.argv) > 1:
    sys.path.insert(0, os.path.dirname(sys.argv[1])); import promemoria as P
    oggi = date(2027, 1, 10)
    d = {"farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [
        {"nome": "A", "scadenza": (oggi + timedelta(days=90)).isoformat(), "avviso_scadenza": 90},
        {"nome": "B", "scadenza": (oggi + timedelta(days=90)).isoformat()},
        {"nome": "C", "scadenza": (oggi + timedelta(days=30)).isoformat(), "avviso_scadenza": 90}]}}
    ins, _, _ = P.raccogli(d, oggi)
    nomi = sorted(x[2] for x in ins)
    v(nomi == ["A", "C"], f"promemoria: A (90 giorni, scelto) e C (30, di sempre) sì, B no: {nomi}")
print(f"\n{ok}/{tot} prove riuscite")
