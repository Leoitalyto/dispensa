"""Prova degli avvisi a ora precisa su Google (avvisi_google_core.py e avvisi_google.gs), con dati finti.
Uso: python3 prova_avvisi_google.py [cartella di dispensa-dati]   → con la cartella confronta anche, mezz'ora per mezz'ora, con promemoria.py: stessi avvisi, stessi testi."""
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
      "avvisi_famiglia_ritardi": True, "avvisi_sezioni": {"dispensa": {"ora": "21:00", "giorni": [30, 7, 1, 0]}}, "scadenziario": {"impostazioni": {}},
      "articoli": [{"nome": f"Prodotto {i}", "scadenza": (date(2027, 3, 1) + timedelta(days=i * 5)).isoformat()} for i in range(40)],
      "farmacia": {"profili": [{"id": "p0", "nome": "Uno"}, {"id": "p1", "nome": "Due"}], "medicinali": [{"id": "m1", "nome": "Alfa"}, {"id": "m2", "nome": "Beta"}],
        "terapie": [{"id": "t1", "med": "m1", "profilo": "p1", "orari": ["08:00", "20:30"], "giorni": sett, "inizio": "2027-01-01", "quantita": "1 compressa"},
                    {"id": "t2", "med": "m2", "profilo": "p1", "orari": ["08:00"], "intervallo": {"tipo": "giorni", "ogni": 3}, "giorni": [], "inizio": "2027-03-20", "fine": "2027-04-20"},
                    {"id": "t3", "med": "m2", "profilo": "p0", "orari": ["23:15"], "giorni": [0, 2, 4], "pause": [{"dal": "2027-03-29", "al": "2027-04-02"}]},
                    {"id": "t4", "med": "m1", "profilo": "p1", "orari": ["09:00"], "giorni": sett, "stato": "sospesa", "stato_dal": "2027-03-28"}],
        "registro": {"t1|2027-03-26|08:00": {"ora": "08:01"}}, "saltate": {"t1|2027-03-27|20:30": {}},
        "visite": [{"id": "v1", "categoria": "Dentista", "data": "2027-03-30", "ora": "15:30", "medico": "Dott. Prova", "profilo": "p0"}, {"id": "v2", "categoria": "Oculista", "data": "2027-04-02", "profilo": "p1"}]},
      "casa": {"raccolta": [{"id": "r1", "attivo": True, "avvisi": {"attivi": True, "secondo": True}, "giorni": {"0": {"tipi": ["Carta"]}, "3": {"tipi": ["Vetro", "Organico"], "nota": "presto"}}}],
               "ingombranti": [{"nome": "Divano", "prossimo_ritiro": "2027-03-31"}], "bollette": []}}
file = {"dispense/admin.json": ammin(), "utenti.json": {"utenti": [{"id": "u2", "nome": "Tre", "famiglia": True}, {"id": "u3", "attivo": False}]},
        "dispense/u2.json": {"farmacia": {"terapie": [{"id": "x", "nome_med": "Gamma", "orari": ["08:00"], "giorni": sett}]}}}
