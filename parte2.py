import os


# =====================================================================
# PARTE 2 - ARCHIVIO DEI DATI E ACCESSO CON PASSWORD
# =====================================================================
class Conflitto(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------------
# CIFRATURA DEI DATI PERSONALI (D1: documenti, email, schede di ogni utente, famiglia, utenti, chat e messaggi). Se nei Secrets c'è «chiave_documenti», i file delle cartelle qui sotto si salvano su GitHub chiusi a chiave
# (compressi e poi cifrati con Fernet = AES-128 + firma HMAC): chi vedesse l'archivio dati senza la chiave legge solo lettere a caso. L'app li apre da sola.
# Senza chiave tutto resta come prima (in chiaro). I file vecchi in chiaro si leggono sempre: si chiudono a chiave con «🔐 Cifratura» in Utilità → Sicurezza dati.
# ---------------------------------------------------------------------------------------------------------------------
import zlib as _cif_zlib

CIF_CARTELLE = ("documenti/", "posta_medico/", "posta_amm/", "posta/", "dispense/", "famiglia/", "modelli_lavoro/")
CIF_FILE = ("utenti.json", "chat.json", "messaggi.json", "condivisioni.json")      # utenti, chat, messaggi e condivisioni


class ChiaveDocumentiErrata(RuntimeError):
    pass


def _cif_fernet():
    """La serratura (o None se la chiave non c'è). Una chiave scritta male NON fa salvare in chiaro: dà errore."""
    k = segreto("chiave_documenti") if "segreto" in globals() else None
    if not k:                                                        # incollata per sbaglio sotto un [gruppo] dei Secrets: la trovo lo stesso
        try:
            for _v in st.secrets.values():
                if hasattr(_v, "get") and _v.get("chiave_documenti"):
                    k = _v.get("chiave_documenti")
                    break
        except Exception:
            pass
    if not k:
        return None
    try:
        from cryptography.fernet import Fernet
        return Fernet(str(k).strip().strip('"').encode("ascii"))
    except Exception:
        raise ChiaveDocumentiErrata(t("La «chiave_documenti» nei Secrets è scritta male: ricopiala intera (44 caratteri, finisce con =) da dove l'hai conservata."))


def cif_stato():
    """'spenta', 'attiva' oppure 'errata'."""
    try:
        return "attiva" if _cif_fernet() else "spenta"
    except ChiaveDocumentiErrata:
        return "errata"


def cif_serve(nome):
    n = str(nome or "")
    return n.startswith(CIF_CARTELLE) or n in CIF_FILE


def cif_e_chiuso(dati):
    return isinstance(dati, dict) and dati.get("vmcif") == 1 and isinstance(dati.get("d"), str)


def cif_chiudi(nome, dati):
    """Prima di salvare: chiude a chiave (solo le cartelle riservate e solo se la chiave c'è)."""
    if not cif_serve(nome) or not isinstance(dati, dict) or cif_e_chiuso(dati):
        return dati
    f = _cif_fernet()
    if f is None:
        return dati
    grezzo = _cif_zlib.compress(json.dumps(dati, ensure_ascii=False).encode("utf-8"), 6)
    return {"vmcif": 1, "z": 1, "d": f.encrypt(grezzo).decode("ascii")}


def cif_apri(nome, dati):
    """Dopo aver letto: apre (i file in chiaro passano come sono). Senza la chiave giusta: errore, MAI dati vuoti (si perderebbe il file al salvataggio)."""
    if not cif_e_chiuso(dati):
        return dati
    try:
        f = _cif_fernet()
    except ChiaveDocumentiErrata:
        raise
    if f is None:
        raise ChiaveDocumentiErrata(t("Questo file è chiuso a chiave ma nei Secrets manca «chiave_documenti»: rimettila (Streamlit → Settings → Secrets)."))
    try:
        b = f.decrypt(dati["d"].encode("ascii"))
    except Exception:
        raise ChiaveDocumentiErrata(t("Questo file è stato chiuso con un'altra chiave: in «chiave_documenti» serve quella di prima."))
    if dati.get("z"):
        b = _cif_zlib.decompress(b)
    return json.loads(b.decode("utf-8") or "{}")


def cif_avviso():
    """Riquadro rosso in cima se un file chiuso a chiave non si è aperto (chiave mancante o sbagliata). I dati NON si perdono."""
    e = st.session_state.pop("cif_errore", None)
    if e:
        st.error("🔐 " + t("Alcuni dati chiusi a chiave non si aprono") + ": " + str(e) + " "
                 + t("Chi gestisce l'app deve controllare «chiave_documenti» nei Secrets di Streamlit. Nel frattempo non si salva nulla sopra quei dati."))


def _cif_segnala(nome, e):
    try:
        st.session_state["cif_errore"] = str(e)
    except Exception:
        pass


class ArchivioLocale:
    """File accanto all'app. ATTENZIONE: su Streamlit Cloud si cancellano quando l'app si riavvia."""
    permanente = False

    def __init__(self, cartella):
        self.cartella = cartella

    def _percorso(self, nome):
        return os.path.join(self.cartella, *nome.split("/"))

    def _leggi_crudo(self, nome):
        try:
            with open(self._percorso(nome), encoding="utf-8") as f:
                return json.load(f), "locale"
        except (FileNotFoundError, json.JSONDecodeError):
            return None, None

    def _leggi_aperto(self, nome):
        d, _ = self._leggi_crudo(nome)
        return cif_apri(nome, d) if d is not None else {}

    def leggi_grezzo(self, nome):
        try:
            return self._leggi_aperto(nome)
        except ChiaveDocumentiErrata as e:
            _cif_segnala(nome, e)
            return {}

    def leggi(self, nome):
        dati = self.leggi_grezzo(nome)
        return _img_risolvi(self, nome, dati) if "_img_risolvi" in globals() else dati

    def _scrivi_json(self, nome, dati):
        percorso = self._percorso(nome)
        os.makedirs(os.path.dirname(percorso), exist_ok=True)
        with tempfile.NamedTemporaryFile("w", delete=False, dir=os.path.dirname(percorso), encoding="utf-8") as tmp:
            json.dump(cif_chiudi(nome, dati), tmp, ensure_ascii=False)
        os.replace(tmp.name, percorso)

    def _img_scrivi(self, nome, uri):
        if not os.path.exists(self._percorso(nome)):
            self._scrivi_json(nome, {"d": uri})

    def _img_leggi(self, nome):
        return (self.leggi_grezzo(nome) or {}).get("d")

    def modifica(self, nome, fn, messaggio=""):
        dati = self._leggi_aperto(nome)                              # chiave sbagliata: errore, non un file vuoto da sovrascrivere
        dati = _img_risolvi(self, nome, dati) if "_img_risolvi" in globals() else dati
        fn(dati)
        self._scrivi_json(nome, _img_estrai(self, nome, dati) if "_img_estrai" in globals() else dati)
        return dati

    def elimina(self, nome, messaggio=""):
        try:
            os.remove(self._percorso(nome))
        except FileNotFoundError:
            pass


# ---------------------------------------------------------------------------------------------------------------------
# MEMORIA DELLE LETTURE E DELLE SCRITTURE (velocità): prima ogni salvataggio faceva 3 richieste a GitHub (leggere, scrivere, rileggere per ridisegnare la pagina) e ogni file
# nuovo ne faceva 2 (una lettura che dava «non esiste» e la scrittura). Ora si ricorda l'ultimo contenuto e la sua impronta («sha»): il salvataggio parte subito con la scrittura
# (se nel frattempo qualcuno ha cambiato il file GitHub risponde «conflitto» e si rilegge, come sempre: i dati sono al sicuro) e dopo aver scritto non serve rileggere.
# Solo file piccoli (i dati), per poco tempo (60 secondi, come la memoria delle letture); i file grandi (foto, PDF) non si tengono in memoria. Si spegne con ARCHIVIO_VELOCE = "no".
# ---------------------------------------------------------------------------------------------------------------------
import copy as _gh_copy
import threading as _gh_thr
@st.cache_resource
def _gh_memoria_globale():
    """La memoria è UNA per tutto il server (e resta fra un ridisegno e l'altro: questo file si rilegge a ogni ridisegno, un semplice {} si svuoterebbe ogni volta)."""
    return {}, _gh_thr.Lock()


_GH_MEMORIA, _GH_BLOCCO = _gh_memoria_globale()               # (archivio, ramo, nome) -> {"dati", "sha", "t"}
_GH_TTL, _GH_MAX_BYTE, _GH_MAX_VOCI = 60.0, 2 * 1024 * 1024, 40


def _gh_veloce():
    try:
        return str(st.secrets.get("ARCHIVIO_VELOCE", "si")).strip().lower() not in ("no", "off", "0", "spento")
    except Exception:
        return True


# ---------------------------------------------------------------------------------------------------------------------
# FOTO A PARTE: le foto grandi dentro i dati (prodotti, medicinali, persone…) si salvano in file separati (documenti/<persona>/vmi_….json) e nel file
# dei dati resta solo un segnaposto «vmimg:vmi_…». Chi legge riceve i dati con le foto rimesse al loro posto (nessun'altra parte dell'app cambia).
# Così ogni «Salva» manda pochi KB invece di molti MB. Le foto sono file «per impronta»: la stessa foto non si carica mai due volte.
# I file vecchi si convertono da soli al primo salvataggio. Le foto dei prodotti troppo pesanti vengono rimpicciolite un poco (lato 560 px).
# ---------------------------------------------------------------------------------------------------------------------
_IMG_SEGNO = "vmimg:"
_IMG_SOGLIA = 12000                                   # sotto questa misura (circa 9 KB) la foto resta dentro i dati
_IMG_RAM_MAX = 120 * 1024 * 1024                      # memoria del server per le foto già lette (poi si buttano le meno usate)


@st.cache_resource
def _img_memoria_globale():
    import collections
    return collections.OrderedDict(), {"byte": 0}, set(), _gh_thr.Lock()


_IMG_RAM, _IMG_STATO, _IMG_ESISTONO, _IMG_BLOCCO = _img_memoria_globale()


def _img_file_dati(nome):
    return bool(re.fullmatch(r"dispense/[A-Za-z0-9_\-]+\.json|famiglia/dispensa\.json", str(nome or "")))


def _img_cartella(nome):
    m = re.fullmatch(r"dispense/([A-Za-z0-9_\-]+)\.json", nome)
    return f"documenti/{m.group(1) if m else 'famiglia'}"


def _img_ram_metti(fid, uri):
    with _IMG_BLOCCO:
        if fid in _IMG_RAM:
            _IMG_RAM.move_to_end(fid)
            return
        _IMG_RAM[fid] = uri
        _IMG_STATO["byte"] += len(uri)
        while _IMG_STATO["byte"] > _IMG_RAM_MAX and len(_IMG_RAM) > 1:
            _k, _v = _IMG_RAM.popitem(last=False)
            _IMG_STATO["byte"] -= len(_v)


def _img_ram_leggi(fid):
    with _IMG_BLOCCO:
        v = _IMG_RAM.get(fid)
        if v is not None:
            _IMG_RAM.move_to_end(fid)
        return v


def _img_rimpicciolisci(uri):
    """Foto di un prodotto troppo pesante: lato massimo 560 px, WebP 80 (la differenza non si vede sul telefono)."""
    try:
        from PIL import Image as _I
        testa, b64 = uri.split(",", 1)
        im = _I.open(io.BytesIO(base64.b64decode(b64)))
        if max(im.size) <= 560:                                       # già piccola: non si ricomprime mai (perderebbe qualità a ogni salvataggio)
            return uri
        im = im.convert("RGBA") if (im.mode in ("RGBA", "LA", "P")) else im.convert("RGB")
        im.thumbnail((560, 560), _I.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=80, method=6)
        nuovo = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        return nuovo if len(nuovo) < len(uri) else uri
    except Exception:
        return uri


def _img_estrai(arch, nome, dati):
    """Copia dei dati con le foto grandi al posto di un segnaposto; carica (tutte insieme) le foto che mancano. Se una foto non si riesce a salvare resta dentro i dati: niente si perde."""
    if not _img_file_dati(nome) or not isinstance(dati, dict):
        return dati
    cart = _img_cartella(nome)
    scelte = {}                                                   # foto originale -> (fid, foto da salvare)
    da_caricare = {}

    def _prepara(x, chiave=None):
        if isinstance(x, dict):
            for k, v in x.items():
                _prepara(v, k)
        elif isinstance(x, list):
            for v in x:
                _prepara(v, chiave)
        elif isinstance(x, str) and len(x) > _IMG_SOGLIA and x.startswith("data:image/") and x not in scelte:
            uri = _img_rimpicciolisci(x) if (chiave == "immagine" and len(x) > 160000) else x
            fid = "vmi_" + hashlib.sha1(uri.encode("utf-8")).hexdigest()[:24]
            scelte[x] = (fid, uri)
            percorso = f"{cart}/{fid}.json"
            with _IMG_BLOCCO:
                gia = (id(arch), percorso) in _IMG_ESISTONO
            if not gia:
                da_caricare[percorso] = uri
    _prepara(dati)
    if not scelte:
        return dati
    riusciti = set()
    if da_caricare:
        if hasattr(arch, "_img_scrivi_tanti"):
            try:
                riusciti = set(arch._img_scrivi_tanti(da_caricare))
            except Exception:
                riusciti = set()
        else:
            for p_, u_ in da_caricare.items():
                try:
                    arch._img_scrivi(p_, u_)
                    riusciti.add(p_)
                except Exception:
                    pass
        with _IMG_BLOCCO:
            for p_ in riusciti:
                _IMG_ESISTONO.add((id(arch), p_))
    pronti = {}
    for orig, (fid, uri) in scelte.items():
        percorso = f"{cart}/{fid}.json"
        if percorso in da_caricare and percorso not in riusciti:
            continue                                              # non caricata: resta dentro i dati
        _img_ram_metti(fid, uri)
        pronti[orig] = _IMG_SEGNO + fid

    def _giro(x):
        if isinstance(x, dict):
            return {k: _giro(v) for k, v in x.items()}
        if isinstance(x, list):
            return [_giro(v) for v in x]
        if isinstance(x, str) and x in pronti:
            return pronti[x]
        return x
    return _giro(dati)


def _img_risolvi(arch, nome, dati):
    """Rimette le foto al posto dei segnaposti (dalla memoria del server; quelle che mancano si leggono insieme, in parallelo)."""
    if not _img_file_dati(nome) or not isinstance(dati, dict):
        return dati
    cart = _img_cartella(nome)
    mancanti = set()

    def _cerca(x):
        if isinstance(x, dict):
            for v in x.values():
                _cerca(v)
        elif isinstance(x, list):
            for v in x:
                _cerca(v)
        elif isinstance(x, str) and x.startswith(_IMG_SEGNO) and _img_ram_leggi(x[len(_IMG_SEGNO):]) is None:
            mancanti.add(x[len(_IMG_SEGNO):])
    _cerca(dati)
    if mancanti:
        from concurrent.futures import ThreadPoolExecutor

        def _prendi(fid):
            try:
                uri = arch._img_leggi(f"{cart}/{fid}.json")
                if uri:
                    _img_ram_metti(fid, uri)
                    with _IMG_BLOCCO:
                        _IMG_ESISTONO.add((id(arch), f"{cart}/{fid}.json"))
            except Exception:
                pass
        with ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(_prendi, sorted(mancanti)))

    def _giro(x):
        if isinstance(x, dict):
            return {k: _giro(v) for k, v in x.items()}
        if isinstance(x, list):
            return [_giro(v) for v in x]
        if isinstance(x, str) and x.startswith(_IMG_SEGNO):
            return _img_ram_leggi(x[len(_IMG_SEGNO):]) or ""            # foto introvabile: come se non ci fosse
        return x
    return _giro(dati)


