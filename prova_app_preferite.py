"""Prova dei link di «⭐ App preferite» (app_preferite.py): pulizia dei parametri di tracciamento e apertura in italiano.
Uso: python3 prova_app_preferite.py (serve streamlit installato)."""
src = open("app_preferite.py", encoding="utf-8").read()
exec(compile(src[:src.index("def _apf_elenco")], "app_preferite.py", "exec"))
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
T = "_x_tr_tl=it"
v(apf_pulisci("https://pdfgrapa.com/?fbclid=Iwb21&utm_source=fb&a=1") == "https://pdfgrapa.com/?a=1", "toglie fbclid e utm_")
v(apf_link_italiano("https://pdfgrapa.com/?fbclid=x").startswith("https://pdfgrapa-com.translate.goog/") and T in apf_link_italiano("https://pdfgrapa.com/"), "sito solo straniero → Google Traduttore")
v(apf_link_italiano("www.ilovepdf.com/it") == "https://www.ilovepdf.com/it", "sito con /it → aperto così, https aggiunto")
v(apf_link_italiano("https://www.google.com/maps") == "https://www.google.com/maps?hl=it", "Google → hl=it")
v(apf_link_italiano("https://www.ansa.it/") == "https://www.ansa.it/", "sito .it → aperto così")
v(apf_traduttore("https://my-site.example.org/a?b=1").startswith("https://my--site-example-org.translate.goog/a?b=1&"), "trattini e punti nel nome del sito")
v("hl=it" in apf_link_italiano("https://x.com", "hl") and apf_link_italiano("https://x.com/", "gia_it") == "https://x.com/", "scelte manuali")
v(APF_INIZIALI[0]["url"] == "https://pdfgrapa.com/" and APF_INIZIALI[0]["descrizione"], "prima voce: PDFGrapa senza fbclid, con descrizione")
print(f"{ok}/{tot}")
