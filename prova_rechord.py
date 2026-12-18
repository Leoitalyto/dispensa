"""Prova di ReChord in «🎵 Utilità musicali» (utilita.py): scelta dell'APK giusto dall'ultima versione pubblicata, voce nell'elenco, immagini.
Uso: python3 prova_rechord.py (serve streamlit installato)."""
import os, sys, types
src = open("utilita.py", encoding="utf-8").read()
exec(compile(src[:src.index("@st.dialog(\"🎵 ReChord\"")], "utilita.py", "exec"))
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
class R:
    def __init__(s, code, d): s.status_code, s._d = code, d
    def json(s): return s._d
def finto(code, nomi):
    m = types.ModuleType("requests")
    m.get = lambda *a, **k: R(code, {"tag_name": "v1.9.3", "assets": [{"name": n, "browser_download_url": "https://x/" + n} for n in nomi]})
    sys.modules["requests"] = m; _rc_ultima_versione.clear()
finto(200, ["ReChord-v1.9.3_arm64-v8a.apk", "ReChord-v1.9.3.apk", "ReChord-v1.9.3_x86_64.apk", "SHA256SUMS.txt"])
v(_rc_ultima_versione() == ("v1.9.3", "https://x/ReChord-v1.9.3.apk"), "sceglie l'APK universale")
finto(200, ["ReChord-v1.9.3_armeabi-v7a.apk", "ReChord-v1.9.3_arm64-v8a.apk"])
v(_rc_ultima_versione()[1] == "https://x/ReChord-v1.9.3_arm64-v8a.apk", "senza universale → arm64")
finto(403, [])
v(_rc_ultima_versione() == (None, None), "GitHub non risponde → pagina ufficiale")
u = next(x for x in UTILITA if x["id"] == "rechord")
v(u.get("installa") and all(os.path.exists(u[k]) for k in ("play", "targa")), "voce ReChord con immagini")
v("GPL-3.0" in u["bugiardino"] and "BitChord" in u["bugiardino"], "licenza e autori citati")
v(RC_APRI.startswith("intent://#Intent;") and "package=com.music.rechord;" in RC_APRI and "browser_fallback_url" in RC_APRI, "«Apri ReChord» apre l'app Android")
v("href='{RC_APRI}' target='_top'" in src and "rc_apri_app_js()" in src, "«Apri ReChord» aperto dalla pagina principale (dentro la finestra di Streamlit Cloud: faccina triste)")
v("com.rechord.preview" in src and "Esporta dati" in src, "spiega come passare da ReChord Preview alla versione che si aggiorna")
print(f"{ok}/{tot}")
