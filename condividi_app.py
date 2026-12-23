# -*- coding: utf-8 -*-
"""CONDIVIDI VITAMEMO (richiesta di Leo, 23/12/2026): un pulsante che pulsa di luce, con il simbolo e la scritta «SHARE», in alto a destra sulla schermata iniziale.
Si tocca e si apre una finestra con: WhatsApp, Facebook, Email, Telegram, X e «Copia il link».
• Si condivide solo l'indirizzo dell'app (CDV_LINK): MAI l'indirizzo della pagina aperta, che può contenere dati della sessione.
• Facebook accetta soltanto il link (il testo lo scrive la persona); gli altri ricevono anche due righe di invito nella lingua scelta.
• Il punto in cui sta il pulsante è CDV_ZONA, nei pixel dell'immagine della Home (720×1280): centro x, centro y, larghezza, altezza. Sporge un po' sopra il bordo dell'immagine.
Lo disegna vm_schermata_home (vitamemo.py). Se questo file manca, la Home resta com'era. Prefisso dei nomi: cdv_ / CDV_.
Icone dei servizi: Simple Icons (CC0)."""
import html as _cdv_html
from urllib.parse import quote as _cdv_q

import streamlit as st

CDV_LINK = "https://appdispensapy-dnm9nfxduk9xb889put5xh.streamlit.app/"
CDV_ZONA = (616, 14, 184, 60)
CDV_SCRITTA = "SHARE"                       # uguale in tutte le lingue (Leo, 23/12/2026: «una scritta comprensibile a livello internazionale»)

# titolo, spiegazione, email, copia, copiato, nota Facebook, oggetto dell'email, testo dell'invito
CDV_TESTI = {
    "it": ("Condividi VitaMemo", "Scegli come mandare il link a chi vuoi.", "Email", "Copia il link", "Link copiato", "Su Facebook parte solo il link: il testo lo scrivi tu.",
           "Ti consiglio VitaMemo", "Ti consiglio VitaMemo: tiene in ordine documenti, salute, spesa, casa e scadenze, e ti avvisa in tempo. Provala qui:"),
    "en": ("Share VitaMemo", "Choose how to send the link.", "Email", "Copy the link", "Link copied", "Facebook only takes the link: you write the text yourself.",
           "I recommend VitaMemo", "I recommend VitaMemo: it keeps documents, health, shopping, home and deadlines in order, and reminds you in time. Try it here:"),
    "es": ("Comparte VitaMemo", "Elige cómo enviar el enlace a quien quieras.", "Correo", "Copiar el enlace", "Enlace copiado", "En Facebook solo se envía el enlace: el texto lo escribes tú.",
           "Te recomiendo VitaMemo", "Te recomiendo VitaMemo: mantiene en orden documentos, salud, compras, casa y vencimientos, y te avisa a tiempo. Pruébala aquí:"),
    "fr": ("Partager VitaMemo", "Choisis comment envoyer le lien.", "E-mail", "Copier le lien", "Lien copié", "Sur Facebook, seul le lien est envoyé : tu écris le texte.",
           "Je te conseille VitaMemo", "Je te conseille VitaMemo : elle garde en ordre documents, santé, courses, maison et échéances, et te prévient à temps. Essaie-la ici :"),
    "de": ("VitaMemo teilen", "Wähle, wie du den Link senden möchtest.", "E-Mail", "Link kopieren", "Link kopiert", "Facebook übernimmt nur den Link: Den Text schreibst du selbst.",
           "Ich empfehle dir VitaMemo", "Ich empfehle dir VitaMemo: Dokumente, Gesundheit, Einkauf, Zuhause und Fristen bleiben in Ordnung, und du wirst rechtzeitig erinnert. Probier es hier aus:"),
    "pt": ("Partilhar o VitaMemo", "Escolha como enviar o link.", "Email", "Copiar o link", "Link copiado", "No Facebook segue só o link: o texto é escrito por si.",
           "Recomendo o VitaMemo", "Recomendo o VitaMemo: mantém em ordem documentos, saúde, compras, casa e prazos, e avisa a tempo. Experimente aqui:"),
    "ro": ("Distribuie VitaMemo", "Alege cum trimiți linkul.", "E-mail", "Copiază linkul", "Link copiat", "Pe Facebook se trimite doar linkul: textul îl scrii tu.",
           "Îți recomand VitaMemo", "Îți recomand VitaMemo: ține în ordine documentele, sănătatea, cumpărăturile, casa și termenele și te anunță la timp. Încearc-o aici:"),
    "ar": ("شارك VitaMemo", "اختر كيف ترسل الرابط.", "البريد الإلكتروني", "انسخ الرابط", "تم نسخ الرابط", "على فيسبوك يُرسل الرابط فقط: النص تكتبه أنت.",
           "أنصحك بتطبيق VitaMemo", "أنصحك بتطبيق VitaMemo: يرتب المستندات والصحة والمشتريات والمنزل والمواعيد، وينبهك في الوقت المناسب. جرّبه هنا:"),
}

