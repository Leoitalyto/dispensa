"""Prova della CLASSIFICAZIONE dei documenti di Casa (17/12/2026): verbale di assemblea, SORIS → TARI, Condominio, Poste → Telefono e Internet,
«📂 Sposta in…» con la regola che si ricorda, domanda «🤔 Dove lo metto?» quando non è sicuro. Solo funzioni, senza Streamlit.
python3 prova_classificazione_documenti.py [cartella dei moduli]"""
import sys, os, types
cart = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
st_finto = types.ModuleType("streamlit")
st_finto.cache_resource = st_finto.cache_data = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
sys.modules["streamlit"] = st_finto
g = {"__name__": "casa"}
src = open(os.path.join(cart, "casa.py"), encoding="utf-8").read()
src = src[:src.index("SEZIONI_NAV")].rsplit("\n", 1)[0]                 # solo le funzioni (la pagina ha bisogno dell'app intera)
exec(compile(src, "casa", "exec"), g)
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t)

VERBALE = """VERBALE DI ASSEMBLEA
Straordinaria
(C.c., art. 1136)
- Condominio VIA ROSSI 13 -
Verbale di assemblea
Oggi 14/12/2026 alle ore 18.30, Studio Bianchi VIA VERDI 21 TORINO, si è radunata in seconda convocazione, l'Assemblea dei condomini dello stabile
Ordine del Giorno
1. Lavori di manutenzione straordinaria: esame preventivi appalto ditta - riparto spesa rate - inizio lavori
Essendo intervenuti nr. 8 condòmini su un totale di nr. 24 convocati, per complessivi millesimi 397, NON si può procedere"""
r = g["ca_riconosci"]("verbale.pdf", "application/pdf", b"", VERBALE, {})
c_ = {k: x["valore"] for k, x in r["campi"].items()}
v(c_.get("tipo") == "Verbale o convocazione di assemblea", "il verbale di assemblea NON è una fattura: tipo «Verbale o convocazione di assemblea»")
v(c_.get("argomento") == "Condominio" and c_.get("ente", "").startswith("Condominio VIA ROSSI 13") and c_.get("data_doc") == "2026-12-14", "argomento Condominio, ente «Condominio VIA ROSSI 13», data 14/12/2026")
v(not g["ca_posto_dubbio"](r["campi"]), "per il verbale non serve chiedere: è sicuro")

P = g["ca_posto_da_ente"]
v(P("SORIS S.p.A.")[0] == "Rifiuti (TARI)", "SORIS S.p.A. → Rifiuti (TARI)")
v(P("CONDOMINIO VIA GAGLIANICO 13")[0] == "Condominio", "«CONDOMINIO VIA …» → Condominio")
v(P("Amministrazione Stabili di Luciano Matera & c. sas")[0] == "Condominio", "«Amministrazione Stabili di …» → Condominio")
v(P("Poste Italiane S.p.A.")[0] == "Telefono e Internet" and P("PosteMobile")[0] == "Telefono e Internet", "Poste Italiane / PosteMobile → Telefono e Internet")
v(P("Rossi Mario")[0] == "", "un ente sconosciuto non va da nessuna parte da solo")
v(P("Poste Italiane S.p.A.", {"poste italiane": "Altro"}) == ("Altro", "regola tua"), "la regola insegnata da te vince su quella dell'app")
v(g["ca_chiave_ente"]("SORIS S.p.A.") == g["ca_chiave_ente"]("Soris spa") == "soris", "«SORIS S.p.A.» e «Soris spa» sono lo stesso ente")

A = g["_ca_argomento_di"]
v(A({"argomento": "Altro", "ente": "SORIS S.p.A.", "tipo": "Ricevuta di pagamento"}) == "Rifiuti (TARI)", "i documenti SORIS già archiviati in «Altro» ora stanno nella TARI")
v(A({"argomento": "Altro", "ente": "Poste Italiane S.p.A."}) == "Telefono e Internet", "quelli di Poste in Telefono e Internet")
v(A({"argomento": "Altro", "ente": "CONDOMINIO VIA GAGLIANICO 13"}) == "Condominio", "quello del condominio in Condominio")
v(A({"argomento": "Altro", "ente": "SORIS S.p.A.", "posto_scelto": "si"}) == "Altro", "ma se l'hai messo TU in «Altro», resta lì")
v(A({"argomento": "Luce", "ente": "SORIS S.p.A."}) == "Luce", "un argomento già deciso non si tocca")

