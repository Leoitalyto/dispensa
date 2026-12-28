# -*- coding: utf-8 -*-
"""📜 RICHIESTE INVIATE AL MEDICO (28/12/2026): ogni richiesta di medicine o messaggio mandato alla dottoressa resta memorizzato, con giorno, ora, mezzo e testo intero.

L'app non può vedere se in WhatsApp o nella posta si è premuto davvero «Invia». Per questo la richiesta si salva SUBITO, al tocco del pulsante, come «da confermare»:
se il telefono ricarica la pagina mentre si è in WhatsApp non si perde niente, e al ritorno (anche giorni dopo) l'app chiede «L'hai inviata?».
Le email che partono dall'app sono già sicure e si salvano come «inviata».

Dati: farmacia["richieste_medico"] = [{id, profilo, il («AAAA-MM-GG HH:MM», ora italiana; solo il giorno se l'ora non si conosce), come, a, tipo («ricette»|«messaggio»),
oggetto, testo, meds: [{id, nome}], allegati: [nomi], stato («da_confermare»|«inviata»), recuperata, taglio}].
Nomi: prefisso rim_ (ric_ è già di richiami_alimentari.py). Caricato da app_dispensa.py dopo salute_scorte.py; lo usano salute_scorte.py (rinnovo ricette) e farmacia.py (messaggio al medico)."""
import html as _rim_h
import uuid as _rim_uuid
from datetime import datetime as _rim_dt, timedelta as _rim_td

import streamlit as st

RIM_CANALI = ["WhatsApp", "Email", "SMS", "Telefono", "A mano", "Altro"]
RIM_STESSO_TOCCO = _rim_td(minutes=30)                    # lo stesso testo toccato di nuovo entro mezz'ora è la stessa richiesta, non una seconda


# ---------------------------------------------------------------------------------------------------------------------
# DATI (senza Streamlit: si provano da soli)
# ---------------------------------------------------------------------------------------------------------------------
def rim_data(voce):
    """Il momento dell'invio (datetime), None se non si capisce."""
    t = str(voce.get("il") or "")
    for f_ in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return _rim_dt.strptime(t, f_)
        except ValueError:
            continue
    return None


def rim_quando(voce):
    """«28/12/2026 alle 13:14», oppure solo il giorno se l'ora non si conosce."""
    d = rim_data(voce)
    if not d:
        return "data sconosciuta"
    return d.strftime("%d/%m/%Y alle %H:%M") if len(str(voce.get("il"))) > 10 else d.strftime("%d/%m/%Y")


def rim_lista(f, pid):
    """Le richieste di una persona, dalla più recente."""
    return sorted([x for x in f.get("richieste_medico") or [] if x.get("profilo", "p0") == pid], key=lambda x: str(x.get("il") or ""), reverse=True)


def rim_aggiungi(f, voce):
    """Aggiunge la richiesta. La stessa, ancora da confermare e toccata poco prima, si aggiorna invece di raddoppiare."""
    tutte = f.setdefault("richieste_medico", [])
    if any(x.get("id") == voce["id"] for x in tutte):
        return
    ora = rim_data(voce)
    for x in tutte:
        prima = rim_data(x)
        if (x.get("stato") == "da_confermare" and all(x.get(k) == voce.get(k) for k in ("profilo", "testo", "oggetto", "allegati")) and prima and ora
                and abs(ora - prima) <= RIM_STESSO_TOCCO):
            x.update({k: voce[k] for k in ("il", "come", "a", "stato")})
            if voce["stato"] == "inviata":
                _rim_segna_medicinali(f, x)
            return
    tutte.append(dict(voce))
    if voce["stato"] == "inviata":
        _rim_segna_medicinali(f, voce)


def _rim_segna_medicinali(f, voce):
    """Ricetta chiesta: da quel giorno l'app non avvisa più per quei medicinali. Se intanto è arrivata una scatola nuova, il conto è già ripartito e non si tocca."""
    giorno, ids = str(voce.get("il") or "")[:10], {m.get("id") for m in voce.get("meds") or []}
    for m in f.get("medicinali") or []:
        if m.get("id") in ids and str((m.get("scorta") or {}).get("avvio") or "")[:10] <= giorno:
            m.setdefault("scorta", {})["rinnovo_richiesto"] = giorno


def rim_conferma(f, rid):
    for x in f.get("richieste_medico") or []:
        if x.get("id") == rid and x.get("stato") != "inviata":
            x["stato"] = "inviata"
            _rim_segna_medicinali(f, x)


