# -*- coding: utf-8 -*-
"""«📒 Foglio ore» (pagina Lavoro): il modulo Excel ORE_LAVORO… caricato UNA volta (da PC o da telefono) e compilato ogni giorno in modo guidato.
· Le liste (luoghi, assenze, orari, targhe) sono LETTE dal file stesso (foglio «Liste»): se cambiano nel file, cambiano nell'app.
· L'app scrive SOLO nelle celle di inserimento (colonne D–J di ogni giorno, sbloccate, senza formule). Nessuna formula viene toccata:
  prima di salvare si confrontano TUTTE le formule del file con quelle di partenza; se anche una sola differisce, il salvataggio è annullato.
· Le giornate dimenticate (dal primo giorno compilato fino a ieri, escluse domeniche e festività) vengono richieste una alla volta.
· Il file è lo stesso di «💰 Stipendio previsto» (c["modulo_ore"]): compilando qui, la previsione si aggiorna dopo che il file è stato ricalcolato da Excel.
Prefisso: fo_ / FO_."""
import io
import html as _fo_html
from datetime import date, datetime, timedelta
import streamlit as st

FO_MESI = ["GENNAIO", "FEBBRAIO", "MARZO", "APRILE", "MAGGIO", "GIUGNO", "LUGLIO", "AGOSTO", "SETTEMBRE", "OTTOBRE", "NOVEMBRE", "DICEMBRE"]
FO_GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
FO_MESI_IT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
FO_PRIMA_RIGA = 7                         # il giorno 1 sta alla riga 7: giorno d → riga 6+d
FO_COL = {"luogo1": 4, "entrata1": 5, "uscita1": 6, "luogo2": 7, "entrata2": 8, "uscita2": 9, "targa": 10}
FO_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class FoErrore(Exception):
    """Errore comprensibile (messaggio in italiano, mostrabile così com'è)."""


# ----------------------------------------------------------------------------------------------------------------------------
# Orari
# ----------------------------------------------------------------------------------------------------------------------------
def fo_td_testo(v):
    """timedelta/time/testo → «HH:MM» (24:00 per un giorno intero); None se vuoto."""
    if v is None or v == "":
        return None
    if isinstance(v, timedelta):
        t = int(round(v.total_seconds() / 60))
        return f"{t // 60:02d}:{t % 60:02d}"
    if hasattr(v, "hour") and hasattr(v, "minute"):
        return f"{v.hour:02d}:{v.minute:02d}"
    s = str(v).strip()
    return s[:5] if s else None


def fo_testo_td(s):
    """«HH:MM» → timedelta (24:00 = un giorno); None se vuoto."""
    if s in (None, "", "—"):
        return None
    h, m = str(s).split(":")[:2]
    return timedelta(hours=int(h), minutes=int(m))


# ----------------------------------------------------------------------------------------------------------------------------
# Lettura del file
# ----------------------------------------------------------------------------------------------------------------------------
def _fo_apri(dati, solo_valori=False):
    from openpyxl import load_workbook
    try:
        return load_workbook(io.BytesIO(dati), data_only=solo_valori)
    except Exception as e:
        raise FoErrore(f"Non riesco ad aprire il file Excel ({type(e).__name__}).")


def fo_controlla(wb):
    """Il file è il modulo ORE LAVORO? Altrimenti FoErrore."""
    manca = [m for m in FO_MESI if m not in wb.sheetnames]
    if manca or "Liste" not in wb.sheetnames:
        raise FoErrore("Questo non è il modulo «ORE LAVORO»: mancano i fogli dei mesi o il foglio «Liste». Carica il file ORE_LAVORO_20_ANNI.")
    if not isinstance(wb["GENNAIO"]["O1"].value, (int, float)):
        raise FoErrore("Nel foglio GENNAIO la cella dell'anno (O1) non è un numero: il modulo non è nel formato atteso.")


def fo_anno(wb):
    return int(wb["GENNAIO"]["O1"].value)


def fo_dipendente(wb):
    try:
        return str(wb["GENNAIO"]["C2"].value or "").strip()
    except Exception:
        return ""


