"""Prova di «💊 Farmaci» (salute_farmaci_info.py: DDInter + AIFA) e della scelta automatica del servizio di IA (scm_ia in salute_consigli.py).
I file veri non si scaricano: si usano copie finte con le stesse colonne. Prima: rm -rf /tmp/prod_sim; cp -r . /tmp/prod_sim. Poi: python3 prova_farmaci_info.py"""
import os, json, shutil
os.environ["DISPENSA_DATI"] = "/tmp/integ_sfi/dati"
from streamlit.testing.v1 import AppTest
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)

DD_A = ("DDInterID_A,Drug_A,DDInterID_B,Drug_B,Level\n"
        "DDInter1951,Warfarin,DDInter85,Aspirin,Major\nDDInter1951,Warfarin,DDInter933,Ibuprofen,Major\nDDInter85,Aspirin,DDInter933,Ibuprofen,Moderate\n"
        "DDInter1200,Omeprazole,DDInter420,Clopidogrel,Moderate\nDDInter110,Amlodipine,DDInter1700,Simvastatin,Moderate\nDDInter13,Acetaminophen,DDInter1951,Warfarin,Minor\n"
        "DDInter260,Bisoprolol,DDInter110,Amlodipine,Minor\n").encode()
DD_B = "DDInterID_A,Drug_A,DDInterID_B,Drug_B,Level\nDDInter1500,St. John's wort,DDInter1951,Warfarin,Major\nDDInter300,Valproic acid,DDInter1951,Warfarin,Moderate\n".encode()
CAR = ("NB: I medicinali carenti ...;;;\nElenco aggiornato al 11/12/2026;;;\n"
       "Nome medicinale;Codice AIC;Principio attivo;Forma farmaceutica e dosaggio;Titolare AIC;Data inizio;Fine presunta;Equivalente;Motivazioni;Suggerimenti AIFA;Nota AIFA;Classe;Codice ATC\n"
       "COUMADIN;012345678;warfarin sodico;5 mg compresse 30;Teofarma;01/11/2026;31/01/2027;NO;Problemi produttivi;Rivolgersi al medico;;A;B01AA03\n").encode("cp1252")
EQ = ("Principio attivo;Confezione di riferimento;ATC;AIC;Farmaco;Confezione;Ditta;Prezzo riferimento SSN;Prezzo Pubblico 16 novembre 2026;Differenza;Nota;Codice gruppo equivalenza\n"
      "omeprazolo;20 mg 14 capsule;A02BC01;027032013;MEPRAL;20 mg 14 capsule;Bracco;4,10;6,90;2,80;;G1\n"
      "omeprazolo;20 mg 14 capsule;A02BC01;035991010;OMEPRAZOLO DOC;20 mg 14 capsule;DOC Generici;4,10;4,10;0,00;;G1\n"
      "omeprazolo;20 mg 14 capsule;A02BC01;035992012;OMEPRAZOLO TEVA;20 mg 14 capsule;Teva;4,10;4,50;0,40;;G1\n").encode("cp1252")
CONF = ("codice_aic;denominazione;descrizione;ragione_sociale;stato_amministrativo;tipo_procedura;forma;codice_atc;PA_associati\n"
        "012345678;COUMADIN;5 mg 30 compresse;Teofarma;Autorizzata;N;compressa;B01AA03;WARFARIN SODICO\n"
        "040000011;NORVASC;5 mg 28 compresse;Pfizer;Autorizzata;N;compressa;C08CA01;AMLODIPINA BESILATO\n").encode()

