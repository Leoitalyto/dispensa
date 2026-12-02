# -*- coding: utf-8 -*-
"""🎛️ DOMOTICA CONDIVISA (richiesta del 2 dicembre 2026: «nella sezione Casa, in Domotica voglio condividere le mie installazioni con qualche familiare»).

COME FUNZIONA
  • Chi ha gli apparecchi (il PROPRIETARIO) apre Casa → Domotica, in fondo trova «👥 Condividi la mia domotica» e sceglie, persona per persona:
    «Nessuno», «👁️ Solo vedere» (stato e temperatura, nessun comando) o «🎮 Vedere e comandare» (accendere, spegnere, regolare, avviare gli scenari).
  • Serrature, allarmi e sensori di sicurezza NON si condividono, a meno che il proprietario non lo accenda con la sua casella; in ogni caso
    può togliere dalla condivisione i singoli apparecchi che non vuole mostrare.
  • Chi riceve trova in cima alla scheda Domotica il selettore «🧑 La mia domotica» / «👤 Domotica di Mario». I comandi partono dai collegamenti
    del proprietario (Tuya / Smart Life, BTicino): il familiare non vede mai le chiavi, né Salute, né altri dati del proprietario.
  • Chi guarda la domotica di un altro non cambia i suoi dati: niente apparecchi, stanze, orari o scenari. Scrive una sola cosa: una riga nello
    Storico dell'apparecchio («Mario: Luce cucina → sì»), così il proprietario sa sempre chi ha fatto cosa.
  • Ogni comando viene ricontrollato al momento dell'invio (la condivisione c'è ancora? l'apparecchio è tra quelli condivisi? il permesso è di comandare?):
    se il proprietario toglie la condivisione, smette di funzionare subito.
  • Dati: nel file del proprietario, d["domotica_condivisione"] = {utenti: {uid: livello}, con_sicurezza: bool, nascosti: [id apparecchi]};
    un indice «chi ha condiviso con chi» in condivisioni.json (chiave "domotica"), come per la dispensa.
Caricato da app_dispensa.py dopo domotica_orologio.py. Prefisso: dc_ / DC_."""
import streamlit as st

DC_INDICE = "condivisioni.json"
DC_LIVELLI = {"nessuno": "Nessuno", "visualizzatore": "👁️ Solo vedere", "collaboratore": "🎮 Vedere e comandare"}
DC_ASSEGNABILI = ["visualizzatore", "collaboratore"]


def dc_nome_utente(uid):
    try:
        return fd_nome_di(uid)
    except Exception:
        return uid


def dc_ctx_fresco(uid_prop):
    """Il permesso che «io» ho oggi sulla domotica di uid_prop, riletto dal file del proprietario; None se non c'è.
    Ritorna {uid, nome, livello, ids (apparecchi condivisi), ammessi (id del cloud degli apparecchi condivisi), case {id: nome}}."""
    mio = (st.session_state.get("sess") or {}).get("uid")
    if not mio or mio == "prova" or not uid_prop or mio == uid_prop:
        return None
    try:
        d = carica_dati(crea_archivio(), f"dispense/{uid_prop}.json")
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    cond = d.get("domotica_condivisione") or {}
    liv = (cond.get("utenti") or {}).get(mio) if isinstance(cond.get("utenti"), dict) else None
    if liv not in DC_ASSEGNABILI:
        return None
    dm = ((d.get("casa") or {}).get("domotica")) or {}
    nasc = set(cond.get("nascosti") or [])
    sicurezza = bool(cond.get("con_sicurezza"))
    disp = [x for x in dm.get("dispositivi") or [] if x.get("id") not in nasc and (sicurezza or x.get("categoria") not in DM_SENSIBILI)]
    case = {"": "Casa principale"}
    for cs in (d.get("casa") or {}).get("case") or []:
        if isinstance(cs, dict) and cs.get("id"):
            case[cs["id"]] = cs.get("nome") or "Casa"
    return {"uid": uid_prop, "nome": dc_nome_utente(uid_prop), "livello": liv, "ids": [x["id"] for x in disp], "ammessi": [x["ext_id"] for x in disp if x.get("ext_id")],
            "case": case, "case_con_apparecchi": sorted({(x.get("casa_id") or "") for x in disp})}


