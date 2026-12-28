"""Prova di «📜 Richieste inviate» (salute_richieste.py): ogni richiesta di medicine mandata al medico con WhatsApp o email resta salvata, anche se il telefono ricarica la pagina.
Avvia da sola l'app con dati finti: non parte niente di vero.
Uso: python3 prova_richieste_medico.py [ricette | medico: solo una delle due parti, si possono lanciare insieme] (Python con i pacchetti di requirements.txt e playwright). Le schermate vanno in /tmp/prova_richieste."""
import datetime, json, os, shutil, subprocess, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

QUI, BASE, PASSWORD, PORTA = os.path.dirname(os.path.abspath(__file__)), "/tmp/prova_richieste", "prova-segreta-123", 8594
PARTE = sys.argv[1] if len(sys.argv) > 1 else "tutte"
if PARTE == "medico":
    BASE, PORTA = BASE + "_2", 8593
ok = tot = 0


def v(c, t):
    global ok, tot
    tot += 1
    ok += bool(c)
    print(("OK      " if c else "FALLITO ") + t, flush=True)


oggi = datetime.datetime.now(ZoneInfo("Europe/Rome")).date()
ieri = (oggi - datetime.timedelta(days=1)).isoformat()
med = lambda i, nome, chiesta="": {"id": i, "nome": nome, "dosaggio": "100 mg", "categoria": "Farmaco", "quantita": 4, "unita": "pz", "profilo": "p0", "uso": "regolare",
                                   "scorta": {"attiva": True, "avvio": ieri, "pastiglie": 4, "per_giorno": 1, "preavviso": 7, "rinnovo_richiesto": chiesta}}
shutil.rmtree(BASE, ignore_errors=True)
for x in ("dati/dispense", "dati/famiglia", "dati/documenti/admin", "app/.streamlit"):
    os.makedirs(f"{BASE}/{x}")
json.dump({"articoli": [], "versione": 1}, open(BASE + "/dati/famiglia/dispensa.json", "w"))
json.dump({"utenti": []}, open(BASE + "/dati/utenti.json", "w"))
DATI = BASE + "/dati/dispense/admin.json"
json.dump({"articoli": [], "farmacia": {"profili": [{"id": "p0", "nome": "Mario", "dottore": {"tipo": "Dottoressa", "nome": "Dott.ssa Prova", "cellulare": "333 1234567", "email": "medico@prova.it",
           "messaggi_inviati": [{"il": "2026-12-20 09:30", "oggetto": "Vecchio messaggio", "testo": "Buongiorno dottoressa", "allegati": []}]}}],
           "medicinali": [med("m1", "Cardioaspirina"), med("m2", "Ramipril"), med("m3", "Pantoprazolo", oggi.isoformat())], "terapie": [], "visite": [], "prescrizioni": [],
           "vaccinazioni": [], "documenti": []}}, open(DATI, "w"))
for x in os.listdir(QUI):
    if x not in (".git", ".streamlit"):
        os.symlink(os.path.join(QUI, x), f"{BASE}/app/{x}")
if os.path.exists(QUI + "/.streamlit/config.toml"):
    shutil.copy(QUI + "/.streamlit/config.toml", BASE + "/app/.streamlit/")
open(BASE + "/app/.streamlit/secrets.toml", "w").write(f'admin_password = "{PASSWORD}"\n')
sys.path.insert(0, QUI)


def farm():
    d = json.load(open(DATI))
    if "vmcif" in d:                                       # se nell'ambiente c'è la chiave, l'app cifra anche i dati finti
        import vm_cifra
        d = vm_cifra.decifra(d)
    return d["farmacia"]


