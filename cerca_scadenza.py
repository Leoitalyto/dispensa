# -*- coding: utf-8 -*-
"""🔎 «Cerca per scadenza» nella pagina Dispensa, nello spazio tra «Avvisi di questa sezione» e «Scorte | Spesa Smart».
Si scrive una data (anche a pezzi) e/o un nome: compaiono SUBITO i prodotti che corrispondono, ordinati per scadenza, ognuno con i tasti
✏️ Modifica · 🗑️ Elimina · ➖ Ne ho usato uno (gli stessi della lista, senza doverla scorrere).
Si capiscono: 15/03/2027 · 15-3-27 · 03/2027 · 3/27 · 15/03 (ogni anno) · marzo 2027 · marzo · 15 marzo · 15 marzo 2027 · 2027 · 2027-03-15 ·
scaduti · oggi · domani · entro 30 giorni · questo mese · prossimo mese. Le parole che restano cercano nel nome, nella marca e nella categoria (es. «latte 2027»).
Prefisso: csd_ / CSD_ (cs_ è già del cestino)."""
import re as _csd_re
import calendar as _csd_cal
import html as _csd_html
from datetime import date as _csd_date, timedelta as _csd_td
import streamlit as st

CSD_MESI = {"gennaio": 1, "gen": 1, "febbraio": 2, "feb": 2, "marzo": 3, "mar": 3, "aprile": 4, "apr": 4, "maggio": 5, "mag": 5, "giugno": 6, "giu": 6,
           "luglio": 7, "lug": 7, "agosto": 8, "ago": 8, "settembre": 9, "set": 9, "sett": 9, "ottobre": 10, "ott": 10, "novembre": 11, "nov": 11, "dicembre": 12, "dic": 12}