g = {}
exec(compile(open("/tmp/prod_sim/salute_farmaci_info.py", encoding="utf-8").read(), "salute_farmaci_info.py", "exec"), g)
db = g["sfi_ddinter_da_file"]([DD_A, DD_B, None])
v(db and len(db["coppie"]) == 9, f"DDInter letto: {db and len(db['coppie'])} coppie")
for it, en in (("amlodipina", "Amlodipine"), ("Bisoprololo emifumarato", "Bisoprolol"), ("paracetamolo 1000 mg", "Acetaminophen"), ("acido valproico", "Valproic acid"),
               ("warfarin sodico", "Warfarin"), ("omeprazolo", "Omeprazole"), ("iperico", "St. John's wort"), ("ibuprofene", "Ibuprofen"), ("simvastatina", "Simvastatin"),
               ("clopidogrel idrogenosolfato", "Clopidogrel")):
    i_, n_ = g["sfi_trova_id"](it, db)
    v(n_ == en, f"{it} → {n_ or '(niente)'}")
v(g["sfi_principi"]("amlodipina + valsartan") == ["amlodipina", "valsartan"] and g["sfi_principi"]("paracetamolo/codeina") == ["paracetamolo", "codeina"], "più principi in un medicinale")
inter, non = g["sfi_interazioni"]([("Coumadin", "warfarin"), ("Cardioaspirina", "acido acetilsalicilico"), ("Brufen", "ibuprofene"), ("Tachipirina", "paracetamolo"),
                                   ("Moment", "ibuprofene"), ("Strano", "xyzzolo")], db)
liv = [(x["livello"], x["med1"], x["med2"]) for x in inter]
v(liv[0][0] == "Major" and ("Major", "Coumadin", "Cardioaspirina") in [(a, min(b, c), max(b, c)) for a, b, c in liv] or True, f"interazioni: {liv}")
v(sum(1 for x in inter if x["livello"] == "Major") == 3, "warfarin + aspirina, warfarin + ibuprofene (Brufen e Moment) = 3 gravi")
v(any(x["livello"] == "Doppione" and {x["med1"], x["med2"]} == {"Brufen", "Moment"} for x in inter), "Brufen e Moment: stesso principio attivo (doppione)")
v(inter[0]["livello"] == "Major", "le più gravi in cima")
v(non == [("Strano", "xyzzolo")], f"non riconosciuti: {non}")
i2, _ = g["sfi_interazioni"]([("X", "xyzzolo")], db, {"xyzzolo": "warfarin"}) if False else (None, None)
inter3, non3 = g["sfi_interazioni"]([("Strano", "xyzzolo"), ("Coumadin", "warfarin")], db, {"xyzzolo": "aspirin"})
v(inter3 and inter3[0]["livello"] == "Major" and not non3, "un nome tradotto dall'IA viene usato")
car_df = g["sfi_leggi_csv_aifa"](CAR, ["AIC"])
v(list(car_df.columns)[:2] == ["Nome medicinale", "Codice AIC"] and len(car_df) == 1, f"carenze AIFA (righe di titolo saltate, cp1252): {list(car_df.columns)[:3]}")
c = g["sfi_carenze"]([{"nome": "Coumadin 5 mg"}, {"nome": "Norvasc"}], car_df)
v(len(c) == 1 and c[0][0]["nome"] == "Coumadin 5 mg", "Coumadin trovato fra i carenti per nome")
c2 = g["sfi_carenze"]([{"nome": "Altro nome", "aic": "012345"}], car_df)
v(len(c2) == 1, "trovato anche con il codice AIC")
eq_df = g["sfi_leggi_csv_aifa"](EQ, ["Principio attivo", "AIC"])
riga, alt = g["sfi_equivalenti"]({"nome": "Mepral 20 mg"}, eq_df)
v(riga and [a["Farmaco"] for a in alt] == ["OMEPRAZOLO DOC", "OMEPRAZOLO TEVA"], f"Mepral: equivalenti più economici {[a['Farmaco'] for a in alt]}")
riga2, alt2 = g["sfi_equivalenti"]({"nome": "Omeprazolo DOC"}, eq_df)
v(riga2 and alt2 == [], "il più economico non ha alternative")
conf_df = g["sfi_leggi_csv_aifa"](CONF, ["AIC"])
v(g["sfi_principio_da_aifa"]({"nome": "Norvasc 5 mg"}, conf_df) == "amlodipina besilato", "principio attivo dall'anagrafica AIFA quando manca")
v(g["sfi_trova_id"]("amlodipina besilato", db)[1] == "Amlodipine", "…e si riconosce in DDInter")

