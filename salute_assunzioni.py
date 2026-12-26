# -*- coding: utf-8 -*-
"""SALUTE · «💊 HO PRESO UN MEDICINALE» (26/12/2026, chiesto da Leo): il bottone neon in apertura di Salute, la pagina per segnare in due tocchi un medicinale preso
o dimenticato, l'estratto conto delle assunzioni e la parte per il PDF del dottore.

REGOLE
• Le dosi previste dalla terapia e non segnate valgono SEMPRE come prese («Considerata presa»): il bottone serve per ritardi, dosi in più, medicinali al bisogno e dimenticanze.
• Una dose prevista già confermata e segnata di nuovo col bottone viene SOSTITUITA: vale l'ultima. Solo «Una dose in più» ne aggiunge una.
• Segnare una dose prevista in ritardo corregge solo l'orario (la scorta l'ha già contata); una dose in più scala la scorta; una dimenticata la restituisce.
• Una dose data per presa si può correggere anche giorni dopo, per ogni persona («Correggi un giorno passato»).
• Una terapia sospesa non conta dosi; i giorni di sospensione restano in terapia.pause = [{dal, al}] (al escluso) anche dopo la ripresa (li legge terapia_e_giorno).
• Per il dottore si distingue ciò che è stato confermato con un tocco da ciò che è solo previsto.

DATI (in `farmacia`)
• registro[k]: dosi confermate. k = «terapia|giorno|ora» per quelle previste (come prima), «x|…» per quelle in più (con extra=True e med).
• saltate[k]: dosi previste segnate come dimenticate. Stanno fuori da `registro` perché tutto il resto dell'app legge `registro` come «prese».
• medicinale.mov = [{k, d, q}]: di quanto la scorta si scosta dal previsto (+ in più, − dimenticata). Lo legge scorta_calcola (qui e in promemoria.py di dispensa-dati).
  Con qta=True la quantità è stata tolta dal campo `quantita` del medicinale, per quelli di cui non si tiene la scorta.
Nomi con prefisso asr_. Prova: prova_assunzioni.py."""
import html as _asr_h
import re as _asr_re
import uuid as _asr_uuid
from datetime import date, datetime, timedelta

import streamlit as st

ASR_AVVISO_ORE = 4                      # se lo stesso medicinale è stato segnato da meno di tante ore, prima di salvare si avvisa
ASR_CONTROLLO_GIORNI = 14               # ogni quanto chiedere «quante pastiglie restano?»
ASR_NOTA_RECUPERO = "Se e come recuperare una dose lo dicono il foglietto illustrativo, il medico o il farmacista."
ASR_STATI = {"Confermata": "✅", "Considerata presa": "☑️", "In più": "➕", "Dimenticata": "❌", "Da fare": "⏳"}
_ASR_SING = {"compresse": "compressa", "capsule": "capsula", "fiale": "fiala", "bustine": "bustina", "supposte": "supposta", "cerotti": "cerotto", "dosi": "dose"}
_ASR_FORME = ("compresse", "capsule", "gocce", "fiale", "bustine", "cerotti", "supposte")


# ---------------------------------------------------------------- dati (funzioni pure sul dizionario della Salute)
def _asr_med(f, med_id):
    return next((m for m in f.get("medicinali", []) if m.get("id") == med_id), None) if med_id else None


def asr_nome(f, med_id, nome=""):
    """Nome e dosaggio («Tachipirina 1000 mg»)."""
    m = _asr_med(f, med_id)
    if not m:
        return nome or "Medicinale"
    d_ = str(m.get("dosaggio") or "").strip()
    return m.get("nome", "") + (f" {d_}" if d_ and d_.lower() not in m.get("nome", "").lower() else "")


def _asr_mov(f, med_id, k, d, q):
    """Scrive (q diverso da 0) o toglie (q = 0) lo scostamento della scorta legato alla registrazione k."""
    m = _asr_med(f, med_id)
    if not m:
        return
    resto = []
    for x in m.get("mov") or []:
        if x.get("k") != k:
            resto.append(x)
        elif x.get("qta"):                                          # era stata tolta dalla quantità del medicinale: torna indietro
            m["quantita"] = round(float(m.get("quantita") or 0) + float(x.get("q") or 0), 2)
    if q:
        resto.append({"k": k, "d": d.isoformat(), "q": q})
    if resto:
        m["mov"] = resto[-400:]
    else:
        m.pop("mov", None)


def asr_nuovo_conteggio(m, avvio=None):
    """La quantità è stata riscritta (contata, comprata, corretta): gli scostamenti fino a quel giorno sono già dentro il numero nuovo.
    Restano le dimenticanze del giorno stesso, perché le dosi previste di quel giorno si scalano a fine giornata."""
    resto = [x for x in m.get("mov") or [] if avvio and not x.get("qta") and (str(x.get("d")) > str(avvio) or (str(x.get("d")) == str(avvio) and x.get("q", 0) < 0))]
    if resto:
        m["mov"] = resto
    else:
        m.pop("mov", None)


def asr_annulla(f, k):
    """Toglie una registrazione (presa, in più o dimenticata) e rimette a posto la scorta."""
    r = (f.get("registro") or {}).pop(k, None) or (f.get("saltate") or {}).pop(k, None) or {}
    med = r.get("med") or next((t_.get("med") for t_ in f.get("terapie", []) if t_.get("id") == r.get("t")), None)
    _asr_mov(f, med, k, None, 0)


def _asr_rec(f, pid, t_, d, ora, quando):
    return {"t": t_["id"], "p": pid, "d": d.isoformat(), "o": ora, "nome": _fa_nome_med(f, t_.get("med"), t_.get("nome_med", "")), "med": t_.get("med"),
            "q": t_.get("quantita", ""), "quando": quando.isoformat(timespec="minutes")}


