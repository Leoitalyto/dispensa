"""Prova dei fogli Excel a schermo pieno (excel_schermo.py): lettura, testo delle celle, scrittura sicura (formule intatte). Senza dati veri.
python3 prova_excel_schermo.py [cartella dei moduli]"""
import io
import os
import sys
import logging
from datetime import time, timedelta, datetime

logging.disable(logging.WARNING)
cart = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
g = {"__name__": "xs", "_cartella": cart}
exec(compile(open(os.path.join(cart, "excel_schermo.py"), encoding="utf-8").read(), "xs", "exec"), g)
ok = tot = 0


def v(c, t):
    global ok, tot
    tot += 1
    ok += bool(c)
    print(("OK      " if c else "FALLITO ") + t)


from openpyxl import Workbook, load_workbook
wb = Workbook()
ws = wb.active
ws.title = "GENNAIO"
ws["A1"], ws["B1"], ws["C1"] = "Giorno", "Entrata", "Uscita"
ws["A2"], ws["B2"], ws["C2"] = 1, time(8, 0), timedelta(hours=17)
ws["D2"] = "=C2-B2"
ws["E2"] = 13.2226
ws["F2"] = datetime(2026, 1, 1)
ws2 = wb.create_sheet("Parametri")
ws2["A1"], ws2["B1"] = "Paga oraria", 13.5
ws2["B2"] = "=B1*2"
ws2.protection.sheet = True
from openpyxl.styles import Protection
ws2["B1"].protection = Protection(locked=False)
buf = io.BytesIO()
wb.save(buf)
dati = buf.getvalue()

T, V = g["xs_testo"], g["xs_valore"]
v(T(time(8, 30)) == "08:30" and T(timedelta(hours=25, minutes=15)) == "25:15" and T(datetime(2026, 12, 25)) == "25/12/2026", "ore, durate e date scritte all'italiana")
v(T(13.2226) == "13,2226" and T(4.0) == "4" and T(None) == "" and T(True) == "VERO", "numeri con la virgola, interi senza decimali, vuoto e VERO")
v(V("08:30", time(8, 0)) == time(8, 30) and V("17:30", timedelta(hours=17)) == timedelta(hours=17, minutes=30) and V("09:00", None) == timedelta(hours=9), "un'ora resta un'ora (time o durata come prima; cella vuota → durata come il foglio ore)")
v(V("13,5") == 13.5 and V("1.234,50") == 1234.5 and V("7") == 7 and V("0123") == "0123" and V("") is None, "numeri con la virgola e con i punti delle migliaia; 0123 resta testo; vuoto = cella vuota")
v(V("25/12/2026") == datetime(2026, 12, 25) and V("ciao") == "ciao" and V("08:30", "testo") == "08:30", "date, testo, e un'ora scritta in una cella di testo resta testo")

info = g["xs_leggi"]("x1", dati, "prova.xlsx")
f0 = info["fogli"][0]
v([f["nome"] for f in info["fogli"]] == ["GENNAIO", "Parametri"] and f0["righe"][1][:3] == ["1", "08:00", "17:00"] and (2, 4) in f0["formule"], "lettura: fogli, celle come testo, celle con formula riconosciute")
v(info["senza_calcoli"] and "D2" in f0["mancanti"], "file mai aperto in Excel: le celle con formula senza risultato sono annotate")
df = g["xs_tabella"](f0, extra=True)
v(list(df.columns[:6]) == ["A", "B", "C", "D", "E", "F"] and df.index[0] == "1" and len(df) == f0["n_righe"] + g["XS_RIGHE_IN_PIU"], "tabella con colonne A, B, C… righe 1, 2, 3… e righe vuote in più per scrivere")
df2 = df.copy()
df2.iloc[1, 1] = "08:30"
df2.iloc[1, 3] = "999"
df2.iloc[4, 0] = "nuova riga"
diff = g["xs_differenze"](df, df2)
v(diff == {(2, 2): "08:30", (2, 4): "999", (5, 1): "nuova riga"}, "trovate solo le celle cambiate")
nuovi, scritte, saltate = g["xs_scrivi"](dati, "GENNAIO", diff, "prova.xlsx")
w = load_workbook(io.BytesIO(nuovi))
v(scritte == 2 and saltate == [("D2", "contiene una formula")], "la cella con formula è saltata e segnalata; le altre scritte")
v(w["GENNAIO"]["B2"].value == time(8, 30) and w["GENNAIO"]["D2"].value == "=C2-B2" and w["GENNAIO"]["A5"].value == "nuova riga" and w["Parametri"]["B2"].value == "=B1*2", "nel file: ora cambiata, formula intatta, riga nuova scritta, altro foglio intatto")
n2, s2, sal2 = g["xs_scrivi"](dati, "Parametri", {(1, 2): "14,2", (1, 1): "Altro", (3, 3): "=A1"}, "prova.xlsx")
w2 = load_workbook(io.BytesIO(n2))
v(s2 == 1 and w2["Parametri"]["B1"].value == 14.2 and w2["Parametri"]["A1"].value == "Paga oraria" and {c for c, _ in sal2} == {"A1", "C3"}, "foglio protetto: si scrive solo nelle celle sbloccate; le formule nuove non si scrivono")
n3, s3, _ = g["xs_scrivi"](dati, "GENNAIO", {(2, 4): "1"}, "prova.xlsx")
v(s3 == 0 and n3 == dati, "se non c'è niente da scrivere il file resta identico")
try:
    g["xs_scrivi"](b"non sono un excel", "GENNAIO", {(1, 1): "x"})
    v(False, "file rotto: errore comprensibile")
except g["XsErrore"] as e:
    v("Excel" in str(e), "file rotto: errore comprensibile")
# formule calcolate dall'app quando il file non ha i risultati (salvato senza Excel)
wc = Workbook()
w1 = wc.active
w1.title = "DICEMBRE"
w1["O1"] = 2026
w1["A7"] = "=DATE($O$1,12,25)"
w1["A7"].number_format = "dd/mm/yyyy"
w1["B7"] = '=CHOOSE(WEEKDAY(A7,2),"lun","mar","mer","gio","ven","sab","dom")'
w1["E7"], w1["F7"] = time(8, 0), time(17, 30)
w1["G7"] = "=MOD(F7-E7,1)*24"
w1["H7"] = "=F7-E7"
w1["H7"].number_format = "hh:mm"
bc = io.BytesIO()
wc.save(bc)
fc = g["xs_leggi"]("x2", bc.getvalue(), "calc.xlsx")["fogli"][0]
fc2, stato = g["_xs_con_risultati"](fc, bc.getvalue(), "calc.xlsx")
ic = fc2["righe"][6]
v(stato == "calcolati", "tutte le formule del foglio calcolate (nessuna cella vuota)")
v(ic[0] == "25/12/2026" and ic[1] == "ven" and ic[6] == "9,5" and ic[7] == "09:30", "file senza risultati: date, giorni, ore e totali calcolati dall'app come in Excel")
print(f"\n{ok}/{tot} prove superate")
sys.exit(0 if ok == tot else 1)
