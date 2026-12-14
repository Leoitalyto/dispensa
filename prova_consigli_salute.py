"""Prova di «💡 Consigli e informazioni» (salute_consigli.py): consigli con regole fisse, storia, glicemia dei sensori, battiti da ECG, e la pagina in Salute.
Prima: copiare il codice in /tmp/prod_sim (rm -rf /tmp/prod_sim; cp -r . /tmp/prod_sim). Poi: python3 prova_consigli_salute.py"""
import os, json, shutil, math, random
from datetime import date, datetime, timedelta
os.environ["DISPENSA_DATI"] = "/tmp/integ_scm/dati"
from streamlit.testing.v1 import AppTest
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)

# ---- 1) funzioni pure (senza Streamlit)
g = {}
exec(compile(open("/tmp/prod_sim/salute_consigli.py", encoding="utf-8").read(), "salute_consigli.py", "exec"), g)
oggi = date(2026, 12, 14)
f = {"profili": [{"id": "p0", "nome": "Maria Rossi", "sp": {"nascita": "1950-03-02", "sesso": "Femmina", "altezza": "160", "peso": "80"},
                  "parametri": [{"tipo": "Pressione", "data": "2026-12-10", "valore": "150", "valore2": "95"}, {"tipo": "Glicemia", "data": "2026-12-11", "valore": "130", "nota": "a digiuno"},
                                {"tipo": "Saturazione", "data": "2026-12-12", "valore": "98"}],
                  "docsan": [{"id": "d1", "titolo": "Mammografia bilaterale", "data": "2025-06-01"}], "sanitario": {"interventi": "Protesi d'anca 2019", "patologie": "Ipertensione"}}],
     "vaccinazioni": [{"profilo": "p0", "nome": "Tetano", "data": "2010-05-01"}], "visite": [{"profilo": "p0", "categoria": "Cardiologia", "data": "2026-01-10"}], "allergie": {}}
c = g["scm_consigli"](f, "p0", oggi)
tit = " | ".join(t for _l, t, _x in c)
v(c[0][0] in ("urgente", "attenzione"), "gli avvisi più importanti stanno in cima: " + c[0][1])
v("Pressione" in tit and "Glicemia" in tit and "Saturazione" not in tit, "pressione e glicemia a digiuno alte segnalate, saturazione normale no")
v("Obesità" in tit, "indice di massa corporea 31,2 → obesità")
v("Mammografia" not in tit, "mammografia fatta nel 2025 → non la richiede (" + tit[:0] + ")")
v("Sangue occulto" not in tit and "Pap" not in tit, "a 76 anni lo screening del colon (50–74) non si propone")
v("antinfluenzale" in tit and "pneumococco" in tit and "zoster" in tit and "tetano" in tit, "vaccini per l'età: influenza, pneumococco, zoster, richiamo del tetano (2010)")
v("Allergie non indicate" in tit, "le allergie mancanti sono segnalate")
s = g["scm_storia"](f, "p0")
v(s[0][0] == "2026-01-10" and any("Protesi" in t for _d, _i, t in s), f"storia in ordine di tempo con interventi: {s[:2]}")
v(g["scm_valuta_parametro"]("Pressione", 185, 100)[0] == "urgente" and g["scm_valuta_parametro"]("Pressione", 120, 80)[0] == "ok", "pressione 185 urgente, 120/80 ok")
v(g["scm_valuta_parametro"]("Emoglobina glicata", 6.8)[0] == "attenzione" and g["scm_valuta_parametro"]("Emoglobina glicata", 36)[0] == "ok", "glicata in % e in mmol/mol")
# glicemia del sensore: CSV in stile LibreView (riga in testa, «Storico» ogni 15 minuti, data italiana)
righe = ["Glicemia,Creato il,14-12-2026 10:00 UTC,Creato da,x", "Dispositivo,Numero di serie,Timestamp dispositivo,Tipo di registrazione,Storico glicemia mg/dL,Scansione glicemia mg/dL"]
t0 = datetime(2026, 11, 30, 0, 0)
random.seed(1)
for i in range(14 * 96):
    t = t0 + timedelta(minutes=15 * i)
    val = 130 + 50 * math.sin(i / 96 * 2 * math.pi) + random.uniform(-10, 10)
    righe.append(f"FreeStyle Libre 3,ABC,{t.strftime('%d-%m-%Y %H:%M')},0,{val:.0f},")
