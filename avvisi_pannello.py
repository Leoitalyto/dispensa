# -*- coding: utf-8 -*-
"""🔔 IL PANNELLO DEGLI AVVISI (Utilità → Avvisi; 27/12/2026, richiesta di Leo).

Un solo posto per tutti gli avvisi ad app chiusa, in tre schede:
• «Che cosa ricevo»: per ogni categoria si accendono o si spengono Telegram, email e WhatsApp. Dentro l'app gli avvisi si vedono sempre.
• «Da dove arrivano» (solo il capo famiglia): ogni categoria la manda Google o GitHub, e si può spostare quando si vuole.
• «Consumi» (solo il capo famiglia): quanto si sta usando dei due servizi gratuiti. Un dato che non si può leggere è scritto come tale, mai stimato.
Le regole stanno in avvisi_google_core.py (CATEGORIE, canali_cat, servizio_cat). Ogni tocco si salva subito.
Le stesse righe compaiono nel campanellino 🔔 delle sezioni (avvisi_sezione.py). Tutti i nomi iniziano con avp_."""
import streamlit as st

_AVP_CANALI = {"telegram": "📱 Telegram", "email": "✉️ Email", "whatsapp": "🟢 WhatsApp", "sms": "💬 SMS"}
_AVP_SERVIZI = {"google": "⏰ Google", "github": "📨 GitHub"}
_AVP_CSS = """<style>[class*='st-key-avp_riga_']{border:1px solid rgba(21,101,192,.35);border-radius:14px;padding:10px 12px;margin-bottom:2px;background:rgba(21,101,192,.05)}
.avp-n{font-size:1.05rem;font-weight:800;line-height:1.3}.avp-q{font-size:.9rem;opacity:.85;line-height:1.35}.avp-g{font-size:1.1rem;font-weight:800;margin:14px 0 4px}
[class*='st-key-avp_riga_'] button{min-height:42px}
[class*='st-key-avp_riga_'] button[data-variant='pills'][aria-pressed='true']{background:#1b7f3b!important;border-color:#1b7f3b!important}
[class*='st-key-avp_riga_'] button[data-variant='pills'][aria-pressed='true'] *{color:#fff!important;font-weight:700}
[class*='st-key-avp_riga_'] button[data-variant='pills'][aria-pressed='true']::after{content:'✓';color:#fff;font-weight:800;margin-left:6px}
[class*='st-key-avp_riga_'] button[data-variant='pills'][aria-pressed='false']{opacity:.7}</style>"""


def _avp_capo():
    return "fam_e_capo" in globals() and fam_e_capo()


def _avp_dati():
    """(i miei dati, quelli del capo famiglia: lì c'è scritto quale servizio manda ogni categoria)."""
    d = carica_dati(crea_archivio(), percorso_mio())
    return d, (d if percorso_mio() == AG_FILE else carica_dati(crea_archivio(), AG_FILE) or {})


def _avp_salva(percorso, fn, messaggio, avviso):
    try:
        salva_file(percorso, fn, messaggio)
    except Exception as e:
        st.session_state["avp_msg"] = (False, f"Non sono riuscito a salvare ({type(e).__name__}). Riprova fra un minuto.")
    else:
        st.session_state["avp_msg"] = (True, avviso)
    _ag_ridisegna()


def _avp_messaggio():
    msg = st.session_state.pop("avp_msg", None)
    if msg:
        st.toast(msg[1], icon="✅" if msg[0] else None)
        if not msg[0]:
            st.error(msg[1])


def avp_categorie(sezione=None):
    core = ag_core()
    membro = "fd_ruolo" in globals() and fd_ruolo()
    return [c for c, v in core.CATEGORIE.items() if (sezione is None or v[3] == sezione) and (_avp_capo() or not v[6]) and (c != "dispensa_fam" or membro)]


def _avp_nota(d, cat, canali):
    """Perché una categoria accesa potrebbe non arrivare."""
    if cat == "raccolta" and not any(ag_core().ha_giorni_raccolta(p) for p in ag_core().programmi_raccolta(d).values()):
        return "Prima scrivi i giorni della raccolta in Casa → Amministrazione."
    return "" if canali else "🔕 Nessun messaggio: lo vedi solo dentro l'app."


