"""Prova del 27/12/2026: gli importi scritti all'italiana dalla lettura con l'IA («1.234,56 €») non rompono più «Le tue buste paga».
Uso: python3 prova_importi_buste.py dati → scrive i dati finti in /tmp/dati_buste; poi avviare l'app:
  DISPENSA_DATI=/tmp/dati_buste VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599   (secrets: admin_password = "prova-segreta-123")
e infine: python3 prova_importi_buste.py (Playwright)."""
import ast, json, os, re, shutil, sys, time
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
D = "/tmp/dati_buste"
def busta(i, mese, netto, lordo, **k):
    return {"id": f"b{i}", "tipo": "Busta paga", "argomento": "Buste paga", "titolo": f"Busta {mese}", "ente": "Ditta finta", "competenza": mese, "mensilita": "Mensile", "netto": netto, "lordo": lordo,
            "trattenute": "", "voci": [], "file": {}, **k}
if sys.argv[1:] == ["dati"]:
    shutil.rmtree(D, ignore_errors=True)
    for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"{D}/{d}")
    json.dump({"articoli": [], "versione": 1}, open(f"{D}/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open(f"{D}/utenti.json", "w"))
    buste = [busta(1, "2026-09", "1000.00", "1500.00"), busta(2, "2026-10", "1.234,56", "1800,00"), busta(3, "2026-11", "1100,50", "1.700,00 €", voci=[{"descrizione": "Premio", "importo": "50,00"}]),
             busta(4, "2026-08", "non leggibile", "")]
    json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [], "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": []},
               "casa": {"beni": [], "manutenzioni": [], "documenti": buste}, "auto": {"veicoli": []}}, open(f"{D}/dispense/admin.json", "w"))
    sys.exit()
# 1. le funzioni
qui = os.path.dirname(os.path.abspath(__file__))
def prendi(file, nomi, g):
    for n in ast.parse(open(os.path.join(qui, file), encoding="utf-8").read()).body:
        if (isinstance(n, ast.FunctionDef) and n.name in nomi) or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in nomi):
            exec(compile(ast.Module([n], []), file, "exec"), g)
g = {"re": re, "LU_SEZIONI": {"lavoro": {"campi": {"netto": "Netto", "ente": "Ente"}}}}
prendi("casa.py", {"CA_CAMPI_IMPORTO", "ca_num", "ca_importi_sani"}, g); prendi("lettore_unico.py", {"_lu_valore", "lu_cambi"}, g)
for t, atteso in (("1.234,56", 1234.56), ("1234,56 €", 1234.56), ("€ 87.35", 87.35), ("1,234.56", 1234.56), ("1.450", 1450), ("1234.56", 1234.56), ("-12,5", -12.5), ("0.500", 0.5), (99.9, 99.9), ("boh", None), ("", None), (None, None)):
    v(g["ca_num"](t) == atteso, f"{t!r} → {atteso}")
x = [{"netto": "1.234,56 €", "lordo": "1500.00", "importo": "da vedere"}]; g["ca_importi_sani"](x)
v(x == [{"netto": "1234.56", "lordo": "1500.00", "importo": "da vedere"}], "gli importi si sistemano, il resto non si tocca")
c = lambda prima, letto: g["lu_cambi"]("lavoro", {"netto": prima, "ente": "A"}, {"campi": {"netto": letto}})
v(c("1234.56", "1.234,56") == {}, "stesso importo scritto in modo diverso: nessuna proposta"); v("netto" in c("1000.00", "1.234,56"), "importo diverso: proposta")
v(c("1000.00", "non indicato") == {}, "una lettura che non è un numero non si propone")
# 2. l'app
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    pg = b.new_context(**p.devices["Pixel 7"], locale="it-IT").new_page(); pg.goto(os.environ.get("VM_PROVA_URL", "http://localhost:8599/"))
    pw = pg.locator("input[type=password]").first; pw.wait_for(timeout=90000); pw.fill("prova-segreta-123"); pw.press("Enter"); pg.wait_for_timeout(15000)
    pg.get_by_role("button", name="Lavoro").first.click(force=True); pg.wait_for_timeout(8000)
    pg.get_by_text("💶 Buste paga").first.click(force=True); pg.wait_for_timeout(8000)
    testo = pg.inner_text("body")
    v("Le tue buste paga (4)" in testo, "elenco delle buste paga")
    v(pg.locator("[data-testid=stException]").count() == 0, "nessun errore nella pagina")
    v("3.385,06" in testo, "netto ricevuto dell'anno = 1.000,00 + 1.234,56 + 1.100,50 + 50,00")
    if "2026 · 4 buste" in testo:
        pg.get_by_text("2026 · 4 buste").first.click(force=True); pg.wait_for_timeout(3000)
        testo = pg.inner_text("body")
        v("€ 1.234,56" in testo and "€ 1.700,00" in testo, "gli importi si vedono giusti nelle schede")
    pg.get_by_text("Le tue buste paga (4)").first.scroll_into_view_if_needed(); pg.screenshot(path=os.environ.get("VM_PROVA_FOTO", "/tmp/buste.png"), scale="css")
    b.close()
print(f"{ok}/{tot}")
