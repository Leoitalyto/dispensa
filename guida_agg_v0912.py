# -*- coding: utf-8 -*-
"""AGGIORNAMENTO DELLE ISTRUZIONI E DELL'ASSISTENTE DEL 09/12/2026 — le novità di semplicità e accessibilità (gruppi A–J).

RICHIESTA (Leonardo, 9/12/2026 13:25): «completa le modifiche nell'app vera avendo cura di effettuare le modifiche necessarie anche
nelle altre lingue e nelle informazioni e nell'assistente digitale».
• Schede riscritte: «🏁 La schermata iniziale» (vm_home) e «↩️ Tornare alla schermata iniziale» (vm_torna).
• Schede nuove: guida passo passo, «Dimmi che cosa devi fare» (anche a voce), grandezza del testo, «Salvato» e messaggi chiari,
  «Altre cose» in fondo alle pagine (anche Salute in ordine), tabella a tutto schermo.
• «Cosa c'è di nuovo» dell'assistente e due capitoli del giro del robottino (la Home riscritta e «Muoversi facilmente»).
• Tutto in italiano qui, e in inglese, spagnolo, francese, tedesco, portoghese, rumeno e arabo in guida_agg_v0912_lingue.py.
• Versione delle istruzioni: 5.9 del 09/12/2026.
L'assistente (scritto e vocale), la ricerca e il pulsante Informazioni leggono tutti la stessa base (_GUIDE), quindi rispondono anche sulle novità.
Caricato dopo guida_agg_v0512b.py (ordine alfabetico). Se qualcosa manca, la guida resta com'era."""