def _fo_colonna(wb, nome_def, foglio_default, col):
    """I valori di una lista con nome (L_Luoghi…); se il nome manca si legge la colonna di «Liste»."""
    try:
        d = wb.defined_names[nome_def]
        valori = []
        for fogl, rng in d.destinations:
            for riga in wb[fogl][rng.replace("$", "")]:
                for c in (riga if isinstance(riga, tuple) else (riga,)):
                    valori.append(c.value)
        return [v for v in valori if v not in (None, "")]
    except Exception:
        ws = wb[foglio_default]
        return [ws.cell(r, col).value for r in range(2, ws.max_row + 1) if ws.cell(r, col).value not in (None, "")]


def fo_liste(wb):
    """{lavoro:[luoghi di lavoro], luoghi:[lavoro + assenze], assenze:[…], entrate:[HH:MM], uscite:[HH:MM], targhe:[…]}."""
    lavoro = [str(x) for x in _fo_colonna(wb, "L_Lavoro", "Liste", 1)]
    luoghi = [str(x) for x in _fo_colonna(wb, "L_Luoghi", "Liste", 1)]
    return {"lavoro": lavoro, "luoghi": luoghi, "assenze": [x for x in luoghi if x not in lavoro],
            "entrate": [fo_td_testo(x) for x in _fo_colonna(wb, "L_Entrata", "Liste", 3)],
            "uscite": [fo_td_testo(x) for x in _fo_colonna(wb, "L_Uscita", "Liste", 4)],
            "targhe": [str(x) for x in _fo_colonna(wb, "L_Targhe", "Liste", 5)]}


def fo_feste(wb):
    """Insieme delle date festive (dal foglio RIEPILOGO del modulo; altrimenti quelle calcolate dall'app)."""
    out = set()
    try:
        for fogl, rng in wb.defined_names["FEST_DATE"].destinations:
            for riga in wb[fogl][rng.replace("$", "")]:
                for c in (riga if isinstance(riga, tuple) else (riga,)):
                    v = c.value
                    if isinstance(v, datetime):
                        out.add(v.date())
                    elif isinstance(v, date):
                        out.add(v)
    except Exception:
        pass
    if not out:                                           # nel file le date sono formule senza risultato memorizzato: le calcolo io
        out = set(_fo_feste_calcolate(fo_anno(wb)))
    return out


def _fo_feste_calcolate(anno):
    """Le feste nazionali italiane dell'anno (Pasquetta compresa), senza servizi esterni."""
    a, b, c_ = anno % 19, anno // 100, anno % 100
    d_, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d_ - g + 15) % 30
    i, k = c_ // 4, c_ % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mese, giorno = (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1
    pasqua = date(anno, mese, giorno)
    fisse = [(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15), (11, 1), (12, 8), (12, 25), (12, 26)]
    return {date(anno, mm, gg) for mm, gg in fisse} | {pasqua, pasqua + timedelta(days=1)}


def _fo_riga(d):
    return FO_PRIMA_RIGA - 1 + d.day


def fo_giorno(wb, d):
    """I valori inseriti per quel giorno: {luogo1, entrata1, uscita1, luogo2, entrata2, uscita2, targa} (None se vuoti)."""
    ws = wb[FO_MESI[d.month - 1]]
    r = _fo_riga(d)
    out = {}
    for k, col in FO_COL.items():
        v = ws.cell(r, col).value
        out[k] = fo_td_testo(v) if k.startswith(("entrata", "uscita")) else (str(v) if v not in (None, "") else None)
    return out


def fo_compilato(v):
    return any(x not in (None, "") for x in v.values())


def fo_giorni_compilati(wb):
    """Le date dell'anno del modulo che hanno almeno una cella di inserimento piena."""
    anno = fo_anno(wb)
    out = []
    for m in range(12):
        ws = wb[FO_MESI[m]]
        for g in range(1, 32):
            try:
                d = date(anno, m + 1, g)
            except ValueError:
                break
            if any(ws.cell(FO_PRIMA_RIGA - 1 + g, col).value not in (None, "") for col in FO_COL.values()):
                out.append(d)
    return out


