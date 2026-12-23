"""Prova di «Condividi VitaMemo» (condividi_app.py e guida_agg_v2312.py): link giusti nelle 8 lingue, niente dati personali, pulsante al posto giusto nella Home.
Uso: python3 prova_condividi.py (serve streamlit installato)."""
from urllib.parse import parse_qs, urlsplit
exec(compile(open("condividi_app.py", encoding="utf-8").read(), "condividi_app.py", "exec"))
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
v(set(CDV_TESTI) == {"it", "en", "es", "fr", "de", "pt", "ro", "ar"} and all(len(x) == 8 and all(x) for x in CDV_TESTI.values()), "testi completi nelle 8 lingue")
v(CDV_LINK.startswith("https://") and "?" not in CDV_LINK, "indirizzo pulito, senza dati della sessione")
for lg in CDV_TESTI:
    d = {k: {a: b[0] for a, b in parse_qs(urlsplit(u).query).items()} for k, _n, u in cdv_collegamenti(lg)}
    inv = CDV_TESTI[lg][7]
    v(list(d) == ["whatsapp", "facebook", "email", "telegram", "x"] and d["whatsapp"]["text"] == inv + "\n" + CDV_LINK and d["facebook"] == {"u": CDV_LINK}
      and d["email"] == {"subject": CDV_TESTI[lg][6], "body": inv + "\r\n" + CDV_LINK} and d["telegram"] == {"url": CDV_LINK, "text": inv} and d["x"] == {"text": inv, "url": CDV_LINK}, "link " + lg)
home = open("vitamemo.py", encoding="utf-8").read()
home = home[home.index("def vm_schermata_home"):]
v(home.index("vm-ciao") < home.index("cdv_pulsante_home()") < home.index("    _vm_riepilogo(sc)"), "il pulsante sta sotto «Ciao…» e prima di «Dov'è l'auto»")
g = {"cdv_pulsante_home": 1, "GA_SCHEDE": {}, "GA_DOVE": {}, "GA_NOVITA": [], "_ga_applica": lambda: None, "tr": {}}
g["ga_traduci"] = lambda lg, s, n: g["tr"].__setitem__(lg, (s, n))
exec(compile(open("guida_agg_v2312.py", encoding="utf-8").read(), "guida_agg_v2312.py", "exec"), g)
v("x_condividi" in g["GA_SCHEDE"] and len(g["GA_NOVITA"]) == 1 and len(g["tr"]) == 7, "guida e novità nelle 8 lingue")
print(f"{ok}/{tot}")
