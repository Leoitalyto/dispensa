"""Prova di «🚨 Allergie e farmaci da evitare» (farmaci_evitare.py): riconoscimento, scrittura e PDF per il medico. Uso: python3 prova_farmaci_evitare.py"""
import base64, html, io, re, uuid, json, hashlib, sys
from datetime import date
from PIL import Image
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
class _St:
    session_state = {}
g = {"html": html, "uuid": uuid, "st": _St()}
exec(compile(open("farmaci_evitare.py", encoding="utf-8").read(), "farmaci_evitare.py", "exec"), g)
T = g["fe_trova"]; M = lambda nome, pa="", marca="": {"nome": nome, "principio": pa, "marca": marca}
for termine, med, atteso in [
    ("amoxicillina", M("Augmentin", "amoxicillina"), True), ("penicilline", M("Augmentin"), True), ("Penicillina", M("Zimox", "Amoxicillina triidrato"), True),
    ("FANS", M("Oki"), True), ("antinfiammatori", M("Brufen", "ibuprofene"), True), ("antiinfiammatori", M("x", "naproxene"), True), ("anti-infiammatori", M("Voltaren"), True),
    ("aspirina", M("Generico", "acido acetilsalicilico"), True), ("Oki", M("Ketoprofene EG", "ketoprofene"), True), ("cortisone", M("Bentelan"), True), ("cortisone", M("Deltacortene", "prednisone"), True),
    ("cefalosporine", M("Rocefin"), True), ("macrolidi", M("Zitromax"), True), ("chinolonici", M("Ciproxin"), True), ("sulfamidici", M("Bactrim"), True), ("ACE inibitori", M("Triatec", "ramipril"), True),
    ("betabloccanti", M("Congescor", "bisoprololo"), True), ("betabloccanti", M("Inderal", "propranololo"), True), ("betabloccanti", M("Seloken", "metoprololo"), True), ("statine", M("Torvast", "atorvastatina"), True),
    ("benzodiazepine", M("Xanax", "alprazolam"), True), ("sulfamidici", M("x", "cotrimossazolo"), True), ("cortisonici", M("x", "desametasone"), True), ("cortisonici", M("x", "mometasone"), True), ("cortisonici", M("x", "beclometasone"), True),
    ("cortisonici", M("x", "fluticasone"), True), ("penicilline", M("Tachipirina", "paracetamolo"), False), ("FANS", M("Tachipirina"), False), ("aspirina", M("Brufen", "ibuprofene"), False), ("asa", M("Azilect", "rasagilina"), False),
    ("antinfiammatori steroidei", M("Oki"), False), ("penicilline", M("Rocefin"), False), ("ace-inibitori", M("Aprile sciroppo"), False), ("paracetamolo", M("Tachipirina"), True), ("ibuprofene", M("Moment"), True), ("ibuprofene", M("Momendol"), False)]:
    v(bool(T(termine, med)) == atteso, f"{termine} / {med['nome']} {med['principio']} → {'avviso' if atteso else 'niente'}")
f = {"allergie": {"p0": ["Penicillina", "lattosio"]}}
v([r["tipo"] for r in g["fe_lista"](f, "p0")] == ["allergia", "allergia"], "le allergie già scritte restano nella lista")
im = Image.new("RGBA", (300, 200), (200, 30, 30, 255)); b = io.BytesIO(); im.save(b, "WEBP"); uri = "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()
g["fe_metti"](f, "p0", {"nome": "Ibuprofene", "tipo": "controindicazione", "motivo": "gastrite", "chi": "medico di base", "foto": uri})
v(f["allergie"]["p0"] == ["Penicillina", "lattosio"] and len(g["fe_lista"](f, "p0")) == 3, "la controindicazione si aggiunge e non finisce fra le allergie")
r = g["fe_lista"](f, "p0")[0]; g["fe_metti"](f, "p0", {"nome": "Penicilline", "tipo": "allergia", "motivo": "orticaria", "chi": "", "foto": ""}, r["id"])
v(sorted(f["allergie"]["p0"]) == ["Penicilline", "lattosio"], "correggere un'allergia vecchia la rinomina, senza doppioni")
r = next(x for x in g["fe_lista"](f, "p0") if x["nome"] == "Ibuprofene"); g["fe_metti"](f, "p0", {**{k: r[k] for k in ("nome", "motivo", "chi", "foto")}, "tipo": "intolleranza"}, r["id"])
v("Ibuprofene" in f["allergie"]["p0"] and not g["fe_controindicazioni"](f, "p0"), "cambio di tipo: passa fra allergie e intolleranze")
r = next(x for x in g["fe_lista"](f, "p0") if x["nome"] == "Ibuprofene"); g["fe_metti"](f, "p0", {**{k: r[k] for k in ("nome", "motivo", "chi", "foto")}, "tipo": "controindicazione"}, r["id"])
g["fe_metti"](f, "p0", {"nome": "ibuprofene", "tipo": "controindicazione", "motivo": "", "chi": "", "foto": ""})
x = [y for y in g["fe_lista"](f, "p0") if y["nome"].lower() == "ibuprofene"]
v(len(x) == 1 and x[0]["foto"] == uri and x[0]["motivo"] == "gastrite", "riscriverlo non lo raddoppia e non perde foto e motivo")
c = g["_fa_conflitti"](f, "p0", M("Augmentin")); v(len(c) == 1 and "orticaria" in c[0] and "famiglia: penicilline" in c[0], f"frase dell'avviso: {c}")
g["fe_togli"](f, "p0", next(y["id"] for y in g["fe_lista"](f, "p0") if y["nome"] == "lattosio")); v("lattosio" not in f["allergie"]["p0"], "si toglie anche un'allergia scritta prima")
# PDF: prendo da salute_plus.py solo le funzioni che servono
src = open("salute_plus.py", encoding="utf-8").read()
h = {"io": io, "re": re, "base64": base64, "Image": Image, "html": html, "_sp_e": lambda x: html.escape(str(x or ""), quote=True)}
for nome in ("sp_html_evitare", "sp_pdf_da_html"):
    exec(re.search(rf"^def {nome}\(.*?(?=^\S)", src, re.S | re.M).group(0), h)
pdf = h["sp_pdf_da_html"]("<html><body><h1>Scheda</h1>" + h["sp_html_evitare"]({"evitare_voci": g["fe_lista"](f, "p0")}) + "</body></html>")
import pymupdf
d = pymupdf.open(stream=pdf, filetype="pdf"); testo = " ".join(d[0].get_text().split());
v(all(p in testo for p in ("Penicilline", "ibuprofene", "gastrite", "medico di base", "Controindicazione")), "il PDF riporta l'elenco"); v(len(d[0].get_images()) == 1, "il PDF riporta la foto")
print(f"{ok}/{tot}"); sys.exit(ok != tot)
