"""Prova del 17/12/2026: un documento aperto (es. il codice fiscale) resta aperto se la pagina si ridisegna o riparte, e si chiude solo con ✕, Indietro o cambiando sezione.
Uso: avviare l'app con dati finti e il server che dimentica presto le sessioni (imita il telefono rimasto a lungo su un'altra app):
  DISPENSA_DATI=/tmp/dati VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599 --server.disconnectedSessionTTL 10   (secrets: admin_password = "prova-segreta-123")
poi: python3 prova_documento_aperto.py (Playwright)."""
from playwright.sync_api import sync_playwright
import time
ok=tot=0
def v(c,t):
    global ok,tot; tot+=1; ok+=bool(c); print(("OK      " if c else "FALLITO ")+t, flush=True)
def aperto(pg): return pg.locator("[role=dialog]").filter(has_text="Di chi è").count()>0
def entra(pg):
    pg.locator("input[type=password]").first.wait_for(timeout=90000)
    pg.locator("input[type=password]").first.fill("prova-segreta-123"); pg.locator("input[type=password]").first.press("Enter"); time.sleep(15)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    ctx = b.new_context(**p.devices["Pixel 7"], locale="it-IT"); pg = ctx.new_page()
    pg.goto("http://localhost:8599/"); entra(pg)
    pg.get_by_role("button", name="I miei documenti").first.click(force=True); time.sleep(8)
    if not pg.locator("[class*='st-key-doc_apri_'] button").count():
        pg.get_by_role("button", name="➕ Aggiungi un documento").click(); time.sleep(6)
        pg.get_by_role("button", name="💾 Salva il documento").click(force=True); time.sleep(8)
    v(pg.locator("[class*='st-key-doc_apri_'] button").count()>0, "documento di prova in elenco")
    pg.locator("[class*='st-key-doc_apri_'] button").first.click(force=True); time.sleep(5)
    v(aperto(pg), "documento aperto")
    pg.get_by_role("button", name="🔄 Aggiorna").first.evaluate("e=>e.click()"); time.sleep(8)
    v(aperto(pg), "dopo un ridisegno di tutta la pagina resta aperto")
    print("url:", pg.url)
    # il telefono «stacca» l'app oltre il tempo (server in prova: 10 s) e la pagina riparte
    pg.goto("about:blank"); time.sleep(15); pg.go_back(); time.sleep(5)
    if pg.locator("input[type=password]").count(): entra(pg)
    time.sleep(8)
    v(aperto(pg), "pagina ripartita (sessione nuova) → il documento si riapre")
    pg.screenshot(path="/tmp/pt/riaperto.png")
    pg.locator("[role=dialog] button[aria-label=Close]").first.click(force=True); time.sleep(6)
    v(not aperto(pg), "chiuso con ✕ → si chiude")
    pg.get_by_role("button", name="🔄 Aggiorna").first.evaluate("e=>e.click()"); time.sleep(8)
    v(not aperto(pg), "dopo la chiusura e un ridisegno resta chiuso")
    pg.locator("[class*='st-key-doc_apri_'] button").first.click(force=True); time.sleep(5)
    v(aperto(pg), "riaperto")
    pg.go_back(); time.sleep(8)
    v(not aperto(pg), "tasto Indietro del telefono → il documento si chiude")
    v("I miei documenti" in pg.inner_text("body"), "… e resti in I miei documenti")
    pg.locator("[class*='st-key-doc_apri_'] button").first.click(force=True); time.sleep(5)
    pg.get_by_role("button", name="🏠 Torna alla Home").first.evaluate("e=>e.click()"); time.sleep(8)
    pg.get_by_role("button", name="I miei documenti").first.click(force=True); time.sleep(8)
    v(not aperto(pg), "dopo Home e ritorno nei documenti non si riapre da solo")
    b.close()
print(f"{ok}/{tot}")
