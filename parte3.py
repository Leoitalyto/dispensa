

# =====================================================================
# PARTE 4 - PAGINA
# =====================================================================
st.set_page_config(page_title=t("La nostra dispensa"), page_icon="🥫", layout="wide")
# niente righe vuote dentro lo stile: una riga vuota "spezza" il blocco e il codice dello stile compariva
# scritto sulla pagina (si vedeva in arabo, in alto). Togliere le righe vuote non cambia nessuna regola di stile.
st.markdown("\n".join(_r for _r in CSS.split("\n") if _r.strip()), unsafe_allow_html=True)
# niente «trascina in giù per ricaricare» di Chrome sul telefono (10/12/2026): scorrendo verso l'alto quando si era già in cima,
# Chrome ricaricava tutta l'app. Ora lo scorrimento si ferma lì. Lo scorrimento normale della pagina non cambia.
st.markdown("<style>html,body,.stApp,[data-testid='stApp'],[data-testid='stAppViewContainer'],[data-testid='stMain']"
            "{overscroll-behavior-y:none !important}</style>", unsafe_allow_html=True)
# 14/12/2026: online (Streamlit Cloud) l'app sta DENTRO una finestra della pagina di Streamlit, e il «trascina per ricaricare» di Chrome
# lo decide la pagina esterna: la regola qui sopra da sola non bastava. La stessa regola va anche lì (una volta per sessione).
if not st.session_state.get("_vm_no_ptr") and "_inietta" in globals():
    st.session_state["_vm_no_ptr"] = True
    try:
        _inietta("try{var d=window.top.document;if(!d.getElementById('vm-no-ptr')){var s=d.createElement('style');s.id='vm-no-ptr';"
                 "s.textContent='html,body{overscroll-behavior-y:none !important}';d.head.appendChild(s)}}catch(e){}"
                 + (";" + ICA_JS if "ICA_JS" in globals() else ""))          # 23/12/2026: nome e icona di VitaMemo quando si installa (icona_app.py)
    except Exception:
        pass
# NIENTE overscroll-behavior sugli elementi DENTRO le finestre (10/12/2026): «contain» su tutti gli elementi bloccava lo
# scorrimento col dito nelle finestre (es. Badante) sul telefono. Il trascina-per-ricaricare lo ferma già la regola qui sopra.

archivio = crea_archivio()
data_oggi = oggi()
configurato = bool(password_admin())
_FOTO_VUOTA = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="      # pixel trasparente
HERO = ("<div class='hero'><div class='hero-ico'><svg viewBox='0 0 24 24' width='30' height='30' fill='none' stroke='#fff' "
        "stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'><rect x='6' y='2.8' width='12' height='3.6' rx='1.4'/>"
        "<path d='M7 6.4h10v12.3a2.3 2.3 0 0 1-2.3 2.3H9.3A2.3 2.3 0 0 1 7 18.7z'/><path d='M12 17c-2.6-.2-3.6-2-3.4-4 2.2.1 3.6 1.4 3.4 4z'/></svg></div>"
        f"<div class='hero-testi'><h1>{t('La nostra dispensa')}</h1><p>{t('Scorte, scadenze e allergeni sempre sotto controllo')}</p></div></div>")


def leggi_utenti():
    try:
        return carica_dati(archivio, "utenti.json").get("utenti", [])
    except Exception as e:
        st.error(t("Non riesco a leggere i dati: {e}", e=e))
        st.stop()


def esci():
    try:
        dimentica_codice(codice_ricordato())             # questo telefono non resta più ricordato
    except Exception:
        pass
    dimentica_su_telefono()                              # e il cookie del telefono si cancella
    for k in ("sess", "percorso", "k_provato", "pw_mostrata"):
        st.session_state.pop(k, None)
    st.query_params.clear()


