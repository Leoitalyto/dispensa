"""Prova di GPT-6.3 Astra (OpenAI) fra i servizi dell'IA (18/12/2026): chiave, ordine, riservato a chi sceglie l'amministratore, formato della richiesta.
Nessuna chiamata vera. python3 prova_openai_astra.py [cartella dei moduli]"""
import os, sys, types
cart = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
SEGRETI, SESS = {}, {}
st_finto = types.ModuleType("streamlit")
st_finto.cache_resource = st_finto.cache_data = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
st_finto.secrets, st_finto.session_state = SEGRETI, SESS
sys.modules["streamlit"] = st_finto
g = {"__name__": "vitamemo"}
exec(compile(open(os.path.join(cart, "ia_lettura.py"), encoding="utf-8").read(), "ia_lettura", "exec"), g)
g["_il_elenco_modelli"] = lambda prov, imp: []
g["il_permessi"] = lambda: {"openai": ["u2"]}
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
v("openai" not in g["il_disponibili"](), "senza OPENAI_API_KEY non c'è")
SEGRETI["OPENAI_API_KEY"] = "sk-prova"; SEGRETI["GROQ_API_KEY"] = "gk"
SESS["sess"] = {"uid": "u1"}
v(g["il_disponibili"]() == ["groq"], "con la chiave, chi non è stato scelto non lo usa (costa)")
SESS["sess"] = {"uid": "u2"}
v(g["il_disponibili"]() == ["openai", "groq"], "chi è stato scelto lo usa, per secondo dopo DeepSeek nella lettura dei documenti")
SESS["sess"] = {"uid": "u9", "admin": True}
v(g["il_disponibili"](g["IL_ORDINE_TESTO"]) == ["groq", "openai"], "l'amministratore sempre; per il solo testo è l'ultimo (i gratuiti prima)")
corpi = []
class R:
    status_code = 200
    def json(self): return {"choices": [{"message": {"content": "OK"}}]}
def post(url, headers=None, json=None, timeout=None):
    corpi.append((url, headers, json)); return R()
g["_il_req"].post = post
r, e = g["il_chiama"]("openai", "istr", "Scrivi OK", immagini=[b"\xff\xd8\xff"], max_tokens=500)
u, h, c = corpi[0]
v(r == "OK" and u == "https://api.openai.com/v1/chat/completions" and h["Authorization"] == "Bearer sk-prova", "chiamata a OpenAI con la chiave")
v(c["model"] == "gpt-6.3-astra" and "max_completion_tokens" in c and "max_tokens" not in c and "temperature" not in c and c["reasoning_effort"] == "low",
  "modello gpt-6.3-astra, max_completion_tokens, senza temperature")
v(c["messages"][1]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,"), "le immagini dei documenti arrivano")
v("openai" in g["_IL_GUIDE"] and "openai" in g["IL_RISERVATI"], "guida per la chiave e servizio riservato")
print(f"\n{ok}/{tot} prove superate"); sys.exit(0 if ok == tot else 1)
