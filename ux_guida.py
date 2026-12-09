# ---------------------------------------------------------------------------------------------------------------------
# UX GUIDA — gruppi E e F (stesso interruttore degli altri: ux_gruppi nei Secrets; senza la riga sono accesi).
#
#   E  Modalità guidata (facoltativa, scelta da ogni persona): sulla Home «🧭 Che cosa vuoi fare?» con frasi semplici.
#      Toccandone una l'app porta nella sezione giusta, apre la scheda giusta, illumina il pulsante da toccare e
#      accompagna «Passo 1 di 3» con «Indietro», «Avanti», «Ascolta» (voce del telefono) ed «Esci dalla guida».
#      La guida non tocca mai quello che hai scritto: tornare indietro non cancella niente.
#   F  «Dimmi che cosa devi fare»: si scrive (o si detta col microfono) una frase come «devo pagare una bolletta»;
#      l'app capisce con parole chiave (gratis, senza internet, senza IA a pagamento), dice cosa ha capito e chiede
#      conferma prima di portarti lì. Non salva e non cambia mai niente da sola.
# ---------------------------------------------------------------------------------------------------------------------
import html as _ux_h
import json as _ux_json
import re as _ux_re
import unicodedata as _ux_ud

_UXG = ux_gruppi() if "ux_gruppi" in globals() else set()