def entra(accesso, ricorda=False):
    st.session_state["sess"] = accesso
    st.session_state["percorso"] = f"dispense/{accesso['uid']}.json"
    if ricorda and accesso.get("uid") != "prova":
        try:                                            # codice casuale, MAI la password: va nel cookie del telefono, non nell'indirizzo
            ricorda_su_telefono(crea_codice_ricordami(accesso))
        except Exception:
            pass
    utenti = leggi_utenti() if accesso["uid"] != "prova" else []
    registra_accesso(accesso["uid"], utenti)
    # lingua: quella salvata dalla persona, altrimenti quella scelta da chi gestisce, altrimenti quella attuale
    try:
        salvata = carica_dati(archivio, st.session_state["percorso"]).get("lingua")
    except Exception:
        salvata = None
    iniziale = next((u.get("lingua") for u in utenti if u["id"] == accesso["uid"]), None)
    if (salvata or iniziale) in LINGUE:
        st.session_state["lang"] = salvata or iniziale


def selettore_lingua(posizione):
    """Menu per cambiare lingua. Dopo l'accesso la scelta resta salvata per quella persona."""
    codici = list(LINGUE)
    attuale = lingua() if lingua() in LINGUE else "it"
    scelta = st.selectbox("🌐 Lingua / Language", codici, index=codici.index(attuale),
                          format_func=lambda c: LINGUE[c], key="sel_lingua_" + posizione)
    if scelta != attuale:
        st.session_state["lang"] = scelta
        if st.session_state.get("sess") and st.session_state["sess"].get("uid") != "prova":
            try:
                salva(lambda d: d.__setitem__("lingua", scelta), "Lingua")
            except Exception:
                pass
        st.rerun()


# ---------------------------------------------------------------------
# ACCESSO
# ---------------------------------------------------------------------
sess = st.session_state.get("sess")
if sess and sess.get("uid") != "prova" and not sessione_valida(sess, leggi_utenti()):
    esci()
    sess = None
    st.session_state["avviso_login"] = "La tua password non è più valida. Chiedi una nuova password a chi gestisce la dispensa."

if not sess:
    st.markdown(HERO, unsafe_allow_html=True)
    if not configurato:
        st.warning("Prima configurazione: manca la password dell'amministratore.")
        st.markdown("In Streamlit apri **Settings → Secrets** e scrivi (con la tua password):\n"
                    "```\nadmin_password = \"scegli-una-password-lunga\"\n\n[github]\n"
                    "token = \"il_tuo_token\"\nrepo = \"TuoNome/dispensa-dati\"\n```\n"
                    "Per ora puoi solo provare l'app: i dati NON vengono conservati.")
        if st.button("Prova l'app senza salvare i dati"):
            st.session_state["sess"] = {"uid": "prova", "nome": "Prova", "admin": True, "h": ""}
            st.session_state["percorso"] = "dispense/prova.json"
            st.rerun()
        st.stop()
    if st.session_state.get("avviso_login"):
        st.warning(t(st.session_state.pop("avviso_login")))
    ricordami_cancella_cookie()                         # appena usciti: il cookie del telefono si cancella
    # accesso automatico: il codice salvato su questo telefono (cookie; i telefoni ricordati prima del 06/12/2026 lo hanno ancora nel link)
    k = codice_ricordato()
    if k and not st.session_state.get("k_provato"):
        st.session_state["k_provato"] = True
        if not troppi_tentativi():
            accesso = accesso_da_codice(k, leggi_utenti())
            if accesso:
                if st.session_state.get("_vmi_da_telefono"):
                    st.session_state["_vmi_scelta"] = True      # accesso automatico: vale l'ultima lingua usata su questo telefono
                entra(accesso)
                st.rerun()
            if not str(k).startswith("t1."):            # link vecchio con la password dentro: entra una volta e lo sostituisce con un codice
                accesso = cerca_accesso(k, leggi_utenti())
                if accesso:
                    entra(accesso, ricorda=True)
                    st.rerun()
            segna_errore()
        st.query_params.clear()
        st.session_state["_ric_k_cancella"] = True          # codice non più valido (password cambiata): il telefono lo dimentica
        st.session_state["_ric_uscito"] = True
        ricordami_cancella_cookie()
        st.warning(t("L'accesso salvato non è più valido: scrivi la tua password."))
    elif not k:
        ricordami_leggi_dal_telefono()                  # online il programma non vede il cookie: lo legge il telefono (10/12/2026)
    selettore_lingua("accesso")
    st.caption(t("Tieni sotto controllo scorte, scadenze e allergeni: fotografa il codice a barre e l'app compila i dati del prodotto."))
    with st.form("accesso"):
        pw = st.text_input(t("La tua password personale"), type="password")
        ricorda = st.checkbox(t("Ricordami su questo telefono"), value=True)
        invio = st.form_submit_button(t("Entra"), type="primary", _chiudi=False)
    if invio:
        if troppi_tentativi():
            st.error(t("Troppi tentativi sbagliati. Aspetta un minuto e riprova."))
        else:
            accesso = cerca_accesso(pw, leggi_utenti())
            if accesso:
                st.session_state["_vmi_scelta"] = True          # la lingua che si vede nella pagina di accesso è quella con cui si entra (e si salva)
                entra(accesso, ricorda)
                st.rerun()
            segna_errore()
            time.sleep(1)
            st.error(t("Password non corretta."))
            cif_avviso()
    st.caption(t("Non hai una password? Chiedila a chi gestisce la dispensa."))
    st.stop()