class ArchivioGitHub:
    """Salva i file JSON in un repository GitHub privato (i dati restano per sempre)."""
    permanente = True

    def _mem_chiave(self, nome):
        return (self.repo, self.ramo or "", nome)

    def _mem_leggi(self, nome):
        if not _gh_veloce():
            return None
        with _GH_BLOCCO:
            e = _GH_MEMORIA.get(self._mem_chiave(nome))
            if e and time.time() - e["t"] <= _GH_TTL:
                return _gh_copy.deepcopy(e["dati"]), e["sha"]
        return None

    def _mem_metti(self, nome, dati, sha):
        if not _gh_veloce() or not sha:
            return self._mem_togli(nome)
        try:
            if len(json.dumps(dati, ensure_ascii=False)) > _GH_MAX_BYTE:              # file grandi (foto, PDF): non si tengono in memoria
                return self._mem_togli(nome)
            copia = _gh_copy.deepcopy(dati)
        except Exception:
            return self._mem_togli(nome)
        with _GH_BLOCCO:
            _GH_MEMORIA[self._mem_chiave(nome)] = {"dati": copia, "sha": sha, "t": time.time()}
            while len(_GH_MEMORIA) > _GH_MAX_VOCI:
                del _GH_MEMORIA[min(_GH_MEMORIA, key=lambda k: _GH_MEMORIA[k]["t"])]

    def _mem_togli(self, nome):
        with _GH_BLOCCO:
            _GH_MEMORIA.pop(self._mem_chiave(nome), None)

    def __init__(self, token, repo, ramo=None, http=requests):
        self.repo, self.ramo, self.http = repo, ramo, http
        self.intest = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                       "X-GitHub-Api-Version": "2022-11-28"}

    def _url(self, nome):
        return f"https://api.github.com/repos/{self.repo}/contents/{nome}"

    def _leggi(self, nome):
        dati_, sha = self._leggi_crudo(nome)
        if dati_ is None:
            return None, None
        dati_ = cif_apri(nome, dati_)                                # chiuso a chiave → aperto (errore se manca la chiave giusta)
        self._mem_metti(nome, dati_, sha)
        return dati_, sha

    def _leggi_crudo(self, nome):
        """Il file com'è su GitHub (anche se chiuso a chiave), senza memoria."""
        par = {"ref": self.ramo} if self.ramo else None
        r = self.http.get(self._url(nome), headers=self.intest, params=par, timeout=20)
        if r.status_code == 404:
            return None, None
        r.raise_for_status()
        j = r.json()
        if j.get("content"):
            grezzo = base64.b64decode(j["content"])
        else:                                   # file grande: lo leggo come "blob"
            b = self.http.get(f"https://api.github.com/repos/{self.repo}/git/blobs/{j['sha']}",
                              headers=self.intest, timeout=30)
            b.raise_for_status()
            grezzo = base64.b64decode(b.json()["content"])
        try:
            dati_ = json.loads(grezzo.decode("utf-8"))
        except json.JSONDecodeError:
            dati_ = {}
        return dati_, j["sha"]

    def leggi_grezzo(self, nome):
        m = self._mem_leggi(nome)                                   # appena letto o scritto da noi: niente richiesta
        if m is not None:
            return m[0]
        try:
            dati, _ = self._leggi(nome)
        except ChiaveDocumentiErrata as e:
            _cif_segnala(nome, e)
            return {}
        return dati if dati is not None else {}

    def leggi(self, nome):
        return _img_risolvi(self, nome, self.leggi_grezzo(nome))

    def _img_scrivi(self, nome, uri):
        try:
            self._scrivi(nome, {"d": uri}, None, "Foto")
        except Conflitto:                                           # esiste già (stessa impronta = stessa foto): va bene così
            pass
        self._mem_togli(nome)

    def _img_scrivi_tanti(self, voci):
        """Tante foto in UN solo salvataggio su GitHub (blob in parallelo, un albero, un commit). Se qualcosa va storto: una alla volta."""
        voci = dict(voci)
        if len(voci) <= 2:
            fatti = []
            for p_, u_ in voci.items():
                try:
                    self._img_scrivi(p_, u_)
                    fatti.append(p_)
                except Exception:
                    pass
            return fatti
        api = f"https://api.github.com/repos/{self.repo}"
        try:
            ramo = self.ramo
            if not ramo:
                r = self.http.get(api, headers=self.intest, timeout=20)
                r.raise_for_status()
                ramo = r.json().get("default_branch") or "main"
            from concurrent.futures import ThreadPoolExecutor

            def _blob(item):
                p_, u_ = item
                rb = self.http.post(f"{api}/git/blobs", headers=self.intest, json={"content": json.dumps(cif_chiudi(p_, {"d": u_}), ensure_ascii=False), "encoding": "utf-8"}, timeout=60)
                rb.raise_for_status()
                return p_, rb.json()["sha"]
            with ThreadPoolExecutor(max_workers=6) as ex:
                blobs = dict(ex.map(_blob, list(voci.items())))
            for _tent in range(4):
                rr = self.http.get(f"{api}/git/ref/heads/{ramo}", headers=self.intest, timeout=20)
                rr.raise_for_status()
                testa = rr.json()["object"]["sha"]
                rc = self.http.get(f"{api}/git/commits/{testa}", headers=self.intest, timeout=20)
                rc.raise_for_status()
                rt = self.http.post(f"{api}/git/trees", headers=self.intest, timeout=60, json={
                    "base_tree": rc.json()["tree"]["sha"], "tree": [{"path": p_, "mode": "100644", "type": "blob", "sha": b_} for p_, b_ in blobs.items()]})
                rt.raise_for_status()
                rn = self.http.post(f"{api}/git/commits", headers=self.intest, timeout=30, json={"message": f"Foto ({len(blobs)})", "tree": rt.json()["sha"], "parents": [testa]})
                rn.raise_for_status()
                ru = self.http.patch(f"{api}/git/refs/heads/{ramo}", headers=self.intest, timeout=30, json={"sha": rn.json()["sha"], "force": False})
                if ru.status_code == 422:                          # qualcuno ha salvato nello stesso istante: riprovo sopra il suo salvataggio
                    time.sleep(0.6 * (_tent + 1))
                    continue
                ru.raise_for_status()
                return list(blobs)
        except Exception:
            pass
        fatti = []
        for p_, u_ in voci.items():
            try:
                self._img_scrivi(p_, u_)
                fatti.append(p_)
            except Exception:
                pass
        return fatti

    def _img_leggi(self, nome):
        try:
            dati, _ = self._leggi(nome)
        except ChiaveDocumentiErrata as e:
            _cif_segnala(nome, e)
            return None
        self._mem_togli(nome)                                       # le foto hanno la loro memoria: non occupano quella dei dati
        return (dati or {}).get("d")

    def _scrivi(self, nome, dati, sha, messaggio):
        corpo = {"message": messaggio or "Aggiornamento dispensa",
                 "content": base64.b64encode(json.dumps(cif_chiudi(nome, dati), ensure_ascii=False).encode("utf-8")).decode()}
        if sha:
            corpo["sha"] = sha
        if self.ramo:
            corpo["branch"] = self.ramo
        r = self.http.put(self._url(nome), headers=self.intest, json=corpo, timeout=30)
        if r.status_code in (409, 422):
            self._mem_togli(nome)
            raise Conflitto()
        r.raise_for_status()
        try:
            nuovo_sha = ((r.json() or {}).get("content") or {}).get("sha")
        except Exception:
            nuovo_sha = None
        self._mem_metti(nome, dati, nuovo_sha)                       # così il ridisegno della pagina non deve rileggere il file

    def modifica(self, nome, fn, messaggio=""):
        for tentativo in range(4):
            m = self._mem_leggi(nome) if tentativo == 0 else None
            if m is not None:
                dati, sha = m                                        # lo so già: parto direttamente dalla scrittura (se è cambiato, GitHub risponde «conflitto» e si rilegge)
            elif tentativo == 0 and nome.startswith("documenti/") and _gh_veloce():
                dati, sha = {}, None                                 # un file di documento è quasi sempre NUOVO: provo a crearlo senza leggere prima
            else:
                dati, sha = self._leggi(nome)
                dati = dati if dati is not None else {}
            dati = _img_risolvi(self, nome, dati)                     # le foto al loro posto, così fn() lavora sui dati di sempre
            fn(dati)
            try:
                self._scrivi(nome, _img_estrai(self, nome, dati), sha, messaggio)
                return dati
            except Conflitto:                    # qualcun altro ha salvato nel frattempo: riprovo
                time.sleep(0.5 * (tentativo + 1))
        raise RuntimeError(t("Non riesco a salvare: troppe modifiche contemporanee. Riprova."))

    def elimina(self, nome, messaggio=""):
        self._mem_togli(nome)
        _, sha = self._leggi(nome)
        if sha is None:
            return
        corpo = {"message": messaggio or "Eliminato", "sha": sha}
        if self.ramo:
            corpo["branch"] = self.ramo
        r = self.http.delete(self._url(nome), headers=self.intest, json=corpo, timeout=30)
        self._mem_togli(nome)
        if r.status_code != 404:
            r.raise_for_status()


