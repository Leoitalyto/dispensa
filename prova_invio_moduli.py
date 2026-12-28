"""Prova dell'invio immediato dei moduli di Lavoro (27/12/2026): appena il modulo è completo si apre l'invio (WhatsApp con il PDF allegato, email con il PDF allegato),
e dal catalogo si riapre con «📤 Invia». Avvia da sola l'app con dati finti e una finta casella di posta: non parte niente di vero.
Uso: python3 prova_invio_moduli.py [--senza-casella: l'app non ha una casella di posta sua | --voci: più voci in un modulo e domanda che resta] (Python con i pacchetti di requirements.txt e playwright). Le schermate vanno in /tmp/prova_moduli."""
import base64, datetime, email, glob, io, json, os, shutil, socketserver, ssl, subprocess, sys, threading, time, urllib.request
from email import policy
from zoneinfo import ZoneInfo
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

QUI, BASE = os.path.dirname(os.path.abspath(__file__)), "/tmp/prova_moduli"
PASSWORD, PORTA, PORTA_SMTP = "prova-segreta-123", 8597, 8465
if "--senza-casella" in sys.argv:                          # le due prove si possono fare insieme
    BASE, PORTA, PORTA_SMTP = BASE + "_2", 8596, 8466
if "--voci" in sys.argv:
    BASE, PORTA, PORTA_SMTP = BASE + "_3", 8595, 8467
ok = tot = 0


def v(c, t):
    global ok, tot
    tot += 1
    ok += bool(c)
    print(("OK      " if c else "FALLITO ") + t, flush=True)


# --- dati finti e finta casella di posta
shutil.rmtree(BASE, ignore_errors=True)
os.makedirs(BASE + "/dati/modelli_lavoro")
os.makedirs(BASE + "/app/.streamlit")
foglio = Image.new("RGB", (1240, 1754), "white")
ImageDraw.Draw(foglio).text((400, 60), "MODULO DI PROVA", fill="black")
b_ = io.BytesIO()
foglio.save(b_, "JPEG")
for mod in ("frassati_permessi", "frassati_vestiario"):
    with open(f"{BASE}/dati/modelli_lavoro/{mod}.json", "w") as f:
        json.dump({"nome": mod + ".jpg", "mime": "image/jpeg", "b64": base64.b64encode(b_.getvalue()).decode()}, f)
for x in os.listdir(QUI):
    if x not in (".git", ".streamlit"):
        os.symlink(os.path.join(QUI, x), f"{BASE}/app/{x}")
if os.path.exists(QUI + "/.streamlit/config.toml"):
    shutil.copy(QUI + "/.streamlit/config.toml", BASE + "/app/.streamlit/")
with open(BASE + "/app/.streamlit/secrets.toml", "w") as f:
    f.write(f'admin_password = "{PASSWORD}"\n' + ("" if "--senza-casella" in sys.argv else
            f'EMAIL_USER = "app@prova.it"\nEMAIL_PASSWORD = "x"\nEMAIL_SMTP = "localhost"\nEMAIL_PORT = "{PORTA_SMTP}"\n'))
k_ = rsa.generate_private_key(65537, 2048)
n_ = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "localhost")])
ora = datetime.datetime.now(datetime.timezone.utc)
cert = x509.CertificateBuilder().subject_name(n_).issuer_name(n_).public_key(k_.public_key()).serial_number(1).not_valid_before(ora).not_valid_after(
    ora + datetime.timedelta(days=2)).sign(k_, hashes.SHA256())
with open(BASE + "/c.pem", "wb") as f:
    f.write(k_.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()) + cert.public_bytes(serialization.Encoding.PEM))
ctx_ssl = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx_ssl.load_cert_chain(BASE + "/c.pem")
POSTA = []


