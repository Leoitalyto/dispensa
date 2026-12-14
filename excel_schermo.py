# -*- coding: utf-8 -*-
"""📊 FOGLI EXCEL A SCHERMO PIENO (sezione Lavoro, 10/12/2026).
Ogni file Excel della sezione Lavoro (il modulo ore di «📒 Foglio ore» e di «💰 Stipendio previsto», il foglio caricato in «🧮 Controllo ore»)
ha il pulsante «🖥️ Apri a schermo pieno»: la pagina mostra SOLO il foglio, grande, con la scelta del foglio (mese) e due modi:
· 👁️ Guarda: la tabella intera, con le righe e le colonne come in Excel (1, 2, 3… / A, B, C…);
· ✏️ Modifica: si scrive nelle celle e si salva. Le celle con una FORMULA non si cambiano mai (sono saltate e segnalate);
  se il foglio è protetto, nemmeno le celle bloccate. Prima di salvare si confrontano TUTTE le formule del file con quelle di partenza:
  se anche una sola fosse diversa, il salvataggio è annullato.
Da fuori si usa solo xs_pulsante(chiave, nome, fonte, ...). fonte = {"tipo": "modulo_ore"} | {"tipo": "sessione", "chiave": "cob_x", "sola_lettura": True}.
Prefisso: xs_ / _XS_."""
import io
import re
import hashlib
import html as _xs_html
from datetime import date, datetime, timedelta
from datetime import time as _xs_ora            # NON «time»: tutti i moduli condividono gli stessi nomi e «time» è il modulo del tempo usato dall'app
import streamlit as st

XS_ESTENSIONI = (".xlsx", ".xlsm", ".xltx", ".xltm")
XS_MAX_RIGHE = 3000
XS_MAX_COLONNE = 120
XS_RIGHE_IN_PIU = 15                  # righe vuote in fondo, per scrivere qualcosa di nuovo
XS_COLONNE_IN_PIU = 3


class XsErrore(Exception):
    """Errore comprensibile (in italiano, mostrabile così com'è)."""


def xs_e_excel(nome, mime=""):
    n = str(nome or "").lower()
    return n.endswith(XS_ESTENSIONI) or "spreadsheetml" in str(mime or "")


# ----------------------------------------------------------------------------------------------------------------------------
# Valori ⇄ testo della cella
# ----------------------------------------------------------------------------------------------------------------------------
def _xs_num(v):
    if isinstance(v, int):
        return str(v)
    if v == int(v) and abs(v) < 1e15:
        return str(int(v))
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def xs_testo(v):
    """Il valore di una cella come lo si legge (all'italiana)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "VERO" if v else "FALSO"
    if isinstance(v, datetime):
        if v.hour == v.minute == v.second == 0:
            return v.strftime("%d/%m/%Y")
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, _xs_ora):
        return v.strftime("%H:%M:%S") if v.second else v.strftime("%H:%M")
    if isinstance(v, timedelta):
        t = int(round(v.total_seconds() / 60))
        segno = "-" if t < 0 else ""
        t = abs(t)
        return f"{segno}{t // 60:02d}:{t % 60:02d}"
    if isinstance(v, (int, float)):
        return _xs_num(v)
    return str(v)


_XS_RE_NUM = re.compile(r"^-?\d+(?:[.,]\d+)?$")
_XS_RE_NUM_MIGLIAIA = re.compile(r"^-?\d{1,3}(?:\.\d{3})+(?:,\d+)?$")
_XS_RE_ORA = re.compile(r"^(-?)(\d{1,3}):(\d{2})(?::(\d{2}))?$")
_XS_RE_DATA = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})(?:\s+(\d{1,2}):(\d{2}))?$")


def xs_valore(testo, prima=None):
    """Il testo scritto in una cella → il valore da mettere nel file. prima = il valore che c'era (per tenere lo stesso tipo: ora, data…)."""
    s = "" if testo is None else str(testo).strip()
    if s == "":
        return None
    if isinstance(prima, bool) and s.upper() in ("VERO", "FALSO", "TRUE", "FALSE", "SI", "SÌ", "NO"):
        return s.upper() in ("VERO", "TRUE", "SI", "SÌ")
    m = _XS_RE_ORA.match(s)
    if m and not isinstance(prima, str):                              # un'ora: resta un'ora (time o durata, come era nella cella; vuota → durata, come il foglio ore)
        segno, h, mi, se = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0)
        if mi < 60 and se < 60:
            if isinstance(prima, _xs_ora) and not segno and h < 24:
                return _xs_ora(h, mi, se)
            td = timedelta(hours=h, minutes=mi, seconds=se)
            return -td if segno else td
    m = _XS_RE_DATA.match(s)
    if m:
        g, me, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a < 100:
            a += 2000
        try:
            return datetime(a, me, g, int(m.group(4) or 0), int(m.group(5) or 0))
        except ValueError:
            return s
    if _XS_RE_NUM_MIGLIAIA.match(s):
        s2 = s.replace(".", "").replace(",", ".")
        return float(s2) if "." in s2 else int(s2)
    if _XS_RE_NUM.match(s):
        s2 = s.replace(",", ".")
        if "." in s2:
            return float(s2)
        if len(s2.lstrip("-")) > 1 and s2.lstrip("-").startswith("0"):       # 0123: un codice, non un numero (si tiene lo zero)
            return s
        return int(s2)
    return s