def _rim_sposta_segno(f, voce, giorno):
    """Se la richiesta cambia giorno o viene tolta, cambia (o sparisce) anche il «ricetta chiesta il…» dei suoi medicinali."""
    ids, prima = {m.get("id") for m in voce.get("meds") or []}, str(voce.get("il") or "")[:10]
    for m in f.get("medicinali") or []:
        if prima and m.get("id") in ids and str((m.get("scorta") or {}).get("rinnovo_richiesto") or "")[:10] == prima:
            m["scorta"]["rinnovo_richiesto"] = giorno


def rim_correggi(f, rid, nuovo):
    for x in f.get("richieste_medico") or []:
        if x.get("id") == rid:
            if x.get("stato") == "inviata":
                _rim_sposta_segno(f, x, nuovo["il"][:10])
            x.update(nuovo)


def rim_togli(f, rid):
    for x in f.get("richieste_medico") or []:
        if x.get("id") == rid and x.get("stato") == "inviata":
            _rim_sposta_segno(f, x, "")
    f["richieste_medico"] = [x for x in f.get("richieste_medico") or [] if x.get("id") != rid]


def rim_da_recuperare(f, pid):
    """Le richieste fatte PRIMA di questo archivio, ricostruite da quello che l'app sapeva: i messaggi mandati per email e i medicinali segnati «ricetta chiesta»."""
    gia = f.get("richieste_medico") or []
    ids = {x.get("id") for x in gia}
    nuove = []
    for p in f.get("profili") or []:
        if p.get("id") != pid:
            continue
        for v in (p.get("dottore") or {}).get("messaggi_inviati") or []:
            testo = str(v.get("testo") or "")
            nuove.append({"id": f"rv_{pid}_{v.get('il', '')}", "profilo": pid, "il": str(v.get("il") or ""), "come": "Email", "a": (p.get("dottore") or {}).get("email", ""), "tipo": "messaggio",
                          "oggetto": v.get("oggetto", ""), "testo": testo, "meds": [], "allegati": list(v.get("allegati") or []), "stato": "inviata", "recuperata": True,
                          "taglio": len(testo) >= 500})
    segnate = {(m.get("id"), str(x.get("il") or "")[:10]) for x in gia for m in x.get("meds") or []}
    per_giorno = {}
    for m in f.get("medicinali") or []:
        g = str((m.get("scorta") or {}).get("rinnovo_richiesto") or "")[:10]
        if g and m.get("profilo", "p0") == pid and (m.get("id"), g) not in segnate:
            per_giorno.setdefault(g, []).append({"id": m.get("id"), "nome": rim_nome_med(m)})
    for g, meds in per_giorno.items():
        nuove.append({"id": f"rr_{pid}_{g}_{meds[0]['id']}", "profilo": pid, "il": g, "come": "", "a": "", "tipo": "ricette", "oggetto": "", "testo": "", "meds": meds, "allegati": [],
                      "stato": "inviata", "recuperata": True})
    return [x for x in nuove if x["id"] not in ids]


def rim_nome_med(m):
    return (m.get("nome", "") + (f" {m['dosaggio']}" if m.get("dosaggio") else "")).strip()


def rim_titolo(voce):
    nomi = [m.get("nome", "") for m in voce.get("meds") or []]
    return "💊 " + ", ".join(nomi) if nomi else "✉️ " + (voce.get("oggetto") or "Messaggio")


# ---------------------------------------------------------------------------------------------------------------------
# SALVATAGGIO
# ---------------------------------------------------------------------------------------------------------------------
def rim_voce(pid, come, a, oggetto, testo, tipo="messaggio", meds=(), allegati=(), stato="da_confermare"):
    return {"id": "ri_" + _rim_uuid.uuid4().hex[:12], "profilo": pid, "il": adesso().strftime("%Y-%m-%d %H:%M"), "come": come, "a": a, "tipo": tipo, "oggetto": (oggetto or "").strip(),
            "testo": (testo or "").strip(), "meds": [dict(m) for m in meds], "allegati": list(allegati), "stato": stato}


def rim_registra(voce):
    """Salva la richiesta. Se non ci riesce la tiene da parte e la pagina propone di riprovare: non si perde in silenzio."""
    try:
        _fa_salva(lambda f: rim_aggiungi(f, voce), "Salute: richiesta al medico")
        return True
    except Exception:
        attesa = st.session_state.setdefault("rim_non_salvate", [])
        if not any(x["id"] == voce["id"] for x in attesa):
            attesa.append(voce)
        return False


def rim_al_tocco(*args, **kw):
    """on_click dei pulsanti che aprono WhatsApp o la posta: la richiesta è salvata nel momento del tocco."""
    rim_registra(rim_voce(*args, **kw))