# ogni compito: (id, icona, frase, sezione, passi, parole chiave). Un passo: (scheda da aprire, testo del pulsante da illuminare, spiegazione)
_UX_COMPITI = [
    ("prodotto", "🥫", "Aggiungere un prodotto alla dispensa", "dispensa", [
        ("Aggiungi", "Nome del prodotto", "Scrivi il nome del prodotto. Se hai la confezione in mano puoi anche inquadrare il codice a barre: l'app compila da sola."),
        ("Aggiungi", "Quante unità", "Scrivi quante confezioni hai e, se c'è, la data di scadenza stampata sulla confezione."),
        ("Aggiungi", "Salva in dispensa", "Tocca «💾 Salva in dispensa». Quando compare «✅ Salvato», il prodotto è nella tua dispensa."),
    ], ["prodott", "dispensa", "cibo", "alimen", "confezion", "scatol", "barattol", "latte", "pasta", "~aggiung", "~ho comprato", "~ho preso", "~comprato", "~messo in"]),
    ("scadenze", "⏰", "Vedere cosa sta per scadere", "scadenziario", [
        (None, "Scadute", "Qui trovi tutte le scadenze di VitaMemo in un posto solo: quelle già passate, quelle di oggi, dei prossimi 7 e 30 giorni."),
        (None, "Cerca e filtra", "Se cerchi una cosa precisa, tocca «🔎 Cerca e filtra» e scrivi una parola."),
    ], ["~scade", "scadut", "in scadenza", "cosa scade", "scadenze"]),
    ("spesa", "🛒", "Fare la lista della spesa", "dispensa", [
        ("Spesa", None, "Si è aperta la scheda «Spesa»: qui c'è la tua lista. Scrivi quello che devi comprare e salvalo."),
        ("Spesa", None, "Al supermercato, tocca le cose che hai preso per spuntarle."),
    ], ["~spesa", "~comprare", "da comprare", "lista della spesa", "~lista", "~supermercat", "~negozio"]),
    ("medicinale", "💊", "Aggiungere un medicinale", "salute", [
        ("Medicinali", "Aggiungi medicinale", "Tocca «➕ Aggiungi medicinale» (è illuminato)."),
        ("Medicinali", None, "Scrivi il nome del medicinale e la scadenza che trovi sulla scatola, poi salva. Comparirà «✅ Salvato»."),
    ], ["medicin", "farmaco", "farmaci", "pastigl", "compress", "sciropp", "gocce", "pillol"]),
    ("visita", "🩺", "Segnare una visita o un esame", "salute", [
        ("Visite", None, "Si è aperta la scheda «Visite»: qui segni visite, esami e referti."),
        ("Visite", "Aggiungi visita", "Tocca il pulsante per aggiungere (è illuminato), scrivi la data e il tipo di visita, poi salva."),
    ], ["visita", "esame", "esami", "analisi", "dottore", "medico", "referto", "ecografia", "radiografia"]),
    ("documento", "🪪", "Conservare un documento (carta d'identità, patente…)", "documenti", [
        (None, "Aggiungi un documento", "Tocca «➕ Aggiungi un documento» (è illuminato)."),
        (None, None, "Scegli che documento è, scrivi la scadenza e fai una foto o carica il file. L'app ti avviserà 6 e 3 mesi prima della scadenza."),
    ], ["document", "carta d'identita", "carta di identita", "identita", " patente", " passaporto", "tessera", "codice fiscale"]),
    ("bolletta", "💡", "Inserire una bolletta o una fattura arrivata", "casa", [
        ("Documenti", "Scatta foto", "Sei in Casa, scheda «📚 Documenti». Tocca «📷 Scatta foto» (è illuminato) e fotografa la bolletta, oppure carica il PDF che ti è arrivato."),
        ("Documenti", None, "L'app legge da sola ente, importo e scadenza e te li propone: controllali e salva. Se la bolletta non è ancora pagata, l'app te lo ricorderà prima della scadenza."),
    ], ["bollett", "fattur", "luce", "gas", "acqua", "enel", "telefono", "internet", "~pagare", "~pago", "~arrivata", "~arrivato"]),
    ("ricevuta", "🧾", "Aggiungere la ricevuta di una bolletta pagata", "casa", [
        ("Documenti", "Scatta foto", "Sei in Casa, scheda «📚 Documenti». Tocca «📷 Scatta foto» (è illuminato) e fotografa la ricevuta, oppure carica il PDF o la schermata del pagamento."),
        ("Documenti", "Allega come ricevuta", "L'app riconosce che è una ricevuta e cerca da sola la bolletta giusta. Se è quella, tocca «✅ Allega come ricevuta di pagamento»: la bolletta risulta pagata."),
        ("Documenti", "I tuoi documenti", "Altro modo: scorri fino a «📚 I tuoi documenti», apri la bolletta e tocca «📎 Aggiungi ricevute»."),
    ], ["ricevut", "quietanz", "contabile", "bonifico", "bollettino pagato", "ho pagato", "pagata", "pagato", "bollett", "fattur", "~aggiung", "~allega"]),
    ("promemoria", "⏰", "Ricordarmi una scadenza (rata, affitto, tassa…)", "scadenziario", [
        (None, "Nuova scadenza personale", "Tocca «➕ Nuova scadenza personale» (è illuminato)."),
        (None, None, "Scrivi che cosa devi ricordare (per esempio «Rata della macchina») e il giorno. Salva: l'app te lo ricorderà."),
    ], ["~ricord", "promemoria", "rata", "rate", "affitto", "tassa", "tasse", "imu", "tari", "bollo", "scadenza personale", "~pagare", "~pago"]),
    ("messaggio", "💬", "Scrivere un messaggio a un familiare", "chat", [
        (None, None, "Scegli la persona a cui vuoi scrivere toccando il suo nome."),
        (None, "Invia", "Scrivi il messaggio in basso e tocca «Invia»."),
    ], ["messaggio", "messaggi", "~scrivere a", "~scrivo a", "~chat", "~dire a", "~avvisare"]),
    ("appuntamento", "📅", "Segnare un appuntamento", "salute", [
        (None, "Appuntamenti", "Tocca «📅 Appuntamenti» (è illuminato): lì trovi e aggiungi tutti gli appuntamenti."),
    ], ["appuntament", "prenotaz", "prenotato", "incontro"]),
    ("farmacia", "🔎", "Trovare una farmacia aperta", "salute", [
        (None, "Trova una farmacia aperta", "Tocca «🔎 Trova una farmacia aperta» (è illuminato)."),
    ], ["farmacia aperta", "farmacia di turno", "farmacia", "farmacie"]),
    ("offerte", "🏆", "Trovare dove costa meno e le offerte", "spesa_smart", [
        (None, "Dove costa meno", "Tocca «🏆 Dove costa meno» (è illuminato): vedi in quale negozio i tuoi prodotti costano meno."),
        (None, "Offerte interessanti", "Per le offerte dei volantini tocca «🔥 Offerte interessanti»."),
    ], ["offert", "volantin", "sconto", "sconti", "costa meno", "risparmi", "conviene", "prezzi", "supermercato piu"]),
    ("prezzo", "⚡", "Segnare il prezzo di un prodotto", "spesa_smart", [
        (None, "Inserisci un prezzo", "Tocca «⚡ Inserisci un prezzo» (è illuminato), poi scrivi prodotto, negozio e prezzo, e salva."),
    ], ["prezzo", "quanto costa", "costava", "~segnare il prezzo"]),
    ("scontrino", "🧾", "Caricare uno scontrino della spesa", "spesa_smart", [
        (None, "Scontrino", "Tocca «🧾 Scontrino» (è illuminato) e fotografa lo scontrino: l'app legge prodotti e prezzi."),
    ], ["scontrin"]),
    ("busta", "💶", "Vedere o caricare la busta paga", "lavoro", [
        (None, "Buste paga", "Tocca «💶 Buste paga» (è illuminato): qui carichi la busta paga del mese e la controlli."),
    ], ["busta paga", "buste paga", "stipendio", "cedolino", "tredicesima", "~lavoro"]),
    ("ore", "📒", "Segnare le ore di lavoro", "lavoro", [
        (None, "Foglio ore", "Tocca «📒 Foglio ore» (è illuminato) e segna le ore del giorno."),
        (None, "Controllo ore", "Per confrontare le ore segnate con la busta paga tocca «🧮 Controllo ore»."),
    ], ["ore di lavoro", "foglio ore", "straordinar", "turno", "turni", "timbratur", "ore lavorate"]),
    ("auto", "🚗", "Bollo, assicurazione o revisione dell'auto", "auto", [
        (None, "Imposta le scadenze", "Sei nella sezione Auto. Se c'è «⏰ Imposta le scadenze» (illuminato), toccalo; altrimenti scegli la tua auto e apri le sue scadenze."),
        (None, None, "Scrivi la data del bollo, dell'assicurazione o della revisione e salva: l'app te lo ricorderà prima."),
    ], ["auto", "macchina", "bollo", "assicurazion", "revision", "tagliando", "veicolo", "moto"]),
    ("patente", "🪪", "Patente e multe", "auto", [
        (None, "Patente e multe", "Tocca «🪪 Patente e multe» (è illuminato): qui trovi la patente, i punti e le multe."),
    ], ["multa", "multe", "punti della patente", "punti patente"]),
    ("animale", "🐾", "Aggiungere un animale o le sue visite dal veterinario", "animali", [
        (None, "Aggiungi animale", "Se l'animale non c'è ancora, tocca «➕ Aggiungi animale» (è illuminato)."),
        (None, None, "Tocca il nome dell'animale per segnare vaccini, visite dal veterinario e medicine."),
    ], ["animal", "cane", "gatto", "veterinar", "cucciol", "antiparassit"]),
    ("compleanno", "🎂", "Ricordare un compleanno", "utilita", [
        (None, "Compleanni", "Tocca «Compleanni» (è illuminato) e aggiungi la persona con la sua data di nascita."),
    ], ["compleann", "anniversari", "festeggi", "auguri"]),
    ("copia", "🛟", "Fare una copia di sicurezza dei dati", "utilita", [
        (None, "Copia di sicurezza", "Tocca «🛟 Copia di sicurezza, ripristino e spazio» (è illuminato) e segui le istruzioni."),
    ], ["copia di sicurezza", "backup", "salvare tutto", "ripristin"]),
    ("cestino", "🗑️", "Ritrovare una cosa cancellata", "utilita", [
        (None, "Cestino", "Apri «🗑️ Cestino» (è illuminato): lì ci sono le cose cancellate, e puoi rimetterle a posto."),
    ], ["cestino", "cancellat", "eliminat", "ho cancellato", "recuper", "sparit"]),
    ("menu", "🔑", "Cambiare la password, la lingua o uscire", "", [
        (None, None, "Si è aperto il menu a sinistra: lì trovi «Esci», la password e la lingua. Per chiuderlo tocca fuori dal menu."),
    ], ["password", "~uscire", "~esci ", "~esco", "lingua", "disconnett", "logout"]),
]
_UX_C = {c[0]: c for c in _UX_COMPITI}