def _xs_formula(v):
    if v is None:
        return False
    if isinstance(v, str):
        return v.startswith("=")
    return type(v).__name__ in ("ArrayFormula", "DataTableFormula")


# ----------------------------------------------------------------------------------------------------------------------------
# Lettura e scrittura del file
# ----------------------------------------------------------------------------------------------------------------------------
def _xs_apri(dati, solo_valori=False, nome=""):
    from openpyxl import load_workbook
    try:
        return load_workbook(io.BytesIO(dati), data_only=solo_valori, keep_vba=str(nome or "").lower().endswith((".xlsm", ".xltm")))
    except Exception as e:
        raise XsErrore(f"Non riesco ad aprire il file Excel ({type(e).__name__}). Se è un vecchio .xls, aprilo con Excel o Fogli Google e salvalo come .xlsx.")


def xs_formule(wb):
    """{(foglio, cella): formula} di tutto il file."""
    out = {}
    for ws in wb.worksheets:
        for riga in ws.iter_rows():
            for c in riga:
                if _xs_formula(c.value):
                    out[(ws.title, c.coordinate)] = str(getattr(c.value, "text", None) or c.value)
    return out


XS_CALCOLO_SECONDI = 40                 # oltre questo tempo il calcolo si ferma e il resto delle celle resta vuoto (la pagina non deve mai restare bloccata)
XS_CALCOLO_SECONDI_STIPENDIO = 150      # lo stipendio ha bisogno di tutti i mesi: più tempo (si fa una volta per versione del file)
XS_CALCOLO_MAX_CELLE = 8000             # fogli con più formule di così non si calcolano


def _xs_cartella():
    if "_cartella" in globals():
        return _cartella
    import os as _xs_os
    try:
        return _xs_os.path.dirname(_xs_os.path.abspath(__file__))
    except NameError:
        return "."


def _xs_esegui_calcolo(dati, nome, richieste, secondi, cartella):
    """Avvia xs_calcolatore.py e aspetta. Ritorna (valori, finito, diagnosi). Tutto dentro la funzione: gira anche in un thread."""
    import json as _xs_json
    import os as _xs_os
    import subprocess as _xs_sp
    import sys as _xs_sys
    import tempfile as _xs_tmp
    import time as _xs_tempo
    diag = {"inizio": _xs_tempo.strftime("%H:%M:%S"), "celle": len(richieste)}
    script = _xs_os.path.join(cartella, "xs_calcolatore.py")
    if not _xs_os.path.exists(script):
        diag["errore"] = "manca xs_calcolatore.py in " + cartella
        return {}, False, diag
    cart = _xs_tmp.mkdtemp(prefix="xs_")
    t0 = _xs_tempo.monotonic()
    try:
        f_x = _xs_os.path.join(cart, "foglio" + (".xlsm" if str(nome or "").lower().endswith(".xlsm") else ".xlsx"))
        f_r = _xs_os.path.join(cart, "richieste.json")
        with open(f_x, "wb") as fh:
            fh.write(dati)
        with open(f_r, "w", encoding="utf-8") as fh:
            _xs_json.dump([list(x) for x in richieste], fh)
        try:
            p = _xs_sp.run([_xs_sys.executable, script, f_x, f_r, str(secondi)], capture_output=True, text=True, timeout=secondi + 90)
        except _xs_sp.TimeoutExpired:
            diag["errore"] = f"tempo scaduto ({secondi + 90} s)"
            return {}, False, diag
        except Exception as e:
            diag["errore"] = f"avvio: {type(e).__name__}: {e}"
            return {}, False, diag
        diag["codice"] = p.returncode
        diag["stderr"] = "\n".join((p.stderr or "").strip().splitlines()[-6:])
        try:
            ris = _xs_json.loads((p.stdout or "").strip().splitlines()[-1])
        except Exception:
            diag["errore"] = "risposta vuota (il calcolo si è interrotto" + (", forse per la memoria" if p.returncode in (-9, 137) else "") + ")"
            return {}, False, diag
        valori = {(a, b): v for a, b, v in ris.get("valori") or []}
        diag["calcolate"] = len(valori)
        if ris.get("errore"):
            diag["errore"] = ris["errore"]
        return valori, bool(ris.get("finito")), diag
    finally:
        diag["secondi"] = round(_xs_tempo.monotonic() - t0, 1)
        try:
            import shutil as _xs_sh
            _xs_sh.rmtree(cart, ignore_errors=True)
        except Exception:
            pass