def asr_conferma(f, pid, t_, d, ora, quando):
    """Una dose prevista è stata presa, all'ora `quando`. La scorta non cambia: la dose era già contata."""
    k = _fa_chiave(t_, d, ora)
    asr_annulla(f, k)
    f.setdefault("registro", {})[k] = _asr_rec(f, pid, t_, d, ora, quando)


def asr_salta(f, pid, t_, d, ora, quando):
    """Una dose prevista è stata dimenticata: la pastiglia è ancora nella scatola."""
    k = _fa_chiave(t_, d, ora)
    asr_annulla(f, k)
    f.setdefault("saltate", {})[k] = _asr_rec(f, pid, t_, d, ora, quando)
    _asr_mov(f, t_.get("med"), k, d, -(scorta_parse_dose(t_.get("quantita")) or 1.0))


def asr_extra(f, pid, med_id, nome, n, q, quando, togli_quantita=False):
    """Una dose fuori programma. Se del medicinale si tiene la scorta, la scala; altrimenti, se chiesto, toglie dalla quantità scritta nella scheda."""
    reg = f.setdefault("registro", {})
    ora_ = quando.isoformat(timespec="minutes")
    if any(r.get("extra") and r.get("p", "p0") == pid and r.get("med") == med_id and r.get("nome") == nome and r.get("quando") == ora_ for r in reg.values()):
        return None                                                 # doppio tocco: una volta sola
    k = "x|" + _asr_uuid.uuid4().hex[:12]
    reg[k] = {"t": "", "p": pid, "d": quando.date().isoformat(), "o": quando.strftime("%H:%M"), "nome": nome, "med": med_id, "q": q, "quando": ora_, "extra": True}
    m = _asr_med(f, med_id)
    if m and (m.get("scorta") or {}).get("attiva"):
        if str((m["scorta"] or {}).get("avvio") or "") <= quando.date().isoformat():
            _asr_mov(f, med_id, k, quando.date(), float(n))
    elif m and togli_quantita:
        tolte = min(float(n), float(m.get("quantita") or 0))
        if tolte > 0:
            m["quantita"] = round(float(m.get("quantita") or 0) - tolte, 2)
            m["mov"] = (m.get("mov") or []) + [{"k": k, "d": quando.date().isoformat(), "q": tolte, "qta": True}]
    return k


def asr_elenco(f, pid, oggi_):
    """(in terapia, altri): voci {med, nome, dosi: [(quantità, orari)], m}. In terapia = programmi attivi oggi, uno per medicinale."""
    ter = {}
    for t_ in f.get("terapie", []):
        if t_.get("profilo", "p0") != pid or t_.get("stato", "attiva") != "attiva":
            continue
        ini, fin = _fa_data(t_.get("inizio")), _fa_data(t_.get("fine"))
        if (ini and oggi_ < ini) or (fin and oggi_ > fin):
            continue
        m = _asr_med(f, t_.get("med"))
        v = ter.setdefault(t_.get("med") or t_["id"], {"med": t_.get("med"), "nome": asr_nome(f, t_.get("med"), t_.get("nome_med", "")), "dosi": [], "m": m or {}})
        v["dosi"].append(((t_.get("quantita") or "").strip(), list(t_.get("orari") or []), ter_giorni_testo(t_) if ter_intervallo(t_) else ""))
    altri = [{"med": m["id"], "nome": asr_nome(f, m["id"]), "dosi": [], "m": m} for m in f.get("medicinali", [])
             if m.get("profilo", "p0") == pid and m.get("id") not in ter and m.get("categoria") != "Dispositivo medico"]
    chiave = lambda v: v["nome"].lower()
    return sorted(ter.values(), key=chiave), sorted(altri, key=chiave)


def _asr_stesso(f, med_id, t_):
    """La terapia riguarda questo medicinale? Anche se in casa ce ne sono due schede uguali (due scatole con lo stesso nome e dosaggio)."""
    return t_.get("med") == med_id or (bool(_asr_med(f, med_id)) and asr_nome(f, t_.get("med"), t_.get("nome_med", "")).lower() == asr_nome(f, med_id).lower())


def asr_dosi_vicine(f, pid, med_id, adesso_):
    """Le dosi previste di oggi (tutte, anche già confermate) e di ieri (non confermate, o confermate e di meno di 12 ore fa), la più recente per prima:
    [(momento, ora, terapia, dimenticata?, quando era stata confermata o None)]. Segnare una dose già confermata la SOSTITUISCE (Leo, 26/12/2026)."""
    out = []
    for d in (adesso_.date() - timedelta(days=1), adesso_.date()):
        for ora, t_ in _fa_dosi_giorno(f, pid, d):
            if not _asr_stesso(f, med_id, t_):
                continue
            k, mom = _fa_chiave(t_, d, ora), datetime.fromisoformat(f"{d.isoformat()}T{ora}")
            r = (f.get("registro") or {}).get(k)
            if not r or d == adesso_.date() or adesso_ - mom <= timedelta(hours=12):
                out.append((mom, ora, t_, k in (f.get("saltate") or {}), (_asr_quando(r) or mom) if r else None))
    return sorted(out, key=lambda x: x[0], reverse=True)


def asr_proposta(dosi, adesso_):
    """Quale dose è, molto probabilmente, quella che si sta segnando. Prima le dosi non confermate già passate (oggi o meno di 12 ore fa) o in arrivo entro 3 ore;
    poi quella di oggi già confermata (verrà sostituita); poi quella prevista più tardi. None = una in più."""
    buone = ([i for i, x in enumerate(dosi) if not x[4] and x[0] <= adesso_ + timedelta(hours=3) and (x[0].date() == adesso_.date() or abs(adesso_ - x[0]) <= timedelta(hours=12))]
             or [i for i, x in enumerate(dosi) if x[0].date() == adesso_.date() and x[4]] or [i for i, x in enumerate(dosi) if x[0].date() == adesso_.date()])
    return min(buone, key=lambda i: abs(adesso_ - dosi[i][0])) if buone else None


