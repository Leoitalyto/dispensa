"""Prova di DEEPSEEK-OCR (18/12/2026): pulizia del testo, chiamata al servizio (finta), scelta del servizio e del modello, pause dopo gli errori,
memoria delle pagine già lette, tabelle in Excel, trascrizione passata all'IA dal lettore unico e salvata per la ricerca.
Nessuna chiamata vera: i servizi sono simulati. python3 prova_deepseek_ocr.py [cartella dei moduli]"""
import io, os, sys, threading, time, types
cart = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
SEGRETI = {}
st_finto = types.ModuleType("streamlit")
st_finto.cache_resource = st_finto.cache_data = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
st_finto.secrets = SEGRETI
sys.modules["streamlit"] = st_finto
g = {"__name__": "vitamemo"}
exec(compile(open(os.path.join(cart, "deepseek_ocr.py"), encoding="utf-8").read(), "deepseek_ocr", "exec"), g)
ok = tot = 0


def v(c, t):
    global ok, tot
    tot += 1
    ok += bool(c)
    print(("OK      " if c else "FALLITO ") + t)


# 1) pulizia: etichette di posizione, ripetizioni
grezzo = ("<|ref|>title<|/ref|><|det|>[[37, 48, 279, 140]]<|/det|>\n# FATTURA N. 2026/118\n\n"
          "<|ref|>text<|/ref|><|det|>[[40, 150, 600, 200]]<|/det|>\nEnel Energia S.p.A. - Totale da pagare 85,40 €\n\n"
          "<|ref|>image<|/ref|><|det|>[[1,2,3,4]]<|/det|>\n![](images/0.jpg)\n" + "Riga ripetuta\n" * 8)
p = g["dso_pulisci"](grezzo)
v("<|" not in p and "[[" not in p and "FATTURA N. 2026/118" in p and "85,40" in p, "le etichette <|ref|>/<|det|> spariscono, il testo resta")
v(p.count("Riga ripetuta") == 3 and "![](" not in p, "le ripetizioni a catena del modello si tagliano (max 3 righe uguali), niente immagini finte")
v(g["dso_pulisci"]("<|ref|>Mario Rossi<|/ref|><|det|>[[1,1,9,9]]<|/det|>").strip() == "Mario Rossi", "in modalità «OCR this image» il testo dentro <|ref|> si tiene")

# 2) senza chiavi: spento, l'app resta come prima
v(not g["dso_attivo"]() and g["dso_leggi_immagine"](b"x") == ("", "") and g["dso_aggiungi_al_testo"]("ciao", [b"x"]) == "ciao", "senza chiavi DeepSeek-OCR è spento e non cambia nulla")

# immagine vera di prova
from PIL import Image
b = io.BytesIO(); Image.new("RGB", (300, 200), "white").save(b, "PNG"); PNG = b.getvalue()

# 3) chiamata simulata: formato della richiesta, modello di riserva, errori
chiamate = []


class R:
    def __init__(self, code, js=None, txt=""):
        self.status_code, self._js, self.text = code, js, txt

    def json(self):
        return self._js


risposte = []


def post_finto(url, headers=None, json=None, timeout=None):
    chiamate.append((url, headers, json))
    time.sleep(0.05)
    return risposte.pop(0)


g["_dso_req"].post = post_finto
SEGRETI["NOVITA_API_KEY"] = "nk-prova"
v(g["dso_attivo"]() and g["dso_disponibili"]() == ["novita"], "con la chiave di Novita si accende")
risposte[:] = [R(404, txt='{"error":"model not found"}'), R(200, {"choices": [{"message": {"content": "<|ref|>text<|/ref|><|det|>[[1,1,2,2]]<|/det|>\nTARI 2026 SORIS"}}]})]
t, s = g["dso_leggi_immagine"](PNG)
u, h, corpo = chiamate[0]
cont = corpo["messages"][0]["content"]
v(u == "https://api.novita.ai/openai/chat/completions" and h["Authorization"] == "Bearer nk-prova", "indirizzo e chiave giusti")
v(corpo["model"] == "deepseek/deepseek-ocr-2" and chiamate[1][2]["model"] == "deepseek/deepseek-ocr", "prima DeepSeek-OCR 2; se il servizio non ce l'ha, la versione 1")
v(cont[0]["type"] == "image_url" and cont[0]["image_url"]["url"].startswith("data:image/jpeg;base64,") and cont[1]["text"] == "<|grounding|>Convert the document to markdown.",
  "immagine in JPEG + istruzione ufficiale «Convert the document to markdown»")
