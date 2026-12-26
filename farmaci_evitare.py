# -*- coding: utf-8 -*-
"""«🚨 Allergie e farmaci da evitare» (Salute → 💊 Medicinali), una lista per ogni persona (26/12/2026).
Per ogni farmaco: tipo (allergia, intolleranza, controindicazione), motivo, chi l'ha detto e una foto. Se un medicinale registrato è nella lista, avviso rosso:
si guardano nome, marca e principio attivo, le marche più comuni (Augmentin → amoxicillina) e le famiglie (penicilline, antinfiammatori…).
Dati: i NOMI di allergie e intolleranze restano in farmacia.allergie[pid] (li leggono scheda sanitaria, scheda per il medico, famiglia, trasferimento);
farmacia.evitare[pid] = [{id, nome, tipo, motivo, chi, foto}] tiene i dettagli e le controindicazioni. Nomi con prefisso fe_. Prova: prova_farmaci_evitare.py."""
import re as _fe_re
import unicodedata as _fe_uni

FE_TIPI = {"allergia": "🤧 Allergia", "intolleranza": "😣 Intolleranza", "controindicazione": "🚫 Controindicazione"}

# famiglia → (come la si scrive, i principi attivi che ne fanno parte). Sono espressioni regolari su testo minuscolo senza accenti.
_FE_FAMIGLIE = {
    "penicilline": (r"penicillin", r"\b(benzil|fenossimetil)?penicillin|\b(amoxi|ampi|bacampi|pipera|flucloxa|oxa|sultami)cillin"),
    "cefalosporine": (r"cefalosporin", r"\bcef[a-z]+"),
    "macrolidi": (r"macrolid", r"\b(azitro|claritro|eritro|roxitro|josa|spira|fidaxo)micin"),
    "chinoloni": (r"chinolon", r"[a-z]+floxacin"),
    "tetracicline": (r"tetraciclin", r"\b(tetra|doxi|mino|lime|meta)ciclin"),
    "sulfamidici": (r"sulfamid", r"\bsulfamet|\bco-?trimoss?x?azol|\bsulfadiazin|\bsulfasalazin"),
    "antinfiammatori (FANS)": (r"\bfans\b|anti-?i?nfiammator", r"\b(dex)?(ibuprofen|ketoprofen)|\bflurbiprofen|\bnapro(ss|x)en|\b(di|ace)clofenac|\bketorolac|\bnimesulid|"
                               r"\b(piro|melo|lorno|teno)(x|ss)icam|\bindometacin|acetilsalicil|\b(cele|etori)coxib|\bmefenamic|\bniflumic"),
    "cortisonici": (r"cortison|corticosteroid", r"cortison|prednis|\b(beta|desa|beclo|flutica|mometa)(metason|son)|\bdeflazacort|\bbudesonid|\btriamcinolon"),
    "statine": (r"\bstatin", r"[a-z]+vastatin"),
    "ACE-inibitori": (r"\bace[ -]?inibitor", r"\b[a-z]+april\b|\b(rami|lisino|perindo|fosino|zofeno)pril"),
    "betabloccanti": (r"beta[ -]?bloccant", r"\b(biso|meto)prolol|\bpropranolol|\b(ateno|nebivo|sota|timo)lol|\b(carvedi|labeta)lol"),
    "benzodiazepine": (r"benzodiazepin", r"\b(dia|lora|broma|clona|oxa|lormeta|delora)zepam|\b(alpra|tria|mida|eti)zolam"),
    "oppioidi": (r"oppioid|oppiace", r"\bmorfin|codein|\btramadol|\b(oss|ox)icodon|\bfentan[iy]l|\bbuprenorfin|\btapentadol|\bmetadon|\bidromorfon"),
    "anticoagulanti": (r"anticoagulant", r"\bwarfarin|\bacenocumarol|\b(api|rivaro|edo)xaban|\bdabigatran|eparin"),
    "acido acetilsalicilico (aspirina)": (r"\baspirin|\basa\b|acetilsalicil", r"acetilsalicil"),
}
# marche più comuni in Italia → principio attivo (serve quando nel medicinale il principio attivo non è stato scritto)
_FE_MARCHE = {
    "augmentin": "amoxicillina", "clavulin": "amoxicillina", "zimox": "amoxicillina", "velamox": "amoxicillina", "klacid": "claritromicina", "macladin": "claritromicina", "veclam": "claritromicina",
    "zitromax": "azitromicina", "ciproxin": "ciprofloxacina", "levoxacin": "levofloxacina", "tavanic": "levofloxacina", "bactrim": "sulfametoxazolo", "rocefin": "ceftriaxone",
    "cefixoral": "cefixima", "suprax": "cefixima", "bassado": "doxiciclina", "brufen": "ibuprofene", "moment": "ibuprofene", "nurofen": "ibuprofene", "oki": "ketoprofene",
    "okitask": "ketoprofene", "ketodol": "ketoprofene", "fastum": "ketoprofene", "artrosilene": "ketoprofene", "orudis": "ketoprofene", "enantyum": "dexketoprofene", "aulin": "nimesulide",
    "voltaren": "diclofenac", "dicloreum": "diclofenac", "toradol": "ketorolac", "aspirina": "acido acetilsalicilico", "cardioaspirin": "acido acetilsalicilico",
    "cardioaspirina": "acido acetilsalicilico", "aspirinetta": "acido acetilsalicilico", "ascriptin": "acido acetilsalicilico", "vivin": "acido acetilsalicilico", "synflex": "naprossene",
    "momendol": "naprossene", "feldene": "piroxicam", "arcoxia": "etoricoxib", "celebrex": "celecoxib", "froben": "flurbiprofene", "benactiv": "flurbiprofene", "tachipirina": "paracetamolo",
    "efferalgan": "paracetamolo", "tachidol": "paracetamolo codeina", "coefferalgan": "paracetamolo codeina", "contramal": "tramadolo", "bentelan": "betametasone",
    "deltacortene": "prednisone", "medrol": "metilprednisolone", "urbason": "metilprednisolone", "coumadin": "warfarin",
}