def _ux_bcp():
    """La lingua della voce (ascolto e lettura) uguale a quella scelta nell'app: it-IT, en-GB, ar-SA…"""
    try:
        lg = lingua()
    except Exception:
        lg = "it"
    return (globals().get("LINGUE_BCP47") or {}).get(lg) or {"pt": "pt-PT"}.get(lg, "it-IT")

# F a voce: pulsante «🎤 Tocca e parla». Usa il riconoscimento vocale di Chrome (gratis, nessuna chiave). La frase detta finisce
# nella casella e parte da sola (come toccare «Capisci e aiutami»); la risposta viene letta ad alta voce.
# L'app NON fa niente da sola: chiede sempre «Sì, portami lì» prima di spostarsi.
def _ux_js_parla():
    T = {"parla": "🎤 " + t("Tocca e parla"), "ascolto": "🔴 " + t("Ti ascolto… parla ora"),
         "nulla": t("Non ho sentito niente: tocca di nuovo e parla."),
         "permesso": t("Il telefono non mi lascia usare il microfono: quando te lo chiede, tocca «Consenti»."),
         "manca": t("Su questo telefono la voce non funziona: scrivi la frase nella casella.")}
    return ("<div class='ux-parla-box'><button type='button' class='ux-parla'>"
            + _ux_h.escape(T["parla"]) + "</button><div class='ux-parla-msg'></div></div>"
            "<style>.ux-parla{width:100%;min-height:56px;border-radius:16px;border:0;background:linear-gradient(135deg,#1CAA70,#169A88);color:#fff;"
            "font-weight:900;font-size:18px;cursor:pointer;box-shadow:0 3px 10px rgba(22,154,136,.45)}"
            ".ux-parla.on{background:#E5484D;animation:uxP 1s infinite}@keyframes uxP{0%{box-shadow:0 0 0 0 rgba(229,72,77,.6)}100%{box-shadow:0 0 0 14px rgba(229,72,77,0)}}"
            ".ux-parla-msg{color:#ffb4ab;font-weight:700;font-size:15px;margin:6px 2px 0}</style>"
            "<script>(function(){var T=" + _ux_json.dumps(T) + ";"
            "var SR=window.SpeechRecognition||window.webkitSpeechRecognition;"
            "window.uxParla=function(b){var box=b.parentNode,msg=box.querySelector('.ux-parla-msg');msg.textContent='';"
            " if(!SR){msg.textContent=T.manca;return;}"
            " if(window.__uxRec){try{window.__uxRec.stop()}catch(e){}return;}"
            " var r=new SR();window.__uxRec=r;r.lang=" + _ux_json.dumps(_ux_bcp()) + ";r.interimResults=false;r.maxAlternatives=1;var preso=false;"
            " b.classList.add('on');b.textContent=T.ascolto;"
            " r.onresult=function(e){try{var tx=e.results[0][0].transcript||'';if(!tx.trim())return;preso=true;"
            "  var inp=document.querySelector('.st-key-ux_frase input');if(!inp)return;"
            "  var set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;set.call(inp,tx);"
            "  inp.dispatchEvent(new Event('input',{bubbles:true}));window.__uxRispondiAVoce=1;"
            "  setTimeout(function(){var k=[].slice.call(document.querySelectorAll('.st-key-ux_chiedi button')).filter(function(x){"
            "   return x.offsetParent&&(x.innerText||'').indexOf('Capisci')>=0})[0];if(k)k.click();},600);}catch(err){}};"
            " r.onerror=function(e){msg.textContent=(e&&(e.error=='not-allowed'||e.error=='service-not-allowed'))?T.permesso:T.nulla;};"
            " r.onend=function(){window.__uxRec=null;b.classList.remove('on');b.textContent=T.parla;if(!preso&&!msg.textContent)msg.textContent=T.nulla;};"
            " try{r.start();}catch(e){window.__uxRec=null;b.classList.remove('on');b.textContent=T.parla;msg.textContent=T.manca;}};"
            "})();</script>" + _UX_JS_TOCCHI)