def segreto(nome, default=None):
    try:
        return st.secrets[nome]
    except Exception:
        return default


def password_admin():
    p = segreto("admin_password")
    return str(p) if p else ""


def nome_admin():
    return str(segreto("admin_nome", "Amministratore"))


@st.cache_resource
def crea_archivio():
    g = segreto("github")
    if g and g.get("token") and g.get("repo"):
        return ArchivioGitHub(g["token"], g["repo"], g.get("branch"))
    return ArchivioLocale(os.environ.get("DISPENSA_DATI", "dati_locali"))


# L'archivio resta in memoria sul server fra un ridisegno e l'altro, con il codice del momento in cui è nato. Se è nato mentre un nome comune
# era rovinato (10/12/2026: «time» coperto da un altro file), continuerebbe a dare errore anche dopo la correzione, fino al riavvio dell'app.
# Qui si controlla che il suo codice veda i nomi giusti; altrimenti lo si rifà subito con il codice di adesso.
def _archivio_sano(_a):
    try:
        _g = type(_a).__dict__.get("_mem_leggi") or next(v for v in type(_a).__dict__.values() if callable(v) and hasattr(v, "__globals__"))
        _g = _g.__globals__
        return _g.get("time") is time and _g.get("os") is os
    except Exception:
        return True