_CDV_ICONE = {
    "whatsapp": "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z",
    "facebook": "M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z",
    "telegram": "M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z",
    "x": "M14.234 10.162 22.977 0h-2.072l-7.591 8.824L7.251 0H.258l9.168 13.343L.258 24H2.33l8.016-9.318L16.749 24h6.993zm-2.837 3.299-.929-1.329L3.076 1.56h3.182l5.965 8.532.929 1.329 7.754 11.09h-3.182z",
    "email": "M2 4h20a1 1 0 0 1 1 1v.8l-11 7-11-7V5a1 1 0 0 1 1-1zm-1 4.2 11 7 11-7V19a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1z",
    "copia": "M8 1h12a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2h-2v-2h2V3H8v2H6V3a2 2 0 0 1 2-2zM4 7h10a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2z",
    "condividi": "M18 16.1a3 3 0 0 0-2 .8l-7.1-4.15a3.3 3.3 0 0 0 0-1.4l7.05-4.11A3 3 0 1 0 15 5c0 .24.04.47.09.7L8.04 9.81a3 3 0 1 0 0 4.38l7.12 4.16a2.8 2.8 0 0 0-.08.65A2.92 2.92 0 1 0 18 16.1z",
}
_CDV_COLORI = {"whatsapp": "#128c4a", "facebook": "#1877f2", "email": "#c5392b", "telegram": "#1c86c0", "x": "#000000"}


def _cdv_lg():
    lg = st.session_state.get("lang", "it")
    return lg if lg in CDV_TESTI else "it"