v(t == "TARI 2026 SORIS" and s == "novita", "testo pulito e servizio usato")
n0 = len(chiamate)
v(g["dso_leggi_immagine"](PNG) == (t, s) and len(chiamate) == n0, "la stessa pagina non si paga due volte (memoria per impronta)")

# due letture della stessa pagina nello stesso momento → una sola chiamata
b2 = io.BytesIO(); Image.new("RGB", (310, 200), "white").save(b2, "PNG"); PNG2 = b2.getvalue()
risposte[:] = [R(200, {"choices": [{"message": {"content": "Pagina due"}}]})]
esiti = []
fili = [threading.Thread(target=lambda: esiti.append(g["dso_leggi_immagine"](PNG2))) for _ in range(3)]
[f.start() for f in fili]; [f.join() for f in fili]
v(len(chiamate) == n0 + 1 and all(e == ("Pagina due", "novita") for e in esiti), "tre richieste insieme della stessa pagina = una sola chiamata")

# chiave sbagliata → pausa e si passa al servizio dopo
SEGRETI["SILICONFLOW_API_KEY"] = "sf-prova"
b3 = io.BytesIO(); Image.new("RGB", (320, 200), "white").save(b3, "PNG"); PNG3 = b3.getvalue()
risposte[:] = [R(401, txt="invalid key"), R(200, {"choices": [{"message": {"content": "Da Novita"}}]})]
t3, s3 = g["dso_leggi_immagine"](PNG3)
v(chiamate[-2][0].startswith("https://api.siliconflow.com/v1") and chiamate[-2][2]["messages"][0]["content"][0]["image_url"]["detail"] == "high",
  "SiliconFlow è il primo (con detail=high)")
v((t3, s3) == ("Da Novita", "novita") and g["dso_disponibili"]() == ["novita"], "chiave sbagliata: SiliconFlow va in pausa e risponde Novita")
SEGRETI.pop("SILICONFLOW_API_KEY")

# tetto del giorno e interruttore
SEGRETI["DSO_MAX_GIORNO"] = "3"
v(not g["dso_attivo"](), "superato il tetto di pagine del giorno si ferma (DSO_MAX_GIORNO)")
SEGRETI.pop("DSO_MAX_GIORNO"); SEGRETI["DSO"] = "no"
v(not g["dso_attivo"](), "DSO = \"no\" nei Secrets lo spegne")
SEGRETI.pop("DSO")

# 4) Tesseract di riserva
g["_doc_tesseract"] = lambda im, psm: "tesseract"
risposte[:] = [R(500, txt="errore")]
b4 = io.BytesIO(); Image.new("RGB", (330, 200), "white").save(b4, "PNG")
v(g["dso_o_tesseract"](Image.open(io.BytesIO(b4.getvalue())), "6") == "tesseract", "se DeepSeek-OCR non risponde, i manuali si leggono con Tesseract come prima")

# 5) tabelle → Excel
md = ("Dettaglio\n\n<table><tr><td>Voce</td><td>Importo</td></tr><tr><td>Quota fissa</td><td>12,50</td></tr><tr><td>Consumi</td><td>1.234,56</td></tr></table>\n\n"
      "| Mese | kWh |\n|---|---|\n| Gennaio | 210 |\n| Febbraio | 190 |\n")
tab = g["dso_tabelle"](md)
v(len(tab) == 2 and tab[0][2] == ["Consumi", "1.234,56"] and tab[1] == [["Mese", "kWh"], ["Gennaio", "210"], ["Febbraio", "190"]], "trova le tabelle HTML e Markdown")
from openpyxl import load_workbook
wb = load_workbook(io.BytesIO(g["dso_excel"](tab)))
v(wb.sheetnames == ["Tabella 1", "Tabella 2"] and wb["Tabella 1"]["B3"].value == 1234.56 and wb["Tabella 2"]["A2"].value == "Gennaio", "Excel: un foglio per tabella, gli importi come numeri")
semp = g["dso_testo_semplice"]("# Titolo\n**grassetto**\n<table><tr><td>a</td><td>b</td></tr></table>")
v("#" not in semp and "**" not in semp and "<" not in semp and "a\tb" in semp, "testo semplice senza Markdown né HTML")