# ---------------------------------------------------------------------
# DISPENSA DELLA PERSONA CHE HA FATTO L'ACCESSO
# ---------------------------------------------------------------------
utente = sess["nome"]
e_admin = bool(sess.get("admin"))
try:
    dati = carica_dati(archivio, st.session_state["percorso"])
except Exception as e:
    st.error(t("Non riesco a leggere i dati: {e}", e=e))
    st.stop()
articoli = dati.get("articoli", [])

# --- primo accesso: la persona puo' scegliere una password tua (l'amministratore la cambia in Secrets) ---
if not e_admin and sess.get("uid") != "prova" and not st.session_state.get("pw_piu_tardi"):
    _rec = next((u for u in leggi_utenti() if u["id"] == sess["uid"]), None)
    if _rec and _rec.get("deve_cambiare"):
        st.markdown(HERO, unsafe_allow_html=True)
        schermata_primo_accesso()
        st.stop()

try:
    ricordami_scrivi_cookie()                       # il codice «ricordami» nel cookie del telefono, mai nell'indirizzo
except Exception:
    pass
try:
    cif_avviso()                                    # chiave dei dati mancante o sbagliata: lo si vede subito, in cima
except Exception:
    pass

with st.sidebar:
    st.header("👤 " + (t("Amministratore") if e_admin and utente == "Amministratore" else utente))
    if e_admin:
        st.caption(t("Amministratore"))
    if st.button(t("Esci")):
        esci()
        st.rerun()
    if sess.get("uid") != "prova" and st.button("📵 " + t("Esci da tutti i telefoni ricordati")):
        try:                                               # se hai perso un telefono: nessuno entra più con il vecchio link
            salva_file(ACCESSI_FILE, lambda d, u=sess["uid"]: d.__setitem__("t", {k: v for k, v in (d.get("t") or {}).items() if v.get("uid") != u}), "Accessi ricordati tolti")
            st.query_params.pop("k", None)
            st.session_state.pop("_ric_k_scritto", None)
            st.toast(t("Fatto: dovrai scrivere di nuovo la password sugli altri telefoni."))
        except Exception as e:
            st.error(t("Non ci sono riuscito ({e}). Riprova.", e=type(e).__name__))
    if st.button("❓ " + t("Come si usa")):
        st.session_state["riapri_intro"] = True
        st.rerun()
    if e_admin:
        with st.expander("🔑 " + t("Password")):
            st.caption(t("La password dell'amministratore si cambia in Streamlit → Settings → Secrets (admin_password)."))
    elif sess.get("uid") != "prova":
        with st.expander("🔑 " + t("Cambia password")):
            modulo_cambio_password()
    selettore_lingua("barra")
    st.header("🌾 " + t("Allergie"))
    mie = st.multiselect(t("Segnala i prodotti che contengono:"), ELENCO_ALLERGENI, key="mie_allergie",
                         default=[a for a in dati.get("allergie", []) if a in ELENCO_ALLERGENI],
                         format_func=t_all)
    if sorted(mie) != sorted(dati.get("allergie", [])):
        try:
            salva(lambda d: d.__setitem__("allergie", list(mie)), "Allergie")
        except Exception:
            pass
    with st.expander("👶 " + t("Allergie del neonato")):
        mie_neonato = st.multiselect(t("Segnala i prodotti che contengono:"), ELENCO_ALLERGENI, key="mie_allergie_neonato",
                                     default=[a for a in dati.get("allergie_neonato", []) if a in ELENCO_ALLERGENI],
                                     format_func=t_all)
    if sorted(mie_neonato) != sorted(dati.get("allergie_neonato", [])):
        try:
            salva(lambda d: d.__setitem__("allergie_neonato", list(mie_neonato)), "Allergie neonato")
        except Exception:
            pass
    solo_sicuri = st.checkbox(t("Mostra solo prodotti sicuri per me"), value=False,
                              help=t("Nasconde i prodotti con questi allergeni e quelli senza informazioni sugli allergeni."))
    st.divider()
    if archivio.permanente:
        st.success("💾 " + t("Dati salvati su GitHub"))
    else:
        st.warning("⚠️ " + t("Modalità prova: i dati si cancellano quando l'app si riavvia. Collega GitHub (vedi scheda Info)."))
    if st.button("🔄 " + t("Aggiorna")):
        carica_dati.clear()
        st.rerun()