@st.cache_resource(show_spinner=False)
def _xs_magazzino():
    """Risultati dei calcoli (per tutto il server) e calcoli in corso. Si tengono solo i calcoli RIUSCITI: un errore si riprova."""
    import threading as _xs_thr
    return {"ris": {}, "in_corso": {}, "diag": {}}, _xs_thr.Lock()


def xs_calcola_celle(impronta, _dati, nome, richieste, secondi=XS_CALCOLO_SECONDI, attendi=30):
    """Calcola le FORMULE DEL FILE per le celle richieste ((foglio, cella), …) in un processo separato (xs_calcolatore.py, con pycel).
    Il calcolo continua in sottofondo: qui si aspetta al massimo «attendi» secondi.
    Ritorna (valori {(foglio, cella): valore}, finito, stato): stato = ok | in_corso | errore. La diagnosi è in xs_diagnosi(...)."""
    if not richieste:
        return {}, True, "ok"
    import threading as _xs_thr
    chiave = (impronta, hashlib.md5(repr(richieste).encode()).hexdigest())
    mag, blocco = _xs_magazzino()
    with blocco:
        if chiave in mag["ris"]:
            v, f = mag["ris"][chiave]
            return v, f, "ok"
        th = mag["in_corso"].get(chiave)
        if th is None:
            cartella = _xs_cartella()

            def _lavoro(dati=bytes(_dati), richieste=tuple(richieste)):
                try:
                    v, f, d = _xs_esegui_calcolo(dati, nome, richieste, secondi, cartella)
                except Exception as e:
                    v, f, d = {}, False, {"errore": f"{type(e).__name__}: {e}"}
                with blocco:
                    if v:
                        mag["ris"][chiave] = (v, f)
                        while len(mag["ris"]) > 12:
                            mag["ris"].pop(next(iter(mag["ris"])))
                    mag["diag"][chiave] = d
                    mag["in_corso"].pop(chiave, None)
            th = _xs_thr.Thread(target=_lavoro, daemon=True)
            mag["in_corso"][chiave] = th
            th.start()
    th.join(timeout=attendi)
    with blocco:
        if chiave in mag["ris"]:
            v, f = mag["ris"][chiave]
            return v, f, "ok"
        if chiave in mag["in_corso"]:
            return {}, False, "in_corso"
        d = mag["diag"].get(chiave) or {}
    st.session_state["xs_diagnosi"] = d
    return {}, False, "errore"


def xs_attesa_calcolo(testo="⏳ Sto calcolando con le formule del tuo file. La prima volta può volerci un paio di minuti: la pagina si aggiorna da sola."):
    """Mentre il calcolo gira in sottofondo: avviso e aggiornamento automatico della pagina quando finisce."""
    st.info(testo)
    mag, blocco = _xs_magazzino()

    @st.fragment(run_every=5)
    def _controlla():
        with blocco:
            fermi = not mag["in_corso"]
        if fermi:
            st.rerun()
        st.caption("…calcolo in corso")
    _controlla()


def xs_mostra_diagnosi():
    d = st.session_state.get("xs_diagnosi")
    if d:
        with st.expander("🔧 Dettagli del calcolo (se lo mandi a Claude capisce cosa non va)"):
            st.code("\n".join(f"{k}: {v}" for k, v in d.items()), language=None)


def xs_riempi_risultati(wb_valori, dati, nome, fogli=None, righe=None, secondi=None):
    """Mette nel file aperto con data_only (wb_valori) i risultati delle formule che mancano, calcolati dalle formule del file.
    fogli = nomi dei fogli da completare (tutti se None); righe = {foglio: [(riga, colonna), …]} per limitarsi a certe celle.
    Ritorna (quante celle riempite, finito). Lo stato del calcolo (ok | in_corso | errore) resta in st.session_state["xs_stato_riempi"]."""
    wb_f = _xs_apri(dati, False, nome)
    richieste = []
    for ws in wb_f.worksheets:
        if fogli is not None and ws.title not in fogli:
            continue
        ws_v = wb_valori[ws.title]
        celle = righe.get(ws.title) if righe else None
        if celle is None:
            celle = [(c.row, c.column) for r in ws.iter_rows() for c in r if _xs_formula(c.value)]
        for (r, c) in celle:
            cf = ws.cell(r, c)
            if _xs_formula(cf.value) and ws_v.cell(r, c).value is None:
                richieste.append((ws.title, cf.coordinate))
    st.session_state["xs_stato_riempi"] = "ok"
    if not richieste:
        return 0, True
    valori, finito, stato = xs_calcola_celle(hashlib.md5(dati).hexdigest(), dati, nome, tuple(richieste), secondi or XS_CALCOLO_SECONDI_STIPENDIO, attendi=40)
    st.session_state["xs_stato_riempi"] = stato
    n = 0
    for (foglio, cella), v in valori.items():
        if v is None or (isinstance(v, str) and v.startswith("#")):
            continue
        try:
            wb_valori[foglio][cella].value = v
            n += 1
        except Exception:
            pass
    return n, finito


