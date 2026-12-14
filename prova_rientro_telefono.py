"""Prova del rientro automatico sul telefono (14/12/2026): dopo un ricaricamento o una chiusura dell'app non si deve rimettere la password.
Uso: avviare l'app con dati finti, come online (il programma non vede i cookie):
  DISPENSA_DATI=/tmp/dati VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599   (secrets: admin_password = "prova-segreta-123")
poi: python3 prova_rientro_telefono.py  (Playwright; «finestra esterna» imita la pagina di Streamlit Cloud che contiene l'app)."""
import time
from playwright.sync_api import sync_playwright
B = "http://localhost:8599"
PW = "prova-segreta-123"
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
WRAP = "<html><body style='margin:0'><iframe id=f style='border:0;width:100vw;height:100vh' src='/?__wrap=1'></iframe></body></html>"
def fr(pg, wrap):
    return pg.frame_locator("#f") if wrap else pg
def pwvis(pg, wrap, att=18):
    time.sleep(att)
    return fr(pg, wrap).locator("input[type=password]").count() > 0
def entra(pg, wrap):
    f = fr(pg, wrap)
    f.locator("input[type=password]").first.wait_for(timeout=60000)
    f.locator("input[type=password]").first.fill(PW); f.locator("input[type=password]").first.press("Enter")
    time.sleep(14)
def ls(pg, wrap):
    if wrap:
        return pg.frames[1].evaluate("localStorage.getItem('vm_k')"), pg.evaluate("localStorage.getItem('vm_k')")
    return pg.evaluate("localStorage.getItem('vm_k')"), None
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for wrap in (False, True):
        tag = "[finestra esterna] " if wrap else "[pagina diretta] "
        ctx = b.new_context(**p.devices["Pixel 7"], locale="it-IT")
        ctx.route("**/wrap", lambda r: r.fulfill(status=200, content_type="text/html", body=WRAP))
        pg = ctx.new_page(); url = B + ("/wrap" if wrap else "/")
        pg.goto(url); entra(pg, wrap)
        v(not fr(pg, wrap).locator("input[type=password]").count(), tag + "accesso con password")
        a, t = ls(pg, wrap)
        v(str(a).startswith("t1."), tag + "codice nella memoria locale dell'app")
        if wrap: v(str(t).startswith("t1."), tag + "codice anche nella pagina esterna")
        if wrap: v(pg.evaluate("!!document.getElementById('vm-no-ptr')"), tag + "pagina esterna: niente trascina-per-ricaricare")
        pg.reload(); v(not pwvis(pg, wrap), tag + "ricarica → dentro senza password")
        v("k=" not in (pg.frames[1].url if wrap else pg.url), tag + "il codice non resta nell'indirizzo")
        ctx.clear_cookies(); pg.reload(); v(not pwvis(pg, wrap), tag + "senza cookie (solo memoria locale) → dentro")
        pg.evaluate("localStorage.removeItem('vm_k')")
        if wrap: pg.frames[1].evaluate("localStorage.removeItem('vm_k')")
        pg.reload(); v(not pwvis(pg, wrap), tag + "senza memoria locale (solo cookie) → dentro")
        pg.close(); pg = ctx.new_page(); pg.goto(url); v(not pwvis(pg, wrap), tag + "app chiusa e riaperta → dentro")
        ctx.close()
    # codice non più valido: niente giri in tondo, chiede la password
    ctx = b.new_context(**p.devices["Pixel 7"], locale="it-IT"); pg = ctx.new_page()
    pg.goto(B + "/"); time.sleep(6)
    pg.evaluate("localStorage.setItem('vm_k','t1.finto-codice-non-valido')")
    nav = []; pg.on("framenavigated", lambda f: f == pg.main_frame and nav.append(f.url))
    pg.reload(); time.sleep(40)
    v(pg.locator("input[type=password]").count() > 0, "codice non valido → chiede la password")
    v(len(nav) <= 3, f"codice non valido → nessun giro in tondo ({len(nav)} caricamenti)")
    v(pg.evaluate("localStorage.getItem('vm_k')") in (None, ""), "codice non valido → dimenticato dal telefono")
    # Esci
    entra(pg, False); v(not pg.locator("input[type=password]").count(), "accesso di nuovo")
    pg.get_by_role("button", name="Esci", exact=True).first.evaluate("e=>e.click()"); time.sleep(10)
    pg.reload(); v(pwvis(pg, False), "dopo «Esci» e ricarica → chiede la password")
    v(pg.evaluate("localStorage.getItem('vm_k')") in (None, "") and not [c for c in ctx.cookies() if c["name"] == "vm_k" and c["value"]], "dopo «Esci» → codice tolto da cookie e memoria")
    b.close()
print(f"{ok}/{tot}")
