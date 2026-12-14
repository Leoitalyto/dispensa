"""Prova di Radio Orbe in «🎵 Utilità musicali» (utilita.py): voce nell'elenco, immagini, link e bugiardino in italiano.
Uso: python3 prova_radio_orbe.py (serve streamlit installato)."""
import os
src = open("utilita.py", encoding="utf-8").read()
exec(compile(src[:src.index("def _cartella_ut")], "utilita.py", "exec"))
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
u = next((x for x in UTILITA if x["id"] == "orbe"), None)
v(u is not None, "voce Radio Orbe presente")
v(u["link"] == "https://orberadio.com/" and not u.get("installa"), "si apre il sito orberadio.com")
v(all(os.path.exists(u[k]) for k in ("play", "targa")), "immagini (antenna in alto, scritta in basso) presenti")
v(u["targa_proporzioni"] == "600/422", "proporzioni della targa uguali all'immagine")
v("gratuita" in u["bugiardino"] and "Gratis, senza pubblicità" in u["bugiardino"], "bugiardino in italiano")
v(UTILITA[-1]["id"] == "orbe" and len(UTILITA) == 4, "quattro voci, Radio Orbe per ultima")
print(f"{ok}/{tot}")
