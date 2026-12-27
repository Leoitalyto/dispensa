# -*- coding: utf-8 -*-
"""⏰ AVVISI A ORA PRECISA CON GOOGLE (27/12/2026, richiesta di Leo: dividere gli avvisi fra GitHub e Google, tutti e due gratis).

• Il motore è avvisi_google_core.py (copia identica in dispensa-dati); il programma da mettere in Google è avvisi_google.gs.
• Dopo OGNI salvataggio l'app prepara in sottofondo il pacchetto piccolo dei messaggi a ora precisa e, se è cambiato, lo manda a Google: così una dose appena
  registrata non fa partire «Dose non registrata». Se Google non è collegato non succede nulla e tutto resta come prima.
• Il collegamento (solo il capo famiglia) sta in Utilità → Avvisi (avvisi_pannello.py): d["avvisi_google"] = {url, segreto, dal} in dispense/admin.json (cifrato).
Tutti i nomi iniziano con ag_: i file dell'app condividono gli stessi nomi globali."""
import os
import secrets as _ag_secrets
import threading as _ag_thr
import time as _ag_ora
import types as _ag_types

import streamlit as st

AG_FILE = "dispense/admin.json"
AG_RIPETI_ORE = 6
_AG_FILES = ("scadenziario_core", "avvisi_testi", "avvisi_google_core")


@st.cache_resource(show_spinner=False)
def _ag_modulo(versione):
    """Il motore, caricato in uno spazio tutto suo (non copre i nomi dell'app) e ricaricato se i file cambiano."""
    mod = {}
    for nome in _AG_FILES:
        m = _ag_types.ModuleType("ag_" + nome)
        with open(os.path.join(versione[0], nome + ".py"), encoding="utf-8") as f:
            exec(compile(f.read(), nome + ".py", "exec"), m.__dict__)
        mod[nome] = m
    mod["avvisi_google_core"].szc, mod["avvisi_google_core"].txt = mod["scadenziario_core"], mod["avvisi_testi"]
    return mod["avvisi_google_core"]


def ag_core():
    return _ag_modulo((_cartella,) + tuple(os.path.getmtime(os.path.join(_cartella, n + ".py")) for n in _AG_FILES))


@st.cache_resource(show_spinner=False)
def _ag_memoria():
    """Una sola per tutto il server: ultimo pacchetto mandato, ultima risposta di Google, schede già lette, invio in corso."""
    return {"blocco": _ag_thr.Lock(), "impronta": "", "quando": 0.0, "risposta": {}, "schede": {}, "in_corso": False, "ancora": False}


def _ag_leggi_con(arch, mem):
    """Le schede delle altre persone si rileggono ogni 6 ore o quando vengono salvate (salvano tutte da qui): una sola richiesta a salvataggio, non 27."""
    def leggi(nome):
        fresca = mem["schede"].get(nome)
        if fresca and nome not in (AG_FILE, "utenti.json") and _ag_ora.time() - fresca[0] < AG_RIPETI_ORE * 3600:
            return fresca[1]
        d = arch._leggi_aperto(nome) if hasattr(arch, "_leggi_aperto") else ag_leggi_github(arch, nome)
        mem["schede"][nome] = (_ag_ora.time(), {k: v for k, v in d.items() if k in _AG_CHIAVI} if nome.startswith("dispense/") else d)
        return mem["schede"][nome][1]
    return leggi


_AG_CHIAVI = ("utenti", "farmacia", "casa", "articoli", "appuntamenti", "scadenziario", "avvisi_google", "avvisi_canali", "avvisi_sezioni", "avvisi_dosi", "avvisi_casa",
              "avvisi_famiglia_ritardi", "avvisi_famiglia", "avvisi_famiglia_dispensa", "avvisi_famiglia_esaurimento", "avvisi_scelte", "avvisi_servizi", "avviso_prova", "avviso_sms",
              "auto", "compleanni", "badante", "telegram_chat_id", "telegram_privacy", "avviso_email", "avviso_whatsapp", "avviso_whatsapp_chiave", "impostazioni")


def ag_leggi_github(arch, nome):
    """Se un file non si legge deve dare errore: con dati vuoti Google cancellerebbe gli avvisi buoni."""
    m = arch._mem_leggi(nome)
    d = m[0] if m is not None else arch._leggi(nome)[0]
    return d if isinstance(d, dict) else {}