def _avp_quando(d, cat, servizio):
    """Quando arriva: i giorni e l'ora scelti col campanellino della sezione, se ce ne sono."""
    core = ag_core()
    icona, nome, quando, sezione = core.CATEGORIE[cat][:4]
    cfg = core.cfg_sez(d, sezione) if cat in ("prodotti", "medicine", "casa", "auto", "documenti", "compleanni", "badante") else {}
    giorni = sorted({int(g) for g in cfg.get("giorni") or [] if isinstance(g, (int, float))}, reverse=True)
    if giorni:
        quando = ", ".join("il giorno stesso" if g == 0 else str(g) for g in giorni) + (" giorni prima" if giorni[-1] else " (giorni prima)")
        quando += "; il lunedì quelli già scaduti" if cat in ("prodotti", "medicine", "documenti") else ""
    ora = core.cfg_sez(d, sezione).get("ora") if core.minuti_di(core.cfg_sez(d, sezione).get("ora")) is not None else ""
    if cat not in ("dose", "ritardo", "visita", "raccolta", "consumi"):
        quando += f" · alle {ora or '7:00'}" if servizio == "google" else f" · dopo le {ora or '7:00'}, di solito verso le 14 o le 22"      # misurato fra il 27/12 e l'1/1: GitHub salta molti avvii
    return quando


def avp_righe(d, capo, categorie, chiave=""):
    """Una riga per categoria, con i canali da accendere o spegnere. Ogni tocco si salva."""
    core = ag_core()
    pronti = [c for c in _AVP_CANALI if str(d.get(core.CAMPI[c]) or "").strip()]
    for cat in categorie:
        icona, nome = core.CATEGORIE[cat][:2]
        ora = core.canali_cat(d, cat)
        with st.container(key=f"avp_riga_{chiave}{cat}"):
            st.markdown(f"<div class='avp-n'>{icona} {html.escape(nome)}</div><div class='avp-q'>{html.escape(_avp_quando(d, cat, core.servizio_cat(capo, cat)))}<br>"
                        f"Arriva da: <b>{_AVP_SERVIZI[core.servizio_cat(capo, cat)]}</b></div>", unsafe_allow_html=True)
            if pronti:
                # la chiave cambia con il valore salvato: se la scelta cambia da un'altra parte dell'app, qui si vede quella giusta
                scelti = st.pills(f"Dove ricevere: {nome}", pronti, selection_mode="multi", default=ora, format_func=_AVP_CANALI.get, key=f"avp_c_{chiave}{cat}_{'_'.join(ora) or 'no'}",
                                  label_visibility="collapsed")
                if set(scelti) != set(ora):
                    nomi = ", ".join(_AVP_CANALI[c].split(" ", 1)[1] for c in pronti if c in scelti)
                    _avp_salva(percorso_mio(), lambda dd, cat=cat, scelti=list(scelti): core.imposta_canali(dd, cat, scelti), "Avvisi: canali",
                               f"{nome}: " + (nomi if nomi else "nessun messaggio, solo nell'app"))
            nota = _avp_nota(d, cat, ora)
            if nota:
                st.caption(nota)
    mancano = [c for c in ("telegram", "email", "whatsapp") if c not in pronti]
    if mancano:
        st.info("Per usare anche " + " e ".join(_AVP_CANALI[c].split(" ", 1)[1] for c in mancano) + " scrivi il tuo recapito: tocca **🔔 Avvisi di questa sezione** in una sezione qualsiasi, poi **📇 I miei recapiti**.")


def _avp_che_cosa(d, capo):
    st.caption("Tocca un canale per accenderlo o spegnerlo: **verde con ✓ = lo ricevi**. Si salva da solo. **Dentro l'app gli avvisi si vedono sempre**, anche se qui spegni tutto.")
    core, mie, gruppo = ag_core(), avp_categorie(), None
    for cat in mie:
        if core.CATEGORIE[cat][4] != gruppo:
            gruppo = core.CATEGORIE[cat][4]
            st.markdown(f"<div class='avp-g'>{html.escape(gruppo)}</div>", unsafe_allow_html=True)
            avp_righe(d, capo, [c for c in mie if core.CATEGORIE[c][4] == gruppo])
    st.caption("I giorni di preavviso e l'ora si cambiano col campanellino **🔔 Avvisi di questa sezione**, dentro ogni sezione.")