def _ux_js_leggi_se_voce(testo):
    """Legge la risposta ad alta voce solo se la frase era stata detta a voce."""
    return ("<script>(function(){try{if(!window.__uxRispondiAVoce)return;window.__uxRispondiAVoce=0;"
            "var u=new SpeechSynthesisUtterance(" + _ux_json.dumps(testo) + ");u.lang=" + _ux_json.dumps(_ux_bcp()) + ";u.rate=0.95;"
            "speechSynthesis.cancel();speechSynthesis.speak(u);}catch(e){}})();</script>")


def _ux_norm(s):
    s = _ux_ud.normalize("NFD", str(s or "").lower())
    return "".join(ch for ch in s if _ux_ud.category(ch) != "Mn").replace("’", "'")


def _ux_punti(f, chiavi):
    """Le parole che indicano la COSA (bolletta, ricevuta, medicinale…) valgono 3; i verbi generici (con «~»: aggiungere, pagare…) valgono 1."""
    p = 0
    for k in chiavi:
        debole = k.startswith("~")
        k = _ux_norm(k.lstrip("~"))
        if k and k in f:
            p += 1 if debole else (3 + (1 if " " in k.strip() else 0))
    return p


def ux_classifica(frase):
    """F: i compiti in ordine dal più probabile, [(punti, id)], solo quelli con almeno un punto."""
    f = " " + _ux_norm(frase) + " "
    if len(f.strip()) < 3:
        return []
    try:
        extra = (globals().get("_UX_PAROLE_LG") or {}).get(lingua(), {})        # le parole della lingua scelta (lingue_ux.py)
    except Exception:
        extra = {}
    r = sorted(((_ux_punti(f, list(c[5]) + list(extra.get(c[0], []))), i, c[0]) for i, c in enumerate(_UX_COMPITI)), key=lambda x: (-x[0], x[1]))
    return [(p, cid) for p, _, cid in r if p > 0]


def ux_capisci(frase):
    """F: il compito più probabile per una frase (o None). Solo parole chiave: gratis, senza internet."""
    r = ux_classifica(frase)
    return r[0][1] if r else None


def ux_capisci_dubbi(frase):
    """F: il compito più probabile e, se ce n'è uno quasi altrettanto probabile, anche quello (per chiedere «quale dei due?»)."""
    r = ux_classifica(frase)
    if not r:
        return []
    return [cid for p, cid in r[:3] if p >= 3 and p >= r[0][0] - 1] or [r[0][1]]


# ---------------------------------------------------------------------------------------------------------------------
# preferenza della persona (salvata nel suo file, così resta anche al prossimo accesso)
# ---------------------------------------------------------------------------------------------------------------------
def _ux_guidata():
    ss = st.session_state
    if "ux_guidata" not in ss:
        try:
            ss["ux_guidata"] = bool((carica_dati(crea_archivio(), percorso_mio()) or {}).get("ux_guidata", False))
        except Exception:
            ss["ux_guidata"] = False
    return bool(ss["ux_guidata"])