def _fe_norm(testo):
    return _fe_uni.normalize("NFKD", str(testo or "")).encode("ascii", "ignore").decode().lower().strip()


def _fe_con_principi(testo):
    """Il testo, più i principi attivi delle marche che ci sono dentro."""
    parole = _fe_re.findall(r"[a-z]+", testo)
    return " ".join([testo] + [_FE_MARCHE[p] for p in parole if p in _FE_MARCHE])


def fe_trova(termine, m):
    """Il medicinale m contiene il farmaco (o la famiglia) «termine»? Ritorna "" se no, "si" se per nome, oppure il nome della famiglia."""
    t_ = _fe_norm(termine)
    if len(t_) < 3:
        return ""
    testo = _fe_con_principi(_fe_norm(" ".join(str(m.get(k) or "") for k in ("nome", "marca", "principio"))))
    # i nomi corti (es. «Oki») valgono solo a inizio parola: dentro le altre parole darebbero falsi allarmi
    if (_fe_re.search(r"\b" + _fe_re.escape(t_), testo) if len(t_) <= 4 else t_ in testo):
        return "si"
    for p in _fe_re.findall(r"[a-z]+", t_):
        if p in _FE_MARCHE and any(x in testo for x in _FE_MARCHE[p].split() if x != "acido"):
            return "si"
    for nome, (come, membri) in _FE_FAMIGLIE.items():
        if nome == "antinfiammatori (FANS)" and "steroide" in t_ and "non" not in t_:
            continue
        if _fe_re.search(come, t_) and _fe_re.search(membri, testo):
            return nome
    return ""