# dubbio e domanda
dub = {"tipo": {"valore": "Bolletta o fattura", "affidabilita": "media"}, "argomento": {"valore": "Altro", "affidabilita": "bassa"}, "ente": {"valore": "Ditta Sconosciuta", "affidabilita": "media"}}
v(g["ca_posto_dubbio"](dub), "argomento «Altro» poco sicuro → l'app chiede «🤔 Dove lo metto?»")
g["ca_sistema_posto"](dub, {}, "Testo senza nessun importo")
v(dub["tipo"]["affidabilita"] == "bassa", "«Bolletta o fattura» senza nessun importo diventa poco sicura (si chiede)")
reg = {"tipo": {"valore": "Ricevuta di pagamento", "affidabilita": "alta"}, "argomento": {"valore": "Altro", "affidabilita": "bassa"}, "ente": {"valore": "SORIS S.p.A.", "affidabilita": "media"}, "importo": {"valore": "120.00"}}
g["ca_sistema_posto"](reg, {}, "")
v(reg["argomento"]["valore"] == "Rifiuti (TARI)" and not g["ca_posto_dubbio"](reg), "un pagamento SORIS nuovo va da solo nella TARI, senza chiedere")
reg2 = {"tipo": {"valore": "Bolletta o fattura", "affidabilita": "alta"}, "argomento": {"valore": "Luce", "affidabilita": "alta"}, "ente": {"valore": "Ditta Rossi Srl", "affidabilita": "media"}, "importo": {"valore": "50.00"}}
g["ca_sistema_posto"](reg2, {"ditta rossi": "Interventi e riparazioni"}, "")
v(reg2["argomento"] == {"valore": "Interventi e riparazioni", "affidabilita": "alta", "fonte": "regola tua"}, "la regola insegnata da te vale per i documenti nuovi")

# sposta
c = {"documenti": [{"id": "a", "ente": "Poste Italiane S.p.A.", "argomento": "Altro"}, {"id": "b", "ente": "POSTE ITALIANE SPA", "argomento": "Altro"},
                   {"id": "r", "collegato_a": "b", "ente": "", "argomento": ""}, {"id": "z", "ente": "Enel Energia", "argomento": "Luce"},
                   {"id": "bp", "ente": "Poste Italiane", "tipo": "Busta paga", "argomento": "Buste paga"}]}
n = g["ca_sposta_documenti"](c, "a", "Assicurazioni", True, True)
by = {x["id"]: x for x in c["documenti"]}
v(n == 3 and by["a"]["argomento"] == by["b"]["argomento"] == by["r"]["argomento"] == "Assicurazioni", "«📂 Sposta» porta con sé gli altri documenti dello stesso ente e le loro ricevute")
v(by["z"]["argomento"] == "Luce" and by["bp"]["argomento"] == "Buste paga", "gli altri enti e le buste paga non si toccano")
v(c.get("posti_enti") == {"poste italiane": "Assicurazioni"} and by["a"]["posto_scelto"] == "si", "e la scelta si ricorda per i prossimi documenti")
n = g["ca_sposta_documenti"](c, "z", "Gas", False, False)
v(n == 1 and by["z"]["argomento"] == "Gas" and "enel energia" not in c["posti_enti"], "senza «tutti» e senza «ricorda»: si sposta solo quello")
v("Verbale o convocazione di assemblea" in g["CA_TIPI"] and "posto_scelto" in g["_CAMPI_DOC"], "il nuovo tipo e il campo «posto_scelto» esistono")

print(f"\n{ok}/{tot} prove superate")
sys.exit(0 if ok == tot else 1)