def allergie_di(sezione):
    """Allergie da controllare: le tue per gli adulti, quelle del neonato per i neonati, nessuna per gli animali."""
    return mie if sezione == "adulti" else mie_neonato if sezione == "neonati" else []


# --- intestazione e avvisi ---
st.markdown(HERO, unsafe_allow_html=True)

# --- breve introduzione (la prima volta, oppure quando si preme "Come si usa") ---
if st.session_state.get("riapri_intro") or not (dati.get("intro_vista") or st.session_state.get("intro_chiusa")):
    with st.container(border=True):
        st.markdown(t("""**Benvenuto nella tua dispensa!**
1. ➕ **Aggiungi** i prodotti: fotografa il codice a barre (o il QR) e l'app compila nome, ingredienti e allergeni.
2. 📅 Scrivi **quante unità hai** e la **scadenza**.
3. 🟠🔴 L'app ti **avvisa** quando un prodotto scade entro 2 mesi (arancione) o entro 1 mese (rosso).
4. 🌾 Nel menu a sinistra scegli le tue **allergie**: i prodotti a rischio vengono segnalati.
5. 🔍 Apri i **Dettagli** di un prodotto per vedere i valori nutrizionali e cercare prezzi e recensioni online.

La dispensa è solo tua: nessun altro vede i tuoi prodotti."""))
        st.info("✍️ " + t("Se non puoi fotografare nulla o scansionare codici, va bene lo stesso: nella scheda ➕ Aggiungi puoi compilare tutto a mano (bastano nome, unità e scadenza) oppure scrivere solo i numeri del codice a barre."))
        st.markdown("🧑 👶 🐾 " + t("Quando aggiungi un prodotto scegli per chi è: adulti, neonati (0-2 anni) o animali. Nella pagina principale li trovi in tre sezioni separate."))
        st.markdown("🌾 " + t("**Pulsanti degli allergeni:** i prodotti che possono dare allergie hanno un pulsante giallo con il nome dell'allergene (per esempio Glutine). Toccalo: si apre una schermata con la composizione e gli ingredienti del prodotto. Lo stesso avviso compare subito quando inserisci un prodotto."))
        st.markdown("💬 " + t("Per un'idea o una richiesta usa la scheda Suggerimenti: la legge l'amministratore."))
        if st.button(t("Ho capito, iniziamo"), type="primary", key="chiudi_intro"):
            st.session_state["intro_chiusa"] = True
            st.session_state.pop("riapri_intro", None)
            if sess.get("uid") != "prova":
                try:
                    salva(lambda d: d.__setitem__("intro_vista", True), "Intro")
                except Exception:
                    pass
            st.rerun()

con_stato = [(r, *stato_scadenza(r.get("scadenza"), data_oggi)) for r in articoli]