def fo_da_compilare(wb, oggi=None, riposi=(), saltati=()):
    """I giorni dimenticati, dal più vecchio: dal primo giorno compilato (o dal primo del mese) fino a IERI,
    escluse le domeniche, le festività, i giorni già compilati, i riposi confermati e quelli saltati in questa sessione."""
    oggi = oggi or date.today()
    anno = fo_anno(wb)
    if oggi.year != anno:
        if oggi.year < anno:
            return []
        fine = date(anno, 12, 31)
    else:
        fine = oggi - timedelta(days=1)
    fatti = set(fo_giorni_compilati(wb))
    inizio = min(fatti) if fatti else date(anno, oggi.month, 1) if oggi.year == anno else date(anno, 1, 1)
    feste = fo_feste(wb)
    ripos = {str(x) for x in riposi}
    salt = {str(x) for x in saltati}
    out, d = [], inizio
    while d <= fine:
        if d.weekday() != 6 and d not in feste and d not in fatti and d.isoformat() not in ripos and d.isoformat() not in salt:
            out.append(d)
        d += timedelta(days=1)
    return out


def fo_ultimo_turno(wb, prima_di=None):
    """L'ultimo giorno di LAVORO compilato (prima della data data): serve a proporre «come l'ultima volta»."""
    lista = wb and fo_liste(wb)["lavoro"]
    for d in sorted(fo_giorni_compilati(wb), reverse=True):
        if prima_di and d >= prima_di:
            continue
        v = fo_giorno(wb, d)
        if v["luogo1"] in lista and v["entrata1"] and v["uscita1"]:
            return d, v
    return None, None


def fo_formule(wb):
    """{(foglio, cella): formula} di tutto il file: serve al controllo di integrità."""
    return {(s.title, c.coordinate): c.value for s in wb.worksheets for riga in s.iter_rows() for c in riga if isinstance(c.value, str) and c.value.startswith("=")}


# ----------------------------------------------------------------------------------------------------------------------------
# Scrittura (SOLO celle di inserimento)
# ----------------------------------------------------------------------------------------------------------------------------
def fo_scrivi(dati, d, valori):
    """Scrive i valori del giorno d nel file (byte) e ritorna i nuovi byte. valori: chiavi di FO_COL; None/"" = svuota la cella.
    Rifiuta (FoErrore) un giorno di un altro anno, valori fuori dalle liste, celle con formula o bloccate; controlla che nessuna formula sia cambiata."""
    wb = _fo_apri(dati)
    fo_controlla(wb)
    if d.year != fo_anno(wb):
        raise FoErrore(f"Il modulo è dell'anno {fo_anno(wb)}: il {d.day}/{d.month}/{d.year} non si può scrivere. Carica il modulo di quell'anno.")
    L = fo_liste(wb)
    for k, v in valori.items():
        if k not in FO_COL:
            raise FoErrore(f"Campo sconosciuto: {k}")
        if v in (None, ""):
            continue
        if k.startswith("luogo") and v not in L["luoghi"]:
            raise FoErrore(f"«{v}» non è nella lista dei luoghi del modulo.")
        if k.startswith("entrata") and v not in L["entrate"]:
            raise FoErrore(f"L'orario di entrata {v} non è nella lista del modulo (ogni mezz'ora).")
        if k.startswith("uscita") and v not in L["uscite"]:
            raise FoErrore(f"L'orario di uscita {v} non è nella lista del modulo (ogni mezz'ora).")
        if k == "targa" and v not in L["targhe"]:
            raise FoErrore(f"La targa «{v}» non è nella lista del modulo.")
    prima = fo_formule(wb)
    ws = wb[FO_MESI[d.month - 1]]
    r = _fo_riga(d)
    for k, col in FO_COL.items():
        if k not in valori:
            continue
        cella = ws.cell(r, col)
        if isinstance(cella.value, str) and cella.value.startswith("="):
            raise FoErrore(f"La cella {cella.coordinate} contiene una formula: non la tocco.")
        if cella.protection.locked:
            raise FoErrore(f"La cella {cella.coordinate} è bloccata nel modulo: non la tocco.")
        v = valori[k]
        if v in (None, ""):
            cella.value = None
        elif k.startswith(("entrata", "uscita")):
            cella.value = fo_testo_td(v)
        else:
            cella.value = v
    wb.calculation.fullCalcOnLoad = True                      # Excel ricalcola tutto appena aperto il file
    buf = io.BytesIO()
    wb.save(buf)
    nuovo = buf.getvalue()
    if fo_formule(_fo_apri(nuovo)) != prima:
        raise FoErrore("Controllo di sicurezza: una formula del modulo sarebbe cambiata. Non ho salvato niente.")
    return nuovo


