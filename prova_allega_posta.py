"""Prova di «🔗 Allega a una fattura già inserita» dalla Posta in arrivo (17/12/2026: se il file era già stato aperto una volta, il pulsante non faceva niente).
Uso: avviare l'app con dati finti (secrets: admin_password = "prova-segreta-123"):
  DISPENSA_DATI=/tmp/dati VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599
fare un accesso (crea dispense/admin.json), poi: python3 prova_allega_posta.py /tmp/dati   (Playwright, serve reportlab)."""
import sys, os, io, json, base64
from playwright.sync_api import sync_playwright
D = sys.argv[1] if len(sys.argv) > 1 else "/tmp/dati"
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
def prepara():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO(); c = canvas.Canvas(buf); c.drawString(72, 750, "Condominio Baveno 23 - sollecito pagamento riscaldamento 2025-2026"); c.save(); pdf = buf.getvalue()
    a = json.load(open(f"{D}/dispense/admin.json"))
    a["casa"] = {"beni": [], "manutenzioni": [], "documenti": [{"id": "fatt1", "titolo": "Riscaldamento 2025-2026", "tipo": "Bolletta o fattura", "argomento": "Condominio",
                                                                "ente": "Condominio Baveno 23", "importo": "120.00", "data_doc": "2026-10-01", "numero_doc": "77"}]}
    json.dump(a, open(f"{D}/dispense/admin.json", "w"))
    os.makedirs(f"{D}/posta", exist_ok=True); os.makedirs(f"{D}/documenti/admin", exist_ok=True)
    json.dump({"nome": "Sollecito.pdf", "mime": "application/pdf", "b64": base64.b64encode(pdf).decode()}, open(f"{D}/documenti/admin/fileps1.json", "w"))
    json.dump({"items": [{"id": "po1", "file_id": "fileps1", "nome": "Sollecito.pdf", "mime": "application/pdf", "dimensione": len(pdf), "da": "Condominio", "oggetto": "sollecito",
                          "data_mail": "2026-12-05T10:00:00"}]}, open(f"{D}/posta/admin.json", "w"))
def btn(pg, nome):
    pg.locator(f"button:has-text(\"{nome}\") >> visible=true").first.click(force=True)
def dialog(pg):
    return pg.locator("[role=dialog] >> visible=true")
def apri_documenti(p, b):
    ctx = b.new_context(**p.devices["Pixel 7"], locale="it-IT"); pg = ctx.new_page()
    pg.goto("http://localhost:8599/"); pg.locator("input[type=password]").first.wait_for(timeout=90000)
    pg.locator("input[type=password]").first.fill("prova-segreta-123"); pg.locator("input[type=password]").first.press("Enter"); pg.wait_for_timeout(12000)
    pg.get_by_text("Casa", exact=True).first.click(force=True); pg.wait_for_timeout(10000)
    pg.get_by_role("tab", name="📚 Documenti").click(); pg.wait_for_timeout(8000)
    pg.locator("summary:has-text('Posta in arrivo')").first.click(force=True); pg.wait_for_timeout(3000)
    return pg
def allega_e_controlla(pg, tag):
    v(dialog(pg).get_by_text("Allega a una fattura già inserita").count() > 0, tag + "nella finestra c'è la ricerca della fattura")
    v(dialog(pg).get_by_text("Condominio Baveno 23").count() > 0, tag + "si vede la fattura del condominio")
    dialog(pg).get_by_text("Condominio Baveno 23").first.click(force=True); pg.wait_for_timeout(3000)
    dialog(pg).get_by_role("button", name="✅ Allega come ricevuta di pagamento").click(force=True); pg.wait_for_timeout(12000)
    a = json.load(open(f"{D}/dispense/admin.json"))
    v(any(d.get("collegato_a") == "fatt1" and d.get("tipo") == "Ricevuta di pagamento" for d in a["casa"]["documenti"]), tag + "il file è salvato come ricevuta di quella fattura")
    v(not json.load(open(f"{D}/posta/admin.json")).get("items"), tag + "e non è più nella posta in arrivo")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    # 1) il caso di Leo: file già aperto una volta (finestra chiusa), poi «🔗 Allega…» dalla posta
    prepara(); pg = apri_documenti(p, b)
    btn(pg, "📖 Leggi e archivia"); pg.wait_for_timeout(12000)
    v(dialog(pg).count() > 0, "«Leggi e archivia» apre la finestra")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(3000)
    btn(pg, "🔗 Allega a una fattura già inserita"); pg.wait_for_timeout(12000)
    v(dialog(pg).count() > 0, "[già aperto] «Allega a una fattura già inserita» riapre la finestra")
    allega_e_controlla(pg, "[già aperto] ")
    pg.context.close()
    # 2) dentro la finestra: «🔗 Allega…» non deve chiudere la finestra
    prepara(); pg = apri_documenti(p, b)
    btn(pg, "📖 Leggi e archivia"); pg.wait_for_timeout(12000)
    if dialog(pg).locator("button:has-text('🔗 Allega a una fattura già inserita')").count():
        dialog(pg).locator("button:has-text('🔗 Allega a una fattura già inserita')").first.click(force=True); pg.wait_for_timeout(8000)
    v(dialog(pg).count() > 0, "[dentro la finestra] la finestra resta aperta")
    allega_e_controlla(pg, "[dentro la finestra] ")
    b.close()
print(f"{ok}/{tot}")