CSD_NOMI_MESI = ["", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
CSD_MAX = 8                                                     # risultati mostrati per volta


def _csd_anno(s):
    n = int(s)
    return 2000 + n if n < 100 else n


def _csd_giorno_valido(a, m, g):
    try:
        return _csd_date(a, m, g)
    except ValueError:
        return None


def csd_interpreta(testo, oggi):
    """(predicato su una data | None, descrizione | "", testo residuo). Il predicato riceve un date."""
    t = " " + (testo or "").lower().strip() + " "
    pred, desc = None, ""
    visto = False

    def prende(rx):
        nonlocal t, visto
        m = _csd_re.search(rx, t)
        if m:
            t = t[:m.start()] + " " + t[m.end():]
            visto = True
        return m

    m = prende(r"(?<!\d)(20\d{2})-(\d{1,2})-(\d{1,2})(?!\d)")
    if m:
        d = _csd_giorno_valido(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if d:
            pred, desc = (lambda x, d=d: x == d), f"il {d.day:02d}/{d.month:02d}/{d.year}"
    if pred is None:
        m = prende(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})(?!\d)")
        if m:
            d = _csd_giorno_valido(_csd_anno(m.group(3)), int(m.group(2)), int(m.group(1)))
            if d:
                pred, desc = (lambda x, d=d: x == d), f"il {d.day:02d}/{d.month:02d}/{d.year}"
    if pred is None:
        m = prende(r"(?<!\d)(\d{1,2})[/.\-](\d{4}|\d{2})(?!\d)")
        if m:
            a_, b_ = int(m.group(1)), m.group(2)
            if len(b_) == 4 or int(b_) > 12:                    # 03/2027 oppure 3/27: mese e anno
                mese, anno = a_, _csd_anno(b_)
                if 1 <= mese <= 12:
                    pred, desc = (lambda x, mese=mese, anno=anno: (x.month, x.year) == (mese, anno)), f"{CSD_NOMI_MESI[mese]} {anno}"
            else:                                               # 15/03 oppure 12/05: giorno e mese, di ogni anno
                g_, mese = a_, int(b_)
                if 1 <= mese <= 12 and 1 <= g_ <= 31:
                    pred, desc = (lambda x, g_=g_, mese=mese: (x.day, x.month) == (g_, mese)), f"il {g_} {CSD_NOMI_MESI[mese]} (di ogni anno)"
    if pred is None:
        nomi = "|".join(sorted(CSD_MESI, key=len, reverse=True))
        m = prende(rf"(?<![a-z0-9])(\d{{1,2}})\s+({nomi})\b\.?(?:\s+(\d{{4}}|\d{{2}})(?!\d))?")
        if m:
            g_, mese = int(m.group(1)), CSD_MESI[m.group(2)]
            if m.group(3):
                d = _csd_giorno_valido(_csd_anno(m.group(3)), mese, g_)
                if d:
                    pred, desc = (lambda x, d=d: x == d), f"il {g_} {CSD_NOMI_MESI[mese]} {d.year}"
            else:
                pred, desc = (lambda x, g_=g_, mese=mese: (x.day, x.month) == (g_, mese)), f"il {g_} {CSD_NOMI_MESI[mese]} (di ogni anno)"
        else:
            m = prende(rf"(?<![a-z0-9])({nomi})\b\.?(?:\s+(\d{{4}})(?!\d))?")
            if m:
                mese = CSD_MESI[m.group(1)]
                if m.group(2):
                    anno = int(m.group(2))
                    pred, desc = (lambda x, mese=mese, anno=anno: (x.month, x.year) == (mese, anno)), f"{CSD_NOMI_MESI[mese]} {anno}"
                else:
                    pred, desc = (lambda x, mese=mese: x.month == mese), f"{CSD_NOMI_MESI[mese]} (di ogni anno)"
    if pred is None:
        m = prende(r"(?<![\d/])(20\d{2})(?![\d/])")
        if m:
            anno = int(m.group(1))
            pred, desc = (lambda x, anno=anno: x.year == anno), f"l'anno {anno}"
    if pred is None:
        if prende(r"\bscadut[oiae]\b"):
            pred, desc = (lambda x: x < oggi), "già scaduti"
        elif prende(r"\boggi\b"):
            pred, desc = (lambda x: x == oggi), "oggi"
        elif prende(r"\bdomani\b"):
            pred, desc = (lambda x: x == oggi + _csd_td(days=1)), "domani"
        elif prende(r"\b(?:questa )?settimana\b"):
            pred, desc = (lambda x: oggi <= x <= oggi + _csd_td(days=7)), "nei prossimi 7 giorni"
        elif prende(r"\bquesto mese\b"):
            pred, desc = (lambda x: (x.month, x.year) == (oggi.month, oggi.year)), "questo mese"
        elif prende(r"\b(?:prossimo|mese prossimo|il prossimo) mese\b|\bprossimo mese\b"):
            nm = (oggi.month % 12) + 1
            na = oggi.year + (1 if oggi.month == 12 else 0)
            pred, desc = (lambda x, nm=nm, na=na: (x.month, x.year) == (nm, na)), f"{CSD_NOMI_MESI[nm]} {na}"
        else:
            m = prende(r"\bentro\s+(\d{1,3})\s*(?:giorni|gg|g)\b")
            if m:
                n = int(m.group(1))
                pred, desc = (lambda x, n=n: x <= oggi + _csd_td(days=n)), f"entro {n} giorni (compresi i già scaduti)"
    if visto and pred is None:                                   # sembrava una data ma non esiste (32/13/2027): non trova niente, invece di mostrare tutto
        pred, desc = (lambda x: False), "una data che non esiste"
    residuo = " ".join(t.split())
    return pred, desc, residuo


def csd_trova(articoli, testo, oggi):
    """(lista di articoli ordinati per scadenza, descrizione di cosa si cerca). Lista vuota se il testo è vuoto."""
    if not (testo or "").strip():
        return [], ""
    pred, desc, residuo = csd_interpreta(testo, oggi)
    parole = [p for p in residuo.split() if p]
    out = []
    for r in articoli:
        if pred is not None:
            try:
                d = _csd_date.fromisoformat(r.get("scadenza") or "")
            except ValueError:
                continue
            if not pred(d):
                continue
        if parole:
            pagliaio = " ".join(str(r.get(k) or "") for k in ("nome", "marca", "categoria")).lower()
            if not all(p in pagliaio for p in parole):
                continue
        out.append(r)
    out.sort(key=lambda r: (r.get("scadenza") or "9999-12-31", str(r.get("nome") or "").lower()))
    return out, desc


_CSD_CSS = """<style>
.st-key-csd_box{border:2px solid rgba(79,195,247,.55);border-radius:18px;padding:10px 12px 8px;margin:8px 0 10px;background:rgba(13,71,161,.16)}
.csd-titolo{font-weight:800;font-size:.98rem;margin:0 0 4px}
.csd-ris{border:1px solid rgba(128,128,128,.35);border-radius:14px;padding:8px 10px;margin:8px 0 2px;line-height:1.35}
.csd-ris b{font-size:1rem}.csd-ris small{opacity:.85;display:block}
.csd-quando{font-weight:800}
.csd-ok{opacity:.9;font-size:.85rem;margin:4px 0}
</style>"""


def _csd_riga_html(r, oggi):
    stato, giorni = stato_scadenza(r.get("scadenza"), oggi) if "stato_scadenza" in globals() else ("nessuna", None)
    ico = ICONE.get(stato, "") if "ICONE" in globals() else ""
    try:
        quando = f"scade il {data_it(r.get('scadenza'))}" if r.get("scadenza") else "senza scadenza"
        if giorni is not None:
            quando += f" · {testo_giorni(stato, giorni)}"
    except Exception:
        quando = str(r.get("scadenza") or "senza scadenza")
    try:
        qta = descrivi([r])
    except Exception:
        qta = ""
    nome = f"{icona_cat(categoria_di(r))} {r.get('nome', '')}" if "icona_cat" in globals() else str(r.get("nome", ""))
    marca = f" · {_csd_html.escape(str(r['marca']))}" if r.get("marca") else ""
    return (f"<div class='csd-ris'><b>{_csd_html.escape(nome)}</b>{marca}<small>{_csd_html.escape(qta)}</small>"
            f"<small class='csd-quando'>{ico} {_csd_html.escape(quando)}</small></div>")


def _csd_usato(rid):
    """➖ Ne ho usato uno: stesso comportamento del tasto nella scheda del prodotto."""
    esito = {}
    try:
        salva(lambda d: esito.update(consuma_uno(d, rid)), "Consumato un prodotto")
    except Exception as e:
        st.session_state["messaggio"] = f"⚠️ Non sono riuscito a salvare ({type(e).__name__}). Riprova."
        return
    n = esito.get("nome") or "Prodotto"
    if esito.get("stato") == "finito":
        st.session_state["messaggio"] = f"🛒 {n} è finito: l'ho tolto dalla dispensa e messo nella lista della spesa."
    elif esito.get("stato") == "resta":
        st.session_state["messaggio"] = f"✅ {n}: ne resta {fmt_num(esito.get('n'))}." if "fmt_num" in globals() else f"✅ {n}: ne uso uno."
    elif esito.get("stato") == "altre":
        st.session_state["messaggio"] = f"✅ {n}: questa scadenza è finita, ma hai ancora altre unità."
    else:
        st.session_state["messaggio"] = f"✅ {n}: segnato come usato."


def _csd_azzera():
    st.session_state["csd_ultima"] = ""
    st.session_state["csd_q"] = ""


def csd_box():
    """Il campo di ricerca con i risultati, nella pagina Dispensa."""
    try:
        elenco = carica_dati(crea_archivio(), st.session_state["percorso"]).get("articoli", [])
    except Exception:
        return
    if not elenco:
        return
    oggi_ = oggi()
    st.markdown(_CSD_CSS, unsafe_allow_html=True)
    with st.container(key="csd_box"):
        if st.session_state.get("csd_chiuso"):                      # pannello chiuso a mano: resta un solo tasto per richiamarlo (con l'ultima ricerca)
            ultima = st.session_state.get("csd_ultima") or ""
            if st.button("🔎 Riapri la ricerca per scadenza" + (f" · «{ultima}»" if ultima else ""), key="csd_riapri", width="stretch"):
                st.session_state["csd_chiuso"] = False
                st.rerun()
            return
        if "csd_q" not in st.session_state and st.session_state.get("csd_ultima"):
            st.session_state["csd_q"] = st.session_state["csd_ultima"]      # tornando nella pagina (o dopo un'operazione) la ricerca è ancora lì
        c_t, c_x = st.columns([4, 1], gap="small", vertical_alignment="center")
        c_t.markdown("<div class='csd-titolo'>🔎 Cerca per scadenza</div>", unsafe_allow_html=True)
        if c_x.button("✖", key="csd_chiudi", help="Chiudi il pannello (lo richiami con il tasto «Riapri la ricerca»)", width="stretch"):
            st.session_state["csd_chiuso"] = True
            st.rerun()
        q = st.text_input("Cerca per scadenza", key="csd_q", label_visibility="collapsed",
                          placeholder="es. 15/03/2027 · 03/2027 · marzo 2027 · scaduti · latte 2027")
        st.session_state["csd_ultima"] = q
        if not q.strip():
            st.caption("Scrivi una data (anche solo mese e anno) o un nome: trovi subito il prodotto e lo modifichi, elimini o segni come usato.")
            return
        st.button("🧹 Nuova ricerca", key="csd_nuova", width="stretch", on_click=_csd_azzera)
        ris, desc = csd_trova(elenco, q, oggi_)
        quanti = st.session_state.get("csd_n", CSD_MAX) if st.session_state.get("csd_q_prec") == q else CSD_MAX
        st.session_state["csd_q_prec"], st.session_state["csd_n"] = q, quanti
        if not ris:
            st.info("Nessun prodotto trovato" + (f" con scadenza {desc}" if desc else "") + ". Prova con meno parole, per esempio solo il mese e l'anno.")
            return
        st.markdown(f"<div class='csd-ok'>Trovati <b>{len(ris)}</b>" + (f" · scadenza: <b>{_csd_html.escape(desc)}</b>" if desc else "") + "</div>", unsafe_allow_html=True)
        for r in ris[:quanti]:
            st.markdown(_csd_riga_html(r, oggi_), unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3, gap="small")
            if c1.button("✏️ Modifica", key="csd_m_" + r["id"], width="stretch"):
                apri_modifica(r["id"])
            if c2.button("🗑️ Elimina", key="csd_e_" + r["id"], width="stretch"):
                apri_elimina([r["id"]])
            if c3.button("➖ Usato", key="csd_u_" + r["id"], width="stretch", help="Ne ho usato uno: toglie un'unità (se era l'ultima, va nella lista della spesa)."):
                _csd_usato(r["id"])
                st.rerun()
        if len(ris) > quanti:
            if st.button(f"⬇ Mostra altri {min(CSD_MAX, len(ris) - quanti)} (ne vedi {quanti} su {len(ris)})", key="csd_altri", width="stretch"):
                st.session_state["csd_n"] = quanti + CSD_MAX
                st.rerun()


# ---- nella pagina Dispensa: subito sotto «Avvisi di questa sezione», prima di «Scorte | Spesa Smart»
if "nav_pagine" in globals() and "_csd_nav_prima" not in globals():
    _csd_nav_prima = nav_pagine

    def nav_pagine(corrente):                                        # noqa: F811
        r = _csd_nav_prima(corrente)
        if corrente == "dispensa":
            try:
                csd_box()
            except Exception:
                pass
        return r