def fo_etichetta(d):
    return f"{FO_GIORNI[d.weekday()]} {d.day} {FO_MESI_IT[d.month - 1]} {d.year}"


def fo_riassunto(v):
    """Una riga leggibile di ciò che è scritto in un giorno."""
    if not fo_compilato(v):
        return "vuoto"
    parti = []
    for n in ("1", "2"):
        if v.get("luogo" + n) or v.get("entrata" + n):
            t = v.get("luogo" + n) or "?"
            if v.get("entrata" + n) or v.get("uscita" + n):
                t += f" {v.get('entrata' + n) or '?'}–{v.get('uscita' + n) or '?'}"
            parti.append(t)
    if v.get("targa"):
        parti.append(v["targa"])
    return " · ".join(parti)


# ----------------------------------------------------------------------------------------------------------------------------
# Archivio (stesso file di «Stipendio previsto»)
# ----------------------------------------------------------------------------------------------------------------------------
def _fo_file(c):
    """(riferimento, byte) del modulo salvato, oppure (None, None)."""
    rif = c.get("modulo_ore") or {}
    if not rif.get("id") or "_ca_leggi_file" not in globals():
        return None, None
    letto = _ca_leggi_file(rif)
    if not letto:
        return rif, None
    return rif, letto[0][2]


@st.cache_data(ttl=600, show_spinner=False)
def _fo_conta_cache(chiave, dati, oggi_iso, riposi):
    wb = _fo_apri(dati)
    fo_controlla(wb)
    return len(fo_da_compilare(wb, date.fromisoformat(oggi_iso), riposi))


def fo_quanti_mancano(c):
    """Quanti giorni sono da compilare (per l'avviso nella pagina Lavoro); 0 se non c'è modulo o non si legge."""
    try:
        rif, dati = _fo_file(c)
        if not dati:
            return 0
        return _fo_conta_cache(f"{rif.get('id')}|{rif.get('aggiornato')}", dati, date.today().isoformat(), tuple(sorted(c.get("foglio_ore_riposi") or [])))
    except Exception:
        return 0


def fo_salva_file(c, nuovo, nome=None):
    """Sostituisce il contenuto del modulo salvato (stesso id) e aggiorna la data."""
    rif = dict(c.get("modulo_ore") or {})
    if not rif.get("id"):
        raise FoErrore("Non c'è ancora nessun modulo caricato.")
    _ca_scrivi_file(rif["id"], nome or rif.get("nome") or "ORE_LAVORO.xlsx", FO_MIME, nuovo)
    rif["aggiornato"] = datetime.now().isoformat(timespec="minutes")
    _ca_salva(lambda cc, r=rif: cc.__setitem__("modulo_ore", r), "Lavoro: foglio ore compilato")
    try:
        _fo_conta_cache.clear()
    except Exception:
        pass


def fo_segna_riposo(d, si=True):
    def _f(cc):
        lista = [x for x in (cc.get("foglio_ore_riposi") or []) if x != d.isoformat()]
        if si:
            lista.append(d.isoformat())
        cc["foglio_ore_riposi"] = sorted(lista)
    _ca_salva(_f, "Lavoro: giorno di riposo")
    try:
        _fo_conta_cache.clear()
    except Exception:
        pass


# ----------------------------------------------------------------------------------------------------------------------------
# Schermata
# ----------------------------------------------------------------------------------------------------------------------------
_FO_CSS = """<style>
.fo-data{background:linear-gradient(135deg,#0d47a1,#1e90ff);color:#fff;border-radius:16px;padding:12px 14px;margin:6px 0 10px;font-weight:800;font-size:1.05rem}
.fo-data small{display:block;font-weight:600;opacity:.9;font-size:.82rem;margin-top:2px}
.fo-box{border:1px solid rgba(128,128,128,.35);border-radius:14px;padding:8px 12px;margin:6px 0;font-size:.92rem}
</style>"""