def _ux_imposta_guidata(valore):
    st.session_state["ux_guidata"] = bool(valore)
    st.session_state.pop("ux_elenco", None)                           # spenta: l'elenco torna chiuso
    try:
        salva_file(percorso_mio(), lambda d: d.__setitem__("ux_guidata", bool(valore)), "Modalità guidata " + ("accesa" if valore else "spenta"))
    except Exception:
        pass                                                          # la scelta vale comunque per questa volta


def _ux_inizia(cid):
    ss = st.session_state
    ss["ux_guida"] = {"c": cid, "p": 0}
    ss.pop("ux_capito", None)
    ss.pop("ux_elenco", None)
    c = _UX_C[cid]
    if c[3]:
        if "vm_apri" in globals():
            vm_apri(c[3])
        elif "nav_vai" in globals():
            nav_vai(c[3])
    else:
        ss["ux_apri_menu"] = True


def _ux_esci():
    st.session_state.pop("ux_guida", None)


def _ux_passo(delta):
    g = st.session_state.get("ux_guida")
    if g:
        g["p"] = max(0, min(len(_UX_C[g["c"]][4]) - 1, g["p"] + delta))


# ---------------------------------------------------------------------------------------------------------------------
# il programmino che apre la scheda giusta e illumina il pulsante (gira nel telefono, non cambia i dati)
# ---------------------------------------------------------------------------------------------------------------------
# Dove sta ogni pulsante da illuminare: prima si cerca per «chiave» (uguale in tutte le lingue), poi per testo
# (in italiano, nella lingua scelta e com'è stato tradotto dall'app). Così la luce funziona anche in inglese, arabo…
_UX_SEL = {
    "Nome del prodotto": "[class*='st-key-nome_'] input", "Quante unità": "[class*='st-key-quant_'] input",
    "Salva in dispensa": ".st-key-salva_dispensa", "Scadute": ".st-key-szt_scadute", "Aggiungi medicinale": ".st-key-fa_aggiungi",
    "Aggiungi visita": ".st-key-fa_nuova_vis", "Aggiungi un documento": ".st-key-doc_aggiungi", "Scatta foto": "[class*='st-key-scatta_cadoc']",
    "Allega come ricevuta": "[class*='st-key-ca_allega_ok_']", "Nuova scadenza personale": ".st-key-sz_nuova",
    "Invia": "[class*='st-key-FormSubmitter-ch_form']", "Appuntamenti": "[class*='st-key-sc_ap_']", "Trova una farmacia aperta": ".st-key-fa_trova",
    "Dove costa meno": ".st-key-ss_h_dcm", "Offerte interessanti": ".st-key-ss_h_off", "Inserisci un prezzo": ".st-key-ss_h_ins",
    "Scontrino": ".st-key-ss_h_scon", "Buste paga": ".st-key-lv_b_0", "Foglio ore": ".st-key-lv_b_9", "Controllo ore": ".st-key-lv_b_5",
    "Imposta le scadenze": "[class*='st-key-au_g_scad_']", "Patente e multe": ".st-key-au_h_pat,.st-key-au_cond_b",
    "Aggiungi animale": ".st-key-an_b_nuovo", "Compleanni": ".st-key-cp_apri_b", "Copia di sicurezza": ".st-key-bk_apri",
    "Cestino": ".st-key-utq_sicurezza",
}
# il nome intero (con l'emoji) delle schede e dei pulsanti senza chiave: serve a trovare la loro traduzione
_UX_PIENI = {"Medicinali": "💊 Medicinali", "Visite": "🩺 Visite", "Documenti": "📚 Documenti", "Cerca e filtra": "🔎 Cerca e filtra",
             "I tuoi documenti": "📚 I tuoi documenti"}


def _ux_candidati(it):
    """Le parole con cui cercare un pulsante o una scheda: italiano, lingua scelta, traduzione già fatta dall'app."""
    out = []
    for x in (it, t(it)):
        if x and x not in out:
            out.append(x)
    if "ta_frase" in globals():
        for pieno in (_UX_PIENI.get(it), it):
            if not pieno:
                continue
            try:
                tr = _ux_re.sub(r"^[^\w]+", "", ta_frase(pieno) or "", flags=_ux_re.U).strip()
                if tr and tr not in out:
                    out.append(tr)
            except Exception:
                pass
    return out