def _con_icona(r):
    return dict(r, nome=f"{icona_cat(categoria_di(r))} {r.get('nome', '')}")


scaduti = sorted([_con_icona(r) for r, s, g in con_stato if s == "scaduto"], key=lambda r: r["scadenza"])
rossi = sorted([_con_icona(r) for r, s, g in con_stato if s == "rosso"], key=lambda r: r["scadenza"])
arancioni = sorted([_con_icona(r) for r, s, g in con_stato if s == "arancione"], key=lambda r: r["scadenza"])

st.markdown(kpi_html(len(articoli), len(arancioni), len(rossi), len(scaduti)), unsafe_allow_html=True)

if scaduti:
    st.markdown(avviso_html("⚫ " + t("Scaduti: da buttare o controllare"), "scaduto", scaduti, data_oggi), unsafe_allow_html=True)
if rossi:
    st.markdown(avviso_html("🔴 " + t("Scadono entro 1 mese"), "rosso", rossi, data_oggi), unsafe_allow_html=True)
if arancioni:
    st.markdown(avviso_html("🟠 " + t("Scadono entro 2 mesi"), "arancione", arancioni, data_oggi), unsafe_allow_html=True)

_posto_messaggio = st.empty()          # posto fisso: cosi' le schede non tornano alla prima quando il messaggio sparisce
if st.session_state.get("messaggio"):
    _posto_messaggio.success(st.session_state.pop("messaggio"))
if "dp_box_finiti" in globals():                             # ❓ prodotti finiti: cosa faccio? (dispensa_prezzi.py)
    try:
        dp_box_finiti()
    except Exception:
        pass

_n_nuovi = sum(1 for m in carica_messaggi() if not m.get("letto")) if e_admin else 0
_nome_messaggi = (":material/mail: " + t("Messaggi") + (f" ({_n_nuovi})" if _n_nuovi else "")) if e_admin else ":material/chat: " + t("Suggerimenti")
_nomi_schede = ([":material/home: " + t("Dispensa"), ":material/add: " + t("Aggiungi"), ":material/edit: " + t("Gestisci")] + ([":material/group: " + t("Utenti")] if e_admin else [])
                + [":material/shopping_cart: " + t("Spesa"), _nome_messaggi, ":material/info: " + t("Info")])
_schede = st.tabs(_nomi_schede)
tab_dispensa, tab_aggiungi, tab_gestisci = _schede[0], _schede[1], _schede[2]
tab_utenti = _schede[3] if e_admin else None
tab_spesa = _schede[-3]
tab_messaggi = _schede[-2]
tab_info = _schede[-1]