class Smtp(socketserver.StreamRequestHandler):
    def setup(self):
        self.request = ctx_ssl.wrap_socket(self.request, server_side=True)
        super().setup()

    def handle(self):
        w = lambda s: self.wfile.write((s + "\r\n").encode())
        w("220 prova")
        while True:
            r = self.rfile.readline().decode().strip().upper()
            if r.startswith("EHLO"):
                w("250-prova")
                w("250 AUTH PLAIN")
            elif r.startswith("AUTH"):
                w("235 ok")
            elif r == "DATA":
                w("354 vai")
                corpo = b""
                while (l := self.rfile.readline()) != b".\r\n":
                    corpo += l
                POSTA.append(email.message_from_bytes(corpo, policy=policy.default))
                w("250 ok")
            elif not r or r == "QUIT":
                w("221 ciao")
                return
            else:
                w("250 ok")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


threading.Thread(target=Server(("localhost", PORTA_SMTP), Smtp).serve_forever, daemon=True).start()
app = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app_dispensa.py", "--server.port", str(PORTA), "--server.headless", "true"], cwd=BASE + "/app",
                       env=dict(os.environ, DISPENSA_DATI=BASE + "/dati", VM_PROVA_SENZA_COOKIE="1"), stdout=open(BASE + "/app.log", "w"), stderr=subprocess.STDOUT)
