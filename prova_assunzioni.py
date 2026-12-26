"""Prova di «💊 HO PRESO UN MEDICINALE» (salute_assunzioni.py): registrazioni, scorte senza doppioni, estratto conto, PDF.
Uso: python3 prova_assunzioni.py [percorso di promemoria.py di dispensa-dati, per controllare che la scorta sia calcolata uguale]"""
import copy, html, io, re, sys, base64
from datetime import date, datetime, timedelta
from PIL import Image
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
def prendi(nome_file, nomi, g):
    src = open(nome_file, encoding="utf-8").read().replace("d.weekday() not in t_.get(\"giorni\", [])", "not terapia_e_giorno(t_, d)")      # come fa app_dispensa.py quando carica farmacia.py
    for n in nomi:
        m = re.search(rf"^(def {n}\(.*?|{n} = .*?)(?=^\S)", src, re.S | re.M); exec(m.group(1), g)
OGGI, ORA = date(2026, 12, 26), datetime(2026, 12, 26, 10, 40)
class _St:
    session_state = {}
    def __getattr__(self, n): return lambda *a, **k: (lambda f: f)
import types
sys.modules.setdefault("streamlit", types.ModuleType("streamlit"))
g = {"datetime": datetime, "date": date, "timedelta": timedelta, "html": html, "oggi": lambda: OGGI, "adesso": lambda: ORA, "io": io, "re": re, "base64": base64, "Image": Image,
     "_fa_conflitti": lambda f, p, m: ["«paracetamolo» · allergia"] if m.get("nome") == "Vietato" else [], "stato_scadenza": lambda s, o: ("scaduto" if s and s < o.isoformat() else "ok", 0), "data_it": lambda x: x}
prendi("salute_scorte.py", ["_SCORTA_PAROLE", "_scorta_num", "_scorta_data", "scorta_parse_dose", "_scorta_terapie_di", "_scorta_consumo_terapie", "_scorta_aggiungi_mesi", "scorta_freq_valida", "_scorta_e_giorno_di_dose", "scorta_calcola", "scorta_nuova_base"], g)
g["uuid"] = __import__("uuid")
prendi("salute_terapie_intervalli.py", ["_ti_data", "ter_intervallo", "_ti_aggiungi_mesi", "terapia_e_giorno", "ter_giorni_testo"], g)
g["_ti_cal"] = __import__("calendar")
prendi("farmacia.py", ["_fa_data", "_fa_nome_med", "_fa_dosi_giorno", "_fa_chiave", "_fa_righe_report"], g)
prendi("salute_plus.py", ["_SP_STILE", "sp_pdf_da_html"], g)
exec(compile(open("salute_assunzioni.py", encoding="utf-8").read(), "salute_assunzioni.py", "exec"), g)
def nuovo():
    return {"profili": [{"id": "p0", "nome": "Leo"}], "medicinali": [
        {"id": "m1", "nome": "Cardioaspirina", "dosaggio": "100 mg", "quantita": 30, "unita": "pz", "principio": "acido acetilsalicilico", "scorta": {"attiva": True, "avvio": "2026-12-20", "pastiglie": 30}},
        {"id": "m2", "nome": "Tachipirina", "dosaggio": "1000 mg", "quantita": 12, "unita": "pz", "forma": "compresse", "principio": "Paracetamolo"},
        {"id": "m3", "nome": "Efferalgan", "quantita": 8, "principio": "paracetamolo"}, {"id": "m4", "nome": "Cerotti", "categoria": "Dispositivo medico"}],
        "terapie": [{"id": "t1", "profilo": "p0", "med": "m1", "quantita": "1 compressa", "giorni": list(range(7)), "orari": ["08:00", "20:00"], "inizio": "2026-12-20", "stato": "attiva"}]}