try:
    if not _archivio_sano(crea_archivio()):
        crea_archivio.clear()
except Exception:
    pass


@st.cache_data(ttl=15, show_spinner=False)
def carica_dati(_archivio, nome):
    return _archivio.leggi(nome)


def salva_file(nome, fn, messaggio):
    """Ogni salvataggio dell'app passa da qui: si vede «Salvo…» finché GitHub non ha risposto (così non si tocca due volte)."""
    try:
        attesa = st.spinner("💾 " + t("Salvo…"))
        attesa.__enter__()
    except Exception:
        attesa = None
    try:
        crea_archivio().modifica(nome, fn, messaggio)
    finally:
        if attesa is not None:
            try:
                attesa.__exit__(None, None, None)
            except Exception:
                pass
    carica_dati.clear()


def percorso_mio():
    """Il file PERSONALE di chi ha fatto l'accesso, anche mentre sta guardando la dispensa di famiglia o quella di un altro.
    Da usare per tutto quello che non è la dispensa (impostazioni, avvisi, ricerca nei documenti, chat…)."""
    s_ = st.session_state.get("sess") or {}
    if s_.get("uid"):
        return f"dispense/{s_['uid']}.json"
    return st.session_state.get("percorso")


def salva(fn, messaggio):
    """Salva nella dispensa della persona che ha fatto l'accesso."""
    salva_file(st.session_state["percorso"], fn, messaggio)