def _ux_js_guida(scheda, bottone, apri_menu=False):
    """Apre la scheda giusta e illumina il pulsante. Il segno è un attributo (data-uxluce) che il ridisegno di Streamlit
    non cancella; per 30 secondi lo si rimette se la pagina viene ridisegnata."""
    S = _ux_candidati(scheda) if scheda else []
    B = _ux_candidati(bottone) if bottone else []
    SEL = _UX_SEL.get(bottone or "", "")
    return ("<style>[data-uxluce]{outline:4px solid #ffd54f !important;outline-offset:3px;border-radius:14px;animation:uxLuce 1.1s ease-in-out infinite}"
            "@keyframes uxLuce{0%,100%{box-shadow:0 0 0 0 rgba(255,213,79,.9)}50%{box-shadow:0 0 18px 6px rgba(255,213,79,.9)}}</style>"
            "<script>(function(){var S=" + _ux_json.dumps(S) + ",B=" + _ux_json.dumps(B) + ",SEL=" + _ux_json.dumps(SEL)
            + ",M=" + ("true" if apri_menu else "false") + ";"
            "if(window._uxLuceT){clearInterval(window._uxLuceT);}"
            "document.querySelectorAll('[data-uxluce]').forEach(function(x){x.removeAttribute('data-uxluce')});"
            "var n=0,schedaFatta=!S.length,scorso=false;"
            "function ha(tx,L){return L.some(function(p){return p&&tx.indexOf(p)>=0});}"   # niente segno «minore» qui: Streamlit lo scambierebbe per un tag
            "function trova(){if(SEL){var q=[].slice.call(document.querySelectorAll(SEL)).filter(function(x){return x.offsetParent})[0];if(q)return q;}"
            " return [].slice.call(document.querySelectorAll('button,summary,[data-testid=stWidgetLabel],label,input,h3,h4')).filter(function(x){"
            "  var tx=(x.innerText||x.getAttribute('aria-label')||'');return x.offsetParent&&ha(tx,B)})[0];}"
            "function giro(){n++;"
            " if(M){var mb=document.querySelector('[data-testid=stExpandSidebarButton]');if(mb){mb.click();M=false;}}"
            " if(!schedaFatta){var t=[].slice.call(document.querySelectorAll('[role=tab]')).filter(function(x){return x.offsetParent&&ha(x.innerText||'',S)})[0];"
            "  if(t){if(t.getAttribute('aria-selected')!='true')t.click();schedaFatta=true;}}"
            " if(schedaFatta&&B.length){var c=trova();if(c){var box=c.closest('[data-testid=stElementContainer]')||c;"
            "  if(!box.hasAttribute('data-uxluce'))box.setAttribute('data-uxluce','1');"
            "  if(!scorso){box.scrollIntoView({behavior:'auto',block:'center'});scorso=true;}}}"
            " if(n>75)clearInterval(window._uxLuceT);}"
            "window._uxLuceT=setInterval(giro,400);setTimeout(giro,250);})();</script>")


def _ux_js_ascolta(testo):
    """Pulsante «🔊 Ascolta»: legge il testo con la voce del telefono (gratis). Il tocco è raccolto da _UX_JS_TOCCHI."""
    return ("<button type='button' class='ux-ascolta' data-lingua='" + _ux_bcp() + "' data-testo='" + _ux_h.escape(testo, quote=True) + "'>🔊 " + _ux_h.escape(t("Ascolta")) + "</button>"
            "<style>.ux-ascolta{width:100%;min-height:48px;border-radius:14px;border:2px solid #ffd54f;background:#1d2a10;color:#fff;font-weight:800;font-size:16px;cursor:pointer}</style>"
            + _UX_JS_TOCCHI)


# Un solo ascoltatore per tutta la pagina: Streamlit toglie gli «onclick» scritti nei pulsanti, quindi i tocchi si raccolgono qui.
_UX_JS_TOCCHI = """<script>(function(){if(window.__uxTocchi)return;window.__uxTocchi=1;
document.addEventListener('click',function(e){try{
 var a=e.target.closest&&e.target.closest('.ux-ascolta');
 if(a){var u=new SpeechSynthesisUtterance(a.getAttribute('data-testo')||'');u.lang=a.getAttribute('data-lingua')||'it-IT';u.rate=0.95;speechSynthesis.cancel();speechSynthesis.speak(u);return;}
 var p=e.target.closest&&e.target.closest('.ux-parla');
 if(p&&window.uxParla)window.uxParla(p);
}catch(err){}},true);})();</script>"""


_UX_CSS_GUIDA = """<style>
.st-key-ux_guida{background:linear-gradient(135deg,#3a2a00,#5a4300);border:3px solid #ffd54f;border-radius:18px;padding:12px;margin:0 0 10px;box-shadow:0 0 14px rgba(255,213,79,.55)}
.ux-g-tit{color:#ffe082;font-weight:800;font-size:15px}.ux-g-passo{color:#fff;font-weight:900;font-size:20px;margin:2px 0 6px}
.ux-g-testo{color:#fff;font-size:18px;line-height:1.45;margin:0 0 8px}
.st-key-ux_guida button{min-height:50px !important;border-radius:14px !important;font-weight:800 !important}
.st-key-ux_compiti button{min-height:58px !important;border-radius:16px !important;text-align:left !important;justify-content:flex-start !important}
.st-key-ux_compiti button p{font-size:17px !important;font-weight:800 !important}
.st-key-ux_compiti{background:rgba(15,24,48,.85);border:2px solid #4fc3f7;border-radius:18px;padding:12px;margin:8px 0}
.st-key-ux_chiedi{background:rgba(15,24,48,.85);border:2px solid #81c784;border-radius:18px;padding:12px;margin:8px 0}
.ux-t2{color:#fff;font-weight:900;font-size:20px;margin:0 0 6px}.ux-s2{color:#cfe8ff;font-size:15px;margin:0 0 8px}
</style>"""