def dc_condivise_con_me():
    """Le domotiche che altri hanno condiviso con me: [(uid, nome, livello)]. L'elenco viene dall'indice; il permesso vero è sempre quello del file del proprietario."""
    mio = (st.session_state.get("sess") or {}).get("uid")
    if not mio or mio == "prova":
        return []
    try:
        indice = (carica_dati(crea_archivio(), DC_INDICE) or {}).get("domotica", {})
        attivi = {u["id"] for u in leggi_utenti() if u.get("attivo", True)} | {"admin"}
    except Exception:
        return []
    out = []
    for prop, ospiti in (indice.items() if isinstance(indice, dict) else []):
        if prop == mio or prop not in attivi or not isinstance(ospiti, dict) or mio not in ospiti:
            continue
        c = dc_ctx_fresco(prop)
        if c and c["ids"]:
            out.append((prop, c["nome"], c["livello"]))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# il proprietario sceglie con chi condividere
# ---------------------------------------------------------------------------------------------------------------------
def dc_condividi_ui(dm):
    sess = st.session_state.get("sess") or {}
    mio_id = sess.get("uid")
    if not mio_id or mio_id == "prova" or dm_ctx():
        return
    try:
        altri = [("admin", dc_nome_utente("admin"))] + [(u["id"], u["nome"]) for u in leggi_utenti() if u.get("attivo", True)]
    except Exception:
        altri = []
    altri = [(i, n) for i, n in altri if i != mio_id]
    try:
        mia = (carica_dati(crea_archivio(), percorso_mio()) or {}).get("domotica_condivisione") or {}
    except Exception:
        mia = {}
    utenti_att = mia.get("utenti") if isinstance(mia.get("utenti"), dict) else {}
    n = sum(1 for v in utenti_att.values() if v in DC_ASSEGNABILI)
    with st.expander("👥 Condividi la mia domotica con i familiari" + (f" ({n})" if n else "")):
        st.caption("Scegli per ogni persona: **nessuno**, **solo vedere** (stato e temperatura) oppure **vedere e comandare** (accendere, spegnere, regolare, avviare gli scenari). "
                   "I comandi partono dai **tuoi** collegamenti (Tuya / Smart Life, BTicino): la persona non vede mai le tue chiavi, la tua Salute o altri tuoi dati. "
                   "Nello **Storico** di ogni apparecchio vedi chi ha comandato cosa. Puoi togliere la condivisione quando vuoi: smette di funzionare subito.")
        if not altri:
            st.info("Non ci sono ancora altre persone nell'app. Il familiare deve avere il suo accesso (lo crei in **Utenti**): poi lo trovi qui.")
            return
        with st.form("dc_form"):
            scelte = {}
            for uid, nome in altri:
                cur = utenti_att.get(uid) if utenti_att.get(uid) in DC_ASSEGNABILI else "nessuno"
                scelte[uid] = st.selectbox(nome, list(DC_LIVELLI), index=list(DC_LIVELLI).index(cur), format_func=lambda k: DC_LIVELLI[k], key=f"dc_l_{uid}")
            sic = st.checkbox("🔐 Condividi anche serrature, allarmi e sensori di sicurezza (di solito NO)", value=bool(mia.get("con_sicurezza")), key="dc_sic")
            tutti = dm.get("dispositivi") or []
            nomi = {x["id"]: f"{x.get('nome') or 'Apparecchio'}" + (f" ({dm_nome_stanza(dm, x.get('stanza_id'), x.get('casa_id') or '')})" if x.get("stanza_id") else "") for x in tutti}
            nasc = st.multiselect("Apparecchi che NON vuoi condividere", list(nomi), default=[i for i in (mia.get("nascosti") or []) if i in nomi], format_func=lambda i: nomi[i],
                                  key="dc_nasc", placeholder="Nessuno: si condividono tutti" if tutti else "Non hai ancora apparecchi")
            ok = st.form_submit_button("💾 Salva", type="primary", width="stretch")
        if ok:
            nuova = {u: v for u, v in scelte.items() if v in DC_ASSEGNABILI}
            try:
                salva_file(percorso_mio(), lambda d: d.__setitem__("domotica_condivisione", {"utenti": nuova, "con_sicurezza": bool(sic), "nascosti": list(nasc)}),
                           "Domotica: condivisione con i familiari")

                def _indice(d, nuova=nuova):
                    per = d.setdefault("domotica", {})
                    if nuova:
                        per[mio_id] = dict(nuova)
                    else:
                        per.pop(mio_id, None)
                salva_file(DC_INDICE, _indice, "Condivisioni: domotica aggiornata")
                st.session_state["messaggio"] = "✅ Condivisione della domotica salvata."
                st.rerun()
            except Exception as e:
                if type(e).__name__ in ("RerunException", "StopException"):
                    raise
                st.error(f"Non sono riuscito a salvare: {e}")
        if n:
            st.caption("Ora condividi con: " + ", ".join(f"{dc_nome_utente(u)} ({DC_LIVELLI[v].split(' ', 1)[1].lower()})" for u, v in utenti_att.items() if v in DC_ASSEGNABILI) + ".")


