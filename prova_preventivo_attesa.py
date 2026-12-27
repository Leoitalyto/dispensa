"""Prova del 27/12/2026: una cartella di cura con gli accordi di pagamento ancora da definire non mostra rate né scadenze, segnala il preventivo scritto in arrivo
e l'app non propone più un numero di rate da sola.
Uso: python3 prova_preventivo_attesa.py dati → scrive i dati finti in /tmp/dati_prev; poi avviare l'app:
  DISPENSA_DATI=/tmp/dati_prev VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599   (secrets: admin_password = "prova-segreta-123")
e infine: python3 prova_preventivo_attesa.py (Playwright)."""
import json, os, shutil, sys, time
from datetime import date, timedelta
D = "/tmp/dati_prev"
if sys.argv[1:] == ["dati"]:
    shutil.rmtree(D, ignore_errors=True)
    for d in ("dispense", "famiglia", "documenti/admin"): os.makedirs(f"{D}/{d}")
    json.dump({"articoli": [], "versione": 1}, open(f"{D}/famiglia/dispensa.json", "w")); json.dump({"utenti": []}, open(f"{D}/utenti.json", "w"))
    ieri = date.today() - timedelta(days=4)
    pc = {"id": "pcprova", "profilo": "p0", "titolo": "Cura di prova", "tipo": "🦷 Dentista", "stato": "In corso", "creato_il": ieri.isoformat(), "note": "",
          "struttura": {"nome": "Studio finto"}, "preventivo": {"numero": "1", "data": "", "totale": 7500.0, "righe": [], "note": ""},
          "appuntamenti": [], "rate": [{"id": "r1", "scadenza": ieri.isoformat(), "importo": 625.0, "nota": "Rata 1 di 12"}], "pagamenti": [], "diario": [],
          "documenti": [{"id": "docprova", "titolo": "IMG_20261123_153702.jpg", "categoria": "Preventivo", "data": "2026-11-23", "allegati": [{"id": "fileprova001", "nome": "IMG_20261123_153702.jpg", "mime": "image/jpeg"}]}]}
    import base64, io
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (600, 800), "#3366cc").save(buf, "JPEG")
    json.dump({"nome": "IMG_20261123_153702.jpg", "mime": "image/jpeg", "b64": base64.b64encode(buf.getvalue()).decode()}, open(f"{D}/documenti/admin/fileprova001.json", "w"))
    json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "L"}], "medicinali": [], "terapie": [], "visite": [], "prescrizioni": [], "vaccinazioni": [], "documenti": [],
               "percorsi": [pc]}, "casa": {"beni": [], "manutenzioni": [], "documenti": []}, "auto": {"veicoli": []}}, open(f"{D}/dispense/admin.json", "w"))
    sys.exit()
from playwright.sync_api import sync_playwright
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
def salvato(): return json.load(open(f"{D}/dispense/admin.json"))["farmacia"]["percorsi"][0]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    pg = b.new_context(**p.devices["Pixel 7"], locale="it-IT").new_page()
    def tocca(chiave, attesa=6):
        pg.locator(f"[class*='st-key-{chiave}'] button").first.evaluate("e=>e.click()"); time.sleep(attesa)
    def vista(nome):
        pg.locator("[class*='st-key-pc_vista_'] label").filter(has_text=nome).first.click(force=True); time.sleep(6)
    pg.goto("http://localhost:8599/"); pw = pg.locator("input[type=password]").first; pw.wait_for(timeout=90000)
    pw.fill("prova-segreta-123"); pw.press("Enter"); time.sleep(15)
    pg.get_by_role("button", name="Salute").first.click(force=True); time.sleep(10)
    tocca("pc_apri_pcprova")
    v("1 rata/e scaduta/e" in pg.inner_text("body"), "prima: si vede la rata scaduta")
    vista("Pagamenti"); tocca("pc_rate_pcprova")
    n = pg.locator("[class*='st-key-pc_r_n'] input").first
    if not n.is_visible():
        pg.get_by_text("Crea il piano automaticamente").first.click(); time.sleep(2)
    v(n.input_value() == "", "il numero di rate è vuoto, non 12")
    v(pg.locator("[class*='st-key-pc_r_gen'] button").first.is_disabled(), "senza numero di rate il piano non si crea")
    tocca("pc_r_via", 8)
    t = pg.inner_text("body")
    v(salvato()["rate"] == [], "«togli tutte le rate» le toglie dai dati")
    v(salvato()["preventivo"]["totale"] == 7500.0 and "7.500,00" in t, "il totale resta 7.500")
    v("scaduta/e" not in t and "625,00" not in t and "Da definire" in t, "nessuna rata scaduta: «Da definire»")
    vista("Preventivo"); tocca("pc_pv_mod_pcprova")
    pg.locator("[class*='st-key-pc_pv_att'] label").first.click(force=True); time.sleep(3)
    tocca("pc_pv_ok", 8)
    v(salvato()["preventivo"].get("in_attesa") is True and salvato()["preventivo"]["totale"] == 7500.0, "attesa del preventivo scritto salvata")
    v("In attesa del preventivo scritto" in pg.inner_text("body"), "l'avviso di attesa si vede nella cartella")
    pg.locator(".pc-kpi").first.scroll_into_view_if_needed(); pg.screenshot(path="/tmp/prev_dopo.png")
    # il foglio del preventivo si apre dalla scheda Preventivo
    b0 = pg.locator("[class*='st-key-pc_pv_vedi_docprova'] button").first
    v("📷 Vedi la foto" in b0.inner_text(), "pulsante «📷 Vedi la foto» nella scheda Preventivo")
    tocca("pc_pv_vedi_docprova")
    v(pg.locator("[class*='st-key-sp_dl_fileprova001'] button").count() > 0 and "Non trovo questo file" not in pg.inner_text("body"), "si apre la foto, con «Scarica»")
    b0.scroll_into_view_if_needed(); pg.screenshot(path="/tmp/prev_foglio.png")
    tocca("pc_pv_vedi_docprova")
    v(pg.locator("[class*='st-key-sp_dl_fileprova001'] button").count() == 0, "«Chiudi la foto» la richiude")
    vista("Documenti"); v("Preventivo del 23/11/2026" in pg.inner_text("body"), "in Documenti il titolo è leggibile")
    tocca("pc_chiudi", 6); tocca("pc_nuovo_", 6)
    pg.locator("[class*='st-key-pc_n_pt_'] input").first.fill("1000"); pg.keyboard.press("Tab"); time.sleep(4)
    pg.locator("[class*='st-key-pc_n_mod_'] label").filter(has_text="A rate").first.click(force=True); time.sleep(5)
    v(pg.locator("[class*='st-key-pc_n_nr_'] input").first.input_value() == "" and "Lascia vuoto" in pg.locator("[role=dialog]").last.inner_text(), "cartella nuova «A rate»: nessun numero proposto")
    pg.locator("[class*='st-key-pc_n_nr_'] input").first.fill("4"); pg.keyboard.press("Tab"); time.sleep(5)
    v("4 scadenze" in pg.locator("[role=dialog]").last.inner_text(), "scrivendo 4 si creano 4 scadenze")
    v("Traceback" not in pg.inner_text("body"), "nessun errore")
    b.close()
print(f"{ok}/{tot}"); sys.exit(ok != tot)