def _cdv_svg(nome):
    """L'icona bianca come indirizzo «data:» da usare negli stili e nelle immagini."""
    return "data:image/svg+xml," + _cdv_q(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path fill='#fff' d='{_CDV_ICONE[nome]}'/></svg>", safe="")


def cdv_collegamenti(lg="it"):
    """[(codice, nome, indirizzo)] dei cinque servizi, con il link e l'invito nella lingua."""
    tt = CDV_TESTI.get(lg) or CDV_TESTI["it"]
    q = lambda x: _cdv_q(x, safe="")
    return [
        ("whatsapp", "WhatsApp", "https://wa.me/?text=" + q(tt[7] + "\n" + CDV_LINK)),
        ("facebook", "Facebook", "https://www.facebook.com/sharer/sharer.php?u=" + q(CDV_LINK)),
        ("email", tt[2], "mailto:?subject=" + q(tt[6]) + "&body=" + q(tt[7] + "\r\n" + CDV_LINK)),
        ("telegram", "Telegram", "https://t.me/share/url?url=" + q(CDV_LINK) + "&text=" + q(tt[7])),
        ("x", "X", "https://x.com/intent/tweet?text=" + q(tt[7]) + "&url=" + q(CDV_LINK)),
    ]


# «Copia il link»: lo script sta nella pagina principale. Se il telefono non lascia usare gli appunti (l'app online è dentro una cornice), si copia col metodo vecchio.
_CDV_JS = r"""(function(){
if(window.__cdvOK)return;window.__cdvOK=1;
function vecchio(b,t){var ok=false,l=b.parentNode.querySelector('.cdv-l'),s=window.getSelection();
 function su(e){e.clipboardData.setData('text/plain',t);e.preventDefault();e.stopImmediatePropagation();ok=true}
 if(l){var r=document.createRange();r.selectNodeContents(l);s.removeAllRanges();s.addRange(r)}
 window.addEventListener('copy',su,true);try{document.execCommand('copy')}catch(e){}window.removeEventListener('copy',su,true);s.removeAllRanges();return ok}
function fatto(b){b.classList.add('cdv-ok');clearTimeout(b.__t);b.__t=setTimeout(function(){b.classList.remove('cdv-ok')},2600);}
function copia(b){var t='__LINK__';
 if(vecchio(b,t)){fatto(b);return;}
 try{navigator.clipboard.writeText(t).then(function(){fatto(b)},function(){})}catch(e){}}
function tasto(e){return e.target&&e.target.closest?e.target.closest('.cdv-copia'):null}
document.addEventListener('click',function(e){var b=tasto(e);if(b){e.preventDefault();copia(b)}},true);
document.addEventListener('keydown',function(e){var b=tasto(e);if(b&&(e.key==='Enter'||e.key===' ')){e.preventDefault();copia(b)}},true);
})();"""

_CDV_CSS_FINESTRA = ("<style>.cdv-g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:4px 0 12px}"
                     ".cdv-g a,.cdv-copia{display:flex;align-items:center;gap:10px;min-height:58px;padding:8px 12px;box-sizing:border-box;border-radius:16px;cursor:pointer;"
                     "color:#fff !important;font-weight:800;font-size:1.05rem;line-height:1.15;text-decoration:none !important;border:1px solid rgba(255,255,255,.35)}"
                     ".cdv-g img,.cdv-copia img{width:26px !important;height:26px !important;flex:none;margin:0 !important;border-radius:0 !important}"
                     ".cdv-g a:last-child{grid-column:1/-1;justify-content:center}.cdv-g a:active,.cdv-copia:active{transform:scale(.97)}"
                     ".cdv-g a:focus-visible,.cdv-copia:focus-visible{outline:3px solid #fff;outline-offset:2px}"
                     ".cdv-copia{justify-content:center;background:linear-gradient(135deg,#0b4fb3,#0a7ea8)}"
                     ".cdv-copia .cdv-si{display:none}.cdv-copia.cdv-ok .cdv-no{display:none}.cdv-copia.cdv-ok .cdv-si{display:inline}.cdv-copia.cdv-ok{background:#0b7a3e}"
                     ".cdv-l{margin:10px 0 0;padding:9px 12px;border-radius:12px;background:rgba(255,255,255,.08);font-size:.86rem;word-break:break-all;user-select:all;-webkit-user-select:all;direction:ltr;text-align:left}"
                     ".cdv-n{font-size:.86rem;opacity:.8;margin-top:10px}</style>")


def _cdv_contenuto():
    lg = _cdv_lg()
    tt = [_cdv_html.escape(x) for x in CDV_TESTI[lg]]
    voci = "".join(f"<a href='{_cdv_html.escape(url, quote=True)}' target='_blank' rel='noopener noreferrer' style='background:{_CDV_COLORI[k]}'>"
                   f"<img src='{_cdv_svg(k)}' alt=''><span>{_cdv_html.escape(nome)}</span></a>" for k, nome, url in cdv_collegamenti(lg))
    st.markdown(_CDV_CSS_FINESTRA + f"<div{' dir=rtl' if lg == 'ar' else ''}><p>{tt[1]}</p><div class='cdv-g'>{voci}</div>"
                f"<div class='cdv-copia' role='button' tabindex='0'><img src='{_cdv_svg('copia')}' alt=''><span class='cdv-no'>{tt[3]}</span><span class='cdv-si'>✅ {tt[4]}</span></div>"
                f"<div class='cdv-l'>{CDV_LINK}</div><div class='cdv-n'>{tt[5]}</div></div>", unsafe_allow_html=True)
    if "_inietta" in globals():
        _inietta(_CDV_JS.replace("__LINK__", CDV_LINK))


def cdv_dialogo():
    st.dialog("💫 " + CDV_TESTI[_cdv_lg()][0])(_cdv_contenuto)()


def _cdv_css():
    x, y, w, h = CDV_ZONA
    k = "html body .st-key-vm_home.st-key-vm_home .st-key-cdv_home.st-key-cdv_home"
    return ("<style>html body .st-key-vm_home.st-key-vm_home{overflow:visible !important}.st-key-vm_home .vm-scena{border-radius:22px}"
            # la fascia trasparente di Streamlit in cima copre il pulsante e si prende i tocchi: qui passano, tranne che sui suoi bottoni (Menu…)
            "[data-testid='stHeader'],[data-testid='stHeader'] div{pointer-events:none !important}[data-testid='stHeader'] :is(button,a,[role='button'],button *,a *){pointer-events:auto !important}"      # il pulsante e la sua luce possono uscire dal bordo
            + k + "{position:absolute !important;z-index:4;margin:0 !important;padding:0 !important;min-width:0 !important;"
            f"left:{(x - w / 2) / 7.2:.3f}% !important;top:{(y - h / 2) / 12.8:.3f}% !important;width:{w / 7.2:.3f}% !important;height:{h / 12.8:.3f}% !important}}"
            + k + " .stButton{width:100% !important;height:100% !important;margin:0 !important}"
            + k + " button{position:absolute !important;inset:0 !important;width:100% !important;height:100% !important;min-height:0 !important;padding:0 !important;margin:0 !important;"
            "border:2px solid #e6f9ff !important;border-radius:999px !important;color:transparent !important;cursor:pointer;-webkit-tap-highlight-color:transparent;"
            f"background:url(\"{_cdv_svg('condividi')}\") 9% 50%/auto 62% no-repeat,linear-gradient(180deg,#1b86d8 0,#0d5fb8 50%,#0a3f9e 100%) !important;"
            "animation:cdv-luce 1.8s ease-in-out infinite}"
            + k + " button::before{content:'';position:absolute;inset:-9px -6px;border-radius:999px}"          # la zona da toccare è più larga del disegno
            + k + f" button::after{{content:'{CDV_SCRITTA}';position:absolute;inset:0 9% 0 30%;display:flex;align-items:center;justify-content:center;pointer-events:none;"
            "color:#fff;font:900 4cqw/1 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;letter-spacing:.04em;direction:ltr}"
            + k + " button *{font-size:0 !important;color:transparent !important}"
            + k + " button:active{transform:scale(.92);animation:none}"
            + k + " button:focus-visible{outline:3px solid #fff !important;outline-offset:3px}"
            # l'onda di luce che si allarga dal bordo e svanisce
            + k + "::after{content:'';position:absolute;inset:0;border-radius:999px;pointer-events:none;border:2px solid rgba(120,225,255,.95);animation:cdv-onda 1.8s ease-out infinite}"
            "@keyframes cdv-luce{0%,100%{box-shadow:0 0 6px 1px rgba(90,210,255,.6);filter:brightness(1)}50%{box-shadow:0 0 20px 7px rgba(110,225,255,.95);filter:brightness(1.3)}}"
            "@keyframes cdv-onda{0%{transform:scale(1);opacity:.9}100%{transform:scale(1.22,1.7);opacity:0}}"
            "@media (prefers-reduced-motion:reduce){" + k + " button," + k + "::after{animation:none !important}" + k + " button{box-shadow:0 0 14px 4px rgba(110,225,255,.8) !important}}</style>")


def cdv_pulsante_home():
    """Disegna il pulsante dentro l'immagine della Home. Restituisce True se è stato toccato: la finestra si apre dopo, fuori dall'immagine."""
    st.markdown(_cdv_css(), unsafe_allow_html=True)
    return st.button("Share · " + CDV_TESTI[_cdv_lg()][0], key="cdv_home")