def _rim_modifica(fn, msg, ok=""):
    try:
        _fa_salva(fn, "Salute: " + msg)
        if ok:
            st.session_state["rim_msg"] = "✅ " + ok
    except Exception:
        st.session_state["rim_msg"] = "⚠️ Non sono riuscito a salvare: riprova fra poco."


def _rim_riprova():
    for v in st.session_state.pop("rim_non_salvate", []):
        rim_registra(v)


def rim_recupera(pid):
    """Una volta per sessione: porta nell'archivio le richieste di prima, così restano anche quando registri la scatola nuova."""
    k = "rim_recuperate_" + str(pid)
    if st.session_state.get(k):
        return
    st.session_state[k] = True
    try:
        vecchie = rim_da_recuperare(_fa_dati(), pid)
        if vecchie:
            def _m(f):
                gia = {x.get("id") for x in f.get("richieste_medico") or []}
                f.setdefault("richieste_medico", []).extend(x for x in vecchie if x["id"] not in gia)
            _fa_salva(_m, "Salute: richieste al medico di prima, in archivio")
    except Exception:
        pass


# ---------------------------------------------------------------------------------------------------------------------
# INTERFACCIA
# ---------------------------------------------------------------------------------------------------------------------
_RIM_CSS = """<style>
.rim-card{background:rgba(255,255,255,.9);color:#1b2b2b;border-radius:16px;padding:10px 14px;margin:10px 0 4px;border-left:6px solid #2e7d32;box-shadow:0 3px 10px rgba(0,0,0,.08);overflow-wrap:anywhere}
.rim-card.att{border-left-color:#ef6c00}
.rim-card .s{font-size:.9rem;margin-top:3px}
.rim-testo{background:rgba(255,255,255,.9);color:#1b2b2b;border-radius:12px;padding:10px 12px;overflow-wrap:anywhere;font-size:.93rem;line-height:1.45}
div[class*='st-key-invio_prima_']{display:none !important}
</style>"""


def rim_da_confermare(pid):
    """«L'hai inviata?» per le richieste aperte in WhatsApp o nella posta. Sta in cima alle pagine da cui si scrive al medico."""
    st.markdown(_RIM_CSS, unsafe_allow_html=True)
    msg = st.session_state.pop("rim_msg", None)
    if msg:
        (st.warning if msg.startswith("⚠️") else st.success)(msg)
    if st.session_state.get("rim_non_salvate"):
        st.error("⚠️ L'ultima richiesta NON è ancora in archivio: non sono riuscito a salvarla.")
        st.button("🔁 Riprova a salvarla", key="rim_riprova", type="primary", width="stretch", on_click=_rim_riprova)
    for x in [r for r in rim_lista(_fa_dati(), pid) if r.get("stato") == "da_confermare"][:3]:
        with st.container(border=True, key="rim_box_" + x["id"]):
            st.markdown("**📤 L'hai inviata davvero?**")
            st.markdown(f"<div>{_rim_h.escape(rim_titolo(x))}<br>🕓 <b>{_rim_h.escape(rim_quando(x))}</b> · {_rim_h.escape(x.get('come') or '')}</div>", unsafe_allow_html=True)
            st.caption("È già salvata nell'archivio. L'app però non può vedere se hai premuto Invia: dimmelo tu."
                       + (" Con «Sì» non ti avviso più per questi medicinali, finché non registri la scatola nuova." if x.get("meds") else ""))
            c1, c2 = st.columns(2, gap="small")
            c1.button("✅ Sì, inviata", key="rim_si_" + x["id"], type="primary", width="stretch", on_click=_rim_modifica,
                      args=(lambda f, i=x["id"]: rim_conferma(f, i), "richiesta al medico confermata", "Richiesta confermata: la ritrovi in «📜 Richieste inviate»."))
            c2.button("✖️ No, toglila", key="rim_no_" + x["id"], width="stretch", on_click=_rim_modifica,
                      args=(lambda f, i=x["id"]: rim_togli(f, i), "richiesta al medico non inviata", "Tolta dall'archivio: non era partita."))


def rim_pulsante(pid, chiave):
    """Il pulsante che apre l'archivio."""
    n = len(rim_lista(_fa_dati(), pid))
    if st.button(f"📜 Richieste inviate ({n})", key="rim_apri_" + chiave, width="stretch", help="Tutte le richieste mandate al medico: giorno, ora, medicinali e testo intero"):
        st.session_state.pop("fa_modulo_dottore", None)                              # altrimenti la scheda del medico resterebbe davanti
        st.session_state["sp_modulo"] = {"vista": "richieste", "pid": pid}
        st.rerun()


