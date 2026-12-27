"""Prova di «🫀 Anatomia 3D» in Salute (salute_plus.py), nell'app vera con dati finti: telefono Android, iPhone e computer.
Uso: avviare l'app (secrets: admin_password = "prova-segreta-123"):
  DISPENSA_DATI=/tmp/dati VM_PROVA_SENZA_COOKIE=1 streamlit run app_dispensa.py --server.port 8599
poi: python3 prova_anatomia3d.py [cartella per le schermate]   (Playwright)."""
import sys
from playwright.sync_api import sync_playwright
FOTO = sys.argv[1] if len(sys.argv) > 1 else ""
ok = tot = 0
def v(c, t):
    global ok, tot; tot += 1; ok += bool(c); print(("OK      " if c else "FALLITO ") + t, flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for nome, disp, inizio, target in (("android", p.devices["Pixel 7"], "intent:#Intent;", "_top"), ("iphone", {**p.devices["iPhone 13"]}, "https://apps.apple.com/", "_blank"),
                                       ("computer", {"viewport": {"width": 1280, "height": 900}}, "https://browser.anatomylearning.com", "_blank")):
        disp.pop("default_browser_type", None)
        ctx = b.new_context(**disp, locale="it-IT"); pg = ctx.new_page(); errori = []
        pg.on("pageerror", lambda e: errori.append(str(e)))
        pg.goto("http://localhost:8599/"); pg.locator("input[type=password]").first.wait_for(timeout=120000)
        pg.locator("input[type=password]").first.fill("prova-segreta-123"); pg.locator("input[type=password]").first.press("Enter"); pg.wait_for_timeout(9000)
        pg.get_by_text("Salute", exact=True).first.click(force=True)
        a = pg.locator("a.sp-a3d >> visible=true").first
        try:
            a.wait_for(timeout=40000)
        except Exception:
            pass
        v(a.count() == 1, f"[{nome}] il pulsante c'è")
        if not a.count():
            pg.screenshot(path=(FOTO or "/tmp") + f"/{nome}_errore.png"); continue
        h = a.get_attribute("href") or ""
        v(h.startswith(inizio) and a.get_attribute("target") == target, f"[{nome}] indirizzo giusto: {h}")
        pg.wait_for_timeout(4000); a.scroll_into_view_if_needed(); pg.wait_for_timeout(1000)
        box, vicino = a.bounding_box(), pg.locator(".st-key-sp_a_consigli button >> visible=true").first.bounding_box()
        v(box["height"] >= 60 and box["y"] >= vicino["y"] + vicino["height"] + 5 and box["width"] >= vicino["width"] - 4, f"[{nome}] grande come gli altri pulsanti: {box} {vicino}")
        if nome == "android":
            v("package=com.AnatomyLearning.Anatomy3DViewer3;" in h and "browser_fallback_url=https%3A%2F%2Fplay.google.com" in h, "[android] apre l'app, o il Play Store")
            v("l'icona dell'app" in a.inner_text(), "[android] il pulsante dice cosa fare se si apre il Play Store")
            v(pg.evaluate("!!window.__rcIntentOK"), "[android] lo script che apre le app dalla finestra di Streamlit Cloud è attivo")
        if FOTO:
            pg.screenshot(path=f"{FOTO}/{nome}.png")
        ctx.close()
    b.close()
print(f"{ok}/{tot}"); sys.exit(ok != tot)