# 6) PDF: le pagine diventano immagini
import pymupdf
doc = pymupdf.open(); doc.new_page(); doc.new_page(); pdf = doc.tobytes()
pg = g["dso_pagine_file"]("x.pdf", "application/pdf", pdf, max_pagine=4)
v(len(pg) == 2 and all(x[:3] == b"\xff\xd8\xff" for x in pg), "un PDF di 2 pagine → 2 immagini JPEG")

# 7) lettore unico: una trascrizione, passata all'IA nei due tempi e salvata per la ricerca
SEGRETI.clear()
os.environ["VM_DSO_FINTO"] = "1"
os.environ["VM_DSO_FINTO_TESTO"] = "CONDOMINIO VIA ROSSI 13 - Convocazione assemblea straordinaria 20/01/2027"
src = open(os.path.join(cart, "lettore_unico.py"), encoding="utf-8").read()
b5 = io.BytesIO(); Image.new("RGB", (340, 200), "white").save(b5, "PNG"); PNG5 = b5.getvalue()      # pagina mai letta prima
g2 = g
exec(compile(src, "lettore_unico", "exec"), g2)
visti = []
g2["il_immagini"] = lambda nome, mime, dati, max_pagine=2: [PNG5]
g2["il_disponibili"] = lambda ordine=None: ["groq"]
g2["IL_ORDINE_VISTA"] = ["groq"]
g2["il_in_parallelo"] = lambda funzioni, massimo=3: [f() for f in funzioni]


def leggi_campi(contesto, campi, testo="", immagini=None, **k):
    visti.append(testo)
    if "tipo" in campi:
        return {"tipo": "Verbale o convocazione di assemblea", "sezione": "casa"}, ["groq"]
    return {"ente": "Condominio Via Rossi 13", "riassunto": "Convocazione"}, ["groq"]


g2["il_leggi_campi"] = leggi_campi
r = g2["lu_leggi"]([("conv.jpg", "image/jpeg", PNG5)], "casa", ["Bolletta o fattura", "Verbale o convocazione di assemblea"], "un documento di casa")
v(len(visti) == 2 and all("DeepSeek-OCR" in t_ and "CONDOMINIO VIA ROSSI 13" in t_ for t_ in visti), "i due tempi della lettura ricevono la trascrizione di DeepSeek-OCR")
v(r.get("tipo") == "Verbale o convocazione di assemblea" and r.get("trascrizione", "").startswith("CONDOMINIO VIA ROSSI 13") and "DeepSeek-OCR" not in r["trascrizione"],
  "il risultato porta la trascrizione pulita (senza la spiegazione per l'IA)")
doc_x = {"id": "d1", "tipo": "Verbale", "lettura_lu": {"riassunto": "Convocazione", "trascrizione": r["trascrizione"] + " " + "parola " * 200 + "straordinaria"}}
testo_ricerca = g2["_lu_testo_doc"](doc_x)
v("straordinaria" in testo_ricerca and "ROSSI" in testo_ricerca, "la ricerca trova le parole scritte DENTRO il documento (anche in testi lunghi)")

# 8) il_leggi_campi aggiunge la trascrizione anche fuori dal lettore unico
src_il = open(os.path.join(cart, "ia_lettura.py"), encoding="utf-8").read()
v("dso_aggiungi_al_testo(testo, imgs)" in src_il and "dso_blocco_utilita()" in src_il and "dso_aggiungi_al_testo(\"\", immagini)" in src_il,
  "lettura generale, documenti sanitari e pannello delle chiavi usano DeepSeek-OCR")
v("deepseek_ocr.py" in open(os.path.join(cart, "app_dispensa.py"), encoding="utf-8").read(), "il file è nell'elenco dei moduli dell'app")

print(f"\n{ok}/{tot} prove superate")
sys.exit(0 if ok == tot else 1)