def _xs_testo_calcolato(x, formato):
    """Il risultato di una formula calcolata dall'app, scritto come lo mostrerebbe Excel (date e ore secondo il formato della cella)."""
    if x is None or x == "":
        return ""
    if type(x).__name__ in ("XlError",) or (isinstance(x, str) and x.startswith("#")):
        return str(x)
    if isinstance(x, bool):
        return "VERO" if x else "FALSO"
    if isinstance(x, (int, float)):
        try:
            from openpyxl.styles.numbers import is_date_format, is_timedelta_format
            from openpyxl.utils.datetime import from_excel
            f = str(formato or "General")
            if f != "General" and is_date_format(f):
                durata = is_timedelta_format(f)
                v = from_excel(x, timedelta=durata)
                fl = f.lower()
                if not durata and not any(ch in fl for ch in "dy") and hasattr(v, "hour"):   # solo l'ora (h:mm)
                    return f"{v.hour:02d}:{v.minute:02d}"
                return xs_testo(v)
        except Exception:
            pass
        return xs_testo(round(x, 6) if isinstance(x, float) else x)
    return str(x)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=8)
def xs_leggi(impronta, _dati, nome=""):
    """Tutti i fogli come tabelle di testo. Ritorna {"fogli": [{nome, nascosto, righe: [[testo]], formule: set((r, c)), n_righe, n_col, tagliato}], "senza_calcoli": bool}."""
    wb_v = _xs_apri(_dati, True, nome)
    wb_f = _xs_apri(_dati, False, nome)
    fogli, senza_calcoli = [], False
    for ws_v in wb_v.worksheets:
        ws_f = wb_f[ws_v.title]
        n_r = min(ws_f.max_row or 1, XS_MAX_RIGHE)
        n_c = min(ws_f.max_column or 1, XS_MAX_COLONNE)
        righe, formule, mancanti = [], set(), {}
        for r in range(1, n_r + 1):
            riga = []
            for c in range(1, n_c + 1):
                vf = ws_f.cell(r, c).value
                vv = ws_v.cell(r, c).value
                if _xs_formula(vf):
                    formule.add((r, c))
                    if vv is None:
                        cella = ws_f.cell(r, c)
                        mancanti[cella.coordinate] = ((r, c), cella.number_format)
                        senza_calcoli = True
                riga.append(xs_testo(vv))
            righe.append(riga)
        fogli.append({"nome": ws_v.title, "nascosto": ws_v.sheet_state != "visible", "righe": righe, "formule": formule,
                      "n_righe": n_r, "n_col": n_c, "tagliato": (ws_f.max_row or 0) > XS_MAX_RIGHE or (ws_f.max_column or 0) > XS_MAX_COLONNE,
                      "protetto": bool(ws_f.protection.sheet), "mancanti": mancanti})
    return {"fogli": fogli, "senza_calcoli": senza_calcoli}


def xs_scrivi(dati, foglio, modifiche, nome=""):
    """Scrive nel foglio le celle cambiate e ritorna (nuovi byte, scritte, saltate).
    modifiche = {(riga, colonna): testo}. saltate = [(cella, motivo)]: le celle con formula e quelle bloccate di un foglio protetto non si toccano.
    Dopo il salvataggio si controlla che nessuna formula del file sia cambiata (altrimenti XsErrore e niente salvato)."""
    wb = _xs_apri(dati, False, nome)
    if foglio not in wb.sheetnames:
        raise XsErrore(f"Il foglio «{foglio}» non c'è più nel file.")
    ws = wb[foglio]
    prima = xs_formule(wb)
    protetto = bool(ws.protection.sheet)
    scritte, saltate = 0, []
    for (r, c), testo in sorted(modifiche.items()):
        cella = ws.cell(r, c)
        if _xs_formula(cella.value):
            saltate.append((cella.coordinate, "contiene una formula"))
            continue
        if protetto and cella.protection.locked:
            saltate.append((cella.coordinate, "è bloccata (foglio protetto)"))
            continue
        nuovo = xs_valore(testo, cella.value)
        if isinstance(nuovo, str) and nuovo.startswith("="):
            saltate.append((cella.coordinate, "le formule si scrivono in Excel, non qui"))
            continue
        if type(cella).__name__ == "MergedCell":
            saltate.append((cella.coordinate, "fa parte di celle unite"))
            continue
        cella.value = nuovo
        scritte += 1
    if not scritte:
        return dati, 0, saltate
    try:
        wb.calculation.fullCalcOnLoad = True                  # Excel ricalcola tutto appena aperto il file
    except Exception:
        pass
    buf = io.BytesIO()
    wb.save(buf)
    nuovi = buf.getvalue()
    if xs_formule(_xs_apri(nuovi, False, nome)) != prima:
        raise XsErrore("Controllo di sicurezza: una formula del file sarebbe cambiata. Non ho salvato niente.")
    return nuovi, scritte, saltate