def _avp_sposta(scelte, avviso):
    core = ag_core()

    def fn(dd):
        for cat, servizio in scelte.items():
            core.imposta_servizio(dd, cat, servizio)
    _avp_salva(AG_FILE, fn, "Avvisi: servizio", avviso)


def _avp_da_dove(d):
    core = ag_core()
    collegato = core.google_collegato(d)
    st.markdown("- **⏰ Google**: puntuale, controlla ogni 5 minuti.\n- **📨 GitHub**: di solito passa due volte al giorno, verso le 14 e verso le 22: gli avvisi del mattino arrivano **nel primo pomeriggio**.\n\n"
                "Se uno dei due sta finendo il credito gratuito, sposta qui i suoi avvisi sull'altro. Lo spostamento vale da subito e non crea doppioni.")
    if not collegato:
        st.warning("Google non è collegato: adesso manda tutto GitHub. Per collegarlo apri «Collegamento con Google» qui sotto.")
    else:
        c1, c2, c3 = st.columns(3, gap="small")
        if c1.button("⏰ Tutto a Google", key="avp_t_google", width="stretch"):
            _avp_sposta({c: "google" for c in core.CATEGORIE}, "Tutti gli avvisi arrivano da Google")
        if c2.button("📨 Tutto a GitHub", key="avp_t_github", width="stretch"):
            _avp_sposta({c: "github" for c in core.CATEGORIE}, "Tutti gli avvisi arrivano da GitHub")
        if c3.button("↩️ Come consigliato", key="avp_t_base", width="stretch"):
            _avp_sposta({c: v[5] for c, v in core.CATEGORIE.items()}, "Rimesso come consigliato")
        for cat, v in core.CATEGORIE.items():
            ora = core.servizio_cat(d, cat)
            with st.container(key=f"avp_riga_s_{cat}"):
                st.markdown(f"<div class='avp-n'>{v[0]} {html.escape(v[1])}</div>", unsafe_allow_html=True)
                scelto = st.segmented_control(f"Da dove arriva: {v[1]}", list(_AVP_SERVIZI), default=ora, format_func=_AVP_SERVIZI.get, key=f"avp_s_{cat}_{ora}_{st.session_state.get('avp_giro', 0)}",
                                              label_visibility="collapsed")
                if scelto is None:                                     # ha toccato quello già acceso: resta com'è
                    st.session_state["avp_giro"] = st.session_state.get("avp_giro", 0) + 1
                    _ag_ridisegna()
                elif scelto != ora:
                    _avp_sposta({cat: scelto}, f"{v[1]}: ora arriva da {_AVP_SERVIZI[scelto].split(' ', 1)[1]}")
                if ora == "github" and cat in core.PUNTUALI:
                    st.caption("⚠️ Da GitHub può arrivare tardi o saltare: per questo avviso è meglio Google.")
    ag_pannello(d)


def _avp_barra(pct):
    if pct is not None:
        st.progress(min(100, pct) / 100)
        if pct >= ag_core().SOGLIA_CONSUMO:
            st.warning("Si sta esaurendo: in «Da dove arrivano» sposta qualche avviso sull'altro servizio.")


