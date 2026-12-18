# -*- coding: utf-8 -*-
"""Pagina «Utilità»: una raccolta di pulsanti (animati) che avviano un'app o un sito.
Sotto ogni pulsante c'è il nome dell'app (la targa): toccandolo si apre il «bugiardino», cioè la spiegazione di cosa fa.
In cima alla pagina c'è sempre il pulsante «Informazioni» (guida, da info_sezioni.py).

PER AGGIUNGERE UN'ALTRA UTILITÀ: aggiungi un elemento alla lista UTILITA qui sotto (id, nome, link, immagini e bugiardino)
e carica le due immagini (pulsante e targa) nella cartella principale del repository.
Caricato da app_dispensa.py. Se mancano le immagini, la pagina funziona lo stesso con pulsanti di testo."""
import base64
import html
import os
from contextlib import contextmanager

import streamlit as st

UTILITA = [
    {
        "id": "velocity",
        "nome": "Velocity Music",
        "link": "https://velocitymusic.uk/",
        "play": "play.webp",
        "play_tondo": True,
        "targa": "velocity.webp",
        "bugiardino": """**Velocity Music** è un lettore e gestore musicale che consente di accedere gratuitamente all'intera libreria di YouTube tramite un'interfaccia moderna, intuitiva e completamente personalizzabile. Tra i suoi punti di forza spiccano l'assenza totale di pubblicità e la mancanza di costi o abbonamenti.

Il progetto è ancora in fase di sviluppo, ma è già utilizzabile gratuitamente da chiunque. Inoltre, è possibile accedervi come ospiti, senza la necessità di creare un account o effettuare alcuna registrazione.

**Principali vantaggi**
- Accesso gratuito alla libreria musicale di YouTube
- Nessuna pubblicità
- Nessun abbonamento richiesto
- Interfaccia semplice, completa e personalizzabile
- Accesso immediato anche senza registrazione
- Progetto in continua evoluzione e aggiornamento""",
    },
    {
        "id": "wimbi",
        "nome": "Wimbi",
        "link": "https://wimbi.app/it/",
        "play": "wimbi_papero.webp",
        "play_tondo": False,
        "targa": "wimbi.webp",
        "bugiardino": """#### Cerca, tocca, ascolta.
Scrivi una canzone o un artista, tocca un risultato e parte. Il tutorial è tutto qui.
- Cerca per canzone o artista
- Un tocco e si parte
- Niente registrazione, niente attese

#### Playlist per tutti i gusti.
Palestra, concentrazione, viaggi lunghi, domenica mattina, quella canzone in loop: crea una playlist per ogni umore e tienile tutte sul tuo dispositivo.
- Creane quante vuoi
- Riordina i brani come preferisci
- Importa playlist da altre app musicali
- Salvate sul tuo dispositivo
- Sincronizzazione su tutti i tuoi dispositivi *(in arrivo)*

#### La musica non si ferma.
Blocca lo schermo, apri un'altra app, metti il telefono in tasca. Wimbi continua a suonare.
- Suona a schermo spento
- Controlli sulla schermata di blocco
- Va d'accordo con chiamate e altre app

#### Sempre qualcosa di nuovo da indossare.
Wimbi ha tantissimi temi e ne aggiungiamo sempre di nuovi. Scegli quello che si adatta al tuo umore, o lascia che i colori seguano la copertina.
- Tanti temi tra cui scegliere
- Nuovi temi aggiunti di continuo
- Colori che seguono la copertina

#### 17 lingue
Wimbi segue la lingua del tuo telefono e puoi cambiarla quando vuoi nelle Impostazioni.
English (Inglese) · Italiano · Español (Spagnolo) · Français (Francese) · Deutsch (Tedesco) · Português, Portugal (Portoghese) · Português, Brasil (Portoghese del Brasile) · Русский (Russo) · Türkçe (Turco) · हिन्दी (Hindi) · Bahasa Indonesia (Indonesiano) · 日本語 (Giapponese) · 한국어 (Coreano) · ไทย (Thailandese) · Tiếng Việt (Vietnamita) · 简体中文 (Cinese semplificato) · 繁體中文 (Cinese tradizionale)

#### Nessun account richiesto. E resterà così.
Puoi usare Wimbi senza account, oggi e in futuro. La tua libreria resta sul tuo dispositivo.
- Nessuna registrazione per iniziare
- Playlist salvate sul tuo dispositivo
- Usare Wimbi senza account sarà sempre possibile

#### Schermo spento. Musica accesa.
Wimbi è fatta per non darti fastidio, mentre cammini, lavori o guidi.
- Controlli da schermata di blocco e widget
- Riprende dopo chiamate e interruzioni
- Cambi brano fluidi""",
    },
    {
        "id": "rechord",
        "nome": "ReChord",
        "link": "https://github.com/dabestakoh/ReChord/releases/latest",
        "play": "rechord_play.webp",
        "play_tondo": False,
        "targa": "rechord.webp",
        "installa": True,          # app Android: il pulsante apre la finestra «Installa / Apri» (vedi _dialogo_rechord)
        "bugiardino": """**ReChord** è un lettore musicale **gratuito e senza pubblicità** per telefoni **Android**: dà accesso a tutta la musica di YouTube Music con un'interfaccia curata, ed è **già tradotto in italiano** (segue la lingua del telefono).

**Cosa sa fare**
- Ascolto gratuito di brani, album e playlist, anche a schermo spento
- **Testi delle canzoni sincronizzati**, che scorrono insieme alla musica
- **AutoMix** e riproduzione automatica di brani simili («Familiar» e «Discovery»)
- Tre aspetti per la schermata di ascolto: **Default**, **Vinile** (16 finiture con braccio del giradischi) e **Poster**
- Audio ad alta qualità: equalizzatore a 12 bande, uscita verso DAC USB fino a 32 bit/384 kHz
- La tua musica sul telefono (anche su scheda SD o chiavetta USB), con playlist e modifica dei tag
- Scaricamento dei brani per ascoltarli senza internet
- «Ascolta insieme»: la stessa musica, nello stesso momento, con altre persone
- Nessun account obbligatorio, nessun abbonamento

**Come si installa:** tocca l'icona di ReChord qui in Utilità: la finestra ti accompagna passo passo (si fa una volta sola).

**Chi l'ha fatta:** ReChord è un progetto libero di [@dabestakoh](https://github.com/dabestakoh/ReChord), costruito su [BitChord](https://github.com/kushagrasinghx/BitChord) di Kushagra Singh e collaboratori. Licenza **GNU GPL-3.0**: il codice è pubblico e libero. VitaMemo la installa dal sito ufficiale del progetto, senza modificarla.""",
    },
    {
        "id": "orbe",
        "nome": "Radio Orbe",
        "link": "https://orberadio.com/",
        "play": "orbe_play.webp",
        "play_tondo": False,
        "targa": "orbe.webp",
        "targa_proporzioni": "600/422",   # la targa di Radio Orbe è più alta delle altre (scritta su due righe)
        "bugiardino": """**Radio Orbe** è una radio in diretta da **tutto il mondo**, gratuita, che si usa dal browser: fai girare il **globo terrestre**, tocca un punto e ascolti le stazioni radio di quella zona, dal vivo.

**Principali vantaggi**
- **Migliaia di stazioni radio** in diretta da ogni paese
- Si sceglie la radio **esplorando il mappamondo**: un tocco e parte
- Pulsante **«Sorpréndeme»** («sorprendimi»): sceglie per te una radio a caso
- **Gratis, senza pubblicità e senza registrazione**
- Funziona dal telefono e dal computer, senza installare nulla; c'è anche una versione **Lite**, più leggera, per i telefoni meno potenti

**La lingua:** il sito è in **spagnolo**, con il tasto **EN** per passare all'inglese; i comandi sono pochi e si capiscono anche senza leggere.

**Chi l'ha fatta:** Radio Orbe è un progetto di Vibea Studio (vibeastudio.dev); sul sito c'è il pulsante «Apoyar» per sostenerlo con un'offerta libera, se vuoi.""",
    },
]