def ag_invia_ora(arch, core, mem, forza=False, azione="dati", **altro):
    """Prepara e manda il pacchetto. Ritorna la risposta di Google ({} se non è collegato o non c'è niente di nuovo)."""
    leggi = _ag_leggi_con(arch, mem)
    cfg = altro.pop("cfg", None) or leggi(AG_FILE).get("avvisi_google") or {}
    if not cfg.get("url"):
        return {}
    creato = int(_ag_ora.time() * 1000)
    pac = core.crea_pacchetto(leggi, creato=creato)
    imp = core.impronta(pac)
    if not forza and imp == mem["impronta"] and _ag_ora.time() - mem["quando"] < AG_RIPETI_ORE * 3600:
        return {}
    r = core.chiama(cfg, azione, pacchetto=pac, **altro)
    if r.get("ok"):
        mem["impronta"], mem["quando"] = imp, _ag_ora.time()
    mem["risposta"] = dict(r, letta=_ag_ora.time())
    return r


def _ag_lavora(arch, core, mem):
    while True:
        _ag_ora.sleep(1.5)                                            # più salvataggi vicini = un solo invio
        with mem["blocco"]:
            mem["ancora"] = False
        for tentativo in range(3):
            try:
                r = ag_invia_ora(arch, core, mem)
                if r.get("ok") or not r:
                    break
            except Exception as e:
                mem["risposta"] = {"ok": False, "errore": type(e).__name__, "letta": _ag_ora.time()}
            _ag_ora.sleep(5 * (tentativo + 1))
        with mem["blocco"]:
            if not mem["ancora"]:
                mem["in_corso"] = False
                return


def ag_pianifica(nome=""):
    """Dopo un salvataggio (o all'apertura): invio in sottofondo, l'app non aspetta."""
    if nome and not (nome.startswith("dispense/") or nome in ("utenti.json", "famiglia/dispensa.json")):
        return
    mem = _ag_memoria()
    mem["schede"].pop(nome, None)
    with mem["blocco"]:
        mem["ancora"] = True
        if mem["in_corso"]:
            return
        mem["in_corso"] = True
    try:
        _ag_thr.Thread(target=_ag_lavora, args=(crea_archivio(), ag_core(), mem), daemon=True).start()
    except Exception:
        mem["in_corso"] = False


if "salva_file" in globals() and "_ag_salva_prima" not in globals():
    _ag_salva_prima = salva_file

    def salva_file(nome, fn, messaggio):                              # noqa: F811
        r = _ag_salva_prima(nome, fn, messaggio)
        try:
            ag_pianifica(nome)
        except Exception:
            pass
        return r

try:                                                                  # all'apertura, se sono passate 6 ore dall'ultimo invio (anche dopo un riavvio del server)
    if st.session_state.get("sess") and _ag_ora.time() - _ag_memoria()["quando"] > AG_RIPETI_ORE * 3600 and not st.session_state.get("_ag_aperto"):
        st.session_state["_ag_aperto"] = True
        ag_pianifica()
except Exception:
    pass


# ---------------------------------------------------------------------------------------------------------------------
# il collegamento (lo disegna avvisi_pannello.py in Utilità → Avvisi)
# ---------------------------------------------------------------------------------------------------------------------
_AG_ERRORI = {"pagina": "Google non ha dato il permesso. Nel programma di Google controlla che «Chi può accedere» sia **Chiunque** e che tu abbia toccato **Autorizza accesso**.",
              "segreto": "questo programma di Google è già collegato con un'altra chiave. In Google esegui la funzione **ricomincia**, poi riprova.",
              "indirizzo non valido": "l'indirizzo non è quello giusto: deve iniziare con https://script.google.com/macros/ e finire con /exec",
              "occupato": "Google è occupato: riprova fra un minuto."}


def _ag_testo_ora(ms):
    from zoneinfo import ZoneInfo
    dt = datetime.fromtimestamp(ms / 1000, ZoneInfo("Europe/Rome"))
    g = (dt.date() - adesso().date()).days
    return ("oggi" if g == 0 else "domani" if g == 1 else "ieri" if g == -1 else dt.strftime("%d/%m")) + " alle " + dt.strftime("%H:%M")


def ag_errore(r):
    e = str(r.get("errore") or "nessuna risposta")
    return _AG_ERRORI.get(e, f"Google non risponde bene ({e}). Riprova fra qualche minuto.")