def _avp_consumi(d):
    core, oggi_ = ag_core(), adesso().date()
    collegato = core.google_collegato(d)
    email = {}
    if collegato:
        try:
            email = core.email_al_giorno(core.crea_pacchetto(_ag_leggi_con(crea_archivio(), _ag_memoria()))["eventi"])
        except Exception as e:
            st.caption(f"(le email previste non sono disponibili adesso: {type(e).__name__})")
    r = ag_stato(d["avvisi_google"]) if collegato else {}
    c = core.valuta_consumi(oggi_, carica_dati(crea_archivio(), core.CONSUMI) or {}, max((n for g, n in email.items() if g >= oggi_), default=0))
    with st.container(key="avp_riga_k_google"):
        st.markdown("<div class='avp-n'>⏰ Google</div>", unsafe_allow_html=True)
        if not collegato:
            st.caption("Non è collegato: non sta consumando niente.")
        else:
            st.markdown(f"**Email: {email.get(oggi_, 0)} previste oggi**, su {core.LIMITE_GOOGLE_EMAIL} gratuite al giorno. Nel giorno più pieno dei prossimi mesi saranno {c['email']}.")
            _avp_barra(c["google_pct"])
            st.caption("Telegram e WhatsApp non consumano email. Google mette anche un limite di 90 minuti di lavoro al giorno: quanti ne usa **non si può leggere da qui**.")
            if r.get("ok") and core.google_vivo(r):
                st.caption("✅ Google funziona: ultimo controllo " + _ag_testo_ora(r["ultimo_giro"]) + ".")
            else:
                st.caption("⚠️ Non riesco a vedere se Google funziona. Guarda «Collegamento con Google» nella scheda «Da dove arrivano».")
    with st.container(key="avp_riga_k_github"):
        st.markdown("<div class='avp-n'>📨 GitHub</div>", unsafe_allow_html=True)
        if c["minuti"] is None:
            st.markdown("**I minuti di questo mese non sono ancora stati misurati.** Li conta GitHub una volta al giorno, quando funziona.")
        else:
            st.markdown(f"**VitaMemo: {c['minuti']} minuti usati questo mese**, su {core.LIMITE_GITHUB_MIN} gratuiti (misurati il {c['letto'].strftime('%d/%m')})."
                        + (f" A questo ritmo a fine mese saranno circa {c['previsti']}." if c["previsti"] else ""))
            _avp_barra(c["github_pct"])
        st.markdown("**I minuti sono in comune con gli altri tuoi progetti**, e il totale non si può leggere da qui: guardalo su GitHub. Quando arrivi al 90% e al 100%, GitHub ti scrive un'email.")
        st.link_button("Apri i consumi su GitHub", "https://github.com/settings/billing", width="stretch")
        battito = (r or {}).get("battito") or 0
        if battito and _ag_ora.time() * 1000 - battito > 30 * 3600000:
            st.error("⚠️ GitHub è fermo: ultimo segno di vita " + _ag_testo_ora(battito) + ". Nella scheda «Da dove arrivano» tocca **Tutto a Google**.")
        elif battito:
            st.caption("✅ GitHub funziona: ultimo segno di vita " + _ag_testo_ora(battito) + ".")
        elif r.get("ok"):
            st.warning("Da quando hai collegato Google, GitHub non ha ancora dato segni di vita. Se i suoi minuti sono finiti, nella scheda «Da dove arrivano» tocca **Tutto a Google**.")
    prossimo = next(g for g in (oggi_ + timedelta(days=i) for i in range(15)) if core.giorno_consumi(g))
    st.info(f"🔎 Controllo automatico ogni due settimane, il prossimo è **lunedì {prossimo.strftime('%d/%m')}**. Ti scrivo solo se un servizio supera il {core.SOGLIA_CONSUMO}%.")


def _avp_corpo():
    st.markdown(_AVP_CSS, unsafe_allow_html=True)
    _avp_messaggio()
    d, capo = _avp_dati()
    if not _avp_capo():
        _avp_che_cosa(d, capo)
        return
    voci = ["🔔 Che cosa ricevo", "🔁 Da dove arrivano", "📊 Consumi"]
    scelta = st.segmented_control("Scheda", voci, default=voci[0], key="avp_scheda", label_visibility="collapsed", width="stretch") or voci[0]
    if scelta == voci[1]:
        _avp_da_dove(d)
    elif scelta == voci[2]:
        _avp_consumi(d)
    else:
        _avp_che_cosa(d, capo)


def avp_apri():
    st.dialog("🔔 Avvisi", width="large")(_avp_corpo)()


def avp_bottone(chiave):
    if st.button("🔔 Scegli quali avvisi ricevere", key="avp_apri_" + chiave, type="primary", width="stretch"):
        avp_apri()


def avp_blocco_utilita():
    d, capo = _avp_dati()
    core = ag_core()
    mie = avp_categorie()
    accese = [c for c in mie if core.canali_cat(d, c)]
    st.markdown(f"Ricevi messaggi per **{len(accese)} categorie su {len(mie)}**." + (" Arrivano da Google e da GitHub, tutti e due gratis." if core.google_collegato(capo) else ""))
    avp_bottone("ut")