def _cartella_ut():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return "."


@st.cache_resource(show_spinner=False)
def _ut_uri_cache(nome, data_file):
    try:
        with open(os.path.join(_cartella_ut(), nome), "rb") as fh:
            return "data:image/webp;base64," + base64.b64encode(fh.read()).decode()
    except OSError:
        return ""


def _ut_uri(nome):
    try:
        data = os.path.getmtime(os.path.join(_cartella_ut(), nome))
    except OSError:
        data = 0
    uri = _ut_uri_cache(nome, data)
    return (vm_url_file(uri) if "vm_url_file" in globals() else uri)


@st.dialog("📖 Bugiardino", width="large")
def _dialogo_bugiardino(idu):
    u = next((x for x in UTILITA if x["id"] == idu), None)
    if not u:
        return
    targa = _ut_uri(u["targa"])
    if targa:
        st.markdown(f"<div style='text-align:center;margin-bottom:8px'><img src='{targa}' alt='{html.escape(u['nome'])}' "
                    "style='width:min(320px,80%);height:auto'></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"### {u['nome']}")
    st.markdown(u["bugiardino"])
    if u.get("installa"):
        st.info("📲 Per installarla o aprirla chiudi questa finestra e tocca l'icona di " + u["nome"] + ".")
        return
    st.markdown(f"🔗 Indirizzo: {u['link']}")
    st.link_button("🎵 Avvia " + u["nome"], u["link"], type="primary")


RC_PAGINA = "https://github.com/dabestakoh/ReChord/releases/latest"
RC_PACCHETTO = "com.music.rechord"
RC_APRI = ("intent://#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;"
           f"package={RC_PACCHETTO};S.browser_fallback_url=https%3A%2F%2Fgithub.com%2Fdabestakoh%2FReChord%2Freleases%2Flatest;end")


# Online VitaMemo sta in una finestra (iframe) dentro la pagina di Streamlit Cloud: un link «intent://» aperto lì dentro
# fa vedere la faccina triste di Chrome, e in una scheda nuova una pagina vuota (Leo, 14/12/2026). Android apre un'app
# solo se è la PAGINA PRINCIPALE a seguire il link, toccato dalla persona. Questo script, al tocco su un link «intent:»,
# crea lo stesso link nella pagina principale (è dello stesso sito, quindi raggiungibile) e lo segue da lì.
RC_INTENT_JS = ("(function(){if(window.__rcIntentOK)return;window.__rcIntentOK=1;"
                "document.addEventListener('click',function(ev){var a=ev.target&&ev.target.closest?ev.target.closest('a[href^=\"intent:\"]'):null;"
                "if(!a)return;var T=null;try{if(window.top&&window.top!==window&&window.top.document)T=window.top}catch(e){T=null}"
                "if(!T)return;ev.preventDefault();ev.stopPropagation();"
                "try{var b=T.document.createElement('a');b.href=a.getAttribute('href');b.target='_self';b.style.display='none';"
                "T.document.body.appendChild(b);b.click();setTimeout(function(){try{b.remove()}catch(e){}},2000);}"
                "catch(e){try{T.location.href=a.getAttribute('href')}catch(e2){window.location.href=a.getAttribute('href')}}},true);})();")


def rc_apri_app_js():
    """Fa funzionare i link che aprono un'app del telefono (intent://) anche dentro la finestra di Streamlit Cloud."""
    f = globals().get("_inietta")
    if callable(f):
        try:
            f(RC_INTENT_JS)
        except Exception:
            pass


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _rc_ultima_versione():
    """L'ultima versione pubblicata di ReChord (dal sito ufficiale su GitHub): (nome versione, link diretto all'APK «universale»)."""
    try:
        import requests as _rc_rq
        r = _rc_rq.get("https://api.github.com/repos/dabestakoh/ReChord/releases/latest", timeout=8,
                       headers={"Accept": "application/vnd.github+json", "User-Agent": "VitaMemo/1.0 (app personale)"})
        if r.status_code != 200:
            return None, None
        d = r.json()
        apk = [a for a in d.get("assets", []) if str(a.get("name", "")).lower().endswith(".apk")]
        # l'APK «universale» (senza _arm64-v8a, _x86_64…) va bene su tutti i telefoni
        univ = [a for a in apk if "_arm" not in a["name"] and "_x86" not in a["name"]]
        scelta = (univ or [a for a in apk if "arm64-v8a" in a["name"]] or apk or [None])[0]
        return (d.get("tag_name") or d.get("name")), (scelta or {}).get("browser_download_url")
    except Exception:
        return None, None


def _rc_e_android():
    try:
        return "android" in str(st.context.headers.get("User-Agent", "")).lower()
    except Exception:
        return False


@st.dialog("🎵 ReChord", width="large")
def _dialogo_rechord():
    targa = _ut_uri("rechord.webp")
    if targa:
        st.markdown(f"<div style='text-align:center;margin-bottom:6px'><img src='{targa}' alt='ReChord' "
                    "style='width:min(300px,78%);height:auto'></div>", unsafe_allow_html=True)
    st.markdown("Musica gratis, **senza pubblicità**, con i testi delle canzoni. ReChord è un'app per **telefoni Android** "
                "e si presenta **già in italiano** (segue la lingua del telefono).")
    versione, apk = _rc_ultima_versione()
    android = _rc_e_android()
    if not android:
        st.info("📱 ReChord funziona solo sui telefoni e tablet **Android**: apri VitaMemo dal telefono Android e tocca di nuovo "
                "l'icona di ReChord. Su iPhone e computer puoi usare **Velocity Music** o **Wimbi**, qui accanto.")

    if android:
        st.markdown("#### ▶️ È già installata?")
        st.markdown(f"<a href='{RC_APRI}' target='_top' style='display:block;text-align:center;padding:12px;border-radius:14px;font-weight:800;"
                    "text-decoration:none;color:#fff;background:linear-gradient(90deg,#8b5cf6,#d946ef,#f43f5e)'>▶️ Apri ReChord</a>",
                    unsafe_allow_html=True)
        st.caption("Se non è ancora installata, si apre la pagina da cui scaricarla. Se non succede nulla, aprila dalle app del telefono: "
                   "l'icona si chiama **ReChord**.")
        rc_apri_app_js()

    st.markdown("#### 📲 Installala (una volta sola)")
    if apk:
        st.link_button(f"⬇️ Scarica ReChord {versione or ''}".strip(), apk, type="primary", use_container_width=True)
    else:
        st.link_button("⬇️ Scarica ReChord (pagina ufficiale)", RC_PAGINA, type="primary", use_container_width=True)
        st.caption("Nella pagina, sotto «Assets», tocca il file che finisce con **.apk** e non ha _arm o _x86 nel nome.")
    st.markdown("""1. Tocca **⬇️ Scarica ReChord** e conferma lo scaricamento (il file è grande: meglio col Wi‑Fi).
2. A scaricamento finito tocca **Apri** nella notifica (oppure apri il file dalla cartella **Download**).
3. La prima volta il telefono chiede il permesso: tocca **Impostazioni** → attiva **Consenti da questa fonte** → torna indietro.
4. Tocca **Installa**. Se compare Play Protect, tocca **Altri dettagli** → **Installa comunque** (l'app è libera e pubblica, ma non sta nel Play Store).
5. Tocca **Apri**: ReChord è pronta, in italiano. Da ora la trovi tra le app del telefono, oppure qui con **▶️ Apri ReChord**.""")
    with st.expander("🇮🇹 E se la vedo in inglese?"):
        st.markdown("ReChord usa la lingua del telefono. Se il telefono è in italiano ma l'app no: **Impostazioni del telefono → "
                    "App → ReChord → Lingua dell'app → Italiano** (Android 13 e successivi).")
    with st.expander("⚠️ Hai «ReChord Preview»? Gli aggiornamenti non si installano"):
        st.markdown("""Se l'aggiornamento dentro l'app dice **«Downloaded APK is not com.rechord.preview»**, sul telefono hai la versione
**di prova** («ReChord Preview»): gli aggiornamenti ufficiali sono per la versione **normale**, che è un'altra app. La Preview
non potrà mai aggiornarsi da sola. Si sistema **una volta sola**, poi gli aggiornamenti arrivano sempre dentro l'app:
1. Nella Preview: **Impostazioni → Backup e ripristino → Esporta dati** e salva il file (tiene impostazioni e cronologia).
2. Qui sopra tocca **⬇️ Scarica ReChord** e installala: è la versione ufficiale, si affianca alla Preview senza toccarla.
3. Apri la nuova **ReChord**: **Impostazioni → Backup e ripristino → Importa dati** e scegli il file del punto 1.
4. Quando tutto è a posto, disinstalla **ReChord Preview** (tieni premuta l'icona → **Disinstalla**).

Da quel momento, quando l'app dice «Aggiornamento software», tocca **Scarica ora**: si installa da sola.""")
    with st.expander("🔄 Aggiornarla"):
        st.markdown("Quando esce una versione nuova, ReChord te lo dice da sola («Aggiornamento software» → **Scarica ora**). "
                    "Oppure torna qui e tocca di nuovo **⬇️ Scarica ReChord**: si installa sopra la vecchia e tieni playlist e impostazioni." + (f" Versione più recente ora: **{versione}**." if versione else ""))
    st.caption("ReChord è software libero (GNU GPL-3.0) di @dabestakoh, derivato da BitChord di Kushagra Singh e collaboratori. "
               "Codice: https://github.com/dabestakoh/ReChord · Non è collegata a YouTube o Google.")


def _ut_blocco(u, compatto=False):
    k = u["id"]
    larg_play = "min(110px,17vw)" if compatto else "min(190px,52vw)"      # compatto: le quattro icone stanno affiancate anche sul telefono
    larg_targa = "min(150px,18vw)" if compatto else "min(340px,86vw)"
    corto = "font-size:.68rem" if compatto else "font-size:.8rem"
    play = _ut_uri(u["play"])
    targa = _ut_uri(u["targa"])
    css = "<style>"
    if play:
        css += (f".st-key-ut_play_{k} [data-testid='stLinkButton'],.st-key-ut_play_{k} [data-testid='stButton']{{display:flex;justify-content:center}}"
                f".st-key-ut_play_{k} a,.st-key-ut_play_{k} button{{background:url('{play}') center/contain no-repeat !important;border:0 !important;"
                "box-shadow:none !important;color:transparent !important;width:" + larg_play + " !important;height:auto !important;"
                "aspect-ratio:1/1;min-height:0 !important;padding:0 !important;" + ('border-radius:50% !important;' if u.get("play_tondo", True) else "border-radius:0 !important;") +
                "animation:ut-batte 2s ease-in-out infinite}"
                f".st-key-ut_play_{k} a:active,.st-key-ut_play_{k} button:active{{transform:scale(.93);animation:none}}"
                f".st-key-ut_play_{k} a p,.st-key-ut_play_{k} button p{{font-size:0 !important}}")
    if targa:
        css += (f".st-key-ut_nome_{k} [data-testid='stButton']{{display:flex;justify-content:center}}"
                f".st-key-ut_nome_{k} button{{background:url('{targa}') center/contain no-repeat !important;border:0 !important;"
                "box-shadow:none !important;color:transparent !important;width:" + larg_targa + " !important;height:auto !important;"
                "aspect-ratio:" + u.get("targa_proporzioni", "760/233") + ";min-height:0 !important;padding:0 !important;border-radius:0 !important}"
                f".st-key-ut_nome_{k} button p{{font-size:0 !important}}")
    css += "</style>"
    st.markdown(css, unsafe_allow_html=True)
    with st.container(key=f"ut_play_{k}"):
        if u.get("installa"):        # app da installare sul telefono: si apre la finestra «Apri / Installa»
            if st.button("▶️ Avvia " + u["nome"], key=f"ut_play_btn_{k}", help="Tocca per aprire o installare " + u["nome"]):
                _dialogo_rechord()
        else:
            st.link_button("▶️ Avvia " + u["nome"], u["link"], help="Tocca per avviare " + u["nome"])
    st.markdown(f"<div style='text-align:center;{corto};opacity:.75;margin:0 0 6px'>👆 Tocca per avviare</div>",
                unsafe_allow_html=True)
    with st.container(key=f"ut_nome_{k}"):
        premuto = st.button(u["nome"], key=f"ut_nome_btn_{k}", help="Tocca per leggere di cosa si tratta")
    st.markdown(f"<div style='text-align:center;{corto};opacity:.75;margin:0 0 {6 if compatto else 18}px'>👆 {'Tocca il nome' if compatto else 'Tocca il nome: bugiardino'}</div>",
                unsafe_allow_html=True)
    if premuto:
        _dialogo_bugiardino(k)


@contextmanager
def ut_riquadro(chiave, icona, titolo, a_cosa, colore):
    """Un riquadro colorato con il nome e una riga che dice a cosa serve: dentro ci va il suo contenuto."""
    st.markdown(f"<style>.st-key-utq_{chiave}{{border:2px solid {colore} !important;border-radius:20px !important;"
                f"background:{colore}1c !important;margin-bottom:14px}}"
                f".utq-testa-{chiave}{{background:{colore};color:#fff;border-radius:14px;padding:10px 14px;margin:0 0 8px;line-height:1.25}}"
                f".utq-testa-{chiave} b{{font-size:1.12rem;display:block}}.utq-testa-{chiave} span{{font-size:.85rem;opacity:.95}}</style>",
                unsafe_allow_html=True)
    with st.container(border=True, key=f"utq_{chiave}"):
        st.markdown(f"<div class='utq-testa-{chiave}'><b>{icona} {html.escape(titolo)}</b><span>{html.escape(a_cosa)}</span></div>",
                    unsafe_allow_html=True)
        yield


def ut_gruppo(icona, titolo, a_cosa, colore):
    """La striscia che separa i due gruppi: strumenti DELL'app e strumenti FUORI dall'app."""
    st.markdown(f"<div style='border-left:8px solid {colore};padding:6px 12px;margin:18px 0 10px;border-radius:6px;background:{colore}22'>"
                f"<div style='font-size:1.15rem;font-weight:800'>{icona} {html.escape(titolo)}</div>"
                f"<div style='font-size:.85rem;opacity:.85'>{html.escape(a_cosa)}</div></div>", unsafe_allow_html=True)


def _ut_chiama(nome):
    """Disegna un pezzo della pagina, se c'è; un errore in un pezzo non rompe gli altri."""
    f = globals().get(nome)
    if not callable(f):
        return
    try:
        f()
    except Exception as ex:
        st.warning(f"Questa parte non è disponibile ({type(ex).__name__}).")


def _ut_admin():
    return bool((st.session_state.get("sess") or {}).get("admin"))


def schermata_utilita():
    """La pagina Utilità (si apre dalla Home con la terza icona). Due gruppi: 🔧 per far funzionare l'app · 🌐 strumenti fuori dall'app."""
    st.markdown(
        "<style>@keyframes ut-batte{0%,100%{transform:scale(1);filter:drop-shadow(0 4px 6px rgba(0,0,0,.3))}"
        "50%{transform:scale(1.06);filter:drop-shadow(0 0 16px rgba(0,200,215,.95))}}"
        ".ut-hero{background:linear-gradient(135deg,#00838f 0%,#00acc1 55%,#4dd0e1 100%);color:#fff;padding:20px 24px;"
        "border-radius:24px;margin:6px 0 12px;box-shadow:0 10px 30px rgba(0,0,0,.15)}"
        ".ut-hero h1{margin:0;font-size:1.8rem;color:#fff;padding:0}.ut-hero p{margin:4px 0 0;opacity:.92}</style>",
        unsafe_allow_html=True)
    nav_barra("utilita")                                 # ← Archivio
    st.markdown("<div class='ut-hero'><h1>🧰 Utilità</h1><p>Scegli il riquadro colorato: strumenti per l'app o da usare fuori dall'app</p></div>",
                unsafe_allow_html=True)
    if "pulsante_info" in globals():                      # il pulsante Informazioni sta sempre in alto
        pulsante_info("utilita")

    ut_gruppo("🔧", "Per far funzionare l'app", "Copie di sicurezza, cose eliminate, scambio dati, aspetto e telefono", "#1565c0")
    with ut_riquadro("sicurezza", "🛟", "Sicurezza dei tuoi dati", "Copia di riserva, ripristino, spazio · cestino delle cose eliminate", "#2e7d32"):
        _ut_chiama("bk_blocco_utilita")
        _ut_chiama("cs_blocco_utilita")
    with ut_riquadro("scambio", "📦", "Scambio con altre persone", "Mandare i tuoi dati a un altro utente di VitaMemo o riceverli", "#ef6c00"):
        _ut_chiama("sc_blocco_utilita")
    with ut_riquadro("aspetto", "⚙️", "Aspetto e telefono", "Testi più grandi, radio, freccia «torna su», libera spazio sul telefono", "#0277bd"):
        _ut_chiama("pn_blocco_utilita")
    with ut_riquadro("meteo", "🌦️", "Avvisi meteo", "Caldo, gelo, pioggia e vento: avvisi utili in Salute, Auto e Animali", "#f59e0b"):
        _ut_chiama("mt_blocco_utilita")
    with ut_riquadro("ocr", "📝", "Da foto a testo", "Fotografa una pagina o carica un PDF scansionato: testo da copiare, file e tabelle in Excel (DeepSeek-OCR)", "#00897b"):
        _ut_chiama("dso_pannello_utilita")
    if _ut_admin():
        with ut_riquadro("ia", "🤖", "Intelligenza artificiale", "Solo per l'amministratore: chiavi gratuite per leggere documenti, manoscritti e spie", "#6a1b9a"):
            _ut_chiama("il_blocco_utilita")
    if _ut_admin():
        with ut_riquadro("tecnico", "🩺", "Controllo tecnico", "Solo per l'amministratore: l'app funziona bene?", "#546e7a"):
            _ut_chiama("ct_blocco_utilita")

    ut_gruppo("🌐", "Strumenti da usare fuori dall'app", "Si aprono in una nuova scheda del browser: l'app non manda loro i tuoi dati", "#8e24aa")
    with ut_riquadro("pdf", "📄", "Utilità PDF", "Crea, unisci, comprimi, converti, modifica e firma i PDF con i servizi più usati", "#c62828"):
        _ut_chiama("upd_pannello")
    with ut_riquadro("preferite", "⭐", "App preferite", "I tuoi servizi online preferiti, con una breve descrizione: si aprono sempre in italiano", "#ff8f00"):
        _ut_chiama("apf_blocco_utilita")
    with ut_riquadro("compleanni", "🎂", "Compleanni", "Le persone che ami: data, segno, contatti e una candela per chi non c'è più", "#e91e63"):
        _ut_chiama("cp_blocco_utilita")
    with ut_riquadro("musica", "🎵", "Utilità musicali", "Ascolta musica e radio da tutto il mondo gratis, senza pubblicità e senza registrarti · ReChord si installa sul telefono Android", "#7b1fa2"):   # sempre l'ULTIMO riquadro della pagina
        st.markdown("<style>.st-key-ut_musica_riga [data-testid='stHorizontalBlock']{flex-wrap:nowrap !important;gap:.5rem !important}"
                    ".st-key-ut_musica_riga [data-testid='stColumn']{min-width:0 !important;flex:1 1 0 !important;width:auto !important}</style>", unsafe_allow_html=True)
        with st.container(key="ut_musica_riga"):
            for col, u in zip(st.columns(len(UTILITA), gap="small"), UTILITA):          # le icone AFFIANCATE
                with col:
                    _ut_blocco(u, compatto=True)