leggi = lambda p: file.get(p, {})
P = c.crea_pacchetto(leggi, ORA)
ore = lambda tipo: [datetime.fromtimestamp(e["t"] / 1000, c.ROMA).strftime("%m-%d %H:%M") for e in P["eventi"] if e["k"].startswith(tipo + "|")]
v(ore("dose")[:4] == ["03-26 08:00", "03-26 09:00", "03-26 20:30", "03-26 23:15"] and P["eventi"][0]["x"].count("💊") == 1 and "Beta" in P["eventi"][0]["x"], "dosi all'ora esatta; quella già registrata oggi non compare")
v("03-28 08:00" in ore("dose") and "03-28 09:00" not in ore("dose"), "col cambio dell'ora resta alle 08:00; la terapia sospesa si ferma")
v(ore("visita") == ["03-29 15:30", "03-30 14:30", "04-01 09:00", "04-02 08:00"], "visite: un giorno e un'ora prima (senza ora: il giorno prima alle 9 e il mattino stesso)")
v(all("8:00" in e["x"] and "Tre" in e["x"] for e in P["eventi"] if e["k"].startswith("ritardo") and "08:00" in e["k"]) and "03-27 09:30" in ore("ritardo") and "03-27 22:00" not in ore("ritardo"), "«Dose non registrata» 90 minuti dopo, anche per i familiari; non per una dose segnata come dimenticata")
v(not any("Uno" in e["x"] for e in P["eventi"] if e["k"].startswith("ritardo")), "nessun «Dose non registrata» per il capo famiglia stesso")
t = json.dumps(P, ensure_ascii=False)
v(all(k not in t for k in ("registro", "articoli", "utenti", "bollette")) and set(P["gente"]) == {"admin"}, f"nel pacchetto solo messaggi e destinatari ({len(P['eventi'])} avvisi, {len(t) // 1024} KB)")
f = file["dispense/admin.json"]; f["telegram_privacy"] = True; Q = c.crea_pacchetto(leggi, ORA); f["telegram_privacy"] = False
v(not any("Alfa" in e["x"] or "Gamma" in e["x"] for e in Q["eventi"]), "con la riservatezza attiva i nomi dei medicinali non escono")
v(c.url_valido("https://script.google.com/macros/s/AKfycbx1234567890123456789/exec") and not c.url_valido("https://esempio.it/macros/s/AKfycbx1234567890123456789/exec") and not c.url_valido("https://script.google.com/macros/s/AKfycbx1234567890123456789/exec/../x"), "accetta solo indirizzi del programma di Google")
if len(sys.argv) > 1:
    v(open(os.path.join(sys.argv[1], "avvisi_google_core.py"), "rb").read() == open(os.path.join(QUI, "avvisi_google_core.py"), "rb").read(), "le due copie del motore sono identiche")
    sys.path.insert(0, sys.argv[1]); sys.argv = sys.argv[:1]
    import promemoria as pm
    pm.leggi = leggi; d = leggi("dispense/admin.json"); diversi = 0; confronti = 0
    prima = {}
    for e in P["eventi"]:
        prima.setdefault((e["k"].split("|")[0], datetime.fromtimestamp(e["t"] / 1000, c.ROMA).replace(tzinfo=None)), []).append(e["x"])
    base = datetime(2027, 3, 26, 7, 30)
    for i in range(48 * 60):
        m = base + timedelta(minutes=30 * i); fascia = lambda tipo: [x for (k, q), xs in prima.items() if k == tipo and m <= q < m + timedelta(minutes=30) for x in xs]
        dosi = pm.dosi_nella_fascia(d, m); rit = pm.dosi_in_ritardo(m)
        vecchi = {"dose": [pm.testo_dosi(d, dosi)] if dosi else [], "ritardo": [rit] if rit else [], "raccolta": [x.replace("– domani", "– Domani") for _, x in pm.raccogli_rifiuti(d, m)], "prodotti": []}
        if (m.hour, m.minute) == (21, 0):
            a, b, _ = pm.raccogli(d, m.date(), ("dispensa",)); vecchi["prodotti"] = [pm.testo_lungo(d, m.date(), a, b)] if a or b else []
        for k, xs in vecchi.items():
            confronti += len(xs)
            if sorted(xs) != sorted(fascia(k)):
                diversi += 1
                if diversi < 4: print(m, k, xs, fascia(k))
    v(confronti > 200 and diversi == 0, f"60 giorni a confronto con promemoria.py: {confronti} avvisi, {diversi} differenze")
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
    json.dump(P, tmp, ensure_ascii=False)
js = subprocess.run(["node", os.path.join(QUI, "prova_avvisi_google.js"), tmp.name]); os.remove(tmp.name)
v(js.returncode == 0, "programma di Google provato con servizi finti")
print(f"{ok}/{tot}"); sys.exit(ok != tot)