serie = g["scm_leggi_sensore"]("libre.csv", "\n".join(righe).encode())
v(len(serie) == 14 * 96, f"letture del file LibreView: {len(serie)}")
m = g["scm_metriche_glicemia"](serie)
v(125 <= m["media"] <= 135 and 70 <= m["range"] <= 100 and m["giorni"] >= 13.9 and m["dati_pc"] >= 99, f"metriche: media {m['media']}, nel range {m['range']}%, giorni {m['giorni']}, dati {m['dati_pc']}%")
v(abs(m["gmi"] - (3.31 + 0.02392 * m["media"])) < 0.1, f"GMI {m['gmi']}%")
gi = g["scm_giudizio_glicemia"](m)
v(len(gi) == 7 and gi[0][0], "giudizio con gli obiettivi del consenso")
mm = g["scm_leggi_sensore"]("dex.csv", ("Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Glucose Value (mmol/L)\n" + "\n".join(f"{i},{(t0 + timedelta(minutes=5 * i)).isoformat()},EGV,{6.5 + (i % 7) * 0.1:.1f}" for i in range(300))).encode())
v(len(mm) == 300 and 110 < mm[0][1] < 125, f"Dexcom in mmol/l convertito in mg/dl: {mm[0] if mm else None}")
v(len(g["scm_profilo_giorno"](serie)) == 24, "giornata tipo: 24 ore")
# ECG sintetico: 72 battiti/min regolari, poi irregolare
def ecg(fs, rr_list):
    n = int(sum(rr_list) * fs) + fs
    x = [0.02 * math.sin(2 * math.pi * 0.3 * i / fs) for i in range(n)]
    t = 0.5
    for rr in rr_list:
        k = int(t * fs)
        for j in range(-4, 5):
            if 0 <= k + j < n: x[k + j] += 1.0 * math.exp(-(j / 2.0) ** 2)
        t += rr
    return x
fs = 512
b = g["scm_battiti"](ecg(fs, [60 / 72] * 36), fs)
v(b and abs(b["bpm"] - 72) <= 1 and not b["irregolare"], f"ECG regolare 72 bpm: {b and (b['bpm'], b['irregolare'])}")
random.seed(3)
b2 = g["scm_battiti"](ecg(fs, [random.uniform(0.45, 1.2) for _ in range(40)]), fs)
v(b2 and b2["irregolare"], f"ECG irregolare riconosciuto: {b2 and (b2['bpm'], b2['cv'])}")
camp, fs2 = g["scm_leggi_tracciato"](("Name,X\nSample Rate,512 hertz\nLead,Lead I\nUnit,µV\n\n" + "\n".join(f"{x * 1000:.3f}" for x in ecg(512, [0.8] * 20))).encode())
v(fs2 == 512 and len(camp) > 8000, f"file ECG di Apple Salute letto: {fs2} Hz, {len(camp)} campioni")
v("[nome]" in g["_scm_anonimo"]("Maria Rossi ha la pressione alta, tel 333 1234567", "Maria Rossi") and "333" not in g["_scm_anonimo"]("tel 333 1234567", ""), "nome e telefono tolti prima dell'IA")