def xs_lettera(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _xs_con_risultati(foglio, dati, nome):
    """Il foglio con i risultati delle formule che nel file mancano, calcolati dall'app. Ritorna (foglio, stato): ok | calcolati | parziale."""
    mancanti = foglio.get("mancanti") or {}
    if not mancanti:
        return foglio, "ok"
    try:
        if len(mancanti) > XS_CALCOLO_MAX_CELLE:
            return foglio, "parziale"
        with st.spinner("Calcolo date e totali con le formule del file (la prima volta qualche secondo)…"):
            ris, finito, stato_c = xs_calcola_celle(hashlib.md5(dati).hexdigest(), dati, nome, tuple((foglio["nome"], k) for k in mancanti), attendi=25)
        if stato_c == "in_corso":
            return foglio, "in_corso"
        valori = {k: v for (f_, k), v in ris.items()}
    except Exception:
        valori, finito = {}, False
    righe = [list(r) for r in foglio["righe"]]
    for coord, ((r, c), formato) in mancanti.items():
        if coord in valori:
            righe[r - 1][c - 1] = _xs_testo_calcolato(valori[coord], formato)
    tutti = finito and len(valori) == len(mancanti)
    return dict(foglio, righe=righe), ("calcolati" if tutti else "parziale")


def xs_tabella(foglio, extra=False):
    """DataFrame di testo con colonne A, B, C… e righe 1, 2, 3… (con righe/colonne vuote in più per scrivere)."""
    import pandas as pd
    n_r, n_c = foglio["n_righe"], foglio["n_col"]
    righe = [list(r) for r in foglio["righe"]]
    if extra:
        n_c2 = min(n_c + XS_COLONNE_IN_PIU, XS_MAX_COLONNE)
        for r in righe:
            r.extend([""] * (n_c2 - n_c))
        n_r2 = min(n_r + XS_RIGHE_IN_PIU, XS_MAX_RIGHE)
        righe.extend([[""] * n_c2 for _ in range(n_r2 - n_r)])
        n_c = n_c2
    df = pd.DataFrame(righe, columns=[xs_lettera(i) for i in range(1, n_c + 1)], dtype="string")
    df.index = [str(i) for i in range(1, len(righe) + 1)]
    return df.fillna("")


def xs_differenze(prima, dopo):
    """{(riga, colonna): testo} delle celle cambiate fra due tabelle della stessa forma."""
    out = {}
    a = prima.fillna("").astype(str).values
    b = dopo.fillna("").astype(str).values
    for i in range(min(len(a), len(b))):
        for j in range(min(len(a[i]), len(b[i]))):
            if a[i][j] != b[i][j]:
                out[(i + 1, j + 1)] = b[i][j]
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Da dove viene il file e dove si salva
# ----------------------------------------------------------------------------------------------------------------------------
def _xs_carica(fonte):
    """(nome, byte) del file, oppure (None, None)."""
    tipo = fonte.get("tipo")
    if tipo == "modulo_ore":
        c = _ca_dati()
        rif, dati = _fo_file(c) if "_fo_file" in globals() else (None, None)
        if not rif or not dati:
            return None, None
        return rif.get("nome") or "ORE_LAVORO.xlsx", dati
    if tipo == "sessione":
        x = st.session_state.get(fonte.get("chiave"))
        if x:
            return x[0], x[1]
        return None, None
    if tipo == "dati":
        return fonte.get("nome"), fonte.get("dati")
    return None, None


def _xs_salvabile(fonte):
    return fonte.get("tipo") in ("modulo_ore", "sessione") and not fonte.get("sola_lettura")


def _xs_salva(fonte, nome, nuovi):
    tipo = fonte.get("tipo")
    if tipo == "modulo_ore":
        fo_salva_file(_ca_dati(), nuovi)
    elif tipo == "sessione":
        st.session_state[fonte["chiave"]] = (nome, nuovi)
    else:
        raise XsErrore("Questo file si può solo guardare.")


# ----------------------------------------------------------------------------------------------------------------------------
# Il pulsante e la pagina a schermo pieno
# ----------------------------------------------------------------------------------------------------------------------------
def xs_pulsante(chiave, nome, fonte, etichetta="🖥️ Apri a schermo pieno (guarda e modifica)"):
    """Il pulsante che apre il file Excel a schermo pieno."""
    _xs_inietta_js()
    if st.button(etichetta, key=f"xs_apri_{chiave}", width="stretch", type="primary"):
        st.session_state["xs_aperto"] = {"chiave": chiave, "nome": nome, "fonte": fonte, "lv_sezione": st.session_state.get("lv_sezione")}
        st.session_state.pop(f"xs_modo_{chiave}", None)
        st.rerun()


# Lo schermo intero VERO del telefono (come la tabella della Dispensa, tabella_intera.py): al tocco di «Apri a schermo pieno» il browser
# toglie le sue barre; quando la pagina del foglio si chiude, si esce anche dallo schermo intero. Serve il tocco dell'utente: per questo è nel clic.
_XS_JS = r"""
(function () {
  var w = window, d = w.document;
  try {
    if (w.__xsAttivo) return;
    w.__xsAttivo = true;
    var visto = false;
    function entra() {
      try {
        var el = d.documentElement;
        if (d.fullscreenElement) return;
        var p = el.requestFullscreen ? el.requestFullscreen() : (el.webkitRequestFullscreen ? el.webkitRequestFullscreen() : null);
        if (p && p.catch) p.catch(function () {});
      } catch (e) {}
    }
    function esci() {
      try { if (w.screen.orientation && w.screen.orientation.unlock) w.screen.orientation.unlock(); } catch (e) {}
      try { if (d.fullscreenElement && d.exitFullscreen) d.exitFullscreen(); } catch (e) {}
    }
    d.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[class*="st-key-xs_apri_"] button,.st-key-xs_intero button') : null;
      if (b) { visto = false; entra(); }
      var g = e.target && e.target.closest ? e.target.closest('.st-key-xs_gira button') : null;
      if (g) { entra(); try { w.screen.orientation.lock('landscape').catch(function () {}); } catch (e2) {} }
    }, true);
    new w.MutationObserver(function () {
      var aperta = !!d.querySelector('.st-key-xs_pieno');
      if (aperta) visto = true;
      else if (visto) { visto = false; esci(); }
    }).observe(d.body, {childList: true, subtree: true});
  } catch (err) { }
})();
"""


def _xs_inietta_js():
    """Lo script dello schermo intero, una volta per sessione (stesso sistema di tabella_intera.py)."""
    if st.session_state.get("_xs_js"):
        return
    st.session_state["_xs_js"] = True
    import json as _xs_json
    pagina = ("<script>(function(){"
              "function ok(x){try{return !!x.document.querySelector('[data-testid=\\\"stApp\\\"],.stApp,[data-testid=\\\"stAppViewContainer\\\"]')}catch(e){return false}}"
              "var P=window;if(!ok(P)){var c=window;for(var i=0;i<3&&c.parent&&c.parent!==c;i++){c=c.parent;if(ok(c)){P=c;break}}}"
              "var s=P.document.createElement('script');s.textContent=" + _xs_json.dumps(_XS_JS) + ";P.document.head.appendChild(s);})();</script>")
    if "_vm_html_serve" not in globals() or _vm_html_serve(pagina):                                          # VELOCITÀ (14/12/2026): se st.html toglierebbe lo script, non lo si manda per niente
        try:
            st.html(pagina, unsafe_allow_javascript=True)
        except Exception:
            pass
    try:
        if hasattr(st, "iframe"):
            st.iframe(pagina, height=1)
        else:
            import streamlit.components.v1 as _xs_comp
            _xs_comp.html(pagina, height=0)
    except Exception:
        pass


_XS_CSS = """<style>
[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],.st-key-nav_pagine,.st-key-nav_barra,#asst-btn,#asst-pan,#mu-tab,#mu-pan,#pn-su{display:none !important}
[data-testid="stMainBlockContainer"],.block-container{max-width:100% !important;padding:6px 8px 10px !important}
.st-key-xs_pieno{gap:6px !important}
.xs-titolo{font-weight:800;font-size:1.02rem;line-height:1.25;padding:2px 2px 0;margin:2px 0 10px;word-break:break-word}
.xs-titolo small{display:block;font-weight:500;opacity:.8;font-size:.8rem}
</style>"""


def xs_aperto():
    """True se c'è un file aperto a schermo pieno (nella sezione Lavoro scelta)."""
    a = st.session_state.get("xs_aperto")
    if not a:
        return False
    if a.get("lv_sezione") != st.session_state.get("lv_sezione"):
        st.session_state.pop("xs_aperto", None)
        return False
    return True


def _xs_chiudi():
    st.session_state.pop("xs_aperto", None)


def xs_schermo_pieno():
    """La pagina con SOLO il foglio Excel."""
    a = st.session_state.get("xs_aperto") or {}
    chiave, fonte = a.get("chiave", "x"), a.get("fonte") or {}
    st.markdown(_XS_CSS, unsafe_allow_html=True)
    with st.container(key="xs_pieno"):
        if st.button("← Chiudi lo schermo pieno", key="xs_chiudi", width="stretch"):
            _xs_chiudi()
            st.rerun()
        if st.session_state.get("xs_msg"):
            st.success(st.session_state.pop("xs_msg"))
        nome, dati = _xs_carica(fonte)
        if not dati:
            st.warning("Il file non è più disponibile. Chiudi lo schermo pieno e caricalo di nuovo.")
            return
        try:
            info = xs_leggi(hashlib.md5(dati).hexdigest(), dati, nome)
        except XsErrore as e:
            st.error(str(e))
            return
        fogli = info["fogli"]
        if not fogli:
            st.warning("Nel file non c'è nessun foglio.")
            return
        st.markdown(f"<div class='xs-titolo'>📊 {_xs_html.escape(nome or 'File Excel')}</div>", unsafe_allow_html=True)
        nomi = [f["nome"] for f in fogli]
        k_f = f"xs_foglio_{chiave}"
        if st.session_state.get(k_f) not in nomi:
            visibili = [f["nome"] for f in fogli if not f["nascosto"]]
            st.session_state[k_f] = (visibili or nomi)[0]
        st.markdown(f"**📑 Fogli del file ({len(nomi)})** · tocca quello che vuoi vedere")
        sel = st.pills("Fogli del file", nomi, key=k_f, label_visibility="collapsed",
                       format_func=lambda n: n + (" (nascosto)" if next(f for f in fogli if f["nome"] == n)["nascosto"] else "")) or st.session_state.get(k_f) or nomi[0]
        if sel not in nomi:
            sel = nomi[0]
        salvabile = _xs_salvabile(fonte)
        modi = ["👁️ Guarda", "✏️ Modifica"] if salvabile else ["👁️ Guarda"]
        k_m = f"xs_modo_{chiave}"
        if st.session_state.get(k_m) not in modi:
            st.session_state[k_m] = modi[0]
        c2, c3, c4 = st.columns([3, 2, 2], vertical_alignment="center", gap="small")
        modo = c2.segmented_control("Modo", modi, key=k_m, label_visibility="collapsed") or modi[0]
        with c3:
            st.button("⛶ Tutto schermo", key="xs_intero", width="stretch", help="Toglie le barre del browser (per uscire: indietro del telefono)")
        with c4:
            st.button("🔄 In orizzontale", key="xs_gira", width="stretch", help="Tutto schermo con il telefono girato: più colonne insieme")
        foglio = next(f for f in fogli if f["nome"] == sel)
        foglio, stato_calcolo = _xs_con_risultati(foglio, dati, nome)
        if stato_calcolo == "in_corso":
            xs_attesa_calcolo("⏳ Sto calcolando date e totali di questo foglio con le formule del file: la tabella si aggiorna da sola tra poco.")
            stato_calcolo = "parziale"
        elif stato_calcolo == "parziale":
            xs_mostra_diagnosi()
        altezza = int(st.session_state.get("xs_altezza", 560))
        if modo == "👁️ Guarda":
            st.dataframe(xs_tabella(foglio), width="stretch", height=altezza, key=f"xs_vista_{chiave}")
            st.caption("Scorri con il dito in tutte le direzioni. Per **ingrandire ancora**, tocca la tabella e poi l'icona **⛶** in alto a destra della tabella."
                       + {"ok": "", "calcolati": " Date e totali li ha calcolati l'app (il file non li conteneva).",
                          "parziale": " Alcune celle con formula sono vuote: l'app non è riuscita a calcolarle tutte. In Excel si vedono tutte (pulsante «📗 Scarica e apri con Excel» qui sotto)."}[stato_calcolo])
        else:
            ver = st.session_state.get(f"xs_ver_{chiave}", 0)
            base = xs_tabella(foglio, extra=True)
            config = {col: st.column_config.TextColumn(col) for col in base.columns}
            nuovo = st.data_editor(base, width="stretch", height=altezza, key=f"xs_ed_{chiave}_{sel}_{ver}", column_config=config, num_rows="fixed")
            diff = xs_differenze(base, nuovo)
            if foglio["formule"]:
                toccate = [xs_lettera(c) + str(r) for (r, c) in diff if (r, c) in foglio["formule"]]
                if toccate:
                    st.warning("Queste celle hanno una **formula** e non verranno cambiate: " + ", ".join(toccate[:12]) + ("…" if len(toccate) > 12 else ""))
            b1, b2 = st.columns(2, gap="small")
            if b1.button(f"💾 Salva le modifiche ({len(diff)})" if diff else "💾 Salva le modifiche", key="xs_salva", type="primary", width="stretch", disabled=not diff):
                try:
                    nuovi, scritte, saltate = xs_scrivi(dati, sel, diff, nome)
                    if scritte:
                        _xs_salva(fonte, nome, nuovi)
                        try:
                            xs_leggi.clear()
                        except Exception:
                            pass
                    msg = f"✅ Salvate {scritte} cell{'a' if scritte == 1 else 'e'} nel foglio «{sel}»." if scritte else "Nessuna cella salvata."
                    if saltate:
                        msg += " Non cambiate: " + "; ".join(f"{c_} ({m_})" for c_, m_ in saltate[:6]) + ("…" if len(saltate) > 6 else "") + "."
                    st.session_state["xs_msg"] = msg
                    st.session_state[f"xs_ver_{chiave}"] = ver + 1
                    st.rerun()
                except XsErrore as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Non sono riuscito a salvare ({type(e).__name__}). Riprova fra poco: il file non è stato cambiato.")
            if b2.button("↩️ Annulla le modifiche", key="xs_annulla", width="stretch", disabled=not diff):
                st.session_state[f"xs_ver_{chiave}"] = ver + 1
                st.rerun()
            st.caption("Tocca una cella e scrivi. Le **ore** si scrivono così: 08:30; le **date** così: 25/12/2026; i decimali con la virgola. "
                       "Le celle con una **formula** non si cambiano mai. **Salva prima di cambiare foglio**."
                       + (" Dopo il salvataggio i totali si ricalcolano quando apri il file in Excel." if fonte.get("tipo") == "modulo_ore" else ""))
        if foglio["tagliato"]:
            st.info(f"Il foglio è molto grande: qui vedi le prime {XS_MAX_RIGHE} righe e {XS_MAX_COLONNE} colonne. Per il resto scaricalo.")
        _xs_con_excel(fonte, nome, dati, chiave)
        with st.expander("⚙️ Altezza della tabella"):
            st.slider("Altezza della tabella (più alta = più righe insieme)", 300, 1400, altezza, 20, key="xs_altezza")


def _xs_con_excel(fonte, nome, dati, chiave):
    """Aprire il file con l'app Excel del telefono (o del PC) e rimetterlo nell'app dopo averlo cambiato."""
    st.markdown("---")
    st.markdown("##### 📗 Aprilo con l'app Excel")
    st.download_button("📗 Scarica e apri con Excel", dati, file_name=nome or "foglio.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", key="xs_scarica", type="primary")
    if not _xs_salvabile(fonte):
        st.caption("Quando il telefono ha scaricato il file, tocca **Apri** nell'avviso (oppure aprilo da **Download**) e scegli **Excel**.")
        return
    st.caption("1️⃣ Tocca il pulsante verde: quando il telefono ha scaricato il file, tocca **Apri** nell'avviso (oppure aprilo da **Download**) e scegli **Excel**. "
               "2️⃣ In Excel guarda e cambia quello che vuoi: lì ci sono tutti i fogli, le formule e i totali. Se Excel dice che il file è «di sola lettura», "
               "tocca **Salva una copia**. 3️⃣ Torna qui e rimetti il file con il pulsante qui sotto: **sostituisce** quello dell'app (e i totali si vedono subito).")
    fx = st.file_uploader("📤 Rimetti qui il file salvato da Excel", type=["xlsx", "xlsm"], key=f"xs_rimetti_{chiave}")
    if fx is not None and st.session_state.get("xs_rimesso") != f"{fx.name}{fx.size}":
        nuovi = fx.getvalue()
        try:
            wb = _xs_apri(nuovi, False, fx.name)
            if fonte.get("tipo") == "modulo_ore" and "fo_controlla" in globals():
                fo_controlla(wb)
        except Exception as e:
            st.error(str(e) if isinstance(e, XsErrore) or type(e).__name__ == "FoErrore" else f"Non riesco a leggere questo file ({type(e).__name__}).")
            return
        try:
            _xs_salva(fonte, nome, nuovi)
        except Exception as e:
            st.error(f"Non sono riuscito a salvarlo ({type(e).__name__}). Riprova fra poco: il file dell'app non è stato cambiato.")
            return
        st.session_state["xs_rimesso"] = f"{fx.name}{fx.size}"
        st.session_state[f"xs_ver_{chiave}"] = st.session_state.get(f"xs_ver_{chiave}", 0) + 1
        try:
            xs_leggi.clear()
        except Exception:
            pass
        st.session_state["xs_msg"] = f"✅ File «{fx.name}» rimesso nell'app: ora vedi la versione salvata da Excel."
        st.rerun()


# ---- la pagina Lavoro: se c'è un foglio aperto a schermo pieno si vede SOLO quello
if "schermata_lavoro" in globals() and "_xs_lavoro_prima" not in globals():
    _xs_lavoro_prima = schermata_lavoro

    def schermata_lavoro():                                          # noqa: F811
        if xs_aperto():
            try:
                return xs_schermo_pieno()
            except Exception as e:                                   # un problema qui non deve bloccare la pagina Lavoro
                st.session_state.pop("xs_aperto", None)
                st.error(f"Lo schermo pieno non è disponibile adesso ({type(e).__name__}).")
        return _xs_lavoro_prima()