SHARE = """navigator.canShare=()=>true;navigator.share=async d=>{const f=d.files?d.files[0]:null;
window.__condiviso={testo:d.text,nome:f&&f.name,tipo:f&&f.type,inizio:f?(await f.slice(0,4).text()):''};};"""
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
        c.add_init_script(SHARE)
        pg = c.new_page()
        pg.set_default_timeout(60000)
        bott = lambda t: pg.get_by_role("button", name=t).filter(visible=True).first
        testo = lambda t: pg.get_by_text(t).filter(visible=True).first

        def foto(n):
            pg.wait_for_timeout(2500)
            pg.screenshot(path=f"{BASE}/{n}.png")

        def tocca(t):
            bott(t).evaluate("e=>e.scrollIntoView({block:'center'})")               # al centro: in cima lo coprirebbe il tasto Menu
            bott(t).click(force=True)
            pg.wait_for_timeout(3000)
        pg.goto(f"http://localhost:{PORTA}/")
        pw = pg.locator("input[type=password]").first
        pw.fill(PASSWORD)
        pw.press("Enter")
        pg.wait_for_timeout(12000)
        tocca("Lavoro")
        tocca("📝 Moduli da compilare")
        if "--voci" in sys.argv:                              # più voci in un foglio solo, e la domanda che resta anche se l'app riparte
            tocca("Richiesta di permesso – ferie")
            nome = pg.locator("[class*='st-key-lm_e_'] input[type=text]").first
            nome.fill("Mario Prova")
            nome.press("Tab")
            pg.wait_for_timeout(2000)
            pg.get_by_text("Permessi L. 104", exact=True).filter(visible=True).first.click()
            pg.wait_for_timeout(3000)
            v(pg.get_by_role("button", name="Aggiungi un altro giorno").count() == 2, "due voci scelte: ognuna ha i suoi giorni")
            tocca("Aggiungi un altro giorno · Permessi L. 104")
            testo("Sul modulo").evaluate("e=>e.scrollIntoView({block:'center'})")
            foto("v1_modulo")
            tocca("💾 Salva")
            testo("mandalo subito").wait_for()
            tocca("Manda il PDF")
            d = pg.evaluate("window.__condiviso") or {}
            v("• Ferie:" in d.get("testo", "") and "• Permessi L. 104:" in d.get("testo", ""), "il messaggio elenca le due voci")
            testo("L'hai inviato davvero?").wait_for()
            pg.wait_for_timeout(2000)
            pg.goto("about:blank")                             # il telefono ricarica l'app mentre si è in WhatsApp
            pg.goto(f"http://localhost:{PORTA}/")
            pg.wait_for_timeout(4000)
            if pg.locator("input[type=password]").count():
                pg.locator("input[type=password]").first.fill(PASSWORD)
                pg.locator("input[type=password]").first.press("Enter")
                pg.wait_for_timeout(9000)
            if not pg.get_by_role("button", name="Moduli da compilare").filter(visible=True).count():
                tocca("Lavoro")
            foto("v2_lavoro")
            tocca("l'hai inviato?")
            testo("L'hai inviato davvero?").wait_for()
            v(True, "app ripartita da capo: la domanda sull'invio c'è ancora")
            foto("v3_domanda")
            a = pg.get_by_label("A chi", exact=True).first
            a.fill("Fabio Prova")
            a.press("Tab")
            pg.wait_for_timeout(2000)
            tocca("Sì, archivia")
            testo("Archivio degli invii (1)").wait_for()
            v(not pg.get_by_text("L'hai inviato davvero?").count(), "confermato: in archivio, e non lo chiede più")
            fd = BASE + "/dati/dispense/admin.json"            # un invio recuperato dopo, con l'ora approssimata
            dd = json.load(open(fd))
            dd["casa"]["moduli_lavoro"]["compilati"][0]["invii"][0]["circa"] = True
            json.dump(dd, open(fd, "w"))
            pg.wait_for_timeout(16000)
            pg.get_by_role("button", name="🔄 Aggiorna").first.evaluate("e=>e.click()")
            pg.wait_for_timeout(5000)
            v(testo("verso le").is_visible(), "ora approssimata: si legge «verso le»")
            testo("scrivi quella esatta").evaluate("e=>e.click()")
            pg.wait_for_timeout(1500)
            tocca("Salva l'ora")
            v(not pg.get_by_text("verso le").count(), "ora esatta salvata")
            tocca("✏️")
            v(pg.get_by_role("button", name="Aggiungi un altro giorno").count() == 2, "modifica: le due voci ci sono ancora")
            v(not pg.locator("[data-testid=stException]").count(), "nessun errore in pagina")
            b.close()
            raise SystemExit(0 if ok == tot else 1)
        # ---- permesso: completo → l'invio si apre da solo
        tocca("Richiesta di permesso – ferie")
        nome = pg.get_by_label("Il tuo nome e cognome").first if pg.get_by_label("Il tuo nome e cognome").count() else pg.locator("[class*='st-key-lm_e_'] input[type=text]").first
        tocca("💾 Salva")
        v(not pg.get_by_text("mandalo subito").count(), "modulo incompleto (manca il nome): l'invio non si apre")
        nome.fill("Mario Prova")
        nome.press("Tab")
        pg.wait_for_timeout(3000)
        tocca("💾 Salva")
        testo("mandalo subito").wait_for()
        foto("1_invio_subito")
        v(testo("mandalo subito").bounding_box()["y"] < 200, "modulo completo: l'invio si apre da solo e si vede in cima alla pagina")
        v(bott("Manda il PDF").is_visible(), "c'è il pulsante per WhatsApp")
        pg.wait_for_timeout(3000)
        tocca("Manda il PDF")
        d = pg.evaluate("window.__condiviso") or {}
        v(d.get("nome", "").endswith(".pdf") and d.get("tipo") == "application/pdf" and d.get("inizio") == "%PDF", f"WhatsApp: «Condividi» riceve il PDF ({d.get('nome')})")
        v("Mario Prova" in d.get("testo", "") and d["testo"].startswith("Ciao, "), "… con il messaggio già scritto")
        testo("L'hai inviato davvero?").wait_for()
        v(True, "al ritorno da WhatsApp l'app chiede se è stato inviato")
        foto("1b_conferma")
        tocca("No, non ancora")
        v(not pg.get_by_text("L'hai inviato davvero?").count() and testo("mandalo subito").is_visible(), "«No, non ancora»: niente in archivio, si può riprovare")
        if "--senza-casella" in sys.argv:
            pg.evaluate("window.__condiviso=null")
            tocca("Manda il PDF per email")
            v((pg.evaluate("window.__condiviso") or {}).get("inizio") == "%PDF", "senza casella dell'app: l'email passa da «Condividi» con il PDF")
            foto("senza_casella")
        else:
            bott("Invia l'email adesso").scroll_into_view_if_needed()
            foto("2_email")
            tocca("Invia l'email adesso")
            v(testo("Scrivi l'indirizzo").is_visible() and not POSTA, "senza indirizzo l'email non parte")
            a = pg.get_by_label("A chi (più indirizzi").first
            a.fill("ufficio@prova.it")
            a.press("Tab")
            pg.wait_for_timeout(3000)
            tocca("Invia l'email adesso")
            pg.wait_for_timeout(4000)
            v(len(POSTA) == 1 and POSTA[0]["To"] == "ufficio@prova.it", "email partita una volta sola, all'indirizzo scritto")
            al = list(POSTA[0].iter_attachments()) if POSTA else []
            v(len(al) == 1 and al[0].get_content()[:4] == b"%PDF", "… con il PDF allegato")
            testo("inviato a ufficio@prova.it").wait_for()
            v(not pg.get_by_text("mandalo subito").count(), "dopo l'invio torna all'elenco, segnato «inviato»")
            v(not pg.get_by_role("button", name="📤 Invia con WhatsApp").count(), "un modulo già inviato non chiede più di inviarlo")
            # ---- scheda ordini
            tocca("Scheda ordini abbigliamento")
            foto("3_ordini")
            art = pg.get_by_role("combobox", name="Articolo").first
            art.scroll_into_view_if_needed()
            art.click(force=True)
            art.press_sequentially("Polo")
            pg.wait_for_timeout(1500)
            art.press("Enter")
            pg.wait_for_timeout(4000)
            tocca("➕ Aggiungi alla lista")
            tocca("💾 Salva")
            testo("mandalo subito").wait_for()
            v(True, "scheda ordini completa: si apre l'invio")
            v(pg.get_by_label("A chi (più indirizzi").first.input_value() == "ufficio@prova.it", "l'indirizzo email è ricordato")
            tocca("Lo mando più tardi")
            bott("📤 Invia con WhatsApp").scroll_into_view_if_needed()
            foto("4_catalogo")
            tocca("📤 Invia con WhatsApp")
            v(testo("Invia il modulo").is_visible(), "dal catalogo l'invio si riapre con un tocco")
            tocca("L'ho già mandato")
            pg.get_by_label("A chi", exact=True).first.fill("Fabio Prova")
            pg.get_by_label("A chi", exact=True).first.press("Tab")
            pg.wait_for_timeout(3000)
            adesso = datetime.datetime.now(ZoneInfo("Europe/Rome"))
            tocca("Sì, archivia")
            testo("Archivio degli invii (2)").wait_for()
            ar = pg.locator(".st-key-lm_archivio")
            righe = ar.locator(".lm-card").all_inner_texts()
            print(righe)
            minuti = [(adesso - datetime.timedelta(minutes=i)).strftime("%d/%m/%Y alle %H:%M") for i in range(3)]
            v(any(x in righe[0] for x in minuti) and "Fabio Prova" in righe[0] and "WhatsApp" in righe[0], "archivio: giorno e ora italiani, a chi e con cosa")
            v("ufficio@prova.it" in righe[1] and "Email" in righe[1], "archivio: c'è anche l'email, archiviata da sola")
            ar.scroll_into_view_if_needed()
            foto("5_archivio")
            ar.get_by_role("button", name="Apri la copia inviata").first.click(force=True)
            ar.get_by_text("Scarica la copia inviata").first.wait_for()
            v(True, "la copia inviata si apre e si scarica")
            cest = pg.locator("[class*='st-key-lm_del_'] button").filter(visible=True).first
            cest.evaluate("e=>e.scrollIntoView({block:'center'})")
            cest.click(force=True)
            pg.wait_for_timeout(4000)
            tocca("Sì, elimina")
            v(testo("Catalogo dei moduli (1)").is_visible() and testo("Archivio degli invii (2)").is_visible(), "modulo eliminato: il suo invio resta in archivio")
        v(not pg.locator("[data-testid=stException]").count(), "nessun errore in pagina")
        foto("fine")
        b.close()
finally:
    app.terminate()
    print(f"{ok}/{tot}")