# ---------------------------------------------------------------------------------------------------------------------
# chi riceve: il selettore in cima alla scheda Domotica
# ---------------------------------------------------------------------------------------------------------------------
if "_dc_dm_tab_prima" not in globals():
    _dc_dm_tab_prima = dm_tab


def _dc_miei_apparecchi():
    """Quanti apparecchi ho nella MIA domotica (letti dal mio file, non dal contesto condiviso)."""
    try:
        d = carica_dati(crea_archivio(), percorso_mio()) or {}
        return len((((d.get("casa") or {}).get("domotica")) or {}).get("dispositivi") or [])
    except Exception:
        return 0


def _dc_apri(uid):
    st.session_state["_dc_sel"] = uid
    st.session_state["dc_sel_w"] = uid


def dm_tab(c=None, casa_id=None):                                              # noqa: F811 — avvolge la scheda Domotica di domotica.py
    mie = dc_condivise_con_me()
    codici = [""] + [u for u, _n, _l in mie]
    etich = {"": "🧑 La mia domotica", **{u: f"👤 Domotica di {n}" for u, n, _l in mie}}
    scelta = ""
    if mie:
        att = st.session_state.get("_dc_sel")
        if att is None:                                                          # prima volta: chi non ha apparecchi suoi apre subito quelli condivisi con lui
            att = mie[0][0] if _dc_miei_apparecchi() == 0 else ""
        if att not in codici:
            att = ""
        if len(codici) <= 3:
            s_ = st.segmented_control("Quale domotica", codici, default=att, format_func=lambda k: etich[k], key="dc_sel_w", label_visibility="collapsed", width="stretch")
        else:
            s_ = st.selectbox("Quale domotica", codici, index=codici.index(att), format_func=lambda k: etich[k], key="dc_sel_w", label_visibility="collapsed")
        scelta = s_ or ""
    if scelta != (st.session_state.get("_dc_sel") or ""):                        # cambio di domotica: si riparte puliti
        for k_ in ("dm_stanza_aperta", "_dm_trovati", "_dm_sc_azioni"):
            st.session_state.pop(k_, None)
    st.session_state["_dc_sel"] = scelta
    if not scelta:
        st.session_state.pop("_dm_ctx", None)
        if mie:                                                                  # sono sulla mia: dico chiaramente che c'è altro condiviso con me
            for u_, n_, l_ in mie:
                st.info(f"👤 **{n_}** ha condiviso con te la sua domotica ({DC_LIVELLI[l_].split(' ', 1)[1].lower()}). Tocca qui sotto per aprirla.")
                st.button(f"➡️ Apri la domotica di {n_}", key=f"dc_apri_{u_}", type="primary", width="stretch", on_click=_dc_apri, args=(u_,))
        return _dc_dm_tab_prima(c, casa_id)
    ctx = dc_ctx_fresco(scelta)
    if not ctx or not ctx["ids"]:
        st.session_state.pop("_dm_ctx", None)
        st.warning("Questa domotica non è più condivisa con te.")
        return
    st.session_state["_dm_ctx"] = {k: ctx[k] for k in ("uid", "nome", "livello", "ids", "ammessi")}
    st.caption(f"👤 Domotica di **{ctx['nome']}** · il tuo permesso: **{DC_LIVELLI[ctx['livello']]}**. "
               + ("Puoi comandare gli apparecchi condivisi; ogni comando finisce nello Storico con il tuo nome." if ctx["livello"] == "collaboratore"
                  else "Puoi vedere come stanno gli apparecchi, ma non comandarli."))
    case = [i for i in ctx["case_con_apparecchi"]]
    sel_casa = case[0] if case else ""
    if len(case) > 1:
        sel_casa = st.selectbox("Quale casa", case, format_func=lambda i: ctx["case"].get(i, "Casa"), key="dc_casa_w")
    return _dc_dm_tab_prima(c, sel_casa)
