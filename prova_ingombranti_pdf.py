"""Prova di «📄 Leggi un PDF con l'IA» in Casa → Amministrazione → Ritiro ingombranti (casa_ingombranti_pdf.py), con AppTest e un'IA FINTA (nessuna chiave vera).
Prima: copiare il codice in /tmp/prod_sim (cp -r . /tmp/prod_sim). Poi: python3 prova_ingombranti_pdf.py"""
import os, json, shutil
os.environ["DISPENSA_DATI"] = "/tmp/integ_igp/dati"
from streamlit.testing.v1 import AppTest
import fitz
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
def pdf_testo(righe):
    d = fitz.open(); p = d.new_page(); y = 60
    for r in righe:
        p.insert_text((50, y), r, fontsize=11); y += 18
    b = d.tobytes(); d.close(); return b
def pdf_scansione(righe):                                   # solo un'immagine, niente testo
    pix = fitz.open("pdf", pdf_testo(righe))[0].get_pixmap()
    d = fitz.open(); p = d.new_page(); p.insert_image(p.rect, stream=pix.tobytes("png")); b = d.tobytes(); d.close(); return b
RIGHE = ["RITIRO INGOMBRANTI A DOMICILIO - COMUNE DI PROVA", "Prenotazione al numero verde 800 123 456 dal lunedi al venerdi 8-14",
         "Ritiro gratuito, massimo 3 pezzi per volta", "Si ritirano: mobili, materassi, elettrodomestici", "Non si ritirano: calcinacci, pneumatici",
         "Gli oggetti vanno lasciati sul marciapiede entro le 6 del giorno di ritiro"] + [f"Riga di regolamento numero {i} con altre indicazioni utili." for i in range(12)]
open("/tmp/integ_igp_testo.pdf", "wb").write(pdf_testo(RIGHE)); open("/tmp/integ_igp_scan.pdf", "wb").write(pdf_scansione(RIGHE[:6]))
LETTURA = {"id": "ip1", "titolo": "Ritiro ingombranti Comune di Prova", "testo": "### 📞 Come prenotare\n- Numero verde **800 123 456**\n### 🚫 Cosa NON si ritira\n- calcinacci",
           "fonte": "Groq", "letto_il": "2026-12-11", "nome_file": "volantino.pdf",
           "dati": {"nome": "Comune di Prova - ingombranti", "telefono": "800 123 456", "come": "Telefonare al numero verde", "costo": "gratuito", "date": ["2099-01-15"]}}
def prepara():
    shutil.rmtree("/tmp/integ_igp/dati", ignore_errors=True)
    for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"/tmp/integ_igp/dati/{d}")
    json.dump({"articoli": [], "versione": 1}, open("/tmp/integ_igp/dati/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open("/tmp/integ_igp/dati/utenti.json", "w"))
    casa = {"beni": [], "manutenzioni": [], "documenti": [], "ingombranti_pdf": [LETTURA]}
    json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [], "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": []}, "casa": casa, "auto": {"veicoli": []}}, open("/tmp/integ_igp/dati/dispense/admin.json", "w"))