def _rim_correggi(x):
    """Dentro «✏️ Correggi»: mezzo, giorno e ora; oppure togliere la richiesta."""
    k, d = "rim_c_" + x["id"] + "_", rim_data(x) or adesso()
    canali = RIM_CANALI if x.get("come") in RIM_CANALI else [x.get("come") or "—"] + RIM_CANALI
    come = st.selectbox("Con cosa", canali, index=canali.index(x.get("come") or "—"), key=k + "come")
    a = st.text_input("A chi", value=x.get("a") or "", key=k + "a")
    g = st.date_input("Giorno", value=d.date(), max_value=max(adesso().date(), d.date()), format="DD/MM/YYYY", key=k + "g")
    o = st.time_input("Ora", value=d.time() if len(str(x.get("il"))) > 10 else None, step=60, key=k + "o")
    if st.button("💾 Salva la correzione", key=k + "ok", type="primary", width="stretch"):
        if o and _rim_dt.combine(g, o) > adesso():
            st.error("L'ora è nel futuro: controlla giorno e ora.")
        else:
            nuovo = {"come": "" if come == "—" else come, "a": a.strip(), "il": g.isoformat() + (f" {o:%H:%M}" if o else "")}
            _rim_modifica(lambda f: rim_correggi(f, x["id"], nuovo), "richiesta al medico corretta", "Correzione salvata.")
            st.rerun()
    if x.get("recuperata") and x.get("tipo") == "messaggio":
        return                                                                       # ricostruita dai messaggi della scheda del medico: tolta da qui tornerebbe da sola
    if st.checkbox("Voglio toglierla dall'archivio", key=k + "via") and st.button("🗑️ Togli per sempre", key=k + "del", width="stretch"):
        _rim_modifica(lambda f: rim_togli(f, x["id"]), "richiesta al medico tolta", "Richiesta tolta dall'archivio.")
        st.rerun()


def _rim_scheda(x):
    e, att = _rim_h.escape, x.get("stato") == "da_confermare"
    sotto = " · ".join(t for t in (("a <b>" + e(x["a"]) + "</b>") if x.get("a") else "", e(x.get("come") or ""), "🟠 da confermare" if att else "✅ inviata") if t)
    st.markdown(f"<div class='rim-card{' att' if att else ''}'><b>📤 {e(rim_quando(x))}</b><div class='s'>{e(rim_titolo(x))}<br>{sotto}"
                + (f"<br>📎 {e(', '.join(x['allegati']))}" if x.get("allegati") else "") + "</div></div>", unsafe_allow_html=True)
    if x.get("testo"):
        with st.expander("👁️ Leggi la richiesta intera"):
            st.markdown("<div class='rim-testo'>" + (f"<b>{e(x['oggetto'])}</b><br><br>" if x.get("oggetto") else "") + e(x["testo"]).replace("\n", "<br>") + "</div>", unsafe_allow_html=True)
            if x.get("taglio"):
                st.caption("Di questo messaggio, mandato prima dell'archivio, l'app aveva tenuto solo l'inizio.")
    elif x.get("recuperata"):
        st.caption("Richiesta di prima dell'archivio: so il giorno e i medicinali, il testo non era stato conservato.")
    with st.popover("✏️ Correggi", width="stretch"):
        _rim_correggi(x)


def rim_pagina(pid):
    """📜 L'archivio delle richieste mandate al medico."""
    rim_recupera(pid)
    f, p = _sp_intestazione("📜 Richieste inviate", pid)
    rim_da_confermare(pid)
    voci = rim_lista(f, pid)
    st.caption("Ogni richiesta di medicine o messaggio che mandi al medico dall'app resta qui, con giorno, ora e testo intero.")
    if st.button("💊 Prepara una nuova richiesta di medicine", key="rim_nuova", type="primary", width="stretch"):
        st.session_state["sp_modulo"] = {"vista": "scorte", "pid": pid}
        st.rerun()
    if not voci:
        st.info("Non c'è ancora nessuna richiesta. Quando ne mandi una con WhatsApp o per email la trovi qui.")
        return
    cerca = st.text_input("🔎 Cerca fra le richieste", key="rim_cerca_" + str(pid), placeholder="nome del medicinale, 28/12/2026…").strip().lower()
    if cerca:
        voci = [x for x in voci if cerca in " ".join([rim_titolo(x), rim_quando(x), x.get("oggetto") or "", x.get("testo") or "", x.get("a") or "", x.get("come") or ""]).lower()]
        if not voci:
            st.caption("Nessuna richiesta trovata.")
    tutte = len(voci) <= 10 or st.toggle(f"Mostra tutte ({len(voci)})", key="rim_tutte_" + str(pid))
    for x in voci if tutte else voci[:10]:
        _rim_scheda(x)