def adesso():
    try:
        return datetime.now(ZoneInfo("Europe/Rome")).replace(tzinfo=None)
    except Exception:
        return datetime.now()


# ---------- password personali ----------
PAROLE = ["mela", "luna", "rosa", "sole", "fiore", "mare", "pino", "nuvola", "vento", "lago", "stella", "fiume",
          "prato", "limone", "arancia", "pera", "fico", "noce", "miele", "pane", "olio", "sale", "riso", "grano",
          "menta", "salvia", "basilico", "timo", "aglio", "cipolla", "carota", "zucca", "pesca", "uva", "melone",
          "fragola", "castagna", "mandorla", "nocciola", "ceci", "fagiolo", "farro", "orzo", "pepe", "zenzero",
          "cannella", "vaniglia", "anice", "bosco", "collina", "valle", "monte", "isola", "spiaggia", "sabbia",
          "roccia", "brezza", "alba", "tramonto", "pioggia", "neve", "ruscello", "campo", "orto", "sentiero", "ponte"]


def normalizza_password(pw):
    return re.sub(r"\s+", "", pw or "").lower()


def hash_password(pw):
    """Impronta della password: salvata al posto della password vera (che non si puo' ricostruire)."""
    chiave = str(segreto("pepper") or (password_admin() + "|dispensa")).encode("utf-8")
    return hmac.new(chiave, normalizza_password(pw).encode("utf-8"), hashlib.sha256).hexdigest()


def genera_password(impronte_esistenti):
    """Es.: Mela-Luna-Pino-4821 (casuale, diversa per ogni persona)."""
    sicuro = random.SystemRandom()
    while True:
        pw = "-".join(p.capitalize() for p in sicuro.sample(PAROLE, 3)) + "-" + str(sicuro.randrange(1000, 10000))
        if hash_password(pw) not in impronte_esistenti:
            return pw


@st.cache_resource
def registro_errori():
    return []


TENTATIVI_PER_TELEFONO, TENTATIVI_IN_TUTTO = 8, 40


def _chiave_tentativi():
    """Chi sta provando: la sessione del browser (l'indirizzo di rete dietro Streamlit Cloud può essere lo stesso per tutti, quindi non lo uso)."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return "s:" + str(get_script_run_ctx().session_id)
    except Exception:
        return "?"


def segna_errore():
    registro_errori().append((time.time(), _chiave_tentativi()))


def troppi_tentativi():
    """Massimo 8 password sbagliate al minuto dallo stesso telefono (così chi sbaglia non blocca gli altri) e 40 in tutta l'app."""
    r = registro_errori()
    ora = time.time()
    r[:] = [x for x in r if isinstance(x, tuple) and ora - x[0] < 60]
    mia = _chiave_tentativi()
    return sum(1 for _t, k in r if k == mia) >= TENTATIVI_PER_TELEFONO or len(r) >= TENTATIVI_IN_TUTTO


# ---------- «Ricordami su questo telefono»: un codice casuale, mai la password nel link ----------
ACCESSI_FILE = "accessi_ricordati.json"
ACCESSI_GIORNI = 180


def _impronta_codice(codice):
    return hashlib.sha256(("vm-codice|" + str(codice)).encode("utf-8")).hexdigest()


def crea_codice_ricordami(accesso):
    """Nuovo codice per questo telefono. Vale finché la password della persona resta la stessa."""
    import secrets as _sec
    codice = "t1." + _sec.token_urlsafe(24)
    voce = {"uid": accesso["uid"], "h": accesso["h"], "creato": adesso().isoformat(timespec="minutes"), "usato": adesso().isoformat(timespec="minutes")}

    def _fn(d, imp=_impronta_codice(codice)):
        t_ = d.setdefault("t", {})
        from datetime import timedelta as _td
        limite = (adesso() - _td(days=ACCESSI_GIORNI)).isoformat(timespec="minutes")
        for k in [k for k, v in t_.items() if str(v.get("usato", "")) < limite]:   # i codici non usati da 6 mesi si buttano
            t_.pop(k, None)
        miei = sorted([k for k, v in t_.items() if v.get("uid") == voce["uid"]], key=lambda k: t_[k].get("usato", ""))
        for k in miei[:-9]:                                       # al massimo 10 telefoni ricordati per persona
            t_.pop(k, None)
        t_[imp] = voce
    salva_file(ACCESSI_FILE, _fn, "Accesso ricordato su un telefono")
    return codice


def accesso_da_codice(codice, utenti):
    """L'accesso legato a un codice «ricordami», oppure None se il codice non vale più (password cambiata, persona bloccata)."""
    if not str(codice or "").startswith("t1."):
        return None
    try:
        voce = (carica_dati(crea_archivio(), ACCESSI_FILE).get("t") or {}).get(_impronta_codice(codice))
    except Exception:
        return None
    if not voce:
        return None
    if voce.get("uid") == "admin":
        pa = password_admin()
        if pa and hmac.compare_digest(voce.get("h", ""), hash_password(pa)):
            acc = {"uid": "admin", "nome": nome_admin(), "admin": True, "h": voce["h"]}
        else:
            return None
    else:
        u = next((x for x in utenti if x.get("id") == voce.get("uid") and x.get("attivo", True) and hmac.compare_digest(x.get("hash", ""), voce.get("h", ""))), None)
        if not u:
            return None
        acc = {"uid": u["id"], "nome": u["nome"], "admin": False, "h": voce["h"]}
    try:                                                          # segna l'uso al massimo una volta al giorno
        if (adesso() - datetime.fromisoformat(voce.get("usato") or "2000-01-01T00:00")).days >= 1:
            imp = _impronta_codice(codice)
            salva_file(ACCESSI_FILE, lambda d: (d.get("t") or {}).get(imp, {}).__setitem__("usato", adesso().isoformat(timespec="minutes")), "Accesso ricordato usato")
    except Exception:
        pass
    return acc


def dimentica_codice(codice):
    if not str(codice or "").startswith("t1."):
        return
    try:
        imp = _impronta_codice(codice)
        salva_file(ACCESSI_FILE, lambda d: (d.get("t") or {}).pop(imp, None), "Accesso ricordato tolto")
    except Exception:
        pass


