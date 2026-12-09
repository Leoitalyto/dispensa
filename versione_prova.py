# ---------------------------------------------------------------------------------------------------------------------
# VERSIONE DI PROVA — attiva SOLO se nei Secrets dell'app c'è:   versione_prova = true
# Nella versione vera (senza quella riga) questo file non fa NULLA.
# Nella versione di prova:
#   • una striscia arancione in cima ricorda sempre che è la PROVA (e che i dati sono una copia separata);
#   • email, messaggi Telegram e comandi al termostato e alle prese NON partono davvero: l'app dice cosa avrebbe fatto.
# Così si può provare tutto senza paura: non arriva niente a nessuno e il riscaldamento di casa non cambia.
# ---------------------------------------------------------------------------------------------------------------------

def vp_attiva():
    try:
        v = segreto("versione_prova")
    except Exception:
        return False
    return str(v).strip().lower() in ("true", "1", "si", "sì", "yes")


if vp_attiva():
    _VP_AVVISO = "Versione di prova: non è partito niente."

    def _vp_finto(nome):
        def _f(*a, **k):
            try:
                st.toast("🧪 " + t(_VP_AVVISO) + " (" + t(nome) + ")")
            except Exception:
                pass
            return True
        return _f

    if "inv_invia_email" in globals() and "_vp_email_vera" not in globals():
        _vp_email_vera = inv_invia_email

        def inv_invia_email(*a, **k):
            _vp_finto("email")()
            return True, ""

    if "inv_invia_telegram" in globals() and "_vp_telegram_vero" not in globals():
        _vp_telegram_vero = inv_invia_telegram

        def inv_invia_telegram(*a, **k):
            _vp_finto("Telegram")()
            return True, ""

    if "dm_tuya_comando" in globals() and "_vp_tuya_vero" not in globals():
        _vp_tuya_vero = dm_tuya_comando
        dm_tuya_comando = _vp_finto("comando alla presa")

    if "dm_sm_imposta" in globals() and "_vp_smarther_vero" not in globals():
        _vp_smarther_vero = dm_sm_imposta
        dm_sm_imposta = _vp_finto("comando al termostato")

    _ramo = ""
    try:
        _ramo = str((segreto("github") or {}).get("branch") or "")
    except Exception:
        pass
    _vp_dati_ok = bool(_ramo) and _ramo != "main"
    st.markdown(
        "<div style='position:fixed;top:0;left:0;right:0;z-index:999999;background:#ff9800;color:#1a1a1a;"
        "font-weight:700;text-align:center;padding:4px 8px;font-size:15px;line-height:1.3'>"
        + ("🧪 " + t("VERSIONE DI PROVA · dati separati, i tuoi dati veri non vengono toccati") if _vp_dati_ok else
           "⚠️ " + t("VERSIONE DI PROVA SENZA DATI SEPARATI: nei Secrets manca branch = \"prova-ux\". Non salvare niente!"))
        + "</div>", unsafe_allow_html=True)