def fe_lista(f, pid):
    """Tutti i farmaci da evitare della persona: [{id, nome, tipo, motivo, chi, foto}], prima allergie e intolleranze."""
    dett = [r for r in (f.get("evitare") or {}).get(pid, []) if isinstance(r, dict) and r.get("nome")]
    per_nome = {_fe_norm(r["nome"]): r for r in dett if r.get("tipo") != "controindicazione"}
    out = []
    for nome in (f.get("allergie") or {}).get(pid, []):
        r = per_nome.get(_fe_norm(nome)) or {}
        out.append({"motivo": "", "chi": "", "foto": "", "tipo": "allergia", **r, "nome": nome, "id": r.get("id") or "n:" + nome})
    return out + [{"motivo": "", "chi": "", "foto": "", **r} for r in dett if r.get("tipo") == "controindicazione"]


def fe_testo(r, chi=True):
    """«Ibuprofene (gastrite, detto da: dottoressa)»."""
    note = [x for x in (r.get("motivo"), ("detto da: " + r["chi"]) if chi and r.get("chi") else "") if x]
    return r["nome"] + (f" ({', '.join(note)})" if note else "")


def fe_controindicazioni(f, pid, chi=True):
    """I farmaci controindicati (non allergie), già scritti per le schede."""
    return [fe_testo(r, chi) for r in fe_lista(f, pid) if r["tipo"] == "controindicazione"]


def _fa_conflitti(f, pid, m):
    """Perché questo medicinale è da evitare per questa persona: elenco di frasi (vuoto se va tutto bene)."""
    out = []
    for r in fe_lista(f, pid):
        come = fe_trova(r["nome"], m)
        if come:
            tipo = FE_TIPI.get(r["tipo"], FE_TIPI["allergia"]).split(" ", 1)[1].lower()
            out.append(f"«{r['nome']}» · {tipo}" + (f" · {r['motivo']}" if r.get("motivo") else "") + (f" · famiglia: {come}" if come != "si" else ""))
    return out


# ---------------------------------------------------------------- scrittura (funzioni pure sul dizionario della Salute)
def fe_togli(f, pid, rid):
    voce = next((r for r in fe_lista(f, pid) if r["id"] == rid), None)
    if not voce:
        return
    if voce["tipo"] != "controindicazione":
        n = _fe_norm(voce["nome"])
        f.setdefault("allergie", {})[pid] = [x for x in f["allergie"].get(pid, []) if _fe_norm(x) != n]
    ev = f.setdefault("evitare", {})
    ev[pid] = [r for r in ev.get(pid, []) if r.get("id") != rid]


def fe_metti(f, pid, rec, rid=None):
    """Aggiunge o corregge (rid) un farmaco. Una voce con lo stesso nome viene sostituita, non raddoppiata."""
    n = _fe_norm(rec["nome"])
    if rid:
        fe_togli(f, pid, rid)
    for r in [r for r in fe_lista(f, pid) if _fe_norm(r["nome"]) == n]:
        rec = {**rec, **{k: rec.get(k) or r.get(k) or "" for k in ("motivo", "chi", "foto")}} if not rid else rec
        fe_togli(f, pid, r["id"])
    f.setdefault("evitare", {}).setdefault(pid, []).append({**rec, "id": uuid.uuid4().hex[:10]})
    if rec["tipo"] != "controindicazione":
        f.setdefault("allergie", {}).setdefault(pid, []).append(rec["nome"])


