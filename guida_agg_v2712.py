# -*- coding: utf-8 -*-
# Guida e novità del 27/12/2026: il pannello «Avvisi» in Utilità (avvisi_pannello.py). Per lingua: titolo, testo, parole per la ricerca, novità, dove.
_V2712 = {
    "it": ("🔔 Scegliere quali avvisi ricevere", "Apri **Utilità → Avvisi** e tocca **🔔 Scegli quali avvisi ricevere**.\n1. **Che cosa ricevo**: per ogni avviso tocca **Telegram**, **Email** o **WhatsApp** per accenderlo o spegnerlo. Si salva da solo. Dentro l'app gli avvisi si vedono sempre.\n2. **Da dove arrivano** (solo chi gestisce l'app): ogni avviso lo manda **Google**, puntuale, o **GitHub**, che può arrivare più tardi. Puoi spostarli quando vuoi.\n3. **Consumi** (solo chi gestisce l'app): quanto stai usando dei due servizi gratuiti.",
           "avvisi notifiche messaggi canali telegram email whatsapp spegnere accendere google github consumi crediti gratis", "Il pannello degli avvisi", "Utilità → Avvisi"),
    "en": ("🔔 Choosing which alerts you receive", "Open **Utilità → Avvisi** and tap **🔔 Scegli quali avvisi ricevere**. For each alert tap **Telegram**, **Email** or **WhatsApp** to turn it on or off: it saves by itself. Inside the app alerts are always visible. Whoever manages the app can also choose whether each alert is sent by **Google** (on time) or **GitHub** (may be late) and see how much of the free services is used.",
           "alerts notifications messages channels telegram email whatsapp turn off google github usage free", "The alerts panel", "Utilità → Avvisi"),
    "es": ("🔔 Elegir qué avisos recibir", "Abre **Utilità → Avvisi** y toca **🔔 Scegli quali avvisi ricevere**. En cada aviso toca **Telegram**, **Email** o **WhatsApp** para encenderlo o apagarlo: se guarda solo. Dentro de la app los avisos se ven siempre. Quien gestiona la app puede elegir además si cada aviso lo envía **Google** (puntual) o **GitHub** (puede llegar tarde) y ver cuánto se usa de los servicios gratuitos.",
           "avisos notificaciones mensajes canales telegram email whatsapp apagar google github consumo gratis", "El panel de avisos", "Utilità → Avvisi"),
    "fr": ("🔔 Choisir les alertes à recevoir", "Ouvre **Utilità → Avvisi** et touche **🔔 Scegli quali avvisi ricevere**. Pour chaque alerte touche **Telegram**, **Email** ou **WhatsApp** pour l'activer ou la couper : c'est enregistré tout seul. Dans l'application les alertes restent toujours visibles. La personne qui gère l'application peut aussi choisir si chaque alerte part de **Google** (à l'heure) ou de **GitHub** (parfois en retard) et voir ce qui est utilisé des services gratuits.",
           "alertes notifications messages canaux telegram email whatsapp couper google github consommation gratuit", "Le panneau des alertes", "Utilità → Avvisi"),
    "de": ("🔔 Auswählen, welche Hinweise du bekommst", "Öffne **Utilità → Avvisi** und tippe auf **🔔 Scegli quali avvisi ricevere**. Tippe bei jedem Hinweis auf **Telegram**, **Email** oder **WhatsApp**, um ihn ein- oder auszuschalten: Es wird automatisch gespeichert. In der App sind die Hinweise immer sichtbar. Wer die App verwaltet, kann außerdem wählen, ob ein Hinweis von **Google** (pünktlich) oder **GitHub** (manchmal verspätet) kommt, und den Verbrauch der kostenlosen Dienste sehen.",
           "hinweise benachrichtigungen nachrichten kanäle telegram email whatsapp ausschalten google github verbrauch kostenlos", "Die Übersicht der Hinweise", "Utilità → Avvisi"),
    "pt": ("🔔 Escolher que avisos receber", "Abra **Utilità → Avvisi** e toque em **🔔 Scegli quali avvisi ricevere**. Em cada aviso toque em **Telegram**, **Email** ou **WhatsApp** para o ligar ou desligar: guarda-se sozinho. Dentro da app os avisos veem-se sempre. Quem gere a app pode também escolher se cada aviso é enviado pela **Google** (pontual) ou pelo **GitHub** (pode chegar tarde) e ver quanto se usa dos serviços gratuitos.",
           "avisos notificações mensagens canais telegram email whatsapp desligar google github consumo grátis", "O painel dos avisos", "Utilità → Avvisi"),
    "ro": ("🔔 Alege ce avertizări primești", "Deschide **Utilità → Avvisi** și atinge **🔔 Scegli quali avvisi ricevere**. La fiecare avertizare atinge **Telegram**, **Email** sau **WhatsApp** ca să o pornești sau să o oprești: se salvează singură. În aplicație avertizările se văd mereu. Cine administrează aplicația poate alege și dacă avertizarea vine de la **Google** (punctual) sau de la **GitHub** (poate întârzia) și poate vedea cât se folosește din serviciile gratuite.",
           "avertizări notificări mesaje canale telegram email whatsapp oprire google github consum gratuit", "Panoul de avertizări", "Utilità → Avvisi"),
    "ar": ("🔔 اختيار التنبيهات التي تصلك", "افتح **Utilità → Avvisi** واضغط **🔔 Scegli quali avvisi ricevere**. لكل تنبيه اضغط **Telegram** أو **Email** أو **WhatsApp** لتشغيله أو إيقافه، ويُحفظ تلقائيًا. داخل التطبيق تظهر التنبيهات دائمًا. ويمكن لمن يدير التطبيق أن يختار هل يرسل التنبيه **Google** (في وقته) أم **GitHub** (قد يتأخر)، وأن يرى مقدار استخدام الخدمات المجانية.",
           "تنبيهات إشعارات رسائل قنوات تيليجرام بريد واتساب إيقاف جوجل استهلاك مجاني", "لوحة التنبيهات", "Utilità → Avvisi"),
}


def _v2712_applica():
    it = _V2712["it"]
    GA_SCHEDE["x_avvisi_pannello"] = it[:3]
    GA_DOVE["x_avvisi_pannello"] = ("utilita", "farmacia")
    if not any(n[0] == "nv_avvisi_pannello" for n in GA_NOVITA):
        GA_NOVITA.append(("nv_avvisi_pannello", "🔔", it[3], it[4]))
    _ga_applica()
    for lg, v in _V2712.items():
        if lg != "it":
            ga_traduci(lg, {"x_avvisi_pannello": v[:3]}, {"nv_avvisi_pannello": v[3:]})


if "avp_blocco_utilita" in globals():
    try:
        _v2712_applica()
    except Exception:
        pass