def _fo_form_lavoro(k, L, base, d):
    """I campi del turno di lavoro. Ritorna i valori scelti (dict di FO_COL)."""
    ent = ["—"] + [x for x in L["entrate"] if x]
    usc = ["—"] + [x for x in L["uscite"] if x]

    def _sel(et, opz, chiave, pred):
        i = opz.index(pred) if pred in opz else 0
        return st.selectbox(et, opz, index=i, key=f"fo_{chiave}_{k}")
    v = {}
    v["luogo1"] = _sel("📍 Luogo", L["lavoro"], "l1", base.get("luogo1"))
    c1, c2 = st.columns(2)
    with c1:
        v["entrata1"] = _sel("🕗 Entrata", ent, "e1", base.get("entrata1"))
    with c2:
        v["uscita1"] = _sel("🕛 Uscita", usc, "u1", base.get("uscita1"))
    st.caption("Se l'uscita è prima dell'entrata, il turno finisce il giorno dopo (es. 21:30 → 01:00).")
    if L["targhe"]:
        v["targa"] = _sel("🚚 Mezzo (targa)", ["—"] + L["targhe"], "t", base.get("targa"))
    with st.expander("➕ Secondo turno (se c'è)", expanded=bool(base.get("luogo2"))):
        v["luogo2"] = _sel("📍 Luogo 2", ["—"] + L["lavoro"], "l2", base.get("luogo2"))
        c3, c4 = st.columns(2)
        with c3:
            v["entrata2"] = _sel("🕗 Entrata 2", ent, "e2", base.get("entrata2"))
        with c4:
            v["uscita2"] = _sel("🕛 Uscita 2", usc, "u2", base.get("uscita2"))
    return {a: (None if b in ("—", "", None) else b) for a, b in v.items()}


def _fo_vuoti(extra=None):
    out = {k: None for k in FO_COL}
    out.update(extra or {})
    return out


def _fo_applica(c, dati, d, valori, ok_msg):
    try:
        nuovo = fo_scrivi(dati, d, valori)
        fo_salva_file(c, nuovo)
        riposi = c.get("foglio_ore_riposi") or []
        if d.isoformat() in riposi:
            fo_segna_riposo(d, False)
    except FoErrore as e:
        st.error(str(e))
        return False
    except Exception as e:
        st.error(f"Non sono riuscito a salvare ({type(e).__name__}). Riprova fra poco: il modulo non è stato cambiato.")
        return False
    st.session_state["messaggio"] = ok_msg
    return True


def _fo_scheda_giorno(c, dati, wb, L, d, chiave, titolo_sub="", ammetti_salta=True, sostituisce=False):
    """La scheda guidata di UN giorno: lavoro / riposo / assenza / salta."""
    st.markdown(f"<div class='fo-data'>📅 {_fo_html.escape(fo_etichetta(d).capitalize())}<small>{_fo_html.escape(titolo_sub)}</small></div>", unsafe_allow_html=True)
    k = f"{chiave}_{d.isoformat()}"
    d_ult, ult = fo_ultimo_turno(wb, d)
    base = dict(ult or {})
    if sostituisce:
        base = fo_giorno(wb, d) if fo_compilato(fo_giorno(wb, d)) else base
    if ult and not sostituisce:
        st.caption(f"Proposta: come l'ultimo turno compilato ({fo_etichetta(d_ult)}): {fo_riassunto(ult)}. Cambia quello che serve.")
    st.markdown("**🏭 Ho lavorato**")
    v = _fo_form_lavoro(k, L, base, d)
    if st.button("💾 Salva il turno", key=f"fo_s_{k}", type="primary", width="stretch"):
        if not v.get("entrata1") or not v.get("uscita1"):
            st.error("Scegli entrata e uscita del turno.")
        elif v.get("entrata1") == v.get("uscita1"):
            st.error("Entrata e uscita sono uguali: controlla gli orari.")
        elif v.get("luogo2") and not (v.get("entrata2") and v.get("uscita2")):
            st.error("Nel secondo turno scegli sia entrata sia uscita (oppure togli il luogo).")
        elif _fo_applica(c, dati, d, {**_fo_vuoti(), **v}, f"✅ {fo_etichetta(d).capitalize()}: turno salvato."):
            st.rerun()
    st.markdown("**😴 Non ho lavorato**")
    cols = st.columns(2)
    with cols[0]:
        if st.button("😴 Riposo", key=f"fo_r_{k}", width="stretch", help="Giorno libero: l'app non lo chiede più e il foglio resta vuoto."):
            if sostituisce and fo_compilato(fo_giorno(wb, d)):
                if not _fo_applica(c, dati, d, _fo_vuoti(), "✅ Giorno svuotato e segnato come riposo."):
                    return
            fo_segna_riposo(d, True)
            st.session_state["messaggio"] = f"😴 {fo_etichetta(d).capitalize()}: riposo."
            st.rerun()
    for i, a in enumerate(L["assenze"]):
        with cols[(i + 1) % 2]:
            if st.button(f"📝 {a}", key=f"fo_a{i}_{k}", width="stretch"):
                if _fo_applica(c, dati, d, {**_fo_vuoti(), "luogo1": a}, f"✅ {fo_etichetta(d).capitalize()}: {a}."):
                    st.rerun()
    if ammetti_salta:
        if st.button("⏭️ Chiedimelo dopo", key=f"fo_k_{k}", width="stretch"):
            st.session_state.setdefault("fo_saltati", []).append(d.isoformat())
            st.rerun()