# ---------------------------------------------------------------- schermo
_FE_CSS = """<style>
@keyframes feAllarme{0%,100%{border-color:#ff1744;box-shadow:0 0 5px 1px rgba(255,23,68,.45)}
 50%{border-color:#ff8a80;box-shadow:0 0 20px 6px rgba(255,23,68,.9)}}
html body .st-key-fe_allarme{padding:8px 0}
html body .st-key-fe_allarme div[data-testid="stExpander"]{border:3px solid #ff1744 !important;border-radius:18px !important;
 background:linear-gradient(135deg,#7f0000,#b71c1c) !important;box-shadow:0 0 12px 3px rgba(255,23,68,.7);animation:feAllarme 1.3s ease-in-out infinite}
html body .st-key-fe_allarme div[data-testid="stExpander"]>details{border:0 !important;background:transparent !important;box-shadow:none !important}
html body .st-key-fe_allarme div[data-testid="stExpander"] summary{min-height:56px}
html body .st-key-fe_allarme div[data-testid="stExpander"] summary,
html body .st-key-fe_allarme div[data-testid="stExpander"] summary p{color:#fff !important;font-weight:900 !important}
html body .st-key-fe_allarme [data-testid="stCaptionContainer"],html body .st-key-fe_allarme [data-testid="stCaptionContainer"] p{color:#fff !important;opacity:1 !important}
.fe-voce{display:flex;gap:12px;align-items:center;background:#fff5f5;color:#3b0a0a;border-left:6px solid #ff1744;border-radius:14px;padding:10px 12px;line-height:1.4}
.fe-voce img{width:84px;height:84px;object-fit:contain;border-radius:10px;background:#fff;flex:0 0 auto}
.fe-voce b{font-size:1.1rem}
@media (prefers-reduced-motion:reduce){html body .st-key-fe_allarme div[data-testid="stExpander"]{animation:none}}
</style>"""


def _fe_apri(pid, rid=None):
    chiusi = dict(st.session_state.get("_co_chiusi") or {})
    if chiusi.pop("fe_form", None) is not None:                     # un «✖ Chiudi» toccato prima non deve nascondere il modulo
        st.session_state["_co_chiusi"] = chiusi
    st.session_state["fa_modulo_evita"] = {"pid": pid, "rid": rid, "k": uuid.uuid4().hex[:6]}


def _fa_blocco_allergie(f, pid, nomi, medicinali):
    lista = fe_lista(f, pid)
    trovati = [(m.get("nome", ""), _fa_conflitti(f, pid, m)) for m in medicinali]
    trovati = [x for x in trovati if x[1]]
    if trovati:
        st.error(f"🚨 Attenzione: per {nomi[pid]} questi medicinali sono tra quelli da evitare:\n\n" + "\n".join(f"- **{n}**: {'; '.join(c)}" for n, c in trovati))
    st.markdown(_FE_CSS, unsafe_allow_html=True)
    with st.container(key="fe_allarme"), st.expander(f"🚨 Allergie e farmaci da evitare di {nomi[pid]}" + (f" ({len(lista)})" if lista else "")):
        st.button("➕ Aggiungi un farmaco da evitare", key="fe_nuovo", type="primary", width="stretch", on_click=_fe_apri, args=(pid,))
        for i, r in enumerate(lista):
            e = html.escape
            foto = f"<img src='{e(r['foto'], quote=True)}' alt=''>" if r.get("foto") and src_sicuro(r["foto"]) else ""
            righe = [FE_TIPI.get(r["tipo"], FE_TIPI["allergia"])] + ([f"Motivo: {r['motivo']}"] if r.get("motivo") else []) + ([f"Detto da: {r['chi']}"] if r.get("chi") else [])
            st.markdown(f"<div class='fe-voce'>{foto}<div><b>{e(r['nome'])}</b><br>{'<br>'.join(e(x) for x in righe)}</div></div>", unsafe_allow_html=True)
            c1, c2 = st.columns(2, gap="small")
            if st.session_state.get("fe_conf") == (pid, r["id"]):
                if c1.button("Sì, elimina", key=f"fe_si_{i}", type="primary", width="stretch"):
                    try:
                        _fa_salva(lambda f_, rid=r["id"]: fe_togli(f_, pid, rid), "Salute: farmaco da evitare tolto")
                    except Exception as ex:
                        st.error(f"Non sono riuscito a salvare: {ex}")
                    else:
                        st.session_state.pop("fe_conf", None)
                        st.session_state["fa_msg"] = f"🗑️ «{r['nome']}» tolto dai farmaci da evitare."
                        st.rerun()
                c2.button("Annulla", key=f"fe_no_{i}", width="stretch", on_click=lambda: st.session_state.pop("fe_conf", None))
            else:
                c1.button("✏️ Modifica", key=f"fe_mod_{i}", width="stretch", on_click=_fe_apri, args=(pid, r["id"]))
                c2.button("🗑️ Elimina", key=f"fe_del_{i}", width="stretch", on_click=lambda rid=r["id"]: st.session_state.__setitem__("fe_conf", (pid, rid)))
        st.caption("L'app confronta la lista con nome, marca e principio attivo dei medicinali e riconosce le famiglie più comuni (penicilline, cefalosporine, antinfiammatori, "
                   "cortisonici…) se scrivi il nome della famiglia. Non riconosce tutto: non sostituisce il parere del medico o del farmacista.")