def asr_troppo_vicine(f, pid, med_id, scelta, quando):
    """Altre dosi previste a meno di 4 ore da `quando`, e più vicine di quanto voglia il programma: [(momento, ora)]. Le dimenticate non contano."""
    out, mia = [], (scelta[2]["id"], scelta[0]) if scelta else None
    for i in (-1, 0, 1):
        d = quando.date() + timedelta(days=i)
        for ora, t_ in _fa_dosi_giorno(f, pid, d):
            mom, k = datetime.fromisoformat(f"{d.isoformat()}T{ora}"), _fa_chiave(t_, d, ora)
            if not _asr_stesso(f, med_id, t_) or (t_["id"], mom) == mia or k in (f.get("saltate") or {}) or k in (f.get("registro") or {}):
                continue
            dista = abs(mom - quando)
            if dista < timedelta(hours=ASR_AVVISO_ORE) and (not scelta or dista < abs(mom - scelta[0]) * 0.75):
                out.append((mom, ora))
    return sorted(out)


def asr_pause(t_, al):
    """Le sospensioni di una terapia che riparte il giorno `al`: in quei giorni nessuna dose era prevista."""
    dal = str(t_.get("stato_dal") or al.isoformat())
    return list(t_.get("pause") or []) + ([{"dal": dal, "al": al.isoformat()}] if dal < al.isoformat() else [])


def asr_stato(f, ter_id, azione, giorno):
    """azione: «sospendi» (dal giorno), «finita» (non si prende più dal giorno), «riprendi» (dal giorno)."""
    for t_ in f.get("terapie", []):
        if t_.get("id") != ter_id:
            continue
        if azione == "riprendi":
            t_["pause"] = asr_pause(t_, giorno)
            t_.update({"stato": "attiva", "stato_dal": None})
        else:
            t_.update({"stato": "sospesa" if azione == "sospendi" else "terminata", "stato_dal": giorno.isoformat()})
            if azione == "finita":
                t_["fine"] = (giorno - timedelta(days=1)).isoformat()


def asr_gia_oggi(f, pid, med, adesso_):
    """Quante pastiglie sono già uscite oggi dalla scatola tra le dosi previste (il conto della scorta le toglie solo a fine giornata)."""
    sc = med.get("scorta") or {}
    if scorta_freq_valida(sc.get("frequenza")) or (_scorta_num(sc.get("per_giorno")) or 0) > 0:
        return 0.0                                                  # senza orari non si può sapere
    d, tot = adesso_.date(), 0.0
    for ora, t_ in _fa_dosi_giorno(f, pid, d):
        k = _fa_chiave(t_, d, ora)
        if t_.get("med") == med.get("id") and k not in (f.get("saltate") or {}) and (k in (f.get("registro") or {}) or datetime.fromisoformat(f"{d.isoformat()}T{ora}") <= adesso_):
            tot += scorta_parse_dose(t_.get("quantita")) or 0.0
    return tot


def asr_da_controllare(f, pid, adesso_):
    """Il medicinale di cui è ora di ricontare le pastiglie (ogni ASR_CONTROLLO_GIORNI): (medicinale, stato della scorta, quante ne restano adesso) o None."""
    oggi_ = adesso_.date()
    for m in f.get("medicinali", []):
        sc = m.get("scorta") or {}
        if m.get("profilo", "p0") != pid or not sc.get("attiva") or str(sc.get("controllo_dopo") or "") > oggi_.isoformat():
            continue
        ultimo = max(str(sc.get("avvio") or ""), str(sc.get("controllata") or ""))
        r = scorta_calcola(m, f.get("terapie", []), pid, oggi_)
        if ultimo and ultimo <= (oggi_ - timedelta(days=ASR_CONTROLLO_GIORNI)).isoformat() and r["stato"] in ("ok", "ok_lungo", "in_esaurimento") and r.get("restano"):
            return m, r, max(0.0, r["restano"] - asr_gia_oggi(f, pid, m, adesso_))
    return None


def _asr_quando(r):
    try:
        return datetime.fromisoformat(str(r.get("quando")))
    except (TypeError, ValueError):
        return None


def asr_ultima(f, pid, med_id, nome=""):
    """L'ultima assunzione confermata di un medicinale (datetime) o None. Le registrazioni di prima non hanno `med`: si risale dalla terapia."""
    di_t = {t_["id"]: t_.get("med") for t_ in f.get("terapie", []) if t_.get("id")}
    qq = [_asr_quando(r) for r in (f.get("registro") or {}).values()
          if r.get("p", "p0") == pid and ((r.get("med") or di_t.get(r.get("t"))) == med_id if med_id else r.get("nome") == nome)]
    return max([q for q in qq if q], default=None)