def fo_avviso(c):
    """Nella pagina Lavoro: il pulsante luminoso se ci sono giorni da compilare. Ritorna True se toccato."""
    n = fo_quanti_mancano(c)
    if not n:
        return False
    testo = f"{n} giorno da compilare nel foglio ore" if n == 1 else f"{n} giorni da compilare nel foglio ore"
    if "ca_avviso_neon" in globals():
        return ca_avviso_neon("📒 " + testo, "foglio_ore", urgente=True, colore="B")
    return st.button("🔴 📒 " + testo, key="fo_avviso", width="stretch")


def fo_pagina(c):
    st.markdown(_FO_CSS, unsafe_allow_html=True)
    st.markdown("#### 📒 Foglio ore")
    st.caption("Carica **una volta** il tuo modulo Excel **ORE_LAVORO…xlsx** (da telefono o da PC). Ogni giorno l'app ti chiede com'è andata e scrive **solo** nelle celle di inserimento: "
               "**le formule non vengono mai cambiate** (le controllo una per una prima di salvare). Le giornate dimenticate te le richiedo io.")
    arrivato, ack_t, err_t = ost_arriva() if "ost_arriva" in globals() else (None, "", "")
    rif_salvato = c.get("modulo_ore") or {}
    errore = ""
    if arrivato:
        nome, dati_n = arrivato
        if not nome.lower().endswith((".xlsx", ".xlsm")):
            errore = f"Il file «{nome}» non è un foglio Excel (.xlsx)."
        else:
            try:
                wb_n = _fo_apri(dati_n)
                fo_controlla(wb_n)
                import uuid
                nid = rif_salvato.get("id") or "mo" + uuid.uuid4().hex[:10]
                _ca_scrivi_file(nid, nome, FO_MIME, dati_n)
                rif = {"id": nid, "nome": nome, "mime": FO_MIME, "aggiornato": datetime.now().isoformat(timespec="minutes")}
                _ca_salva(lambda cc, r=rif: cc.__setitem__("modulo_ore", r), "Lavoro: modulo ore")
                try:
                    _fo_conta_cache.clear()
                except Exception:
                    pass
                st.session_state["messaggio"] = f"✅ Modulo «{nome}» salvato (anno {fo_anno(wb_n)})."
                st.rerun()
            except FoErrore as e:
                errore = str(e)
    if "_ca_avvia_trasferimento" in globals():
        st.markdown(f"<div class='ca-pdf-btn' role='button' tabindex='0' data-ca-pdf='1' style='background:linear-gradient(135deg,#2e7d32,#00897b)'>"
                    f"📤 {'Carica un modulo più recente (sostituisce quello salvato)' if rif_salvato.get('id') else 'Invia il modulo ore (ORE_LAVORO…xlsx)'}</div>"
                    f"<div class='ca-pdf-stato' data-ca-stato='1'>{'⚠️ ' + _fo_html.escape(err_t) if err_t else 'Tocca il pulsante e scegli il file: il telefono mostra tutti i file.'}</div>"
                    f"<span data-ca-ack='{ack_t}' style='display:none'></span><pre data-ca-log='1' style='display:none'></pre>", unsafe_allow_html=True)
    with st.expander("Se il pulsante non funziona: caricamento normale"):
        fx = st.file_uploader("Modulo ore (.xlsx)", key="fo_xlsx")
        if fx is not None and st.session_state.get("fo_x_vista") != f"{fx.name}{fx.size}":
            st.session_state["fo_x_vista"] = f"{fx.name}{fx.size}"
            st.session_state["ca_bozza_in"] = {"nome": fx.name, "dati": fx.getvalue()}
            st.rerun()
    if errore:
        st.error(errore)
    rif, dati = _fo_file(c)
    if not rif:
        st.info("Ancora nessun modulo. Tocca il pulsante verde e scegli il tuo file **ORE_LAVORO…xlsx**.")
        return
    if not dati:
        st.warning("Il modulo salvato non si legge più. Caricalo di nuovo con il pulsante verde.")
        return
    try:
        wb = _fo_apri(dati)
        fo_controlla(wb)
    except FoErrore as e:
        st.error(str(e))
        return
    L = fo_liste(wb)
    quando = str(rif.get("aggiornato") or "")[:16].replace("T", " alle ")
    chi = fo_dipendente(wb)
    st.success(f"📎 {rif.get('nome') or 'Modulo'} · anno {fo_anno(wb)}" + (f" · {chi}" if chi else "") + (f" · aggiornato il {quando}" if quando else ""))
    if "xs_pulsante" in globals():                                   # il modulo intero a schermo pieno: si guarda e si modifica cella per cella
        xs_pulsante("modulo_ore_fo", rif.get("nome") or "ORE_LAVORO.xlsx", {"tipo": "modulo_ore"})
    oggi = date.today()
    if oggi.year != fo_anno(wb):
        st.warning(f"Il modulo è dell'anno {fo_anno(wb)}, ma oggi è il {oggi.day}/{oggi.month}/{oggi.year}. Per compilare il nuovo anno carica il modulo di quell'anno.")
    riposi = c.get("foglio_ore_riposi") or []
    saltati = st.session_state.get("fo_saltati") or []
    mancanti = fo_da_compilare(wb, oggi, riposi, saltati)
    tutti = fo_da_compilare(wb, oggi, riposi)
    if mancanti:
        st.markdown(f"##### ❗ Giornate da compilare: {len(tutti)}")
        d0 = mancanti[0]
        _fo_scheda_giorno(c, dati, wb, L, d0, "fo_m", f"Giornata dimenticata · mancano {len(tutti)}")
    elif tutti:
        st.info("Hai rimandato tutte le giornate dimenticate. Tocca il pulsante per rivederle.")
        if st.button("↩️ Rivedi le giornate rimandate", key="fo_rivedi", width="stretch"):
            st.session_state["fo_saltati"] = []
            st.rerun()
    else:
        st.success("✅ Nessuna giornata dimenticata: sei in regola fino a ieri.")
    st.markdown("---")
    st.markdown("##### ✍️ Compila o correggi un giorno")
    d_sc = st.date_input("Scegli il giorno", value=oggi if oggi.year == fo_anno(wb) else date(fo_anno(wb), 1, 1), min_value=date(fo_anno(wb), 1, 1), max_value=date(fo_anno(wb), 12, 31), format="DD/MM/YYYY", key="fo_data")
    attuale = fo_giorno(wb, d_sc)
    if fo_compilato(attuale):
        st.markdown(f"<div class='fo-box'>Già scritto: <b>{_fo_html.escape(fo_riassunto(attuale))}</b>. Se salvi, lo sostituisci.</div>", unsafe_allow_html=True)
    elif d_sc.isoformat() in riposi:
        st.markdown("<div class='fo-box'>Segnato come <b>riposo</b>.</div>", unsafe_allow_html=True)
    _fo_scheda_giorno(c, dati, wb, L, d_sc, "fo_g", "", ammetti_salta=False, sostituisce=fo_compilato(attuale))
    if fo_compilato(attuale) and st.button("🗑️ Svuota questo giorno", key="fo_vuota", width="stretch"):
        if _fo_applica(c, dati, d_sc, _fo_vuoti(), f"🗑️ {fo_etichetta(d_sc).capitalize()}: giorno svuotato."):
            st.rerun()
    st.markdown("---")
    st.download_button("📥 Scarica il foglio compilato (Excel)", dati, file_name=rif.get("nome") or "ORE_LAVORO.xlsx", mime=FO_MIME, width="stretch", key="fo_scarica")
    st.caption("Aprendo il file in Excel i totali si ricalcolano da soli. Per vedere la previsione dello stipendio aggiornata, aprilo, salvalo e ricaricalo in «💰 Stipendio previsto».")