def dati(): return json.load(open("/tmp/integ_igp/dati/dispense/admin.json"))["casa"]
CODICE = """
import streamlit as st, json
src = open("/tmp/prod_sim/app_dispensa.py", encoding="utf-8").read(); g = globals(); g["__file__"] = "/tmp/prod_sim/app_dispensa.py"
exec(compile(src[:src.index('try:\\n    for _nome in ("voci_libere.py", "parte3.py"')], "x", "exec"), g)
st.session_state["sess"] = {"uid": "admin", "nome": "Leonardo", "admin": True, "h": ""}; st.session_state["percorso"] = "dispense/admin.json"
st.cache_data.clear()
# IA FINTA: ricorda cosa riceve
_viste = []
def il_disponibili(ordine=None): return ["groq", "gemini"]
def il_chiama(prov, istruzioni, testo, immagini=(), **k):
    _viste.append((prov, len(testo), len(immagini or [])))
    if prov == "groq":
        return "", "limite"                                  # il primo non risponde: si passa al secondo
    return ("### 📞 Come prenotare\\n- Numero verde **800 123 456**\\n### ✅ Cosa si ritira\\n- mobili, materassi\\n\\n---DATI---\\n"
            + json.dumps({"titolo": "Volantino ingombranti", "nome": "Comune di Prova", "telefono": "800 123 456", "date": ["2099-02-01"]})), ""
r1 = igp_leggi_pdf("v.pdf", open("/tmp/integ_igp_testo.pdf", "rb").read()); v1 = list(_viste); _viste.clear()
r2 = igp_leggi_pdf("s.pdf", open("/tmp/integ_igp_scan.pdf", "rb").read()); v2 = list(_viste)
st.session_state["_esiti"] = json.dumps({"r1": r1, "v1": v1, "r2": r2, "v2": v2})
def _dialog(titolo, **k):
    def deco(f):
        def apri():
            st.session_state["_dlg"] = f
            _aperta_ora.append(1)
            try:
                f()
            except BaseException as e:
                if type(e).__name__ == "RerunException":
                    st.session_state["_dlg"] = None
                raise
        return apri
    return deco
_aperta_ora = []
st.dialog = _dialog
c_reale = carica_dati(crea_archivio(), "dispense/admin.json").get("casa", {})
st.session_state["amm_vista"] = "ingombranti"
cv = ca_vista_casa(c_reale, "")
ca_amm_tab(cv)
f_aperta = st.session_state.get("_dlg")
if f_aperta and not _aperta_ora:
    try:
        f_aperta()
    except BaseException as e:
        if type(e).__name__ == "RerunException":
            st.session_state["_dlg"] = None
        raise
"""
prepara()
at = AppTest.from_string(CODICE, default_timeout=250); at.secrets["admin_password"] = "x"; at.run()
v(not at.exception, "la schermata Ritiro ingombranti si apre senza errori " + str([str(e.value)[:300] for e in at.exception]))
es = json.loads(at.session_state["_esiti"])
v(es["r1"].get("testo", "").startswith("### 📞") and es["r1"]["dati"].get("telefono") == "800 123 456", "PDF con testo: l'IA scrive il testo e i dati sono separati")
v([x[0] for x in es["v1"]] == ["groq", "gemini"] and all(x[2] == 0 for x in es["v1"]) and es["v1"][0][1] > 300, "PDF con testo: va all'IA il TESTO (niente immagini); se il primo servizio non risponde si passa al successivo")
v(es["r2"].get("scansione") is True and es["v2"] and es["v2"][-1][2] >= 1, "PDF scansionato: va all'IA come IMMAGINE")
v(es["r1"].get("fonte"), "si ricorda quale servizio ha letto: " + str(es["r1"].get("fonte")))
md = " ".join(m.value for m in at.markdown)
v("800 123 456" in md and "Cosa NON si ritira" in md, "il testo letto si vede nella pagina")
v(any(b.key == "igp_nuovo" for b in at.button), "c'è il pulsante «📄 Leggi un PDF con l'IA»")
v(any(b.key == "igp_srv_ip1" for b in at.button) and any(b.key == "igp_mod_ip1" for b in at.button), "ci sono «➕ Crea la scheda del servizio» e «✏️ Correggi il testo»")
at.button(key="igp_srv_ip1").click().run()
v(not at.exception, "«Crea la scheda» apre la finestra senza errori " + str([str(e.value)[:300] for e in at.exception]))
nomi = [t for t in at.text_input if t.key and t.key.startswith("amm_ig_pdf_") and t.key.endswith("_n")]
v(nomi and nomi[0].value == "Comune di Prova - ingombranti", "la scheda è già compilata con i dati del PDF")
k = nomi[0].key[:-2]
at.button(key=k + "_ok").click().run()
srv = dati().get("ingombranti", [])
v(len(srv) == 1 and srv[0]["telefono"] == "800 123 456" and "15/01/2099" in srv[0]["note"], "salvando, il servizio è creato (con telefono e date di ritiro nelle note)")
at.button(key="igp_mod_ip1").click().run()
at.text_area(key="igp_mod_ip1_x").set_value("### Testo corretto\n- prova").run()
at.button(key="igp_mod_ip1_ok").click().run()
v(dati()["ingombranti_pdf"][0]["testo"].startswith("### Testo corretto") and dati()["ingombranti_pdf"][0].get("corretto_a_mano"), "«Correggi il testo» salva il testo corretto")
print(f"\n{ok}/{tot} prove riuscite")