# ---------------------------------------------------------------------------------------------------------------------
# E: la striscia «Passo 1 di 3» nella sezione
# ---------------------------------------------------------------------------------------------------------------------
def ux_striscia_guida(corrente):
    g = st.session_state.get("ux_guida")
    if not g or g.get("c") not in _UX_C:
        return
    c = _UX_C[g["c"]]
    if c[3] != corrente:                                              # sei andato altrove da solo: la guida si chiude
        _ux_esci()
        return
    passi = c[4]
    i = max(0, min(len(passi) - 1, g.get("p", 0)))
    scheda, bottone, testo = passi[i]
    st.markdown(_UX_CSS_GUIDA, unsafe_allow_html=True)
    with st.container(key="ux_guida"):
        st.markdown(f"<div class='ux-g-tit'>🧭 {_ux_h.escape(t('Guida'))}: {c[1]} {_ux_h.escape(t(c[2]))}</div>"
                    f"<div class='ux-g-passo'>{_ux_h.escape(t('Passo'))} {i + 1} {_ux_h.escape(t('di'))} {len(passi)}</div>"
                    f"<div class='ux-g-testo'>{_ux_h.escape(t(testo))}</div>", unsafe_allow_html=True)
        st.html(_ux_js_ascolta(t(testo)), unsafe_allow_javascript=True)
        if i + 1 < len(passi):
            st.button(t("Avanti") + " ▶ " + t("passo") + f" {i + 2}", key="ux_g_avanti", width="stretch", type="primary", on_click=_ux_passo, args=(1,))
        else:
            st.button("✅ " + t("Ho finito"), key="ux_g_fine", width="stretch", type="primary", on_click=_ux_esci)
        if i > 0:
            st.button("◀ " + t("Indietro"), key="ux_g_indietro", width="stretch", on_click=_ux_passo, args=(-1,))
        st.button("✖ " + t("Esci dalla guida"), key="ux_g_esci", width="stretch", on_click=_ux_esci)
    st.html(_ux_js_guida(scheda, bottone), unsafe_allow_javascript=True)


# ---------------------------------------------------------------------------------------------------------------------
# sulla Home: «Che cosa vuoi fare?» (E) e «Dimmi che cosa devi fare» (F)
# ---------------------------------------------------------------------------------------------------------------------
def _ux_chiedi_capisci():
    frase = st.session_state.get("ux_frase", "")
    st.session_state["ux_capito"] = {"frase": frase, "c": ux_capisci(frase), "dubbi": ux_capisci_dubbi(frase), "nuovo": True}


