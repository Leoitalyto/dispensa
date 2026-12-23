# -*- coding: utf-8 -*-
"""ISTRUZIONI DEL 23/12/2026 — il pulsante di luce per condividere VitaMemo (condividi_app.py): scheda della guida e novità, nelle 8 lingue.
L'assistente, la ricerca e il pulsante Informazioni leggono la stessa base. Se qualcosa manca, la guida resta com'era."""

_V2312 = {   # lingua: (titolo, testo, parole per la ricerca, titolo della novità, dove si trova)
    "it": ("💫 Condividere VitaMemo con altre persone",
           "Sulla **schermata iniziale** tocca il **pulsante azzurro «SHARE» che pulsa di luce**, al centro sotto i dodici pulsanti. Si apre una finestra: scegli **WhatsApp**, **Facebook**, **Email**, **Telegram** o **X**, oppure **Copia il link** e incollalo dove vuoi.\nParte solo l'indirizzo dell'app con due righe di invito: **nessun tuo dato** viene mandato. Su Facebook parte solo il link.",
           "condividere condividi link invito invitare amici whatsapp facebook email telegram x twitter copia copiare consigliare", "Condividi VitaMemo", "Schermata iniziale: il pulsante «SHARE» sotto i dodici pulsanti"),
    "en": ("💫 Sharing VitaMemo with other people",
           "On the **start screen** tap the **blue “SHARE” button that pulses with light**, in the centre below the twelve buttons. A window opens: choose **WhatsApp**, **Facebook**, **Email**, **Telegram** or **X**, or **Copy the link** and paste it wherever you like.\nOnly the app's address and a short invitation are sent: **none of your data**. Facebook only takes the link.",
           "share sharing link invite friends whatsapp facebook email telegram x twitter copy recommend", "Share VitaMemo", "Start screen: the “SHARE” button below the twelve buttons"),
    "es": ("💫 Compartir VitaMemo con otras personas",
           "En la **pantalla inicial** toca el **botón azul «SHARE» que late con luz**, en el centro debajo de los doce botones. Se abre una ventana: elige **WhatsApp**, **Facebook**, **Correo**, **Telegram** o **X**, o bien **Copiar el enlace** y pégalo donde quieras.\nSolo se envía la dirección de la app con una breve invitación: **ningún dato tuyo**. En Facebook solo se envía el enlace.",
           "compartir enlace invitar amigos whatsapp facebook correo telegram x twitter copiar recomendar", "Comparte VitaMemo", "Pantalla inicial: el botón «SHARE» debajo de los doce botones"),
    "fr": ("💫 Partager VitaMemo avec d'autres personnes",
           "Sur l'**écran d'accueil**, touche le **bouton bleu « SHARE » qui pulse de lumière**, au centre sous les douze boutons. Une fenêtre s'ouvre : choisis **WhatsApp**, **Facebook**, **E-mail**, **Telegram** ou **X**, ou bien **Copier le lien** et colle-le où tu veux.\nSeules l'adresse de l'appli et une courte invitation sont envoyées : **aucune de tes données**. Sur Facebook, seul le lien est envoyé.",
           "partager lien inviter amis whatsapp facebook e-mail telegram x twitter copier conseiller", "Partager VitaMemo", "Écran d'accueil : le bouton « SHARE » sous les douze boutons"),
    "de": ("💫 VitaMemo mit anderen teilen",
           "Tippe auf dem **Startbildschirm** auf die **blaue Taste „SHARE“, die leuchtend pulsiert**, in der Mitte unter den zwölf Tasten. Ein Fenster öffnet sich: Wähle **WhatsApp**, **Facebook**, **E-Mail**, **Telegram** oder **X**, oder **Link kopieren** und füge ihn ein, wo du willst.\nGesendet werden nur die Adresse der App und eine kurze Einladung: **keine deiner Daten**. Facebook übernimmt nur den Link.",
           "teilen link einladen freunde whatsapp facebook e-mail telegram x twitter kopieren empfehlen", "VitaMemo teilen", "Startbildschirm: die Taste „SHARE“ unter den zwölf Tasten"),
    "pt": ("💫 Partilhar o VitaMemo com outras pessoas",
           "No **ecrã inicial** toque no **botão azul «SHARE» que pulsa de luz**, ao centro por baixo dos doze botões. Abre-se uma janela: escolha **WhatsApp**, **Facebook**, **Email**, **Telegram** ou **X**, ou então **Copiar o link** e cole-o onde quiser.\nSegue apenas o endereço da app com um pequeno convite: **nenhum dado seu**. No Facebook segue só o link.",
           "partilhar compartilhar link convidar amigos whatsapp facebook email telegram x twitter copiar recomendar", "Partilhar o VitaMemo", "Ecrã inicial: o botão «SHARE» por baixo dos doze botões"),
    "ro": ("💫 Distribuie VitaMemo altor persoane",
           "Pe **ecranul de început** atinge **butonul albastru „SHARE” care pulsează luminos**, în centru sub cele douăsprezece butoane. Se deschide o fereastră: alege **WhatsApp**, **Facebook**, **E-mail**, **Telegram** sau **X**, ori **Copiază linkul** și lipește-l unde vrei.\nSe trimit doar adresa aplicației și o scurtă invitație: **niciuna dintre datele tale**. Pe Facebook se trimite doar linkul.",
           "distribuie partajare link invită prieteni whatsapp facebook e-mail telegram x twitter copiază recomandă", "Distribuie VitaMemo", "Ecranul de început: butonul „SHARE” de sub cele douăsprezece butoane"),
    "ar": ("💫 مشاركة VitaMemo مع الآخرين",
           "في **الشاشة الأولى** اضغط **الزر الأزرق «SHARE» الذي ينبض بالضوء** في الوسط تحت الأزرار الاثني عشر. تفتح نافذة: اختر **WhatsApp** أو **Facebook** أو **البريد الإلكتروني** أو **Telegram** أو **X**، أو **انسخ الرابط** والصقه حيث تريد.\nيُرسل عنوان التطبيق ودعوة قصيرة فقط: **لا شيء من بياناتك**. على فيسبوك يُرسل الرابط فقط.",
           "مشاركة شارك رابط دعوة أصدقاء واتساب فيسبوك بريد تيليجرام نسخ", "شارك VitaMemo", "الشاشة الأولى: الزر «SHARE» تحت الأزرار الاثني عشر"),
}


def _v2312_applica():
    it = _V2312["it"]
    GA_SCHEDE["x_condividi"] = it[:3]
    GA_DOVE["x_condividi"] = ("vitamemo", "dispensa")
    if not any(n[0] == "nv_condividi" for n in GA_NOVITA):
        GA_NOVITA.append(("nv_condividi", "💫", it[3], it[4]))
    _ga_applica()
    for lg, v in _V2312.items():
        if lg != "it":
            ga_traduci(lg, {"x_condividi": v[:3]}, {"nv_condividi": v[3:]})


if "cdv_pulsante_home" in globals():
    try:
        _v2312_applica()
    except Exception:
        pass