_V0912_SCHEDE = {
    "vm_home": ("🏁 La schermata iniziale",
        """Quando entri vedi la **schermata iniziale**: il titolo **VitaMemo**, il mondo che gira e **dodici pulsanti luminosi**, uno per sezione.
1. **Tocca un pulsante** (per esempio **Salute**): si apre quella sezione.
2. Sotto i pulsanti trovi **🧭 Che cosa vuoi fare?** (un elenco di cose comuni: ne tocchi una e l'app ti porta nel posto giusto e ti guida passo passo) e **💬 Dimmi che cosa devi fare** (scrivi o dici con parole tue cosa ti serve).
3. In fondo c'è **🔠 Grandezza del testo**, per avere scritte e pulsanti più grandi.
4. In basso a destra c'è il **robottino** che ti aiuta: se ti copre qualcosa, **tienilo premuto e trascinalo** dove vuoi (resta lì anche nelle altre pagine).""",
        "schermata iniziale home inizio pulsanti luminosi dodici sezioni che cosa vuoi fare dimmi che cosa devi fare grandezza testo robottino spostare entrare"),
    "vm_torna": ("↩️ Tornare alla schermata iniziale e cambiare sezione",
        """In **ogni pagina**, in alto, c'è il riquadro **📍 Sei in:** con il nome della sezione in cui ti trovi. Sotto ci sono due pulsanti grandi:
- **🏠 Torna alla Home**: ti riporta alla schermata iniziale con i 12 pulsanti;
- **🔀 Vai a un'altra sezione**: apre l'elenco di tutte le sezioni, per passare da una all'altra senza tornare all'inizio. Toccalo di nuovo per richiuderlo.
In alto a sinistra c'è il pulsante **Menu · esci, password, lingua**: lì esci dall'app, cambi la password e la lingua.""",
        "tornare indietro home schermata iniziale sei in torna alla home vai a un'altra sezione cambiare sezione elenco menu esci password lingua"),
    "x_guida": ("🧭 «Che cosa vuoi fare?»: la guida passo passo",
        """Sulla **schermata iniziale** tocca **🧭 Che cosa vuoi fare?** → **📋 Mostrami le cose che posso fare**: c'è un elenco di cose comuni (aggiungere un prodotto, un medicinale, una visita, una bolletta, la ricevuta di una bolletta, la busta paga, un compleanno…).
1. **Tocca una frase**: l'app apre la sezione giusta e, se serve, anche la scheda giusta.
2. In alto compare **«Passo 1 di 3»** con la spiegazione; il pulsante o la casella da usare è **illuminato in giallo**.
3. **🔊 Ascolta** legge il passo con la voce del telefono. **Avanti** e **◀ Indietro** cambiano passo; quello che hai scritto non si perde. **✅ Ho finito** o **✖ Esci dalla guida** la chiudono.
**Modalità guidata:** con **🧭 Accendi la modalità guidata** l'elenco resta sempre aperto sulla schermata iniziale (la scelta vale per te anche le volte dopo).""",
        "che cosa vuoi fare guida passo passo elenco compiti illuminato giallo passo avanti indietro ascolta esci dalla guida modalità guidata aiuto principianti anziani"),
    "x_dimmi": ("💬 «Dimmi che cosa devi fare» (anche a voce)",
        """Sulla **schermata iniziale**, nel riquadro **💬 Dimmi che cosa devi fare**, scrivi con parole tue cosa ti serve (per esempio «devo pagare la bolletta della luce», «ho comprato il latte», «il cane deve andare dal veterinario») e tocca **🔎 Capisci e aiutami**.
Oppure tocca il pulsante verde **🎤 Tocca e parla** e dillo a voce: la frase parte da sola e la risposta viene **letta ad alta voce**. La prima volta il telefono chiede il permesso per il microfono: tocca **Consenti**.
- L'app risponde **«Ho capito che vuoi: …»** e chiede sempre conferma: **✅ Sì, portami lì** (e parte la guida passo passo) oppure **✖ No, scelgo io dall'elenco**. **Non fa mai niente da sola.**
- Se la frase può voler dire due cose, chiede **«Quale di queste?»**; se non capisce, lo dice e mostra l'elenco.
Funziona in tutte le lingue dell'app, è **gratis** e non serve nessuna chiave.""",
        "dimmi che cosa devi fare assistente frase capisci e aiutami voce microfono tocca e parla parlare dettare conferma sì portami lì quale di queste non ho capito gratis"),
    "x_testo": ("🔠 Grandezza del testo",
        """Se le scritte sono piccole, in fondo alla **schermata iniziale** (o in cima al **menu a sinistra**) trovi **🔠 Grandezza del testo** con tre scelte: **A Normale**, **A+ Grande**, **A++ Molto grande**.
Tutta la pagina diventa più grande insieme (scritte, pulsanti, caselle), in tutte le sezioni. La scelta è **solo tua** e resta anche le volte dopo; per tornare com'era tocca **A Normale**. È la stessa scelta di **🧰 Utilità → ⚙️ Aspetto dell'app → 🔤 Grandezza dei testi**: cambiarla in un posto la cambia anche negli altri.""",
        "grandezza del testo scritte piccole ingrandire caratteri grandi normale grande molto grande vista leggere anziani accessibilità zoom"),
    "x_salvato": ("✅ «Salvato» e messaggi chiari",
        """Quando salvi qualcosa compare in basso **✅ Salvato**: vuol dire che è al sicuro nell'archivio.
Se il salvataggio **non riesce**, l'app spiega il perché con parole semplici (per esempio «la connessione internet è lenta o assente») e ti dice cosa fare. **Quello che hai scritto resta sulla pagina**: basta riprovare.""",
        "salvato salvataggio confermato errore non riesco a salvare connessione internet riprova messaggio chiaro"),
    "x_ordine": ("⚙️ Le «altre cose» in fondo alla pagina",
        """Per vedere subito le cose più usate, alcune parti meno usate stanno **in fondo alla pagina**, sotto un pulsante:
- in ogni sezione, **⚙️ Altre cose di questa sezione**: il tasto rosso delle **Informazioni** e **📚 Cerca nei miei manuali e documenti**;
- nella **Dispensa** anche il **pensiero del giorno** e **👥 Condividi la mia dispensa**;
- in **Salute**, **⚙️ Altre funzioni di Salute**: avvisi, dati personali, «Scarica o manda i dati», gestione dei profili e informazioni. In Salute, in alto, ci sono subito profilo e conteggi e poi le schede **Medicinali · Terapie · Prescrizioni · Visite · Vaccini**.
Tocca il pulsante e compaiono; con **▲ Chiudi** si richiudono. Funziona tutto come prima: è cambiato solo il posto.""",
        "altre cose altre funzioni in fondo alla pagina informazioni manuali pensiero del giorno condividi salute in ordine profili avvisi dati personali dove è finito non trovo"),
    "d_tabella_intera": ("⛶ La vista a elenco a tutto schermo",
        """Nella **Dispensa**, scegli **Vista a elenco**: i prodotti diventano una tabella (con le caselle per **modificare** o **eliminare** le righe spuntate).
Sopra ogni tabella c'è il pulsante verde **⛶ Vedi questa tabella a tutto schermo** (e sotto **⛶ Schermo intero**): la tabella riempie tutto lo schermo, con foto, prodotto, marca, quantità, scadenza, stato e allergeni. **Gira il telefono in orizzontale** per vedere tutte le colonne. Per uscire tocca la **X** o il tasto Indietro del telefono.""",
        "vista a elenco tabella schermo intero tutto schermo ingrandire tabella girare telefono orizzontale colonne vista a riquadri"),
}
_V0912_DOVE = {"x_guida": ("vitamemo", "dispensa"), "x_dimmi": ("vitamemo", "dispensa"), "x_testo": ("vitamemo", "dispensa"),
               "x_salvato": ("vitamemo", "dispensa"), "x_ordine": ("vitamemo", "dispensa", "farmacia"), "d_tabella_intera": ("dispensa",)}
