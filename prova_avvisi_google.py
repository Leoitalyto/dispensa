"""Prova degli avvisi a ora precisa su Google (avvisi_google_core.py e avvisi_google.gs), con dati finti.
Uso: python3 prova_avvisi_google.py [cartella di dispensa-dati]   → con la cartella controlla anche che i file comuni siano identici e che cosa manderebbe GitHub (promemoria.py)."""
import json, os, subprocess, sys, tempfile
from datetime import date, datetime, timedelta
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
import avvisi_google_core as c
ok = tot = 0
def v(x, t):
    global ok, tot; tot += 1; ok += bool(x); print(("OK      " if x else "FALLITO ") + t)
ORA = datetime(2027, 3, 26, 7, 10)                                    # dentro c'è anche il cambio dell'ora (28/3/2027)
sett = list(range(7))
def ammin():
    return {"telegram_chat_id": "111", "avviso_email": "a@esempio.it", "avviso_whatsapp": "+390000000000", "avviso_whatsapp_chiave": "1", "avvisi_canali": ["telegram", "email", "whatsapp"], "avvisi_dosi": True, "avvisi_casa": True,
      "avvisi_famiglia_ritardi": True, "avvisi_sezioni": {"dispensa": {"ora": "21:00", "giorni": [30, 7, 1, 0]}}, "avvisi_google": {"url": "https://script.google.com/macros/s/AKfycbx1234567890123456789/exec", "segreto": "x"}, "scadenziario": {"impostazioni": {}},
      "articoli": [{"nome": f"Prodotto {i}", "scadenza": (date(2027, 3, 1) + timedelta(days=i * 5)).isoformat()} for i in range(40)],
      "farmacia": {"profili": [{"id": "p0", "nome": "Uno"}, {"id": "p1", "nome": "Due"}], "medicinali": [{"id": "m1", "nome": "Alfa", "scadenza": "2027-04-25"}, {"id": "m2", "nome": "Beta"}],
        "terapie": [{"id": "t1", "med": "m1", "profilo": "p1", "orari": ["08:00", "20:30"], "giorni": sett, "inizio": "2027-01-01", "quantita": "1 compressa"},
                    {"id": "t2", "med": "m2", "profilo": "p1", "orari": ["08:00"], "intervallo": {"tipo": "giorni", "ogni": 3}, "giorni": [], "inizio": "2027-03-20", "fine": "2027-04-20"},
                    {"id": "t3", "med": "m2", "profilo": "p0", "orari": ["23:15"], "giorni": [0, 2, 4], "pause": [{"dal": "2027-03-29", "al": "2027-04-02"}]},
                    {"id": "t4", "med": "m1", "profilo": "p1", "orari": ["09:00"], "giorni": sett, "stato": "sospesa", "stato_dal": "2027-03-28"}],
        "registro": {"t1|2027-03-26|08:00": {"ora": "08:01"}}, "saltate": {"t1|2027-03-27|20:30": {}},
        "visite": [{"id": "v1", "categoria": "Dentista", "data": "2027-03-30", "ora": "15:30", "medico": "Dott. Prova", "profilo": "p0"}, {"id": "v2", "categoria": "Oculista", "data": "2027-04-20", "profilo": "p1"}, {"id": "v3", "categoria": "Analisi", "data": "2027-05-10", "ora": "08:00", "profilo": "p0"}]},
      "casa": {"raccolta": [{"id": "r1", "attivo": True, "avvisi": {"attivi": True, "secondo": True}, "giorni": {"0": {"tipi": ["Carta"]}, "3": {"tipi": ["Vetro", "Organico"], "nota": "presto"}}}],
               "ingombranti": [{"nome": "Divano", "prossimo_ritiro": "2027-03-31"}], "bollette": []}}
file = {"dispense/admin.json": ammin(), "utenti.json": {"utenti": [{"id": "u2", "nome": "Tre", "famiglia": True}, {"id": "u3", "attivo": False}]},
        "dispense/u2.json": {"farmacia": {"terapie": [{"id": "x", "nome_med": "Gamma", "orari": ["08:00"], "giorni": sett}]}}}