# ---------- dal 06/12/2026 il codice «ricordami» sta in un COOKIE del browser, non più nell'indirizzo della pagina ----------
# Prima stava nel link (?k=…): chi copiava o condivideva il link (anche col pulsante «Share» di Streamlit) dava l'accesso al proprio account.
# Ora: il telefono tiene il codice in un cookie (vm_k, 180 giorni, Secure, SameSite=Lax); l'indirizzo resta pulito.
# I telefoni ricordati PRIMA (link o icona con ?k=…) entrano come sempre: il codice passa da solo nel cookie e sparisce dall'indirizzo.
RIC_COOKIE = "vm_k"


def codice_ricordato():
    """Il codice «ricordami» di questo telefono: prima dal cookie, poi da questa sessione, infine (telefoni vecchi) dall'indirizzo."""
    if st.session_state.get("_ric_uscito"):                          # dopo «Esci» il cookie di questa sessione non vale più
        return None
    c = None
    try:
        if not os.environ.get("VM_PROVA_SENZA_COOKIE"):         # (solo per le prove: si comporta come Streamlit Cloud)
            c = st.context.cookies.get(RIC_COOKIE)
    except Exception:
        c = None
    return c or st.session_state.get("_ric_k_mem") or st.query_params.get("k")


# Streamlit Community Cloud NON passa i cookie al programma (st.context.cookies è vuoto: li toglie per sicurezza).
# Per questo dal 06/12/2026 il «Ricordami» sul telefono non funzionava online e ogni volta si doveva rifare l'accesso.
# Correzione del 10/12/2026: nella pagina della password, il telefono legge da solo il suo cookie e ricarica la pagina UNA volta
# con il codice nell'indirizzo; l'app entra e toglie subito il codice dall'indirizzo (come già faceva). Al massimo un tentativo
# al minuto per scheda, così non può mai girare in tondo; un codice non più valido viene cancellato dal telefono.
# Correzione del 14/12/2026 (Leo: «facendo swipe si chiude l'app e devo rimettere i dati di accesso»): sul telefono il rientro
# automatico non partiva quasi mai (in accessi_ricordati.json un codice nuovo a ogni accesso, fino a 10 al giorno). Ora il codice
# si tiene in QUATTRO posti del telefono (cookie e memoria locale della pagina e della finestra che la contiene, quella di Streamlit
# Cloud) e basta che ne resti uno. La pagina che si ricarica è quella dell'app stessa (prima era la finestra esterna di Streamlit
# Cloud, che non sempre passava il codice all'app). Al massimo 2 tentativi ogni 10 minuti per scheda: non può mai girare in tondo.
_RIC_LEGGI_JS = ("(function(){try{var c=null,ws=[window];try{if(window.top&&window.top!==window&&window.top.document)ws.push(window.top)}catch(e){}"
                 "for(var i=0;i<ws.length&&!c;i++){var w=ws[i];"
                 "try{var m=w.document.cookie.match(/(?:^|;\\s*)vm_k=([^;]+)/);if(m){var x=decodeURIComponent(m[1]);if(x.indexOf('t1.')===0)c=x}}catch(e){}"
                 "if(!c){try{var y=w.localStorage.getItem('vm_k');if(y&&y.indexOf('t1.')===0)c=y}catch(e){}}}"
                 "if(!c)return;var u=new URL(location.href);if(u.searchParams.get('k'))return;"
                 "var n=Date.now(),L=[];try{L=JSON.parse(sessionStorage.getItem('vm_k_prov')||'[]')}catch(e){}if(!Array.isArray(L))L=[];"
                 "L=L.filter(function(x){return n-x<600000});if(L.length>=2||(L.length&&n-L[L.length-1]<20000))return;"
                 "L.push(n);try{sessionStorage.setItem('vm_k_prov',JSON.stringify(L))}catch(e){}"
                 "u.searchParams.set('k',c);location.replace(u.toString());}catch(e){}})();")


def ricordami_leggi_dal_telefono():
    """Nella pagina della password: se il telefono ha il cookie «ricordami», rientra da solo (vedi sopra)."""
    if st.session_state.get("_ric_uscito") or "_inietta" not in globals():
        return
    try:
        _inietta(_RIC_LEGGI_JS)                                      # noqa: F821
    except Exception:
        pass


def _ric_cookie_js(valore, secondi):
    """Scrive (o, con valore vuoto, cancella) il codice nei quattro posti del telefono e toglie ?k= dall'indirizzo."""
    v = json.dumps(f"{RIC_COOKIE}={valore}; Max-Age={int(secondi)}; Path=/; Secure; SameSite=Lax")
    c = json.dumps(str(valore))
    return ("(function(){var ws=[window];try{if(window.top&&window.top!==window&&window.top.document)ws.push(window.top)}catch(e){}"
            "for(var i=0;i<ws.length;i++){var w=ws[i];try{w.document.cookie=" + v + ";}catch(e){}"
            "try{if(" + c + ")w.localStorage.setItem('vm_k'," + c + ");else w.localStorage.removeItem('vm_k');}catch(e){}"
            "try{var u=new URL(w.location.href);if(u.searchParams.has('k')){u.searchParams.delete('k');w.history.replaceState(w.history.state,'',u.toString());}}catch(e){}}"
            "})();")


def ricorda_su_telefono(codice):
    """Da chiamare dopo crea_codice_ricordami(): il codice va nel cookie (alla prossima pagina disegnata) e mai nell'indirizzo."""
    st.session_state["_ric_k_mem"] = codice
    st.session_state["_ric_k_scrivi"] = codice
    st.session_state.pop("_ric_uscito", None)
    try:
        st.query_params.pop("k", None)
    except Exception:
        pass


def ricordami_scrivi_cookie():
    """Chiamata a ogni pagina disegnata dopo l'accesso: scrive il cookie quando serve (una volta), toglie ?k= dall'indirizzo."""
    ss = st.session_state
    da_url = st.query_params.get("k")
    if da_url and str(da_url).startswith("t1.") and not ss.get("_ric_k_scrivi") and ss.get("sess", {}).get("uid") not in (None, "prova"):
        ss["_ric_k_scrivi"] = da_url                                 # telefono ricordato col vecchio link: il codice passa nel cookie
        ss["_ric_k_mem"] = da_url
    try:
        nel_cookie = st.context.cookies.get(RIC_COOKIE)
    except Exception:
        nel_cookie = None
    if not ss.get("_ric_prov_pulito") and "_inietta" in globals():   # entrati: il prossimo rientro automatico può ripartire subito
        ss["_ric_prov_pulito"] = True
        try:
            _inietta("try{sessionStorage.removeItem('vm_k_prov')}catch(e){}try{window.top.sessionStorage.removeItem('vm_k_prov')}catch(e){}")   # noqa: F821
        except Exception:
            pass
    cod = ss.get("_ric_k_scrivi") or ss.get("_ric_k_mem")
    if not cod and ss.get("sess", {}).get("uid") not in (None, "prova"):
        cod = nel_cookie if str(nel_cookie or "").startswith("t1.") else None
    # Una volta per sessione si riscrive SEMPRE (prima solo se mancava nel cookie, ma online il programma il cookie non lo vede):
    # così il codice torna anche nei posti dove mancava (es. memoria locale, per i telefoni ricordati prima del 14/12/2026).
    if cod and ss.get("_ric_k_scritto") != cod and "_inietta" in globals():
        ss["_ric_k_scritto"] = cod
        try:
            _inietta(_ric_cookie_js(cod, ACCESSI_GIORNI * 86400))   # noqa: F821
        except Exception:
            ss.pop("_ric_k_scritto", None)
    if da_url:
        try:
            st.query_params.pop("k", None)                          # l'indirizzo non porta mai il codice
        except Exception:
            pass