def _fe_modulo(pid, rid=None, k=""):
    """Pagina intera (non una finestra): se il telefono sospende il browser mentre si scatta la foto, la pagina resta lì."""
    _fa_ctx("farmacia:medicinale")

    def _via():
        st.session_state.pop("fa_modulo_evita", None)
        st.rerun()
    if "fe_form" in (st.session_state.get("_co_chiusi") or {}):
        chiusi = dict(st.session_state["_co_chiusi"])
        chiusi.pop("fe_form", None)
        st.session_state["_co_chiusi"] = chiusi
        _via()
    _fa_assicura_fotocamera()
    if st.button("← Annulla e torna ai medicinali", key="fe_annulla"):
        _via()
    f = _fa_dati()
    nome_p = next((p["nome"] for p in _fa_profili(f) if p["id"] == pid), "")
    r = next((x for x in fe_lista(f, pid) if x["id"] == rid), {}) if rid else {}
    if rid and not r:
        _via()
    st.subheader(("✏️ Modifica" if rid else "🚨 Nuovo farmaco da evitare") + f" · {nome_p}")
    st.markdown("**📷 Foto del farmaco** (facoltativa)")
    try:
        nuova = campo_foto("fe_" + k, r.get("foto", ""), archivio=False)
    except NameError:
        nuova = ""
        st.caption("La foto non è disponibile in questo momento.")
    with st.form("fe_form"):
        togli = st.checkbox("Rimuovi la foto attuale") if r.get("foto") else False
        nome = st.text_input("Farmaco, principio attivo o famiglia", value=r.get("nome", ""), placeholder="es. amoxicillina, Augmentin, penicilline",
                             help=None if rid else "Puoi scriverne più di uno, separati da virgola.")
        tipo = st.radio("Perché è da evitare?", list(FE_TIPI), index=list(FE_TIPI).index(r["tipo"]) if r.get("tipo") in FE_TIPI else 0, format_func=lambda x: FE_TIPI[x])
        motivo = st.text_input("Motivo o reazione (facoltativo)", value=r.get("motivo", ""), placeholder="es. orticaria, gastrite, problemi ai reni, altra terapia")
        chi = st.text_input("Chi l'ha detto (facoltativo)", value=r.get("chi", ""), placeholder="es. medico di base, allergologo, foglio illustrativo")
        ok = st.form_submit_button("💾 Salva", type="primary")
    if not ok:
        return
    nomi = [nome.strip()] if rid else [x.strip() for x in _fe_re.split(r"[,;\n]", nome) if x.strip()]
    if not nomi or not nomi[0]:
        st.error("Scrivi il nome del farmaco.")
        return
    foto = "" if togli else r.get("foto", "")
    if nuova:
        try:
            foto = _fa_miniatura(nuova, 480)
        except Exception:
            st.error("Non riesco a leggere la foto: prova con un'altra.")
            return

    def _scrivi(f_):
        for n in nomi:
            fe_metti(f_, pid, {"nome": n, "tipo": tipo, "motivo": motivo.strip(), "chi": chi.strip(), "foto": foto}, rid)
    try:
        _fa_salva(_scrivi, "Salute: farmaci da evitare")
    except Exception as ex:
        st.error(f"Non sono riuscito a salvare: {ex}")
        return
    st.session_state["fa_msg"] = f"✅ «{', '.join(nomi)}» salvato tra i farmaci da evitare."
    _via()