rest = lambda f: g["scorta_calcola"](f["medicinali"][0], f["terapie"], "p0", OGGI)
stati = lambda f, da=OGGI, a=OGGI: [(r["ora"], r["stato"]) for r in g["_fa_righe_report"](f, "p0", da, a, ORA)]
f = nuovo(); T = f["terapie"][0]; base = rest(f)
v(stati(f) == [("08:00", "Considerata presa"), ("20:00", "Da fare")], "una dose prevista e non segnata vale come presa; quella di stasera è ancora da fare")
v(base["restano"] == 18 and base["fino_al"] == date(2027, 1, 3), f"scorta di partenza: {base['restano']}, basta fino al {base['fino_al']}")
ter, altri = g["asr_elenco"](f, "p0", OGGI)
v([x["nome"] for x in ter] == ["Cardioaspirina 100 mg"] and [x["nome"] for x in altri] == ["Efferalgan", "Tachipirina 1000 mg"], "elenco: prima le terapie, poi gli altri medicinali, senza i dispositivi")
d = g["asr_dosi_vicine"](f, "p0", "m1", ORA); p = g["asr_proposta"](d, ORA)
v([x[0].isoformat()[5:13] for x in d] == ["12-26T20", "12-26T08", "12-25T20", "12-25T08"] and p == 1, "propone la dose delle 8:00 di oggi")
g["asr_conferma"](f, "p0", T, OGGI, "08:00", ORA)
v(rest(f) == base and stati(f)[0] == ("08:00", "Confermata") and len(stati(f)) == 2, "dose in ritardo confermata: nessun doppione in elenco e scorta identica")
r = g["_fa_righe_report"](f, "p0", OGGI, OGGI, ORA)[0]; v(g["asr_nota"](r) == "presa alle 10:40 (2 h 40 min dopo)", g["asr_nota"](r))
k = g["asr_extra"](f, "p0", "m1", "Cardioaspirina", 1, "1 compressa", ORA)
v(rest(f)["restano"] == 17 and rest(f)["fino_al"] <= base["fino_al"] and ("10:40", "In più") in stati(f), "una dose in più scala subito la scorta di 1")
v(g["asr_extra"](f, "p0", "m1", "Cardioaspirina", 1, "1 compressa", ORA) is None and rest(f)["restano"] == 17, "doppio tocco: registrata una volta sola")
g["asr_annulla"](f, k); v(rest(f) == base and "mov" not in f["medicinali"][0], "Annulla rimette la scorta com'era")
ieri = OGGI - timedelta(days=1); g["asr_salta"](f, "p0", T, ieri, "20:00", ORA); g["asr_salta"](f, "p0", T, ieri, "20:00", ORA)
v(rest(f)["restano"] == 19 and ("20:00", "Dimenticata") in stati(f, ieri, ieri) and len(stati(f, ieri, ieri)) == 2, "dose dimenticata (anche toccata due volte): torna 1 pastiglia nella scorta")
v(rest(f)["fino_al"] >= base["fino_al"], "con una dose dimenticata la scorta dura almeno quanto prima")
g["asr_conferma"](f, "p0", T, ieri, "20:00", ORA); v(rest(f) == base and not f["saltate"], "presa dopo averla segnata dimenticata: torna tutto in pari")
g["asr_salta"](f, "p0", T, OGGI, "08:00", ORA); v(rest(f)["restano"] == 18 and not any(x.startswith("t1|2026-12-26") for x in f["registro"]), "dimenticata di oggi: il conto di oggi non cresce prima del tempo")
g["asr_extra"](f, "p0", "m1", "Cardioaspirina", 1, "1", ORA); g["scorta_nuova_base"](f["medicinali"][0], 40, OGGI)
v(rest(f)["restano"] == 40, "dopo «Ne ho contate» il conto riparte dal numero scritto")
# dose già confermata e segnata di nuovo col bottone: si sostituisce, non si aggiunge
f = nuovo(); T = f["terapie"][0]; g["asr_conferma"](f, "p0", T, OGGI, "08:00", datetime(2026, 12, 26, 8, 5)); d = g["asr_dosi_vicine"](f, "p0", "m1", ORA); p = g["asr_proposta"](d, ORA)
v(d[p][1] == "08:00" and d[p][4] == datetime(2026, 12, 26, 8, 5), "la dose delle 8 già confermata viene riproposta come «già segnata», non come una in più")
g["asr_conferma"](f, "p0", d[p][2], OGGI, d[p][1], ORA); r = g["_fa_righe_report"](f, "p0", OGGI, OGGI, ORA)
v([(x["ora"], x["stato"]) for x in r] == [("08:00", "Confermata"), ("20:00", "Da fare")] and r[0]["quando"] == ORA and len(f["registro"]) == 1 and rest(f) == base, "vale l'ultima registrazione: una sola riga, ora nuova, scorta identica, la dose delle 20 non si tocca")
g["asr_extra"](f, "p0", "m1", "Cardioaspirina", 1, "1", ORA); v(len(stati(f)) == 3 and rest(f)["restano"] == base["restano"] - 1, "una dose davvero in più resta registrabile")
f = nuovo(); g["asr_conferma"](f, "p0", f["terapie"][0], OGGI, "08:00", datetime(2026, 12, 26, 8, 5)); d = g["asr_dosi_vicine"](f, "p0", "m1", datetime(2026, 12, 26, 15)); p = g["asr_proposta"](d, datetime(2026, 12, 26, 15))
v(d[p][1] == "08:00", "alle 15 propone la dose delle 8 già segnata, non quella delle 20")
f = nuovo(); f["terapie"][0]["orari"] = ["20:00"]; d = g["asr_dosi_vicine"](f, "p0", "m1", ORA)
v(d[g["asr_proposta"](d, ORA)][0] == datetime(2026, 12, 26, 20), "unica dose prevista stasera e presa stamattina: è quella, non una in più")
f = nuovo(); f["medicinali"].append({**f["medicinali"][0], "id": "m9", "scorta": {}}); v(len(g["asr_dosi_vicine"](f, "p0", "m9", ORA)) == 4, "seconda scatola con lo stesso nome: riconosce la dose della terapia")
# correzioni giorni dopo, sospensioni, dosi vicine, controllo delle pastiglie
f = nuovo(); T = f["terapie"][0]; g["asr_salta"](f, "p0", T, date(2026, 12, 22), "08:00", ORA)
v(rest(f)["restano"] == 19 and ("08:00", "Dimenticata") in stati(f, date(2026, 12, 22), date(2026, 12, 22)), "una dose di 4 giorni fa, data per presa, si corregge in dimenticata")
f = nuovo(); T = f["terapie"][0]; g["asr_stato"](f, "t1", "sospendi", date(2026, 12, 23))
v(stati(f, date(2026, 12, 23), OGGI) == [] and len(stati(f, date(2026, 12, 20), OGGI)) == 6 and rest(f)["restano"] == 24, "sospesa da 3 giorni fa: da allora nessuna dose contata")
g["asr_stato"](f, "t1", "riprendi", OGGI)
v(stati(f, date(2026, 12, 23), ieri) == [] and len(stati(f)) == 2 and rest(f)["restano"] == 24 and T["stato"] == "attiva", "ripresa: i giorni di sospensione non diventano «prese»")
f_p = copy.deepcopy(f)
f = nuovo(); g["asr_stato"](f, "t1", "finita", date(2026, 12, 25)); v(len(stati(f, date(2026, 12, 20), OGGI)) == 10 and f["terapie"][0]["fine"] == "2026-12-24", "terapia finita prima: niente dosi dopo")
f = nuovo(); tardi = datetime(2026, 12, 26, 19, 30); d = g["asr_dosi_vicine"](f, "p0", "m1", tardi); mattina = next(x for x in d if x[0] == datetime(2026, 12, 26, 8))
v([o for _m, o in g["asr_troppo_vicine"](f, "p0", "m1", mattina, tardi)] == ["20:00"] and not g["asr_troppo_vicine"](f, "p0", "m1", mattina, ORA), "dose delle 8 presa alle 19:30: avviso, quella delle 20 è vicina; alle 10:40 nessun avviso")
v(g["asr_da_controllare"](f, "p0", ORA) is None, "controllo pastiglie: non prima di due settimane")
f["medicinali"][0]["scorta"].update(avvio="2026-12-12"); f["terapie"][0]["inizio"] = "2026-12-20"; x = g["asr_da_controllare"](f, "p0", ORA)
v(x and x[2] == 17, f"controllo pastiglie: 18 meno quella di stamattina = {x and x[2]}")
g["scorta_nuova_base"](f["medicinali"][0], 15 + g["asr_gia_oggi"](f, "p0", f["medicinali"][0], ORA), OGGI)
v(g["scorta_calcola"](f["medicinali"][0], f["terapie"], "p0", OGGI + timedelta(days=1))["restano"] == 14 and g["asr_da_controllare"](f, "p0", ORA) is None, "contate 15 adesso: domani 14 (solo la dose di stasera)")
f["medicinali"][0]["scorta"]["avvio"] = "2026-12-12"; f["medicinali"][0]["scorta"]["controllo_dopo"] = "2026-12-29"; v(g["asr_da_controllare"](f, "p0", ORA) is None, "«Più tardi»: non richiede subito")
f = nuovo(); k = g["asr_extra"](f, "p0", "m2", "Tachipirina", 1, "1 compressa", ORA, True); v(f["medicinali"][1]["quantita"] == 11, "al bisogno: la quantità in casa passa da 12 a 11")
a = g["asr_avvisi"](f, "p0", "m3", "Efferalgan", ORA + timedelta(minutes=25)); v(len(a) == 1 and "stesso principio attivo" in a[0] and "25 min fa" in a[0], str(a))
v("Hai già segnato Tachipirina 1000 mg" in g["asr_avvisi"](f, "p0", "m2", "Tachipirina", ORA + timedelta(hours=2))[0], "avviso se lo stesso medicinale è già stato segnato da poco")
v(not g["asr_avvisi"](f, "p0", "m2", "Tachipirina", ORA + timedelta(hours=5)), "dopo 5 ore nessun avviso")
g["asr_annulla"](f, k); v(f["medicinali"][1]["quantita"] == 12, "Annulla riporta la quantità a 12")
f = nuovo(); g["asr_conferma"](f, "p0", f["terapie"][0], ieri, "08:00", ORA - timedelta(days=1)); f["terapie"][0]["orari"] = ["09:00", "21:00"]
v(sorted(s for _o, s in stati(f, ieri, ieri)) == ["Confermata", "Considerata presa"], "orari della terapia cambiati dopo: le dosi di ieri restano due, non tre")
f = nuovo(); g["asr_conferma"](f, "p0", f["terapie"][0], OGGI, "08:00", ORA); g["asr_salta"](f, "p0", f["terapie"][0], ieri, "20:00", ORA); g["asr_extra"](f, "p0", "m2", "Tachipirina <b>", 1, "1 compressa", ORA)
es = g["asr_estratto"](f, "p0", OGGI - timedelta(days=29), OGGI, ORA); c = next(x for x in es["per_med"] if x["nome"] == "Cardioaspirina")
v((c["confermate"], c["considerate"], c["dimenticate"], c["ritardi"]) == (1, 11, 1, 1) and c["ultima"] == "2026-12-26T10:40", f"estratto conto: {c}")
import pymupdf
def testo(h): return " ".join(" ".join(p_.get_text() for p_ in pymupdf.open(stream=g["sp_pdf_da_html"](h), filetype="pdf")).split())
t = testo("<html><body>" + g["asr_html_corpo"](es) + "</body></html>")
v(all(x in t for x in ("Medicinali assunti dal 27/11/2026 al 26/12/2026", "Dimenticata", "2 h 40 min dopo", "Tachipirina <b>", "In più", "previste, non segnate")) and "prevista, non segnata" not in t, "PDF per il dottore: riepilogo e solo le dosi fuori dal previsto")
v("prevista, non segnata" in testo(g["asr_html_estratto"](es, "Leo", OGGI)), "PDF dell'estratto conto: tutte le assunzioni")
if len(sys.argv) > 1:
    h = {"re": re, "datetime": datetime, "date": date, "timedelta": timedelta, "calendar": __import__("calendar"), "_ti_cal": __import__("calendar")}
    src = open(sys.argv[1], encoding="utf-8").read()
    for n in ["_SCORTA_PAROLE", "_scorta_num", "_scorta_data", "scorta_parse_dose", "_scorta_terapie_di", "_scorta_consumo_terapie", "_scorta_aggiungi_mesi", "scorta_freq_valida", "_scorta_e_giorno_di_dose", "scorta_calcola", "_ti_data", "ter_intervallo", "_ti_aggiungi_mesi", "terapia_e_giorno", "data_di", "dosi_del_giorno", "dosi_in_ritardo", "RITARDO_DOSE_MIN"]:
        m = re.search(rf"^(def {n}\(.*?|{n} = .*?)(?=^\S)", src, re.S | re.M)
        if m: exec(m.group(1), h)
    g["asr_extra"](f, "p0", "m1", "Cardioaspirina", 2, "2", ORA - timedelta(days=2)); m = f["medicinali"][0]
    v(all(h["scorta_calcola"](m, f["terapie"], "p0", OGGI + timedelta(days=i)) == g["scorta_calcola"](m, f["terapie"], "p0", OGGI + timedelta(days=i)) for i in range(20)), "promemoria.py calcola la scorta come l'app")
    v([x[3] for x in h["dosi_del_giorno"](f, "p0", ieri)] == [False, True], "promemoria.py riconosce la dose dimenticata")
    v(h["dosi_del_giorno"](f_p, "p0", ieri) == [] and len(h["dosi_del_giorno"](f_p, "p0", OGGI)) == 2 and h["scorta_calcola"](f_p["medicinali"][0], f_p["terapie"], "p0", OGGI) == rest(f_p), "promemoria.py rispetta i giorni di sospensione")
    h["persone_famiglia"] = lambda: [("Mamma", f, "p0", False)]
    v(h["dosi_in_ritardo"](datetime(2026, 12, 25, 21, 40)) == "" and "20:00" in h["dosi_in_ritardo"](datetime(2026, 12, 26, 21, 40)), "avviso di ritardo: non parte per una dose già segnata come dimenticata")
print(f"{ok}/{tot}"); sys.exit(ok != tot)
