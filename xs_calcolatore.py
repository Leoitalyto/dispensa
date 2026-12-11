# -*- coding: utf-8 -*-
"""CALCOLATORE DELLE FORMULE EXCEL (programma a parte, NON caricato dall'app con gli altri file).
L'app lo avvia come processo separato (excel_schermo.py → xs_calcola_celle): così la memoria usata dal calcolo torna libera subito
e, se un file è troppo pesante, si ferma solo il calcolo e mai l'app.
Uso: python xs_calcolatore.py file.xlsx richieste.json secondi
richieste.json = [["GENNAIO", "A7"], …]. Scrive su stdout un JSON: {"valori": [[foglio, cella, valore], …], "finito": true/false}.
Le formule sono quelle del file: qui non si rifà nessun conto a modo nostro, si calcolano le formule così come sono scritte."""
import json
import logging
import sys
import time as _xs_tempo
import warnings

def _xs_pycel_pronto():
    """La libreria «pycel» (calcola le formule di Excel cella per cella). WEEKDAY con il secondo argomento (2 = lunedì primo giorno) va aggiunto."""
    import ast as _xs_ast
    if not hasattr(_xs_ast, "Str"):                                   # Python 3.14 (Streamlit Cloud) non ha più ast.Str: pycel la usa per ogni formula con + - * / =
        def _str(s=None, **k):
            return _xs_ast.Constant(value=s)
        _xs_ast.Str = _str
    import pycel.lib.date_time as _xs_pdt
    if not getattr(_xs_pdt, "_xs_weekday_ok", False):
        _base = _xs_pdt.weekday

        def _weekday(serial_number, return_type=1):
            try:
                r = _base(serial_number)
            except Exception:                                         # data vuota o testo: in Excel è #VALORE! (e IF sceglie l'altro ramo)
                from pycel.excelutil import VALUE_ERROR
                return VALUE_ERROR
            if not isinstance(r, int):
                return r
            if return_type in (2, 11):
                return (r + 5) % 7 + 1
            if return_type == 3:
                return (r + 5) % 7
            if return_type in (12, 13, 14, 15, 16, 17):
                return (r - (return_type - 10)) % 7 + 1
            return r
        _xs_pdt.weekday = _weekday
        try:
            import pycel.excellib as _xs_pel
            if hasattr(_xs_pel, "weekday"):
                _xs_pel.weekday = _weekday
        except Exception:
            pass
        _xs_pdt._xs_weekday_ok = True
    if not getattr(_xs_pdt, "_xs_data_ok", False):                    # DATE(anno; mese; 0) = ultimo giorno del mese prima (pycel sbagliava: 28 gennaio invece di 31)
        import datetime as _xs_dtm

        def _normalizza(y, m, d):
            y2, m2 = y + (m - 1) // 12, (m - 1) % 12 + 1
            g = _xs_dtm.date(y2, m2, 1) + _xs_dtm.timedelta(days=d - 1)
            return g.year, g.month, g.day
        _xs_pdt.normalize_year = _normalizza
        _xs_pdt._xs_data_ok = True
    import pycel.excellib as _xs_pel0
    if not getattr(_xs_pel0, "_xs_repr_ok", False):                  # ROUND con numeri di numpy 2 (repr = «np.float64(7.5)»): si scrivono come numeri normali
        import builtins as _xs_bi
        _xs_pel0.repr = lambda x: _xs_bi.repr(x.item() if hasattr(x, "item") else x)
        _xs_pel0._xs_repr_ok = True

    import pycel.lib.text as _xs_ptx
    if not hasattr(_xs_ptx, "char"):                                  # CHAR(10) = a capo (usata nelle note del modulo)
        def char(number):
            try:
                return chr(int(number))
            except Exception:
                from pycel.excelutil import VALUE_ERROR
                return VALUE_ERROR
        _xs_ptx.char = char
    import pycel.excelutil as _xs_pxu
    if not getattr(_xs_pxu, "_xs_criteri_ok", False):                # COUNTIF(intervallo; cella vuota): in Excel vale come 0, pycel si fermava
        _crit = _xs_pxu.criteria_parser

        def _criteri(criteria):
            return _crit(0 if criteria is None else criteria)
        _xs_pxu.criteria_parser = _criteri
        _xs_pxu._xs_criteri_ok = True
    import pycel.excelwrapper as _xs_pxw
    if not getattr(_xs_pxw, "_xs_nomi_ok", False):                   # i NOMI del file (ANNO_SEL, FEST_DATE…): pycel li cerca come in openpyxl vecchio
        def _nomi(self):
            if self.workbook is not None and self._defined_names is None:
                self._defined_names = {}
                dn = self.workbook.defined_names
                elenco = list(dn.values()) if hasattr(dn, "values") else list(getattr(dn, "definedName", []))
                for d_name in elenco:
                    try:
                        dest = [(alias, wksht) for wksht, alias in d_name.destinations if wksht in self.workbook]
                    except Exception:
                        continue
                    if dest:
                        self._defined_names[str(d_name.name)] = dest
            return self._defined_names
        for _cl in vars(_xs_pxw).values():
            if isinstance(_cl, type) and isinstance(vars(_cl).get("defined_names"), property):
                _cl.defined_names = property(_nomi)
        _xs_pxw._xs_nomi_ok = True
    from pycel import ExcelCompiler
    import pycel.excelutil as _xs_pu1
    if not getattr(_xs_pu1, "_xs_piatto_ok", False):
        try:                                                          # numeri interi di numpy (np.int64): SUM e simili li saltavano come «non numeri»
            import numpy as _xs_np
            import pycel.excelutil as _xs_pu0
            _piatto = _xs_pu0.flatten

            def _flatten(*a, **k):
                for x in _piatto(*a, **k):
                    yield x.item() if isinstance(x, _xs_np.generic) else x
            for _mod in list(sys.modules.values()):
                if getattr(_mod, "__name__", "").startswith("pycel") and getattr(_mod, "flatten", None) is _piatto:
                    _mod.flatten = _flatten
            _xs_pu0._xs_piatto_ok = True
        except Exception:
            pass
    return ExcelCompiler


def _semplice(x):
    if hasattr(x, "item"):
        try:
            x = x.item()
        except Exception:
            pass
    if isinstance(x, (bool, int, float, str)) or x is None:
        return x
    return str(x)


def main():
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")
    percorso, file_r, secondi = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
    with open(file_r, encoding="utf-8") as fh:
        richieste = json.load(fh)
    fine = _xs_tempo.monotonic() + secondi
    out, finito, primo_errore = [], True, []
    try:
        xl = _xs_pycel_pronto()(filename=percorso)
    except Exception as e:
        print(json.dumps({"valori": [], "finito": False, "errore": f"{type(e).__name__}: {e}"[:300]}))
        return
    for foglio, cella in richieste:
        if _xs_tempo.monotonic() > fine:
            finito = False
            break
        try:
            x = xl.evaluate(f"'{foglio}'!{cella}")
        except Exception as e:
            if not primo_errore:
                primo_errore.append(f"{foglio}!{cella}: {type(e).__name__}: {e}"[:300])
            continue
        if isinstance(x, (tuple, list)):
            continue
        out.append([foglio, cella, _semplice(x)])
    ris = {"valori": out, "finito": finito}
    if primo_errore and not out:                                     # nessuna cella calcolata: si dice perché (si vede in «🔧 Dettagli del calcolo»)
        ris["errore"] = primo_errore[0]
    print(json.dumps(ris))


if __name__ == "__main__":
    main()