# ---------------------------------------------------------------------
# DISPENSA
# ---------------------------------------------------------------------
with tab_dispensa:
    f1, f2, f3 = st.columns([3, 2, 2])
    cerca = f1.text_input("🔎 " + t("Cerca"), placeholder=t("nome o marca"), label_visibility="collapsed")
    _filtri = {"tutti": "Tutti", "2mesi": "Solo in scadenza (2 mesi)", "1mese": "Solo rossi (1 mese)", "scaduti": "Scaduti"}
    filtro = f2.selectbox(t("Mostra"), list(_filtri), format_func=lambda c: t(_filtri[c]),
                          label_visibility="collapsed")
    _viste = {"schede": "Schede", "tabella": "Tabella"}
    vista = f3.radio(t("Vista"), list(_viste), format_func=lambda c: (globals().get("ux_p") or (lambda _x: _x))(t(_viste[c])), horizontal=True,
                     label_visibility="collapsed")

    visibili = []
    for r, stato, giorni in con_stato:
        if cerca and cerca.lower() not in (r.get("nome", "") + " " + r.get("marca", "")).lower():
            continue
        if filtro == "2mesi" and stato not in ("arancione", "rosso", "scaduto"):
            continue
        if filtro == "1mese" and stato not in ("rosso", "scaduto"):
            continue
        if filtro == "scaduti" and stato != "scaduto":
            continue
        _lista = allergie_di(categoria_di(r))
        if solo_sicuri and _lista:
            if any(a in _lista for a in (r.get("allergeni") or [])) or not (r.get("allergeni_noti") or r.get("allergeni")):
                continue
        visibili.append((r, stato, giorni))
    visibili.sort(key=lambda x: (x[0].get("scadenza") or "9999-12-31"))

    if not articoli:
        st.info(t("La dispensa è vuota. Vai nella scheda ➕ Aggiungi per inserire il primo prodotto."))
    elif not visibili:
        st.info(t("Nessun prodotto corrisponde ai filtri."))

    for sezione in CATEGORIE:
        gruppo = [x for x in visibili if categoria_di(x[0]) == sezione]
        st.subheader(f"{nome_cat(sezione)} · {len(gruppo)}")
        if not gruppo:
            st.caption(t("Nessun prodotto in questa sezione."))
            continue
        if vista == "schede":
            _lim_k = "lim_" + str(sezione)                                  # si disegnano 30 schede per volta (con tanti prodotti la pagina sarebbe pesantissima)
            _lim = st.session_state.get(_lim_k, 30)
            _vis = gruppo[:_lim]
            for _i in range(0, len(_vis), 3):
                for _col, (r, _, _) in zip(st.columns(3), _vis[_i:_i + 3]):
                    with _col:
                        st.markdown(scheda_html(r, data_oggi, allergie_di(sezione)), unsafe_allow_html=True)
                        with st.container(key="azioni_" + r["id"]):
                            _b_el, _b_in, _b_mo = st.columns(3, gap="small")
                            if _b_el.button(t("Elimina"), icon=":material/delete:", key="cest_" + r["id"], width="stretch"):
                                apri_elimina([r["id"]])
                            if _b_in.button(t("Info"), icon=":material/info:", key="info_" + r["id"], width="stretch"):
                                apri_guida()
                            if _b_mo.button(t("Modifica"), icon=":material/edit:", key="modif_" + r["id"], width="stretch"):
                                apri_modifica(r["id"])
            if len(gruppo) > _lim:
                if st.button(f"⬇ Mostra altri {min(30, len(gruppo) - _lim)} prodotti (ne vedi {_lim} su {len(gruppo)})", key="altri_" + str(sezione), width="stretch"):
                    st.session_state[_lim_k] = _lim + 30
                    st.rerun()
        else:
            tab = pd.DataFrame([{
                t("Foto"): src_sicuro(r.get("immagine") or "") or _FOTO_VUOTA,
                t("Prodotto"): r.get("nome", ""), t("Marca"): r.get("marca", ""),
                t("Quantità"): descrivi([r]),
                t("Scadenza"): data_it(r.get("scadenza")), t("Stato"): f"{ICONE[s]} {testo_giorni(s, g)}",
                t("Allergeni"): ", ".join(t_all(a) for a in (r.get("allergeni") or []))
                                or ("—" if r.get("allergeni_noti") else t("non verificati")),
                "_stato": s,
            } for r, s, g in gruppo])
            sfondi = {"rosso": "background-color:#ffcdd2", "arancione": "background-color:#ffe0b2",
                      "scaduto": "background-color:#d7ccc8", "ok": "", "nessuna": ""}
            tab.insert(0, "🗑️", False)
            tab.index = [r["id"] for r, _, _ in gruppo]
            stile = tab.style.apply(lambda riga: [sfondi[riga["_stato"]]] * len(riga), axis=1)
            _mod = st.data_editor(stile, hide_index=True, height=min(700, 60 + 72 * len(tab)), key="tabella_" + sezione,
                                  disabled=[c for c in tab.columns if c != "🗑️"],
                                  column_config={"🗑️": st.column_config.CheckboxColumn("🗑️", width="small"),
                                                 t("Foto"): st.column_config.ImageColumn(t("Foto"), width="small"),
                                                 "_stato": None})
            _spunte = list(_mod.index[_mod["🗑️"]])
            with st.container(key="azioni_tab_" + sezione):
                _t_el, _t_mo = st.columns(2, gap="small")
                if _t_el.button(t("Elimina le righe spuntate"), icon=":material/delete:", key="cest_tab_" + sezione, disabled=not _spunte, width="stretch"):
                    apri_elimina(_spunte)
                if _t_mo.button(t("Modifica la riga spuntata"), icon=":material/edit:", key="modif_tab_" + sezione, disabled=len(_spunte) != 1, width="stretch"):
                    apri_modifica(_spunte[0])
            if len(_spunte) > 1:
                st.caption(t("Spunta una sola riga da modificare."))

    if visibili:
        st.divider()
        _nomi = {r["id"]: f"{icona_cat(categoria_di(r))} {r.get('nome', '')}" + (f" · {r['marca']}" if r.get("marca") else "")
                 for r, _, _ in visibili}
        scelto = st.selectbox("🔍 " + t("Dettagli prodotto"), [""] + list(_nomi),
                              format_func=lambda i: _nomi.get(i, t("Scegli un prodotto")))
        if scelto:
            _riga = next(r for r in articoli if r["id"] == scelto)
            mostra_scheda(_riga, allergie_di(categoria_di(_riga)))
            _b_meno, _b_piu = st.columns(2)
            if _b_meno.button("➖ " + t("Ne ho consumato uno"), key="consuma_" + _riga["id"], width="stretch"):
                _esito = {}
                try:
                    salva(lambda d: _esito.update(consuma_uno(d, _riga["id"])), "Consumato un prodotto")
                    if _esito.get("stato") == "finito" and _esito.get("dove") in ("decidere", "offerta", "mai", "gia", "attesa"):
                        st.session_state["messaggio"] = {"decidere": f"❓ {_esito['nome']} è finito: scegli qui sotto se rimetterlo nella lista.",
                                                         "offerta": f"💭 {_esito['nome']} è finito: te lo propongo quando è in offerta.",
                                                         "mai": f"✅ {_esito['nome']} è finito (non lo ricompri: non l'ho messo in lista).",
                                                         "gia": f"✅ {_esito['nome']} è finito: è già nella lista della spesa.",
                                                         "attesa": f"✅ {_esito['nome']} è finito: è già tra quelli da decidere (scheda 🛒 Spesa)."}[_esito["dove"]]
                    elif _esito.get("stato") == "finito":
                        st.session_state["messaggio"] = "🛒 " + t("{nome} è finito: l'ho messo nella lista della spesa.", nome=_esito["nome"])
                    elif _esito.get("dove") in ("decidere", "offerta", "lista"):
                        st.session_state["messaggio"] = f"📦 {_esito['nome']}: sei alla scorta minima" + (" → l'ho messo nella lista della spesa." if _esito["dove"] == "lista" else ": scegli qui sotto se ricomprarlo.")
                    elif _esito.get("stato") == "altre":
                        st.session_state["messaggio"] = "✅ " + t("{nome}: questa scadenza è finita, ma hai ancora altre unità in dispensa.", nome=_esito["nome"])
                    elif _esito.get("stato") == "resta":
                        st.session_state["messaggio"] = "✅ " + t("Ne ho consumato uno: restano {n} unità.", n=fmt_num(_esito["n"]))
                    st.rerun()
                except Exception as e:
                    st.error(t("Non sono riuscito a salvare: {e}", e=e))

            if _b_piu.button("➕ " + t("Ne ho aggiunto uno"), key="aggiungi_" + _riga["id"], width="stretch"):
                _esito = {}
                try:
                    salva(lambda d: _esito.update(aggiungi_uno(d, _riga["id"])), "Aggiunta un'unità")
                    if _esito.get("stato") == "aggiunto":
                        st.session_state["messaggio"] = "✅ " + t("Ne ho aggiunto uno: ora sono {n} unità.", n=fmt_num(_esito["n"]))
                    st.rerun()
                except Exception as e:
                    st.error(t("Non sono riuscito a salvare: {e}", e=e))
            if "dp_pannello" in globals():                       # 💶 prezzi, 🛒 in lista, ⚙️ quando finisce (dispensa_prezzi.py)
                try:
                    dp_pannello(_riga)
                except Exception as e:
                    st.caption(f"(prezzi non disponibili: {type(e).__name__})")

# >>> FINE PARTE 3 di 4: adesso incolla la PARTE 4 qui sotto <<<