def dimentica_su_telefono():
    """«Esci»: questo telefono non è più ricordato (cookie cancellato, niente codice nell'indirizzo)."""
    for k in ("_ric_k_mem", "_ric_k_scrivi", "_ric_k_scritto"):
        st.session_state.pop(k, None)
    st.session_state["_ric_k_cancella"] = True
    st.session_state["_ric_uscito"] = True
    try:
        st.query_params.pop("k", None)
    except Exception:
        pass


def ricordami_cancella_cookie():
    """Chiamata nella pagina della password: se si è appena usciti, cancella il cookie del telefono."""
    if st.session_state.pop("_ric_k_cancella", False) and "_inietta" in globals():
        try:
            _inietta(_ric_cookie_js("", 0))                         # noqa: F821
        except Exception:
            pass


def cerca_accesso(pw, utenti):
    h = hash_password(pw)
    pa = password_admin()
    if pa and hmac.compare_digest(h, hash_password(pa)):
        return {"uid": "admin", "nome": nome_admin(), "admin": True, "h": h}
    for u in utenti:
        if u.get("attivo", True) and hmac.compare_digest(u.get("hash", ""), h):
            return {"uid": u["id"], "nome": u["nome"], "admin": False, "h": h}
    return None


def sessione_valida(sess, utenti):
    """Controlla ad ogni azione che la password non sia stata cambiata o bloccata."""
    if sess.get("uid") == "prova":
        return True
    if sess.get("admin"):
        pa = password_admin()
        return bool(pa) and hmac.compare_digest(sess["h"], hash_password(pa))
    return any(u["id"] == sess["uid"] and u.get("attivo", True) and hmac.compare_digest(u.get("hash", ""), sess["h"])
               for u in utenti)


def registra_accesso(uid, utenti):
    """Annota l'ultimo accesso (al massimo una volta ogni 6 ore, per non fare salvataggi inutili)."""
    u = next((x for x in utenti if x["id"] == uid), None)
    if not u:
        return
    try:
        if u.get("ultimo_accesso") and (adesso() - datetime.fromisoformat(u["ultimo_accesso"])).total_seconds() < 6 * 3600:
            return
    except ValueError:
        pass

    def segna(d):
        for x in d.get("utenti", []):
            if x["id"] == uid:
                x["ultimo_accesso"] = adesso().isoformat(timespec="minutes")
    try:
        salva_file("utenti.json", segna, "Accesso")
    except Exception:
        pass


def applica_modifiche(d, modificata):
    """Applica alla dispensa le modifiche fatte nella tabella 'Gestisci'."""
    nuovi = []
    for r in d.get("articoli", []):
        if r["id"] not in modificata.index:
            nuovi.append(r)
            continue
        m = modificata.loc[r["id"]]
        if bool(m["🗑️"]):
            continue
        r["nome"] = str(m["Prodotto"]).strip() or r.get("nome", "")
        r["quantita"] = float(m["Unità"])
        r["formato_valore"] = float(m["Contenuto"]) if m["Contenuto"] else None
        r["formato_unita"] = m["Misura"] if m["Contenuto"] else None
        r["scadenza"] = pd.to_datetime(m["Scadenza"]).date().isoformat() if pd.notna(m["Scadenza"]) else None
        r["note"] = "" if pd.isna(m["Note"]) else str(m["Note"])
        if r["quantita"] > 0:
            nuovi.append(r)           # 0 unità = finito: lo tolgo dalla dispensa
    d["articoli"] = nuovi


# =====================================================================
# PARTE 3 - GRAFICA (HTML e colori)
# =====================================================================
CSS = """
<style>
.hero{background:linear-gradient(135deg,#1b5e20 0%,#00897b 55%,#0288d1 100%);color:#fff;padding:22px 26px;
 border-radius:22px;margin-bottom:14px;box-shadow:0 10px 30px rgba(0,0,0,.15)}
.hero h1{margin:0;font-size:1.9rem;color:#fff;padding:0}
.hero p{margin:4px 0 0;opacity:.92}
.avviso{border-radius:16px;padding:14px 18px;margin:10px 0;border-left:8px solid;box-shadow:0 4px 14px rgba(0,0,0,.08)}
.avviso h3{margin:0 0 4px 0;font-size:1.08rem;padding:0}
.avviso .tot{font-weight:700;margin-bottom:4px}
.avviso ul{margin:6px 0 0 0;padding-left:20px}
.avviso.rosso{background:#ffebee;border-color:#d32f2f;color:#7f0000}
.avviso.arancione{background:#fff3e0;border-color:#ef6c00;color:#6a3100}
.avviso.scaduto{background:#efebe9;border-color:#4e342e;color:#2b1b17}
.griglia{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:16px;margin-top:8px}
.scheda{background:var(--secondary-background-color,#fff);color:var(--text-color,#222);border-radius:20px;
 overflow:hidden;box-shadow:0 6px 20px rgba(0,0,0,.12);border-top:8px solid var(--c);display:flex;flex-direction:column}
.scheda .foto{height:150px;display:flex;align-items:center;justify-content:center;background:#fff;font-size:64px}
.scheda .foto img{max-height:140px;max-width:92%;object-fit:contain}
.scheda .corpo{padding:12px 14px 16px 14px;display:flex;flex-direction:column;gap:6px}
.scheda .nome{font-weight:700;font-size:1.05rem;line-height:1.2}
.scheda .marca{opacity:.65;font-size:.85rem;margin-top:-4px}
.scheda .quantita{font-size:.95rem}
.scadenza{display:inline-block;color:#fff;background:var(--c);border-radius:999px;padding:4px 12px;font-size:.85rem;font-weight:600;width:fit-content}
.data{font-size:.8rem;opacity:.7}
.badge{display:inline-block;border-radius:999px;padding:2px 9px;font-size:.75rem;margin:2px 3px 0 0;
 background:rgba(128,128,128,.18)}
.badge.pericolo{background:#d32f2f;color:#fff;font-weight:700}
.badge.attenzione{background:#fbc02d;color:#3b2d00;font-weight:700}
.badge.bene{background:#2e7d32;color:#fff}
.nota{opacity:.7;font-size:.8rem}
</style>
"""


def foto_html(r):
    src = src_sicuro(r.get("immagine") or "")
    return f"<img src='{html.escape(src, quote=True)}' alt=''>" if src else "🥫"