def _asr_fa(da, a):
    minuti = max(0, int((a - da).total_seconds() // 60))
    return "adesso" if minuti < 1 else f"{minuti} min fa" if minuti < 60 else f"{minuti // 60} h" + (f" {minuti % 60} min" if minuti % 60 else "") + " fa"


def asr_avvisi(f, pid, med_id, nome, adesso_):
    """Cosa far notare PRIMA di confermare: già segnato da poco (anche con un'altra marca), da evitare, scaduto. Solo fatti: nessun consiglio sulle dosi."""
    out, m = [], _asr_med(f, med_id) or {}
    pa = str(m.get("principio") or "").strip().lower()
    for x in [{"id": med_id, "nome": nome}] + [y for y in f.get("medicinali", []) if pa and y.get("id") != med_id and y.get("profilo", "p0") == pid
                                              and str(y.get("principio") or "").strip().lower() == pa]:
        u = asr_ultima(f, pid, x.get("id"), x.get("nome", ""))
        if u and timedelta(0) <= adesso_ - u < timedelta(hours=ASR_AVVISO_ORE):
            out.append(f"Hai già segnato {asr_nome(f, x.get('id'), x.get('nome', ''))} alle {u.strftime('%H:%M')} ({_asr_fa(u, adesso_)})"
                       + ("." if x.get("id") == med_id else f": ha lo stesso principio attivo ({m.get('principio')})."))
    out += [f"È tra i farmaci da evitare: {c}." for c in (_fa_conflitti(f, pid, m) if m else [])]
    if m.get("scadenza") and stato_scadenza(m["scadenza"], adesso_.date())[0] == "scaduto":
        out.append(f"La confezione risulta scaduta il {data_it(m['scadenza'])}.")
    return out


# ---------------------------------------------------------------- estratto conto
def asr_ritardo(r):
    """«2 h 40 min dopo» per una dose confermata lontano dall'orario previsto; "" se è in orario (30 minuti) o segnata più di un giorno dopo."""
    if r["stato"] != "Confermata" or not r.get("quando"):
        return ""
    minuti = int((r["quando"] - datetime.fromisoformat(f"{r['data'].isoformat()}T{r['ora']}")).total_seconds() // 60)
    if abs(minuti) <= 30 or abs(minuti) > 1440:
        return ""
    a = abs(minuti)
    return (f"{a // 60} h " if a >= 60 else "") + (f"{a % 60} min " if a % 60 else "") + ("dopo" if minuti > 0 else "prima")


def asr_nota(r):
    if r["stato"] == "Confermata" and r.get("quando"):
        rit = asr_ritardo(r)
        return ("presa alle " + r["quando"].strftime("%H:%M" if r["quando"].date() == r["data"] else "%H:%M del %d/%m") if rit or r["quando"].date() == r["data"]
                else "confermata il " + r["quando"].strftime("%d/%m/%Y")) + (f" ({rit})" if rit else "")
    return {"Considerata presa": "prevista, non segnata", "In più": "fuori programma", "Dimenticata": "segnata come non presa"}.get(r["stato"], "")


def asr_estratto(f, pid, da, a, adesso_, solo=None):
    """{da, a, righe, per_med: [{nome, confermate, considerate, extra, dimenticate, ritardi, ultima}]} per il periodo; `solo` = nome di un medicinale."""
    righe = [r for r in _fa_righe_report(f, pid, da, a, adesso_) if r["stato"] != "Da fare" and (not solo or r["medicinale"] == solo)]
    per = {}
    for r in righe:
        v = per.setdefault(r["medicinale"], {"nome": r["medicinale"], "confermate": 0, "considerate": 0, "extra": 0, "dimenticate": 0, "ritardi": 0, "ultima": ""})
        v[{"Confermata": "confermate", "Considerata presa": "considerate", "In più": "extra", "Dimenticata": "dimenticate"}[r["stato"]]] += 1
        v["ritardi"] += asr_ritardo(r).endswith("dopo")
        if r["stato"] != "Dimenticata":
            q = r["quando"] if r.get("quando") and (r["stato"] == "In più" or abs((r["quando"].date() - r["data"]).days) <= 1) else datetime.fromisoformat(f"{r['data'].isoformat()}T{r['ora']}")
            v["ultima"] = max(v["ultima"], q.isoformat(timespec="minutes"))
    return {"da": da.isoformat(), "a": a.isoformat(), "righe": righe, "per_med": sorted(per.values(), key=lambda v: v["nome"].lower())}


ASR_H_MED = ["Medicinale", "Prese in tutto", "di cui confermate", "di cui previste, non segnate", "di cui in più", "In ritardo", "Dimenticate", "Ultima"]
ASR_H_RIGHE = ["Data", "Ora", "Medicinale", "Quantità", "Stato", "Dettaglio"]


def asr_tab_med(es):
    return [[v["nome"], v["confermate"] + v["considerate"] + v["extra"], v["confermate"], v["considerate"], v["extra"], v["ritardi"], v["dimenticate"],
             datetime.fromisoformat(v["ultima"]).strftime("%d/%m/%Y %H:%M") if v["ultima"] else "–"] for v in es["per_med"]]


def asr_tab_righe(righe):
    return [[r["data"].strftime("%d/%m/%Y"), r["ora"], r["medicinale"], r["quantita"], r["stato"], asr_nota(r)] for r in righe]


def _asr_tabella(testa, righe):
    e = _asr_h.escape
    return ("<table border='1' cellpadding='4' cellspacing='0' style='border-collapse:collapse;width:100%;font-size:9pt'><tr>" + "".join(f"<th>{e(x)}</th>" for x in testa) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in righe) + "</table>")


ASR_NOTA_MEDICO = ("«Confermate»: la persona le ha segnate nell'app. «Previste, non segnate»: dosi del programma di terapia che l'app considera prese perché nessuno ha segnato il contrario. "
                   "Non sono verificate da un medico o da un farmacista.")


def asr_html_corpo(es, tutte=False):
    """La parte per il dottore: riepilogo per medicinale, poi le dosi fuori dal previsto (ritardi, in più, dimenticate) oppure tutte."""
    if not es or not es["per_med"]:
        return ""
    d_ = lambda iso: date.fromisoformat(iso).strftime("%d/%m/%Y")
    righe = es["righe"] if tutte else [r for r in es["righe"] if r["stato"] in ("In più", "Dimenticata") or asr_ritardo(r)]
    out = f"<h2>Medicinali assunti dal {d_(es['da'])} al {d_(es['a'])}</h2>" + _asr_tabella(ASR_H_MED, asr_tab_med(es))
    if righe:
        ultime = righe if tutte else righe[-60:]
        out += (f"<h2>{'Tutte le assunzioni' if tutte else 'Ritardi, dosi in più e dimenticanze'}</h2>" + (f"<p>Le ultime 60 di {len(righe)}.</p>" if len(ultime) < len(righe) else "")
                + _asr_tabella(ASR_H_RIGHE, asr_tab_righe(ultime)))
    elif not tutte:
        out += "<p>Nessun ritardo, nessuna dose in più e nessuna dimenticanza segnata nel periodo.</p>"
    return out + f"<p class='nota'>{ASR_NOTA_MEDICO}</p>"


def asr_html_estratto(es, nome, oggi_):
    e = _asr_h.escape
    return (f"<!doctype html><html lang='it'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>Medicinali assunti – {e(nome)}</title><style>{_SP_STILE}</style></head>"
            f"<body><h1>Estratto conto dei medicinali</h1><div class='box'><b>{e(nome)}</b><br>Creato il {oggi_.strftime('%d/%m/%Y')} con l'app «VitaMemo»</div>{asr_html_corpo(es, tutte=True)}</body></html>")


# ---------------------------------------------------------------- schermo
_ASR_CSS = """<style>
@keyframes asrNeon{0%,100%{box-shadow:0 0 8px 1px rgba(57,255,20,.55),inset 0 0 10px rgba(57,255,20,.22);border-color:#39ff14}
 50%{box-shadow:0 0 26px 8px rgba(57,255,20,.9),inset 0 0 20px rgba(57,255,20,.45);border-color:#b6ff9e}}
@keyframes asrScritta{0%,100%{text-shadow:0 0 6px rgba(57,255,20,.8)}50%{text-shadow:0 0 16px #39ff14,0 0 30px #39ff14}}
html body .st-key-asr_neon{padding:8px 4px}
html body .st-key-asr_neon button{min-height:76px !important;border-radius:22px !important;border:3px solid #39ff14 !important;background:#031206 !important;animation:asrNeon 1.5s ease-in-out infinite !important}
html body .st-key-asr_neon button p{color:#39ff14 !important;-webkit-text-fill-color:#39ff14 !important;font-size:1.3rem !important;font-weight:900 !important;letter-spacing:.02em;animation:asrScritta 1.5s ease-in-out infinite}
html body [class*="st-key-asr_riga_"] button{min-height:64px !important;justify-content:flex-start !important;text-align:left !important;border-radius:16px !important}
html body [class*="st-key-asr_riga_"] button>div{justify-content:flex-start !important;width:100%}
html body [class*="st-key-asr_riga_"] button p{text-align:left !important;font-size:1.02rem;line-height:1.35}
.asr-chi{text-align:center;font-weight:800;margin:0 0 4px}
.asr-nome{text-align:center;font-size:1.65rem;line-height:1.2;font-weight:900;color:#39ff14;background:#031206;border:3px solid #39ff14;border-radius:18px;padding:14px 10px;margin:0 0 8px;overflow-wrap:anywhere;
 box-shadow:0 0 14px 2px rgba(57,255,20,.5)}
@media (prefers-reduced-motion:reduce){html body .st-key-asr_neon button,html body .st-key-asr_neon button p{animation:none !important}}
</style>"""


def _asr_apri(pid):
    st.session_state["sp_modulo"] = {"vista": "assunzioni", "pid": pid}


def asr_pulsante(pid, nome):
    st.markdown(_ASR_CSS, unsafe_allow_html=True)
    with st.container(key="asr_neon"):
        st.button("💊 HO PRESO UN MEDICINALE", key="asr_apri", width="stretch", on_click=_asr_apri, args=(pid,), help=f"Segna in due tocchi un medicinale preso o dimenticato da {nome}")


def _asr_salva(fn, msg):
    try:
        _fa_salva(fn, "Salute: assunzione")
    except Exception as ex:
        st.error(f"Non sono riuscito a salvare: {ex}")
        return
    st.session_state["fa_msg"] = msg
    st.rerun()


def _asr_giorno(d, oggi_):
    return "oggi" if d == oggi_ else "ieri" if d == oggi_ - timedelta(days=1) else "il " + d.strftime("%d/%m/%Y")


def _asr_finestra(pid, chi, voce):
    """Il riquadro di conferma: nome in grande, quale dose è, «L'ho preso» / «L'ho dimenticato»."""
    f, ora_, med, nome, m = _fa_dati(), adesso(), voce["med"], voce["nome"], voce["m"]
    oggi_, e, k = ora_.date(), _asr_h.escape, f"asr_f_{med}_{st.session_state.get('asr_giro', 0)}"      # chiavi nuove a ogni apertura: la scelta di prima non deve restare
    st.markdown(f"<div class='asr-chi'>👤 {e(chi)}</div><div class='asr-nome'>💊 {e(nome)}</div>", unsafe_allow_html=True)
    for a in asr_avvisi(f, pid, med, nome, ora_):
        st.warning("⚠️ " + a)
    dosi = asr_dosi_vicine(f, pid, med, ora_) if med else []
    scelta = None
    if dosi:
        def _et(i):
            if i < 0:
                return "Una dose in più, fuori programma"
            mom, o, _t, salt, gia = dosi[i]
            return f"La dose delle {o} di {_asr_giorno(mom.date(), oggi_)}" + (f" (già segnata presa alle {gia.strftime('%H:%M')})" if gia else " (segnata come dimenticata)" if salt else " (in anticipo)" if mom > ora_ else "")
        opz = list(range(len(dosi))) + [-1]
        prop = asr_proposta(dosi, ora_)
        i_ = st.radio("Quale dose è?", opz, index=opz.index(prop if prop is not None else -1), format_func=_et, key=k + "_quale")
        scelta = dosi[i_] if i_ >= 0 else None
        if scelta and scelta[4]:
            st.info("🔁 Questa dose è già registrata: quello che segni adesso **prende il suo posto**. Non viene contata due volte, né nell'estratto conto né nella scorta. "
                    "Se invece ne hai presa un'altra, scegli «Una dose in più».")
    n, q, togli = 1.0, (scelta[2].get("quantita", "") if scelta else ""), False
    if not scelta:
        testo_q = voce["dosi"][0][0] if voce["dosi"] else ""
        n0 = scorta_parse_dose(testo_q) or 1.0
        unita = m.get("forma") if m.get("forma") in _ASR_FORME else ""
        n = st.number_input("Quante" + (f" {unita}" if unita else ""), min_value=0.25, max_value=500.0, step=0.5 if n0 % 1 else 1.0, value=float(n0), key=k + "_n")
        q = testo_q if testo_q and n == n0 else (f"{n:g}".replace(".", ",") + (" " + (_ASR_SING.get(unita, unita) if n <= 1 else unita) if unita else ""))
        ce = float(m.get("quantita") or 0)
        if m and not (m.get("scorta") or {}).get("attiva") and m.get("unita", "pz") in ("pz", "dosi") and unita != "gocce" and ce > 0:
            dopo = max(0.0, ce - n)
            togli = st.checkbox(f"Aggiorna la quantità in casa: da {ce:g} a {dopo:g}".replace(".", ","), value=ce > 2, key=k + "_togli",
                                help="Toglilo se nella scheda del medicinale hai scritto il numero di scatole e non di pastiglie.")
    quando = ora_
    if st.toggle("🕒 L'ho preso a un'altra ora", key=k + "_altra"):
        c1, c2 = st.columns(2, gap="small")
        g_ = c1.date_input("Giorno", value=oggi_, max_value=oggi_, min_value=oggi_ - timedelta(days=366), format="DD/MM/YYYY", key=k + "_g")
        o_ = c2.time_input("Ora", value=ora_.replace(second=0, microsecond=0).time(), step=300, key=k + "_o")
        quando = datetime.combine(g_, o_)
    else:
        st.markdown(f"Salvo l'ora di adesso: **{ora_.strftime('%d/%m/%Y, %H:%M')}**")
    vicine = asr_troppo_vicine(f, pid, med, scelta, quando) if med else []
    if vicine:
        st.warning("⚠️ Dosi vicine: " + "; ".join(f"quella delle {o} di {_asr_giorno(mm.date(), oggi_)} è a {_asr_fa(min(mm, quando), max(mm, quando)).replace(' fa', '')} di distanza" for mm, o in vicine)
                   + ". " + ASR_NOTA_RECUPERO)
    preso = st.button("✅ L'ho preso", key=k + "_si", type="primary", width="stretch")
    dimenticato = st.button("❌ L'ho dimenticato", key=k + "_no", width="stretch") if dosi else False
    if st.button("Annulla", key=k + "_via", width="stretch"):
        st.rerun()
    mie = [t_ for t_ in f.get("terapie", []) if med and t_.get("med") == med and t_.get("profilo", "p0") == pid and t_.get("stato", "attiva") == "attiva"]
    if mie:
        with st.expander("⏸️ Sospendi o chiudi questa terapia"):
            _asr_modulo_stato(pid, mie)
    if preso:
        if quando > ora_ + timedelta(minutes=1):
            st.error("L'ora scelta deve ancora arrivare.")
            return
        ora_t = f"{quando.strftime('%H:%M')} di {_asr_giorno(quando.date(), oggi_)}" if quando.date() >= oggi_ - timedelta(days=1) else quando.strftime("%H:%M del %d/%m/%Y")
        if scelta:
            mom, o, t_, _s, gia = scelta
            _asr_salva(lambda f_: asr_conferma(f_, pid, t_, mom.date(), o, quando), f"✅ {chi}: {nome}, dose delle {o}, presa alle {ora_t}."
                       + (f" Ha sostituito la registrazione delle {gia.strftime('%H:%M')}." if gia else ""))
        else:
            _asr_salva(lambda f_: asr_extra(f_, pid, med, _fa_nome_med(f_, med, nome), n, q, quando, togli), f"✅ {chi}: {nome}, {q or 'una dose'} alle {ora_t}.")
    if dimenticato:
        if not scelta:
            st.error("Scegli qui sopra quale dose hai dimenticato.")
        elif scelta[0] > ora_:
            st.error("Questa dose deve ancora arrivare: potrai segnarla come dimenticata dopo l'orario previsto.")
        else:
            mom, o, t_, _s, _g = scelta
            _asr_salva(lambda f_: asr_salta(f_, pid, t_, mom.date(), o, ora_), f"❌ {chi}: {nome}, dose delle {o} di {_asr_giorno(mom.date(), oggi_)} segnata come dimenticata.")


def _asr_modulo_stato(pid, terapie):
    """Sospendi / È finita / Riprendi, con il giorno: vale per tutte le terapie passate (di solito una)."""
    oggi_, ids, k = oggi(), [t_["id"] for t_ in terapie], "asr_s_" + terapie[0]["id"]
    ferma = terapie[0].get("stato") == "sospesa"
    nome = _fa_nome_med(_fa_dati(), terapie[0].get("med"), terapie[0].get("nome_med", ""))
    giorno = st.date_input("Da quale giorno la riprende?" if ferma else "Da quale giorno non la prende più?", value=oggi_, min_value=oggi_ - timedelta(days=1095), max_value=oggi_, format="DD/MM/YYYY", key=k + "_g")
    st.caption("Nei giorni di sospensione non conto nessuna dose." if ferma else "Da quel giorno non conto più dosi e non mando promemoria. Le dosi di prima restano nell'estratto conto. "
               "Qui aggiorni solo l'app: se sospendere una cura lo decide il medico.")
    azioni = [("▶️ Riprendi terapia", "riprendi", "ripresa")] if ferma else [("⏸️ Sospendi terapia", "sospendi", "sospesa"), ("🏁 È finita", "finita", "chiusa")]
    for (et, az, fatto), c in zip(azioni, st.columns(len(azioni), gap="small")):
        if c.button(et, key=f"{k}_{az}", width="stretch"):
            if ferma and giorno.isoformat() < str(terapie[0].get("stato_dal") or ""):
                st.error("La ripresa non può essere prima della sospensione.")
                return
            _asr_salva(lambda f_, az=az: [asr_stato(f_, i, az, giorno) for i in ids], f"✅ Terapia di {nome} {fatto} dal {giorno.strftime('%d/%m/%Y')}.")


def asr_apri_stato(pid, ter_id):
    t_ = next((x for x in _fa_dati().get("terapie", []) if x["id"] == ter_id), None)
    if t_:
        st.dialog("▶️ Riprendi terapia" if t_.get("stato") == "sospesa" else "⏸️ Sospendi terapia")(_asr_modulo_stato)(pid, [t_])


def _asr_scorta_segna(med_id, **campi):
    def _m(f_):
        m = _asr_med(f_, med_id)
        if m:
            m.setdefault("scorta", {}).update(campi)
    return _m


def asr_controllo_scorte(f, pid):
    """Ogni due settimane, una riga in Salute: «dovrebbero restarne 17: è giusto?»."""
    x = asr_da_controllare(f, pid, adesso())
    if not x:
        return
    m, r, restano = x
    with st.container(border=True, key="asr_conta"):
        st.markdown(f"🔢 **{_asr_h.escape(asr_nome(f, m['id']))}**: secondo i miei conti adesso ne restano **{restano:g}**. È giusto?".replace(".5", ",5"))
        c1, c2, c3 = st.columns(3, gap="small")
        if c1.button("✅ Sì", key="asr_conta_si", width="stretch"):
            _asr_salva(_asr_scorta_segna(m["id"], controllata=oggi().isoformat()), "✅ Scorta controllata. Te lo richiedo tra due settimane.")
        if c2.button("✏️ No", key="asr_conta_no", width="stretch"):
            _scorta_dlg_conteggio(f, pid, m, r)
        if c3.button("Più tardi", key="asr_conta_poi", width="stretch"):
            _asr_salva(_asr_scorta_segna(m["id"], controllo_dopo=(oggi() + timedelta(days=3)).isoformat()), "Va bene, te lo richiedo tra tre giorni.")


def _asr_correggi(f, pid, chi, ora_):
    """Le dosi di un giorno passato, anche di mesi fa: quelle date per prese si possono segnare come dimenticate, e viceversa."""
    oggi_ = ora_.date()
    with st.expander("✏️ Correggi un giorno passato", key="asr_correggi_box"):
        g_ = st.date_input(f"Quale giorno di {chi}?", value=oggi_ - timedelta(days=1), min_value=oggi_ - timedelta(days=1095), max_value=oggi_, format="DD/MM/YYYY", key="asr_corr_g")
        dosi = _fa_dosi_giorno(f, pid, g_)
        for ora, t_ in dosi:
            _fa_riga_dose(f, pid, g_, ora, t_, ora_, "corr")
        fuori = [(k, r) for k, r in (f.get("registro") or {}).items() if r.get("extra") and r.get("p", "p0") == pid and r.get("d") == g_.isoformat()]
        for k, r in sorted(fuori, key=lambda x: x[1].get("o", "")):
            with st.container(border=True):
                st.markdown(f"➕ **IN PIÙ**<br><b>{r.get('o', '')}</b> · 💊 <b>{_asr_h.escape(r.get('nome', ''))}</b> · {_asr_h.escape(r.get('q', ''))}", unsafe_allow_html=True)
                if st.button("↩ Annulla", key="asr_corr_" + k.replace("|", "_"), width="stretch"):
                    _asr_salva(lambda f_, k=k: asr_annulla(f_, k), "↩ Registrazione annullata.")
        if not dosi and not fuori:
            st.caption("Nessuna dose prevista o segnata in quel giorno.")
        st.caption("Una dose in più di quel giorno si aggiunge dalla lista qui sopra: tocca il medicinale, poi «🕒 L'ho preso a un'altra ora».")


def _asr_riga(pid, chi, v, i, ora_, f):
    u = asr_ultima(f, pid, v["med"], v["nome"])
    sotto = [" · ".join(x for x in (q, gg, ", ".join(oo)) if x) for q, oo, gg in v["dosi"]] or [str(v["m"].get("principio") or "").strip()]
    if u:
        sotto.append(f"ultima segnata {_asr_giorno(u.date(), ora_.date())} alle {u.strftime('%H:%M')}")
    et = _asr_re.sub(r"([\\\[\]*_`~$:<>])", r"\\\1", v["nome"])
    if st.button(f"💊 **{et}**  \n" + " · ".join(_asr_re.sub(r"([\\\[\]*_`~$<>])", r"\\\1", x) for x in sotto if x), key=f"asr_riga_{i}", width="stretch"):
        st.session_state["asr_giro"] = st.session_state.get("asr_giro", 0) + 1
        st.dialog("Confermi?")(_asr_finestra)(pid, chi, v)


def asr_pagina(pid):
    f, _p = _sp_intestazione("💊 Medicinali presi", pid)
    st.markdown(_ASR_CSS, unsafe_allow_html=True)
    nomi, ora_ = {p["id"]: p["nome"] for p in _fa_profili(f)}, adesso()
    oggi_ = ora_.date()
    if len(nomi) > 1:
        nuovo = st.selectbox("👤 Per chi?", list(nomi), index=list(nomi).index(pid) if pid in nomi else 0, format_func=lambda x: nomi[x], key="asr_chi_" + pid)
        if nuovo != pid:
            _asr_apri(nuovo)
            st.rerun()
    chi = nomi.get(pid, "")
    ter, altri = asr_elenco(f, pid, oggi_)
    st.markdown("**Tocca il medicinale che hai preso o dimenticato**")
    cerca = st.text_input("Cerca", placeholder="🔎 Cerca un medicinale", label_visibility="collapsed", key="asr_cerca").strip().lower() if len(ter) + len(altri) > 8 else ""
    va = lambda v: not cerca or cerca in (v["nome"] + " " + str(v["m"].get("principio") or "")).lower()
    if not ter and not altri:
        st.info(f"Non c'è ancora nessun medicinale per {chi}: aggiungilo in Salute → 💊 Medicinali.")
    i = 0
    for titolo, gruppo in (("📅 In terapia", ter), ("🧰 Al bisogno e altri medicinali", altri)):
        visibili = [v for v in gruppo if va(v)]
        if visibili:
            st.markdown(f"##### {titolo}")
        for v in visibili:
            _asr_riga(pid, chi, v, f"{i}_{v['med']}", ora_, f)
            i += 1
    st.caption("Le dosi previste dalla terapia valgono sempre come prese: qui segni i ritardi, le dosi in più, i medicinali al bisogno e le dimenticanze.")
    _asr_correggi(f, pid, chi, ora_)
    ferme = [t_ for t_ in f.get("terapie", []) if t_.get("profilo", "p0") == pid and t_.get("stato") == "sospesa"]
    if ferme:
        st.markdown("##### ⏸️ Terapie sospese")
        for t_ in ferme:
            dal = _fa_data(t_.get("stato_dal"))
            if st.button(f"▶️ Riprendi {asr_nome(f, t_.get('med'), t_.get('nome_med', ''))}" + (f" · sospesa dal {dal.strftime('%d/%m/%Y')}" if dal else ""), key="asr_ripr_" + t_["id"], width="stretch"):
                asr_apri_stato(pid, t_["id"])
    # ---- ultime registrazioni, con Annulla
    ultime = sorted([(r.get("quando", ""), k, r, k in (f.get("saltate") or {})) for reg in ("registro", "saltate") for k, r in (f.get(reg) or {}).items() if r.get("p", "p0") == pid],
                    key=lambda x: x[0], reverse=True)[:5]
    if ultime:
        st.markdown("##### 🕒 Ultime segnate")
        for _q, k, r, salt in ultime:
            c1, c2 = st.columns([3, 1], gap="small", vertical_alignment="center")
            qd = _asr_quando(r)
            d_ = _fa_data(r.get("d"))
            testo = (f"❌ **{_asr_h.escape(r.get('nome', ''))}** · dimenticata la dose delle {r.get('o', '')} di {_asr_giorno(d_, oggi_) if d_ else ''}" if salt else
                     f"{'➕' if r.get('extra') else '✅'} **{_asr_h.escape(r.get('nome', ''))}** · " + (f"{_asr_giorno(qd.date(), oggi_)} alle {qd.strftime('%H:%M')}" if qd else ""))
            c1.markdown(testo)
            if c2.button("↩ Annulla", key="asr_ann_" + k.replace("|", "_"), width="stretch"):
                _asr_salva(lambda f_, k=k: asr_annulla(f_, k), "↩ Registrazione annullata.")
    # ---- estratto conto
    st.markdown("##### 📒 Estratto conto")
    periodi = {"7": "Ultimi 7 giorni", "30": "Ultimi 30 giorni", "90": "Ultimi 3 mesi", "365": "Ultimo anno", "x": "Scelgo io la data"}
    per = st.selectbox("Periodo", list(periodi), index=1, format_func=periodi.get, key="asr_periodo")
    if per == "x":
        da = st.date_input("Dal giorno (fino a oggi)", value=oggi_ - timedelta(days=30), min_value=oggi_ - timedelta(days=1095), max_value=oggi_, format="DD/MM/YYYY", key="asr_dal")
    else:
        da = oggi_ - timedelta(days=int(per) - 1)
    es = asr_estratto(f, pid, da, oggi_, ora_)
    if not es["per_med"]:
        st.info("Nessun medicinale preso nel periodo scelto.")
        return
    tutti = "Tutti i medicinali"
    solo = st.selectbox("Medicinale", [tutti] + [v["nome"] for v in es["per_med"]], key="asr_solo")
    if solo != tutti:
        es = asr_estratto(f, pid, da, oggi_, ora_, solo)
    for v in es["per_med"]:
        tot = v["confermate"] + v["considerate"] + v["extra"]
        parti = [f"{v['confermate']} confermate", f"{v['considerate']} previste e considerate prese"] + ([f"{v['extra']} in più"] if v["extra"] else []) + ([f"{v['ritardi']} in ritardo"] if v["ritardi"] else []) + ([f"❌ {v['dimenticate']} dimenticate"] if v["dimenticate"] else [])
        st.markdown(f"<div class='sp-card'><b>💊 {_asr_h.escape(v['nome'])}</b> · presa {tot} volt{'a' if tot == 1 else 'e'}<br>{' · '.join(parti)}"
                    + (f"<br>Ultima: {datetime.fromisoformat(v['ultima']).strftime('%d/%m/%Y alle %H:%M')}" if v["ultima"] else "") + "</div>", unsafe_allow_html=True)
    with st.expander(f"📜 Tutte le assunzioni del periodo ({len(es['righe'])})"):
        st.dataframe([dict(zip(ASR_H_RIGHE, [r[0], r[1], r[2], r[3], ASR_STATI[r[4]] + " " + r[4], r[5]])) for r in reversed(asr_tab_righe(es["righe"]))], hide_index=True)
    html_e = asr_html_estratto(es, chi, oggi_)
    nome_file = f"medicinali_{_asr_re.sub(r'[^A-Za-z0-9]+', '_', chi) or 'persona'}_{da.isoformat()}_{oggi_.isoformat()}"
    pdf = sp_pdf_da_html(html_e)
    allegato = (nome_file + ".pdf", "application/pdf", pdf) if pdf else (nome_file + ".html", "text/html", html_e.encode("utf-8"))
    st.download_button("📕 Scarica l'estratto conto in PDF" if pdf else "📄 Scarica l'estratto conto", allegato[2], file_name=allegato[0], mime=allegato[1], width="stretch", key="asr_pdf")
    if "inv_voce" in globals():
        inv_voce(f"asr_inv_{pid}", "📤 Invia l'estratto conto", f"Medicinali assunti da {chi}", f"Medicinali assunti da {chi}, dal {da.strftime('%d/%m/%Y')} al {oggi_.strftime('%d/%m/%Y')}.", lambda: [allegato])
    st.caption("Lo stesso riepilogo entra da solo nel PDF della «📄 Scheda per il medico».")