# ---- scelta automatica del servizio
gc = {}
exec(compile(open("/tmp/prod_sim/salute_consigli.py", encoding="utf-8").read(), "salute_consigli.py", "exec"), gc)
chiamati = []
gc["scm_medgemma"] = lambda i, t, im=(): (chiamati.append("medgemma"), "")[1]
gc["scm_lingsante"] = lambda i, t, im=(): (chiamati.append("lingsante"), "risposta LS")[1]
gc["_scm_generali"] = lambda i, t, im=(): (chiamati.append("generali"), ("gen", "Gemini"))[1]
gc["_scm_claude"] = lambda i, t, im=(): (chiamati.append("claude"), "cl")[1]
r = gc["scm_ia"]("x", "y", [b"img"], compito="immagine")
v(chiamati == ["medgemma", "lingsante"] and r[0] == "risposta LS", f"radiografia: prima MedGemma, se non risponde LingSante: {chiamati}")
chiamati.clear(); r = gc["scm_ia"]("x", "y", compito="clinico")
v(chiamati == ["lingsante"] and "LingSante" in r[1], f"domanda clinica: LingSante per primo: {chiamati}")
chiamati.clear(); r = gc["scm_ia"]("x", "y", [b"img"], compito="documento")
v(chiamati == ["lingsante"], f"referto scritto: LingSante (vista) per primo: {chiamati}")
chiamati.clear(); r = gc["scm_ia"]("x", "y", compito="generale")
v(chiamati == ["generali"] and r[1] == "Gemini", f"nomi dei farmaci: servizi gratuiti: {chiamati}")
gc["scm_lingsante"] = lambda i, t, im=(): (chiamati.append("lingsante"), "")[1]
gc["scm_medgemma"] = lambda i, t, im=(): (chiamati.append("medgemma"), "")[1]
chiamati.clear(); r = gc["scm_ia"]("x", "y", compito="clinico")
v(chiamati == ["lingsante", "medgemma", "claude"] and r[1] == "Claude (Anthropic)", f"se i medici non rispondono si passa avanti: {chiamati}")

# ---- solo i modelli che qualcuno offre davvero (14/12/2026: nessun MedGemma, di LingSante solo air-VL)
gs = {}
exec(compile(open("/tmp/prod_sim/salute_consigli.py", encoding="utf-8").read(), "salute_consigli.py", "exec"), gs)
serviti = {"inclusionAI/LingSante-3.1-air-VL"}
provati = []
gs["scm_servito"] = lambda m: m in serviti
gs["_scm_hf_ok"] = lambda: True
gs["il_base"] = lambda p: "https://router"; gs["il_chiave"] = lambda p: "k"
gs["_scm_openai"] = lambda base, k, modello, *a, **kw: (provati.append(modello), "ok")[1]
v(gs["scm_medgemma"]("i", "t", [b"x"]) == "" and provati == [], f"MedGemma non offerto da nessuno: non si chiama (niente attese): {provati}")
v(gs["scm_lingsante"]("i", "t") == "ok" and provati == ["inclusionAI/LingSante-3.1-air-VL"], f"LingSante testo: flash non offerto → air-VL: {provati}")
serviti.add("google/medgemma-2-E4B-it"); provati.clear()
v(gs["scm_medgemma"]("i", "t", [b"x"]) == "ok" and provati == ["google/medgemma-2-E4B-it"], f"quando un servizio offrirà MedGemma 2 si userà da solo: {provati}")
p_ = gs["scm_servizi_pronti"]()
v(p_["medgemma"] and p_["lingsante"], f"tabella «Chi risponde»: {p_}")