def badge_allergeni(r, mie):
    pezzi = []
    allergeni, tracce = r.get("allergeni") or [], r.get("tracce") or []
    if not r.get("allergeni_noti") and not allergeni:
        pezzi.append(f"<span class='badge'>❔ {t('Allergeni non verificati')}</span>")
    for a in allergeni:
        classe = "pericolo" if a in mie else ""
        icona = f"⚠️ {t('Contiene')} " if a in mie else ""
        pezzi.append(f"<span class='badge {classe}'>{icona}{html.escape(t_all(a))}</span>")
    for a in tracce:
        classe = "attenzione" if a in mie else ""
        pezzi.append(f"<span class='badge {classe}'>{t('tracce di')} {html.escape(t_all(a))}</span>")
    if r.get("senza_glutine"):
        pezzi.append(f"<span class='badge bene'>🌾 {t('Senza glutine')}</span>")
    return "".join(pezzi)


def scheda_html(r, data_oggi, mie):
    stato, giorni = stato_scadenza(r.get("scadenza"), data_oggi)
    colore = COLORI[stato]
    marca = f"<div class='marca'>{html.escape(r['marca'])}</div>" if r.get("marca") else ""
    data = f"<div class='data'>{data_it(r['scadenza'])}</div>" if r.get("scadenza") else ""
    nota = f"<div class='nota'>📝 {html.escape(r['note'])}</div>" if r.get("note") else ""
    return (f"<div class='scheda' style='--c:{colore}'><div class='foto'>{foto_html(r)}</div>"
            f"<div class='corpo'><div class='nome'>{html.escape(r.get('nome', ''))}</div>{marca}"
            f"<div class='quantita'>📦 {html.escape(descrivi([r]))}</div>"
            f"<span class='scadenza'>{ICONE[stato]} {testo_giorni(stato, giorni)}</span>{data}"
            f"<div>{badge_allergeni(r, mie)}</div>{nota}</div></div>")


def avviso_html(titolo, classe, righe, data_oggi):
    voci = "".join(
        f"<li><b>{html.escape(r.get('nome', ''))}</b>: {html.escape(descrivi([r]))} "
        f"· {t('scade il')} {data_it(r['scadenza'])} ({testo_giorni(*stato_scadenza(r['scadenza'], data_oggi))})</li>"
        for r in righe)
    return (f"<div class='avviso {classe}'><h3>{titolo}</h3>"
            f"<div class='tot'>{t('In totale:')} {html.escape(descrivi(righe))}</div><ul>{voci}</ul></div>")


GRADO_COLORI = {"a": "#038141", "b": "#85bb2f", "c": "#fecb02", "d": "#ee8100", "e": "#e63e11"}


def badge_grado(nome, grado):
    if not grado:
        return ""
    testo = "#3b2d00" if grado == "c" else "#fff"
    return (f"<span class='badge' style='background:{GRADO_COLORI[grado]};color:{testo};font-weight:700'>"
            f"{html.escape(nome)} {grado.upper()}</span>")


def sino(v):
    return {"si": t("Sì"), "no": t("No")}.get(v, t("Non noto"))


def mostra_scheda(p, mie, mostra_link=True):
    """Pannello con le informazioni di un prodotto: valori nutrizionali, ingredienti, prezzi e collegamenti online."""
    extra = p.get("extra") or {}
    c1, c2 = st.columns([1, 3])
    src = src_sicuro(p.get("immagine") or "")
    if src:
        c1.image(src, width=110)
    c2.markdown(f"**{p.get('nome', '')}**" + (f" · {p['marca']}" if p.get("marca") else ""))
    c2.caption(descrivi([p]) if p.get("quantita") else "")
    gradi = badge_grado("Nutri-Score", extra.get("nutriscore")) + badge_grado("Eco-Score", extra.get("ecoscore"))
    if extra.get("nova"):
        gradi += f"<span class='badge'>NOVA {extra['nova']}</span>"
    st.markdown(gradi + badge_allergeni(p, mie), unsafe_allow_html=True)

    n = extra.get("nutrienti") or {}
    if n:
        voci = [("energia_kcal", "Energia (kcal)"), ("grassi", "Grassi (g)"), ("saturi", "di cui saturi (g)"),
                ("carboidrati", "Carboidrati (g)"), ("zuccheri", "di cui zuccheri (g)"), ("fibre", "Fibre (g)"),
                ("proteine", "Proteine (g)"), ("sale", "Sale (g)")]
        st.dataframe(pd.DataFrame([{t("Valori nutrizionali"): t(nome), t("Per 100 g"): fmt_num(n[k])}
                                   for k, nome in voci if k in n]), hide_index=True)
    else:
        st.caption(t("Nessun dato nutrizionale disponibile."))

    righe = []
    categoria = p.get("categoria") or ""
    if categoria:
        righe.append(f"**{t('Categoria')}:** {categoria}")
    if any(extra.get(k, "?") != "?" for k in ("vegano", "vegetariano", "olio_palma")):
        righe.append(f"**{t('Vegano')}:** {sino(extra.get('vegano'))} · **{t('Vegetariano')}:** "
                     f"{sino(extra.get('vegetariano'))} · **{t('Olio di palma')}:** {sino(extra.get('olio_palma'))}")
    if extra.get("origine"):
        righe.append(f"**{t('Provenienza')}:** {extra['origine']}")
    if extra.get("paesi"):
        righe.append(f"**{t('Venduto in')}:** {extra['paesi']}")
    if extra.get("additivi") is not None:
        righe.append(f"**{t('Additivi')}:** {extra['additivi']}")
    if p.get("ingredienti"):
        righe.append(f"**{t('Ingredienti')}:** {p['ingredienti']}")
    if righe:
        st.markdown("\n\n".join(righe))

    if mostra_link:
        if p.get("barcode"):
            prezzi = cerca_prezzi(p["barcode"])
            if prezzi:
                st.markdown(f"**💶 {t('Prezzi segnalati dalla community (Open Prices)')}**")
                for z in prezzi:
                    importo = f"{z['prezzo']:.2f}" if lingua() == "en" else f"{z['prezzo']:.2f}".replace(".", ",")
                    st.write(f"{importo} {z['valuta']} · {z['negozio'] or '—'} · {z['data']}")
            else:
                st.caption(t("Nessun prezzo segnalato."))
        st.markdown(f"**🔗 {t('Cerca online')}**")
        colonne = st.columns(2)
        for i, (etichetta, url) in enumerate(link_online(p.get("nome", ""), p.get("marca", ""), p.get("barcode", ""),
                                                           p.get("immagine", ""))):
            colonne[i % 2].link_button(etichetta, url, width="stretch")
        st.caption(t("I collegamenti aprono siti esterni: prezzi e recensioni non sono verificati da questa app."))


# >>> FINE PARTE 2 di 4: adesso incolla la PARTE 3 qui sotto <<<