def ux_pannello_home():
    st.markdown(_UX_CSS_GUIDA, unsafe_allow_html=True)
    ss = st.session_state
    if ss.pop("ux_apri_menu", False):
        st.html(_ux_js_guida("", "", apri_menu=True), unsafe_allow_javascript=True)
        st.info("🔑 " + t(_UX_C["menu"][4][0][2]))
    if "F" in _UXG:
        with st.container(key="ux_chiedi"):
            st.markdown(f"<div class='ux-t2'>💬 {_ux_h.escape(t('Dimmi che cosa devi fare'))}</div>"
                        f"<div class='ux-s2'>{_ux_h.escape(t('Scrivilo con parole tue, oppure tocca il pulsante verde «🎤 Tocca e parla» e dillo a voce. Per esempio: «devo pagare la bolletta della luce».'))}</div>",
                        unsafe_allow_html=True)
            # In un modulo (form): la frase e il tocco del pulsante partono insieme. Con una casella normale, sul telefono
            # il primo tocco a volte serviva solo a chiudere la tastiera e il pulsante sembrava non fare nulla.
            st.html(_ux_js_parla(), unsafe_allow_javascript=True)
            with st.form("ux_form_frase", clear_on_submit=False, border=False, enter_to_submit=True):
                st.text_input(t("Che cosa devi fare?"), key="ux_frase", placeholder=t("es. devo comprare il latte"), label_visibility="collapsed")
                st.form_submit_button("🔎 " + t("Capisci e aiutami"), width="stretch", on_click=_ux_chiedi_capisci,
                                      **({"_chiudi": False} if getattr(st.form_submit_button, "_vm_chiudi", False) else {}))
            cap = ss.get("ux_capito")
            if cap:
                with st.container(key="ux_risposta"):
                    if not (cap.get("frase") or "").strip():
                        st.warning("✍️ " + t("Prima scrivi nella casella qui sopra che cosa devi fare, poi tocca «Capisci e aiutami»."))
                    elif len([x for x in (cap.get("dubbi") or []) if x in _UX_C]) > 1:
                        _ux_dom = t("Non sono sicuro di aver capito. Quale di queste?")
                        st.info("🤔 " + _ux_dom)
                        _ux_voce = _ux_dom + " " + " ".join(t(_UX_C[x][2]) + "?" for x in cap["dubbi"] if x in _UX_C)
                        st.html(_ux_js_ascolta(_ux_voce) + _ux_js_leggi_se_voce(_ux_voce), unsafe_allow_javascript=True)
                        for cid in [x for x in cap["dubbi"] if x in _UX_C]:
                            c = _UX_C[cid]
                            st.button(f"{c[1]}  {t(c[2])}", key=f"ux_dubbio_{cid}", width="stretch", on_click=_ux_inizia, args=(cid,))
                        st.button("✖ " + t("Nessuna, scelgo io dall'elenco"), key="ux_cap_no", width="stretch",
                                  on_click=lambda: (ss.pop("ux_capito", None), ss.__setitem__("ux_elenco", True)))
                    elif cap.get("c") in _UX_C:
                        c = _UX_C[cap["c"]]
                        st.success(t("Ho capito che vuoi:") + f" **{c[1]} {t(c[2])}**. " + t("Ti porto nel posto giusto e ti spiego cosa fare. Va bene?"))
                        _ux_voce = t("Ho capito che vuoi:") + " " + t(c[2]) + ". " + t("Se va bene, tocca «Sì, portami lì».")
                        st.html(_ux_js_ascolta(_ux_voce) + _ux_js_leggi_se_voce(_ux_voce), unsafe_allow_javascript=True)
                        st.button("✅ " + t("Sì, portami lì"), key="ux_cap_si", width="stretch", type="primary", on_click=_ux_inizia, args=(c[0],))
                        st.button("✖ " + t("No, scelgo io dall'elenco"), key="ux_cap_no", width="stretch",
                                  on_click=lambda: (ss.pop("ux_capito", None), ss.__setitem__("ux_elenco", True)))
                    else:
                        st.warning(t("Non ho capito bene. Prova con altre parole, oppure scegli dall'elenco qui sotto."))
                        st.html(_ux_js_leggi_se_voce(t("Non ho capito bene. Prova con altre parole, oppure scegli dall'elenco qui sotto.")), unsafe_allow_javascript=True)
                        ss["ux_elenco"] = True
                    # la risposta si mette in mezzo allo schermo, così si vede anche appena si chiude la tastiera
                    if cap.pop("nuovo", False):
                        st.html("<script>setTimeout(function(){var e=document.querySelector('.st-key-ux_risposta');"
                                "if(e)e.scrollIntoView({behavior:'auto',block:'center'})},350)</script>", unsafe_allow_javascript=True)
    if "E" in _UXG:
        guidata = _ux_guidata()
        aperto = guidata or ss.get("ux_elenco", False)
        with st.container(key="ux_compiti"):
            st.markdown(f"<div class='ux-t2'>🧭 {_ux_h.escape(t('Che cosa vuoi fare?'))}</div>", unsafe_allow_html=True)
            if aperto:
                st.markdown(f"<div class='ux-s2'>{_ux_h.escape(t('Tocca una frase: ti porto nel posto giusto e ti spiego passo per passo.'))}</div>", unsafe_allow_html=True)
                for c in _UX_COMPITI:
                    st.button(f"{c[1]}  {t(c[2])}", key=f"ux_comp_{c[0]}", width="stretch", on_click=_ux_inizia, args=(c[0],))
                if not guidata:
                    st.button("▲ " + t("Chiudi l'elenco"), key="ux_elenco_chiudi", width="stretch", on_click=lambda: ss.pop("ux_elenco", None))
            else:
                st.button("📋 " + t("Mostrami le cose che posso fare"), key="ux_elenco_apri", width="stretch", on_click=lambda: ss.__setitem__("ux_elenco", True))
            if guidata:
                st.button("⚪ " + t("Spegni la modalità guidata (l'elenco non resta sempre aperto)"), key="ux_guidata_no", width="stretch",
                          on_click=_ux_imposta_guidata, args=(False,))
            else:
                st.button("🧭 " + t("Accendi la modalità guidata (questo elenco sempre aperto)"), key="ux_guidata_si", width="stretch",
                          on_click=_ux_imposta_guidata, args=(True,))


if ("E" in _UXG or "F" in _UXG) and "vm_schermata_home" in globals() and "_uxg_home_prima" not in globals():
    _uxg_home_prima = vm_schermata_home

    def vm_schermata_home():                                         # noqa: F811
        st.session_state.pop("ux_guida", None)                       # tornato alla Home: nessuna guida in corso
        r = _uxg_home_prima()
        try:
            ux_pannello_home()
        except Exception:
            pass
        return r