_V0912_NOVITA = [
    ("nv_semplice", "📍", "Più facile muoversi nell'app", "In ogni pagina: 📍 Sei in, 🏠 Torna alla Home, 🔀 Vai a un'altra sezione; pulsanti e scritte più grandi"),
    ("nv_guida", "🧭", "«Che cosa vuoi fare?»: la guida passo passo", "Home: tocchi una cosa da fare e l'app ti porta lì, illumina il pulsante giusto e spiega i passi"),
    ("nv_dimmi", "💬", "«Dimmi che cosa devi fare», anche a voce", "Home: scrivi o tocca 🎤 Tocca e parla; l'app capisce e chiede sempre conferma prima di portarti lì"),
    ("nv_testo", "🔠", "Grandezza del testo", "In fondo alla Home o nel menu: Normale, Grande, Molto grande; vale per te anche le volte dopo"),
    ("nv_ordine", "⚙️", "Pagine in ordine", "Le cose più usate in alto; informazioni, manuali e il resto in fondo sotto ⚙️ Altre cose. Salute in ordine"),
    ("nv_tabella", "⛶", "Tabella della Dispensa a tutto schermo", "Dispensa → Vista a elenco → ⛶ Vedi questa tabella a tutto schermo, anche col telefono girato"),
]

# il giro del robottino: la Home riscritta e un capitolo nuovo subito dopo
_V0912_GIRO_HOME = {
    "x": "Quando entri vedi la schermata iniziale di VitaMemo, con dodici pulsanti luminosi, uno per ogni parte dell'app: Dispensa, Salute, Spesa Smart, I miei documenti, Archivio, Casa, Lavoro, Auto, Animali, Chat, Scadenziario e Utilità. "
         "Tocchi un pulsante ed entri in quella parte. Se su un pulsante compare un numero giallo fluorescente e il pulsante pulsa di luce, lì c'è qualcosa da guardare. "
         "Dentro ogni pagina, in alto, leggi «Sei in» con il nome della sezione; sotto ci sono «Torna alla Home» e «Vai a un'altra sezione», che apre l'elenco di tutte le sezioni.",
    "d": "La schermata iniziale, appena entri. In ogni pagina, in alto: 📍 Sei in, 🏠 Torna alla Home, 🔀 Vai a un'altra sezione.",
    "k": "home schermata iniziale vitamemo pulsanti luminosi sezioni numero neon pulsa sei in torna alla home vai a un'altra sezione navigare",
}
_V0912_GIRO_NUOVO = {
    "id": "g_semplice", "s": "app", "t": "Muoversi facilmente e farsi guidare",
    "x": "Sotto i dodici pulsanti della schermata iniziale ci sono due aiuti. «Che cosa vuoi fare?» è un elenco di cose comuni: ne tocchi una e l'app ti porta nel posto giusto, illumina in giallo il pulsante da usare e ti spiega i passi uno alla volta. "
         "«Dimmi che cosa devi fare» capisce le tue parole: scrivi, oppure tocca il pulsante verde Tocca e parla e dillo a voce. L'app ti dice cosa ha capito e chiede sempre conferma prima di portarti lì. "
         "In fondo alla schermata iniziale puoi scegliere la grandezza del testo: Normale, Grande o Molto grande. Nelle sezioni, le cose usate di rado stanno in fondo, sotto il pulsante Altre cose.",
    "d": "Schermata iniziale: 🧭 Che cosa vuoi fare?, 💬 Dimmi che cosa devi fare, 🔠 Grandezza del testo. Nelle sezioni: ⚙️ Altre cose, in fondo.",
    "k": "che cosa vuoi fare guida passo passo dimmi che cosa devi fare voce tocca e parla grandezza del testo altre cose in fondo modalità guidata",
}