def _ag_copia_html(testo):
    """Pulsante grande «Copia il programma» (27/12/2026: sul telefono l'icona piccola di Streamlit finiva sotto «Menu»). Scrive «Copiato» solo se la copia è riuscita."""
    import json as _j
    return """<meta charset='utf-8'><style>body{margin:0;background:transparent}button{width:100%;height:62px;border:2px solid #7dffb0;border-radius:31px;
background:linear-gradient(135deg,#0b7a3b,#17c964);color:#fff;font:800 19px 'Source Sans Pro',system-ui,sans-serif;box-shadow:0 0 12px rgba(23,201,100,.6)}
button.no{background:#a52727;border-color:#ffb0b0;font-size:15px}textarea{position:fixed;left:0;top:0;width:1px;height:1px;opacity:0;font-size:16px}</style>
<button id='b'>📋 Copia il programma</button><textarea id='t' readonly></textarea><script>
var p=__P__,b=document.getElementById('b'),t=document.getElementById('t');
function si(){b.className='';b.textContent='✅ Copiato! Ora apri Google';setTimeout(function(){b.textContent='📋 Copia di nuovo'},8000)}
function vecchio(){var ok=false;t.value=p;t.focus();t.select();t.setSelectionRange(0,p.length);try{ok=document.execCommand('copy')}catch(e){}t.value='';b.focus();return ok}
b.onclick=function(){if(vecchio())return si();var no=function(){b.className='no';b.textContent='Copia non riuscita: apri «Guarda il programma»'};
try{navigator.clipboard.writeText(p).then(si,no)}catch(e){no()}};
</script>""".replace("__P__", _j.dumps(testo).replace("<", "\\u003c"))


def _ag_ridisegna():
    """Dentro la finestra degli avvisi si ridisegna solo la finestra: un ridisegno completo la chiuderebbe."""
    try:
        st.rerun(scope="fragment")
    except st.errors.StreamlitAPIException:
        st.rerun()


def ag_stato(cfg):
    """L'ultima risposta di Google (richiesta di nuovo dopo 5 minuti)."""
    mem = _ag_memoria()
    r = mem["risposta"]
    if not r or _ag_ora.time() - r.get("letta", 0) > 300:
        r = mem["risposta"] = dict(ag_core().chiama(cfg, "stato", 20), letta=_ag_ora.time())
    return r


def ag_collegato():
    """Vero se gli avvisi a ora precisa li manda Google (vale per tutte le persone dell'app)."""
    try:
        return ag_core().google_collegato(carica_dati(crea_archivio(), AG_FILE) or {})
    except Exception:
        return False


