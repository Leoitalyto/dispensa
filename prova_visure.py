"""Prova di «📜 Visure catastali» in Casa → Amministrazione (casa_visure.py), con AppTest e dati finti.
Prima: copiare il codice in /tmp/prod_sim (cp -r . /tmp/prod_sim). Poi: python3 prova_visure.py"""
import os, json, shutil, base64
os.environ["DISPENSA_DATI"] = "/tmp/integ_vcs/dati"
from streamlit.testing.v1 import AppTest
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)
PDF = b"%PDF-1.4\n% visura finta\n"
VISURA = {"id": "vs1", "titolo": "Visura appartamento", "immobile": "Foglio 12, Particella 345, Sub 6", "data": "2026-11-30", "note": "per il notaio",
          "aggiunta_il": "2026-12-17", "file": [{"id": "fvis1", "nome": "visura.pdf", "mime": "application/pdf", "sha": "x"}]}
def prepara():
    shutil.rmtree("/tmp/integ_vcs/dati", ignore_errors=True)
    for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"/tmp/integ_vcs/dati/{d}")
    json.dump({"articoli": [], "versione": 1}, open("/tmp/integ_vcs/dati/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open("/tmp/integ_vcs/dati/utenti.json", "w"))
    casa = {"beni": [], "manutenzioni": [], "documenti": [], "visure": [VISURA]}
    json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [], "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": []}, "casa": casa, "auto": {"veicoli": []}}, open("/tmp/integ_vcs/dati/dispense/admin.json", "w"))
def dati(): return json.load(open("/tmp/integ_vcs/dati/dispense/admin.json"))["casa"]
CODICE = """
import streamlit as st, json, base64
src = open("/tmp/prod_sim/app_dispensa.py", encoding="utf-8").read(); g = globals(); g["__file__"] = "/tmp/prod_sim/app_dispensa.py"
exec(compile(src[:src.index('try:\\n    for _nome in ("voci_libere.py", "parte3.py"')], "x", "exec"), g)
st.session_state["sess"] = {"uid": "admin", "nome": "Leonardo", "admin": True, "h": ""}; st.session_state["percorso"] = "dispense/admin.json"
st.cache_data.clear()
_sc_scrivi_file("fvis1", "visura.pdf", "application/pdf", base64.b64encode(b"%PDF-1.4\\n% visura finta\\n").decode())
class _Up:
    def __init__(s, n, b): s.name, s._b = n, b
    def getvalue(s): return s._b
refs = _fa_salva_files([_Up("A.pdf", b"%PDF a"), _Up("B.pdf", b"%PDF b")])
st.session_state["_n1"] = json.dumps([len(vcs_nuove(refs)), len(vcs_nuove(refs, insieme=True)), vcs_nuove(refs, insieme=True)[0]["titolo"], [x["titolo"] for x in vcs_nuove(refs, "Casa")]])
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
v(not at.exception, "Amministrazione si apre senza errori " + str([str(e.value)[:300] for e in at.exception]))
v(any(b.key == "amm_b_visure" and "Visure catastali" in b.label for b in at.button), "c'è il pulsante «📜 Visure catastali» insieme agli altri")
n1 = json.loads(at.session_state["_n1"])
v(n1[0] == 2 and n1[1] == 1 and n1[2] == "A" and n1[3] == ["Casa · A", "Casa · B"], "due file → due visure, oppure una sola con tutte e due le pagine " + str(n1))
at.button(key="amm_b_visure").click().run()
v(not at.exception, "la schermata Visure si apre senza errori " + str([str(e.value)[:300] for e in at.exception]))
md = " ".join(m.value for m in at.markdown)
v("Visura appartamento" in md and "Particella 345" in md and "30/11/2026" in md, "la visura si vede con immobile e data")
v(any(b.key == "vcs_nuova" for b in at.button), "c'è «➕ Aggiungi visure (una o più)»")
at.button(key="vcs_nuova").click().run()
v(not at.exception and any(t.key == "vcs_new_t" for t in at.text_input), "la finestra «Aggiungi» si apre " + str([str(e.value)[:300] for e in at.exception]))
at.button(key="vcs_annulla").click().run()
at.button(key="vcs_mod_vs1").click().run()
at.text_input(key="vcs_mod_vs1_t").set_value("Visura box").run()
at.button(key="vcs_mod_vs1_ok").click().run()
v(dati()["visure"][0]["titolo"] == "Visura box" and dati()["visure"][0]["file"], "«Modifica» salva il titolo e tiene il file")
at.button(key="vcs_el_vs1").click().run()
at.button(key="amm_el_si_vs1").click().run()
v(not dati().get("visure"), "«Elimina» toglie la visura")
print(f"\n{ok}/{tot} prove riuscite")
