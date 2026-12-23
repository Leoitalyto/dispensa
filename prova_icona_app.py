"""Prova dell'icona dell'app installata (icona_app.py): il telefono deve leggere nome e icone di VitaMemo, non quelli di Streamlit, già dalla pagina di accesso.
Uso: avviare l'app con dati finti (secrets: admin_password = "prova-segreta-123"):
  DISPENSA_DATI=/tmp/dati streamlit run app_dispensa.py --server.port 8599
poi: python3 prova_icona_app.py  (Playwright; «finestra esterna» imita la pagina di Streamlit Cloud che contiene l'app)."""
import json
import time
from playwright.sync_api import sync_playwright
B = "http://localhost:8599"
PW = "prova-segreta-123"
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
FUORI = ("<html><head><title>x</title><meta name='theme-color' content='#FFFFFF'><link rel='apple-touch-icon' href='/-/build/favicon_256.png'><link rel='manifest' href='/-/build/manifest.json'></head>"
         "<body style='margin:0'><iframe id=f style='border:0;width:100vw;height:100vh' src='/?__wrap=1'></iframe></body></html>")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for fuori in (False, True):
        tag = "[finestra esterna] " if fuori else "[pagina diretta] "
        ctx = b.new_context(**p.devices["Pixel 7"], locale="it-IT")
        ctx.route("**/wrap", lambda r: r.fulfill(status=200, content_type="text/html", body=FUORI))
        ctx.route("**/-/build/manifest.json", lambda r: r.fulfill(status=200, content_type="application/json", body='{"name":"Streamlit","start_url":"/","display":"standalone"}'))
        pg = ctx.new_page(); pg.goto(B + ("/wrap" if fuori else "/"))
        f = pg.frame_locator("#f") if fuori else pg
        f.locator("input[type=password]").first.wait_for(timeout=90000); pg.wait_for_timeout(3000)
        cdp = ctx.new_cdp_session(pg)
        def controlla(dove):
            m = cdp.send("Page.getAppManifest"); d = json.loads(m.get("data") or "{}")
            v(m["url"].endswith("app/static/icona/manifest.json") and d.get("name") == d.get("short_name") == "VITAMEMO" and not m["errors"], tag + dove + ": nome VITAMEMO, manifesto senza errori")
            e = [x["errorId"] for x in cdp.send("Page.getInstallabilityErrors")["installabilityErrors"] if x["errorId"] != "in-incognito"]
            v(not e, tag + dove + f": il browser la dichiara installabile {e or ''}")
            return m, d
        m, d = controlla("pagina di accesso")
        for ic in d["icons"]:
            mis = pg.evaluate("u=>new Promise(r=>{var i=new Image();i.onload=()=>r(i.naturalWidth+'x'+i.naturalHeight);i.onerror=()=>r('no');i.src=u})", m["url"].rsplit("/", 1)[0] + "/" + ic["src"])
            v(mis == ic["sizes"], tag + ic["src"] + " " + mis)
        ap = pg.evaluate("[...document.querySelectorAll('link[rel=apple-touch-icon]')].map(x=>x.href)")
        v(len(ap) == 1 and pg.request.get(ap[0]).headers["content-type"] == "image/png", tag + "icona per iPhone")
        f.locator("input[type=password]").first.fill(PW); f.locator("input[type=password]").first.press("Enter")
        f.locator(".vm-globo").first.wait_for(timeout=90000); pg.wait_for_timeout(4000)
        controlla("dopo l'accesso")
        v(not f.locator("[data-testid=stException]").count(), tag + "Home senza errori")
        pg.screenshot(path="/tmp/icona_home.png")
        ctx.close()
    # la pagina per installare: nome e icona giusti subito, senza aspettare l'app
    for dev, lg, parola in (("Pixel 7", "it-IT", "Chrome"), ("iPhone 14", "ar-SA", "Safari")):
        ctx = b.new_context(**p.devices[dev], locale=lg); pg = ctx.new_page()
        pg.goto(B + "/app/static/icona/installa.html"); cdp = ctx.new_cdp_session(pg); m = cdp.send("Page.getAppManifest"); d = json.loads(m.get("data") or "{}")
        v(d.get("name") == d.get("short_name") == "VITAMEMO" and d["id"] == "/vitamemo" and not m["errors"], f"[installa {lg}] manifesto di VitaMemo, diverso da quello di Streamlit")
        e = [x["errorId"] for x in cdp.send("Page.getInstallabilityErrors")["installabilityErrors"] if x["errorId"] != "in-incognito"]
        v(not e and parola in pg.locator("#p").inner_text() and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"[installa {lg}] installabile, istruzioni giuste {e or ''}")
        pg.evaluate("()=>{var e=new Event('beforeinstallprompt');e.prompt=()=>{window.__ok=1};window.dispatchEvent(e)}")
        pg.locator("#b").click(); v(pg.evaluate("window.__ok===1"), f"[installa {lg}] il pulsante apre l'installazione")
        pg.screenshot(path=f"/tmp/installa_{lg[:2]}.png"); ctx.close()
    b.close()
print(f"{ok}/{tot}")