def ag_pannello(d):
    """Solo per il capo famiglia: collega Google, mostra se funziona, manda una prova."""
    cfg = d.get("avvisi_google") if isinstance(d.get("avvisi_google"), dict) else {}
    mem, core = _ag_memoria(), ag_core()
    msg = st.session_state.pop("ag_msg", None)
    with st.expander("🔗 Collegamento con Google" + (" ✅" if cfg.get("url") else ""), expanded=bool(msg) or not cfg.get("url")):
        if msg:
            (st.success if msg[0] else st.error)(msg[1])
        if not cfg.get("url"):
            st.caption("Google manda gli avvisi **all'ora giusta**, è gratis e non dipende da GitHub. Si collega una volta sola, **da un computer** (dal telefono Google non lascia incollare il programma).")
            with open(os.path.join(_cartella, "avvisi_google.gs"), encoding="utf-8") as f:
                programma = f.read()
            st.markdown("**1.** Copia il programma")
            st.iframe(_ag_copia_html(programma), height=76)
            st.markdown("**2.** Apri Google e incollalo al posto delle righe che trovi")
            st.link_button("🌐 Apri Google", "https://script.google.com/home/projects/create", width="stretch")
            st.markdown("**3.** Pubblicalo in Google e copia l'indirizzo che ti dà")
            with st.expander("📄 Guarda il programma"):
                st.code(programma, language="javascript", height=260)
            url = st.text_input("Incolla qui l'indirizzo che ti ha dato Google (finisce con /exec)", key="ag_url", placeholder="https://script.google.com/macros/s/…/exec").strip()
            token = inv_segreto("TELEGRAM_TOKEN") if "inv_segreto" in globals() else ""
            if not token:
                token = st.text_input("Codice del bot di Telegram (lo dà @BotFather; l'app non lo salva)", key="ag_token", type="password").strip()
            if st.button("🔗 Collega Google", key="ag_collega", type="primary", width="stretch"):
                if not core.url_valido(url):
                    st.error("Non va bene: " + _AG_ERRORI["indirizzo non valido"])
                    return
                if not token and "telegram" in core.canali_di(d):
                    st.error("Manca il codice del bot di Telegram: senza, Google non può scriverti lì.")
                    return
                # prima si mette da parte la chiave, poi si collega: se la risposta di Google si perde per strada, al nuovo tentativo si riusa la stessa
                attesa = d.get("avvisi_google_attesa") if isinstance(d.get("avvisi_google_attesa"), dict) else {}
                nuova = {"url": url, "segreto": attesa["segreto"] if attesa.get("url") == url and attesa.get("segreto") else _ag_secrets.token_urlsafe(32),
                         "dal": adesso().isoformat(timespec="minutes")}
                if attesa.get("segreto") != nuova["segreto"]:
                    salva_file(AG_FILE, lambda dd: dd.update({"avvisi_google_attesa": nuova}), "Avvisi: collegamento con Google")
                with st.spinner("Collego Google…"):
                    try:
                        r = ag_invia_ora(crea_archivio(), core, mem, True, "collega", cfg=nuova, token=token)
                    except Exception as e:
                        r = {"ok": False, "errore": type(e).__name__}
                if r.get("ok"):
                    salva_file(AG_FILE, lambda dd: (dd.update({"avvisi_google": nuova}), dd.pop("avvisi_google_attesa", None)), "Avvisi: Google collegato")
                    r = core.chiama(nuova, "prova", 90)
                    st.session_state["ag_msg"] = (True, "Google è collegato. " + ("Ti ho mandato una prova: " + _ag_esiti(r) if r.get("ok") else "Ora tocca «Manda una prova»."))
                else:
                    st.session_state["ag_msg"] = (False, "Non è collegato: " + ag_errore(r))
                _ag_ridisegna()
            return
        r = ag_stato(cfg)
        nato = r.get("dal") or 0
        if not r.get("ok"):
            st.error("⚠️ " + ag_errore(r))
        elif core.google_vivo(r, minuti=30):
            st.success("Funziona. Ultimo controllo " + _ag_testo_ora(r["ultimo_giro"]) + ".")
        elif _ag_ora.time() * 1000 - nato < 20 * 60000:
            st.info("Appena collegato: il primo controllo parte entro 5 minuti.")
        else:
            st.error("⚠️ Il controllo automatico di Google è fermo. Apri il programma in Google e guarda se chiede di nuovo il permesso.")
        if r.get("ok"):
            p = r.get("prossimo")
            st.caption((f"Prossimo avviso: **{(core.CATEGORIE.get(p['tipo']) or ('', p['tipo']))[1]}**, {_ag_testo_ora(p['t'])}. " if p else "Per ora non c'è nessun avviso in programma. ")
                       + ("Ultimo segno di vita di GitHub: " + _ag_testo_ora(r["battito"]) + "." if r.get("battito") else ""))
        c1, c2 = st.columns(2, gap="small")
        if c1.button("📨 Manda una prova", key="ag_prova", width="stretch"):
            with st.spinner("Mando…"):
                r = core.chiama(cfg, "prova", 90)
            st.session_state["ag_msg"] = (True, "Prova: " + _ag_esiti(r)) if r.get("ok") else (False, ag_errore(r))
            _ag_ridisegna()
        if c2.button("Scollega", key="ag_scollega", width="stretch"):
            r = core.chiama(cfg, "spegni", 40)
            if r.get("ok") or r.get("errore") == "da collegare":
                salva_file(AG_FILE, lambda dd: dd.pop("avvisi_google", None), "Avvisi: Google scollegato")
                mem["risposta"], mem["impronta"] = {}, ""
                st.session_state["ag_msg"] = (True, "Google è scollegato: tutti gli avvisi tornano a GitHub.")
            else:
                st.session_state["ag_msg"] = (False, "Non sono riuscito a fermare Google, quindi resta collegato. " + ag_errore(r))
            _ag_ridisegna()


def _ag_esiti(r):
    e = r.get("esiti") or {}
    return ", ".join(f"{c.capitalize()} " + ("✅" if v == "ok" else f"❌ ({v})") for c, v in e.items()) or "nessun canale attivo"