leggi = lambda p: file.get(p, {})
P = c.crea_pacchetto(leggi, ORA)
ore = lambda tipo: [datetime.fromtimestamp(e["t"] / 1000, c.ROMA).strftime("%m-%d %H:%M") for e in P["eventi"] if e["k"].startswith(tipo + "|")]
v(ore("dose")[:4] == ["03-26 08:00", "03-26 09:00", "03-26 20:30", "03-26 23:15"] and P["eventi"][0]["x"].count("💊") == 1 and "Beta" in P["eventi"][0]["x"], "dosi all'ora esatta; quella già registrata oggi non compare")
v("03-28 08:00" in ore("dose") and "03-28 09:00" not in ore("dose"), "col cambio dell'ora resta alle 08:00; la terapia sospesa si ferma")
v(ore("visita") == ["03-29 15:30", "03-30 11:30", "04-08 09:00", "04-13 09:00", "04-19 09:00", "04-20 08:00", "04-28 08:00", "05-03 08:00", "05-09 08:00", "05-10 07:00"],
  "visite: 12, 7 e 1 giorno prima e 4 ore prima, mai prima delle 7; senza ora, i giorni prima alle 9 e il mattino stesso " + str(ore("visita")))
v(all("8:00" in e["x"] and "Tre" in e["x"] for e in P["eventi"] if e["k"].startswith("ritardo") and "08:00" in e["k"]) and "03-27 09:30" in ore("ritardo") and "03-27 22:00" not in ore("ritardo"), "«Dose non registrata» 90 minuti dopo, anche per i familiari; non per una dose segnata come dimenticata")
v(not any("Uno" in e["x"] for e in P["eventi"] if e["k"].startswith("ritardo")), "nessun «Dose non registrata» per il capo famiglia stesso")
t = json.dumps(P, ensure_ascii=False)
v(all(k not in t for k in ("registro", "articoli", "utenti", "bollette")) and set(P["gente"]) == {"admin"}, f"nel pacchetto solo messaggi e destinatari ({len(P['eventi'])} avvisi, {len(t) // 1024} KB)")
f = file["dispense/admin.json"]; f["telegram_privacy"] = True; Q = c.crea_pacchetto(leggi, ORA); f["telegram_privacy"] = False
v(not any("Alfa" in e["x"] or "Gamma" in e["x"] for e in Q["eventi"]), "con la riservatezza attiva i nomi dei medicinali non escono")
v(c.url_valido("https://script.google.com/macros/s/AKfycbx1234567890123456789/exec") and not c.url_valido("https://esempio.it/macros/s/AKfycbx1234567890123456789/exec") and not c.url_valido("https://script.google.com/macros/s/AKfycbx1234567890123456789/exec/../x"), "accetta solo indirizzi del programma di Google")
import copy
capo = file["dispense/admin.json"]
# giorni di preavviso dei prodotti: senza scelte 30, 14 e 7 giorni prima, e il lunedì quelli già scaduti
solo = {"telegram_chat_id": "1", "avvisi_canali": ["telegram"], "articoli": [{"nome": "Riso", "scadenza": "2027-05-05"}]}
E = c.crea_eventi(lambda p: solo if p == "dispense/admin.json" else {}, ORA, ORA + timedelta(days=60), ORA)[0]
g = [datetime.fromtimestamp(e["t"] / 1000, c.ROMA).date() for e in E if e["k"].startswith("prodotti|")]
v(g == [date(2027, 4, 5), date(2027, 4, 21), date(2027, 4, 28), date(2027, 5, 10), date(2027, 5, 17), date(2027, 5, 24)], "prodotti: 30, 14 e 7 giorni prima e poi solo il lunedì " + str(g))
# i canali di ogni categoria
d = copy.deepcopy(capo); c.imposta_canali(d, "dose", ["email"])
v(c.canali_cat(d, "dose") == ["email"] and c.canali_cat(d, "visita") == ["telegram", "email", "whatsapp"], "dosi solo per email: le altre categorie non cambiano")
c.imposta_canali(d, "dose", []); v(c.canali_cat(d, "dose") == [] and not d["avvisi_dosi"], "dosi spente: nessun messaggio")
c.imposta_canali(d, "casa", []); v(c.canali_cat(d, "casa") == [] and c.canali_cat(d, "raccolta"), "Casa spenta non spegne la raccolta differenziata")
c.imposta_canali(d, "raccolta", []); v(c.canali_cat(d, "raccolta") == [], "raccolta spenta"); c.imposta_canali(d, "raccolta", ["whatsapp"]); v(c.canali_cat(d, "raccolta") == ["whatsapp"] and c.canali_cat(d, "casa") == [], "raccolta riaccesa solo su WhatsApp")
c.togli_canali(d, ["whatsapp"]); v(c.canali_cat(d, "raccolta") == [], "un canale spento per tutto si spegne anche nelle categorie")
# spostare le categorie fra Google e GitHub: ogni avviso parte da un servizio solo, senza buchi
FINE = ORA + timedelta(days=60)
chiavi = lambda chi, a=ORA: [e["k"] for e in c.crea_eventi(leggi, a, FINE, ORA, chi)[0] if not e["k"].startswith("consumi")]
tutti = sorted(chiavi(None)); v(len(tutti) > 200 and len(set(tutti)) == len(tutti) and sorted(chiavi("google") + chiavi("github")) == tutti and chiavi("google") and chiavi("github"), f"Google e GitHub insieme fanno tutti gli avvisi, una volta sola ({len(tutti)})")
taglio = int(datetime(2027, 4, 10, 12, 0, tzinfo=c.ROMA).timestamp() * 1000)
for k in c.CATEGORIE: c.imposta_servizio(capo, k, "github" if c.CATEGORIE[k][5] == "google" else "google", taglio)
v(sorted(chiavi("google") + chiavi("github")) == tutti, "spostando tutto a metà strada: niente doppioni e niente buchi")
for k in c.CATEGORIE: c.imposta_servizio(capo, k, "google", 1)
v(sorted(chiavi("google", ORA)) == tutti and not chiavi("github"), "«Tutto a Google»: GitHub non manda più niente")
t = len(json.dumps(c.crea_pacchetto(leggi, ORA)).encode()); v(t < 400000, f"tutto a Google sta nello spazio gratuito ({t // 1024} KB su 500)")
capo.pop("avvisi_servizi")
v(not any("'" in e["x"] for e in P["eventi"]) and any("l’hai" in e["x"] for e in P["eventi"]), "apostrofi che WhatsApp (CallMeBot) non toglie")
# i consumi
v(c.valuta_consumi(date(2027, 1, 10), {}, 3)["minuti"] is None, "minuti di GitHub non misurati: lo dice, non li inventa")
x = c.valuta_consumi(date(2027, 1, 10), {"mese": "2027-01", "minuti": 700, "letto": "2027-01-10"}, 3); v(x["previsti"] == 2170 and x["github_pct"] >= c.SOGLIA_CONSUMO and x["google_pct"] == 3, "previsione a fine mese")
v(sum(c.giorno_consumi(date(2027, 1, 1) + timedelta(days=i)) for i in range(84)) == 6, "controllo dei consumi ogni due settimane")
file[c.CONSUMI] = {"mese": "2027-03", "minuti": 1900, "letto": "2027-03-26"}; k = [e for e in c.crea_eventi(leggi, ORA, ORA + timedelta(days=14), ORA)[0] if e["k"].startswith("consumi")]
v(len(k) == 1 and "1900 minuti" in k[0]["x"], "avviso se un servizio si sta esaurendo"); file[c.CONSUMI]["minuti"] = 100
v(not [e for e in c.crea_eventi(leggi, ORA, ORA + timedelta(days=14), ORA)[0] if e["k"].startswith("consumi")], "nessun avviso se i consumi sono bassi")
if len(sys.argv) > 1:
    for nome in ("avvisi_google_core.py", "avvisi_testi.py", "scadenziario_core.py"):
        v(open(os.path.join(sys.argv[1], nome), "rb").read() == open(os.path.join(QUI, nome), "rb").read(), f"le due copie di {nome} sono identiche")
    sys.path.insert(0, sys.argv[1]); sys.argv = sys.argv[:1]
    import promemoria as pm
    pm.leggi = leggi
    v(callable(pm.da_mandare), "promemoria.py si carica con i file nuovi")
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
    json.dump(P, tmp, ensure_ascii=False)
js = subprocess.run(["node", os.path.join(QUI, "prova_avvisi_google.js"), tmp.name]); os.remove(tmp.name)
v(js.returncode == 0, "programma di Google provato con servizi finti")
print(f"{ok}/{tot}"); sys.exit(ok != tot)