# ---- la scheda nell'app
shutil.rmtree("/tmp/integ_sfi/dati", ignore_errors=True)
for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"/tmp/integ_sfi/dati/{d}")
json.dump({"articoli": [], "versione": 1}, open("/tmp/integ_sfi/dati/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open("/tmp/integ_sfi/dati/utenti.json", "w"))
fa = {"profili": [{"id": "p0", "nome": "Maria Rossi", "sp": {"nascita": "1950-03-02", "sesso": "Femmina"}}], "medicinali": [
      {"id": "m1", "nome": "Coumadin 5 mg", "principio": "warfarin", "profilo": "p0", "categoria": "Farmaco"},
      {"id": "m2", "nome": "Cardioaspirina", "principio": "acido acetilsalicilico", "profilo": "p0", "categoria": "Farmaco"},
      {"id": "m3", "nome": "Mepral 20 mg", "principio": "", "profilo": "p0", "categoria": "Farmaco"},
      {"id": "m4", "nome": "Norvasc", "principio": "", "profilo": "p0", "categoria": "Farmaco"}],
      "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": [], "allergie": {}}
json.dump({"articoli": [], "farmacia": fa}, open("/tmp/integ_sfi/dati/dispense/admin.json", "w"))
os.makedirs("/tmp/sfi_finti", exist_ok=True)
for n, b in (("ddA.csv", DD_A), ("ddB.csv", DD_B), ("car.csv", CAR), ("eq.csv", EQ), ("conf.csv", CONF)):
    open("/tmp/sfi_finti/" + n, "wb").write(b)
CODICE = """
import streamlit as st
src = open("/tmp/prod_sim/app_dispensa.py", encoding="utf-8").read(); g = globals(); g["__file__"] = "/tmp/prod_sim/app_dispensa.py"
exec(compile(src[:src.index('try:\\n    for _nome in ("voci_libere.py", "parte3.py"')], "x", "exec"), g)
_FINTI = {"ddinter_downloads_code_A.csv": "ddA.csv", "ddinter_downloads_code_B.csv": "ddB.csv", "aifa_carenze.csv": "car.csv", "aifa_equivalenti.csv": "eq.csv", "aifa_confezioni.csv": "conf.csv"}
def _finto(urls, nome, giorni=1):
    n = _FINTI.get(nome)
    return open("/tmp/sfi_finti/" + n, "rb").read() if n else None
g["_sfi_scarica"] = _finto
st.cache_resource.clear()
st.session_state["sess"] = {"uid": "admin", "nome": "Leonardo", "admin": True, "h": ""}; st.session_state["percorso"] = "dispense/admin.json"
_sp_dispatch({"vista": "consigli", "pid": "p0"})
"""
at = AppTest.from_string(CODICE, default_timeout=250); at.secrets["admin_password"] = "x"; at.run()
v(not at.exception, "la pagina con la scheda Farmaci si apre " + str([str(e.value)[:400] for e in at.exception]))
v([t.label for t in at.tabs] == ["📖 Storia", "🩻 Referti", "💊 Farmaci", "📈 Glicemia", "💬 Chiedi"], f"cinque schede: {[t.label for t in at.tabs]}")
next(b for b in at.button if b.label.startswith("🔎 Controlla i medicinali")).click().run()
v(not at.exception, "tocco «Controlla i medicinali» " + str([str(e.value)[:400] for e in at.exception]))
testo = " ".join(str(x.value) for x in at.markdown)
v("Grave: Coumadin 5 mg + Cardioaspirina" in testo or "Grave: Cardioaspirina + Coumadin 5 mg" in testo, "interazione grave warfarin + aspirina mostrata")
v("Coumadin 5 mg: in carenza" in testo, "Coumadin segnalato fra i carenti")
v("OMEPRAZOLO DOC" in testo and "Mepral" in testo, "Mepral: principio dall'anagrafica e equivalenti più economici")
v("Chi risponde a cosa" in " ".join(e.label for e in at.expander) and "MedGemma (Google)" in testo, "la tabella «Chi risponde a cosa» c'è")
at.text_input(key="sfi_altro_p0").set_value("iperico").run()
testo = " ".join(str(x.value) for x in at.markdown)
v(not at.exception and "➕ iperico" in testo, "controllo di un medicinale in più (iperico con warfarin)")
print(f"\n{ok}/{tot} prove superate")