rich = lambda: farm().get("richieste_medico") or []
chiesta = lambda i: next(m for m in farm()["medicinali"] if m["id"] == i)["scorta"].get("rinnovo_richiesto")
env = {k: x for k, x in os.environ.items() if k != "CHIAVE_DOCUMENTI"}
app = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app_dispensa.py", "--server.port", str(PORTA), "--server.headless", "true"], cwd=BASE + "/app",
                       env=dict(env, DISPENSA_DATI=BASE + "/dati", VM_PROVA_SENZA_COOKIE="1"), stdout=open(BASE + "/app.log", "w"), stderr=subprocess.STDOUT)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{PORTA}/_stcore/health", timeout=2)
            break
        except Exception:
            time.sleep(1)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        c = b.new_context(**p.devices["Pixel 7"], locale="it-IT")
        c.add_init_script("navigator.canShare=()=>true;navigator.share=d=>{window.__condiviso=d.text;return new Promise(()=>{});};")      # «Condividi» aperto e mai tornato
        aperti = []
        c.route("**://wa.me/**", lambda r: (aperti.append(r.request.url), r.fulfill(body="WhatsApp finto")))

        def entra():
            pg = c.new_page()
            pg.set_default_timeout(60000)
            pg.goto(f"http://localhost:{PORTA}/")
            home = pg.locator("button:has-text('Salute')").filter(visible=True).first
            home.or_(pg.locator("input[type=password]").first).first.wait_for()
            if not home.count():                               # la seconda volta l'app ricorda il telefono
                pg.locator("input[type=password]").first.fill(PASSWORD)
                pg.locator("input[type=password]").first.press("Enter")
            home.wait_for()
            pg.wait_for_timeout(4000)
            return pg
        pg = entra()
        vis = lambda sel: pg.locator(sel).filter(visible=True).first

        def premi(sel, attesa=3500):
            vis(sel).wait_for()
            vis(sel).evaluate("e=>e.scrollIntoView({block:'center'})")
            vis(sel).click(force=True)
            pg.wait_for_timeout(attesa)
        bott = lambda t: f"button:has-text(\"{t}\")"

        def foto(n):
            pg.wait_for_timeout(1500)
            pg.screenshot(path=f"{BASE}/{n}.png")
        premi(bott("Salute"), 6000)
        premi(".st-key-sp_a_scorte button", 6000)
        v(len(rich()) == 2 and all(x.get("recuperata") for x in rich()), "le richieste di prima (email e ricetta già chiesta) sono portate nell'archivio")
        if PARTE != "medico":
            # ---- WhatsApp: salvata al tocco, prima di qualsiasi conferma
            premi("a:has-text('mandala su WhatsApp')", 5000)
            r = next((x for x in rich() if not x.get("recuperata")), {})
            inviato = urllib.parse.parse_qs(urllib.parse.urlparse(aperti[0]).query)["text"][0] if aperti else ""
            v(aperti and "/393331234567" in aperti[0], "WhatsApp si apre sul cellulare della dottoressa")
            v(r.get("stato") == "da_confermare" and r.get("come") == "WhatsApp" and r.get("testo") == inviato.strip() and "Cardioaspirina" in inviato,
              "al tocco la richiesta è GIÀ salvata, con lo stesso identico testo mandato")
            v([m["id"] for m in r.get("meds", [])] == ["m1", "m2"] and not chiesta("m1"), "… con i medicinali giusti; gli avvisi restano finché non si conferma")
            # ---- il telefono ricarica: sessione nuova
            for x in c.pages:
                x.close()
            pg = entra()
            premi(bott("Salute"), 6000)
            premi(".st-key-sp_a_richieste button", 5000)
            vis("text=L'hai inviata davvero?").wait_for()
            v(True, "pagina ricaricata: la richiesta c'è ancora e l'app chiede se è stata inviata")
            foto("1_conferma")
            premi("[class*='st-key-rim_si_'] button", 5000)
            v([x["stato"] for x in rich()] == ["inviata"] * 3 and chiesta("m1") == chiesta("m2") == oggi.isoformat(), "«Sì, inviata»: confermata e medicinali segnati «ricetta chiesta»")
            premi("summary:has-text('Leggi la richiesta intera')", 1500)
            v(vis(".rim-testo").inner_text().count("\n•") == 2, "il testo intero si rilegge, una riga per medicinale")
            v(pg.locator(".rim-card").count() == 3, "archivio: tre richieste")
            foto("2_archivio")
            # ---- «Ho chiesto le ricette» per una scelta a mano, senza doppioni
            premi(".st-key-rim_nuova button", 6000)
            vis("text=Nessun medicinale sta per finire adesso").wait_for()
            cs = pg.locator("[class*='st-key-scorta_scelti_'] input").first
            cs.evaluate("e=>e.scrollIntoView({block:'center'})")
            cs.click(force=True)
            cs.press_sequentially("Panto")
            pg.get_by_role("option", name="Pantoprazolo").first.click(force=True)      # non Invio: sceglierebbe «Seleziona tutti»
            pg.wait_for_timeout(4000)
            pg.keyboard.press("Escape")
            premi("[class*='st-key-scorta_chiesto_'] button", 5000)
            v(len(rich()) == 4 and rich()[-1]["stato"] == "inviata" and rich()[-1]["meds"][0]["id"] == "m3", "«Ho chiesto le ricette»: anche questa va in archivio")
        if PARTE != "ricette":
            # ---- messaggio alla dottoressa con «Condividi» e con la posta
            n0 = len(rich())
            premi(bott("Torna a Salute"), 5000)
            premi(".st-key-fa_dottore_btn2 button", 5000)
            premi("summary:has-text('Scrivi un messaggio')", 2000)
            area = vis("textarea[aria-label='Messaggio']")
            area.fill("Mi serve la ricetta <urgente>")
            area.press("Tab")
            pg.wait_for_timeout(3000)
            posta = vis("a:has-text('la mia posta')")
            posta.evaluate("e=>{e.scrollIntoView({block:'center'});e.addEventListener('click',x=>x.preventDefault())}")
            posta.click(force=True)
            pg.wait_for_timeout(4000)
            v(rich()[-1]["come"] == "Email" and rich()[-1]["a"] == "medico@prova.it" and "<urgente>" in rich()[-1]["testo"], "messaggio per email: salvato al tocco")
            premi("[class*='st-key-rim_no_'] button", 5000)
            v(len(rich()) == n0, "«No, toglila»: non resta in archivio")
            pg.locator("input[type=file]").first.set_input_files({"name": "referto.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 prova"})
            pg.wait_for_timeout(5000)
            premi(bott("Prepara per Gmail"), 5000)
            premi(bott("Apri Condividi e scegli Gmail"), 5000)
            v("<urgente>" in (pg.evaluate("window.__condiviso") or "") and len(rich()) == n0 + 1 and rich()[-1]["allegati"] == ["referto.pdf"] and rich()[-1]["stato"] == "da_confermare",
              "«Condividi» aperto e mai tornato: il messaggio è già salvato, con il nome dell'allegato")
            v(not pg.locator("[class*='st-key-invio_prima_'] button >> visible=true").count(), "il pulsante di servizio non si vede")
            # ---- salvare i dati del medico non cancella niente
            premi(".st-key-fa_dott_modifica_btn button", 5000)
            premi(bott("Salva i dati del medico"), 5000)
            v(len(farm()["profili"][0]["dottore"].get("messaggi_inviati") or []) == 1 and len(rich()) == n0 + 1, "modificare i dati del medico non cancella i messaggi già inviati")
        v(not pg.locator("[data-testid=stException]").count(), "nessun errore in pagina")
        foto("3_medico")
        b.close()
finally:
    app.terminate()
print(f"{ok}/{tot}")