# ---- 2) la pagina dentro l'app (salute_plus + salute_consigli)
shutil.rmtree("/tmp/integ_scm/dati", ignore_errors=True)
for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"/tmp/integ_scm/dati/{d}")
json.dump({"articoli": [], "versione": 1}, open("/tmp/integ_scm/dati/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open("/tmp/integ_scm/dati/utenti.json", "w"))
fa = dict(f); fa.update({"medicinali": [], "terapie": [], "prescrizioni": [], "documenti": []})
json.dump({"articoli": [], "farmacia": fa}, open("/tmp/integ_scm/dati/dispense/admin.json", "w"))
CODICE = """
import streamlit as st
src = open("/tmp/prod_sim/app_dispensa.py", encoding="utf-8").read(); g = globals(); g["__file__"] = "/tmp/prod_sim/app_dispensa.py"
exec(compile(src[:src.index('try:\\n    for _nome in ("voci_libere.py", "parte3.py"')], "x", "exec"), g)
st.session_state["sess"] = {"uid": "admin", "nome": "Leonardo", "admin": True, "h": ""}; st.session_state["percorso"] = "dispense/admin.json"
m = st.session_state.get("sp_modulo")
if m:
    _sp_dispatch(m)
else:
    sp_riga_azioni("p0")
"""
at = AppTest.from_string(CODICE, default_timeout=250); at.secrets["admin_password"] = "x"; at.run()
v(not at.exception, "Salute si apre " + str([str(e.value)[:300] for e in at.exception]))
bt = [b for b in at.button if "Consigli e informazioni" in b.label]
v(len(bt) == 1, "c'è il pulsante «💡 Consigli e informazioni»")
if bt:
    bt[0].click().run()
    v(not at.exception, "la pagina si apre senza errori " + str([str(e.value)[:400] for e in at.exception]))
    testo = " ".join(str(x.value) for x in at.markdown)
    v("Pressione" in testo and "Mammografia" in testo and "Protesi" in testo, "nella pagina ci sono consigli e storia")
    v(len(at.tabs) == 4, f"quattro schede: {[t.label for t in at.tabs]}")
    v("LingSante" in testo, "la spiegazione di LingSante c'è")
    v(any(b.label == "← Torna a Salute" for b in at.button), "si torna a Salute")
# ---- 3) con l'intelligenza artificiale «accesa»: la spunta del consenso compare in tre schede (prima: StreamlitDuplicateElementKey, 14/12/2026)
CODICE2 = CODICE.replace("m = st.session_state", "g['scm_ia_attiva'] = lambda: True\nm = st.session_state")
at = AppTest.from_string(CODICE2, default_timeout=250); at.secrets["admin_password"] = "x"
at.session_state["sp_modulo"] = {"vista": "consigli", "pid": "p0"}; at.run()
v(not at.exception, "con l'IA attiva la pagina si apre (nessuna chiave doppia) " + str([str(e.value)[:300] for e in at.exception]))
cons = [c for c in at.checkbox if c.label.startswith("Per questa persona consento")]
v(len(cons) == 2, f"la spunta del consenso c'è in Storia e in Chiedi (in Referti dopo aver scelto un file): {len(cons)}")
if cons:
    cons[0].check().run()
    v(not at.exception, "spunto il consenso senza errori " + str([str(e.value)[:300] for e in at.exception]))
    cons = [c for c in at.checkbox if c.label.startswith("Per questa persona consento")]
    salvato = json.load(open("/tmp/integ_scm/dati/dispense/admin.json"))["farmacia"]["profili"][0].get("sp", {}).get("ai_consenso")
    v(salvato is True and all(c.value for c in cons), f"consenso salvato e uguale nelle tre schede: {salvato}, {[c.value for c in cons]}")
    at.run()
    v(all(c.value for c in at.checkbox if c.label.startswith("Per questa persona consento")), "resta spuntato dopo un altro giro (niente altalena)")
    [c for c in at.checkbox if c.label.startswith("Per questa persona consento")][-1].uncheck().run()
    salvato = json.load(open("/tmp/integ_scm/dati/dispense/admin.json"))["farmacia"]["profili"][0].get("sp", {}).get("ai_consenso")
    v(salvato is False and not any(c.value for c in at.checkbox if c.label.startswith("Per questa persona consento")), "tolto da un'altra scheda: tolto ovunque")
print(f"\n{ok}/{tot} prove superate")