def _v0912_versione():
    """Versione delle istruzioni: 5.8 del 05/12/2026 → 5.9 del 09/12/2026 (italiano e lingue)."""
    try:
        for info in (GUIDA_VERSIONI or {}).values():
            info["versione"], info["data"] = GA_VERSIONE, GA_DATA
        for sez, ids in _ID_GUIDA.items():
            for i, cid in enumerate(ids):
                if cid.startswith("ver_") and i < len(_GUIDE.get(sez) or []):
                    t_, c_, k_ = _GUIDE[sez][i]
                    _GUIDE[sez][i] = (t_, c_.replace("5.8", GA_VERSIONE).replace("05/12/2026", GA_DATA_IT), k_)
        for lg, d in GUIDA_TR.items():
            for cid, v in list(d.items()):
                if cid.startswith("ver_") and isinstance(v, tuple) and len(v) >= 2:
                    d[cid] = (v[0], v[1].replace("5.8", GA_VERSIONE).replace("05/12/2026", GA_DATA_IT)) + tuple(v[2:])
    except Exception:
        pass


def _v0912_giro():
    """Il giro del robottino: riscrive il capitolo della Home e aggiunge «Muoversi facilmente» subito dopo."""
    try:
        for c in AG_CAPITOLI:
            if c.get("id") == "g_home":
                c.update(_V0912_GIRO_HOME)
        if not any(c.get("id") == "g_semplice" for c in AG_CAPITOLI):
            pos = next((i for i, c in enumerate(AG_CAPITOLI) if c.get("id") == "g_home"), len(AG_CAPITOLI) - 2)
            AG_CAPITOLI.insert(pos + 1, dict(_V0912_GIRO_NUOVO))
    except Exception:
        pass


def _v0912_applica():
    global GA_VERSIONE, GA_DATA, GA_DATA_IT
    GA_VERSIONE, GA_DATA, GA_DATA_IT = "5.9", "2026-12-09", "09/12/2026"
    GA_SCHEDE.update(_V0912_SCHEDE)
    GA_DOVE.update(_V0912_DOVE)
    gia = {n[0] for n in GA_NOVITA}
    GA_NOVITA.extend(n for n in _V0912_NOVITA if n[0] not in gia)
    _ga_applica()
    _v0912_versione()
    _v0912_giro()


try:
    _v0912_applica()
except Exception:
    pass
