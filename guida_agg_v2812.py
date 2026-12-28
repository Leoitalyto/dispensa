# -*- coding: utf-8 -*-
# Guida e novità del 28/12/2026: «Richieste inviate al medico» in Salute (salute_richieste.py). Per lingua: titolo, testo, parole per la ricerca, novità, dove.
_V2812 = {
    "it": ("📜 Rivedere le richieste mandate al medico", "Apri **Salute → 📜 Richieste inviate al medico**. Quando mandi una richiesta di medicine o un messaggio con **WhatsApp** o per **email**, l'app lo salva da sola con giorno, ora, medicinali e testo intero.\n1. Al ritorno l'app chiede **«L'hai inviata davvero?»**: tocca **✅ Sì, inviata** oppure **✖️ No, toglila**.\n2. Tocca **👁️ Leggi la richiesta intera** per rileggerla.\n3. Con **✏️ Correggi** cambi giorno, ora o mezzo.\nDegli allegati resta il nome, non una copia.",
           "richiesta richieste ricette medicine dottoressa medico whatsapp email inviata archivio storico", "Le richieste al medico restano salvate", "Salute → Richieste inviate al medico"),
    "en": ("📜 Reviewing the requests sent to the doctor", "Open **Salute → 📜 Richieste inviate al medico**. When you send a medicine request or a message by **WhatsApp** or **email**, the app saves it by itself with day, time, medicines and full text. When you come back it asks whether you really sent it: tap **✅ Sì, inviata** (yes) or **✖️ No, toglila** (no, remove it). For attachments only the name is kept.",
           "request prescriptions medicines doctor whatsapp email sent archive history", "Requests to the doctor are saved", "Salute → Richieste inviate al medico"),
    "es": ("📜 Revisar las solicitudes enviadas al médico", "Abre **Salute → 📜 Richieste inviate al medico**. Cuando envías una solicitud de medicinas o un mensaje por **WhatsApp** o **email**, la app lo guarda sola con día, hora, medicamentos y texto completo. Al volver te pregunta si lo enviaste de verdad: toca **✅ Sì, inviata** (sí) o **✖️ No, toglila** (no, quitarla). De los adjuntos se guarda solo el nombre.",
           "solicitud recetas medicinas doctora médico whatsapp email enviada archivo historial", "Las solicitudes al médico quedan guardadas", "Salute → Richieste inviate al medico"),
    "fr": ("📜 Revoir les demandes envoyées au médecin", "Ouvre **Salute → 📜 Richieste inviate al medico**. Quand tu envoies une demande de médicaments ou un message par **WhatsApp** ou **email**, l'application l'enregistre toute seule avec le jour, l'heure, les médicaments et le texte complet. Au retour elle demande si tu l'as vraiment envoyée : touche **✅ Sì, inviata** (oui) ou **✖️ No, toglila** (non, la retirer). Des pièces jointes, seul le nom est gardé.",
           "demande ordonnances médicaments médecin whatsapp email envoyée archive historique", "Les demandes au médecin restent enregistrées", "Salute → Richieste inviate al medico"),
    "de": ("📜 Gesendete Anfragen an den Arzt ansehen", "Öffne **Salute → 📜 Richieste inviate al medico**. Wenn du eine Medikamentenanfrage oder eine Nachricht per **WhatsApp** oder **E-Mail** schickst, speichert die App sie von selbst mit Tag, Uhrzeit, Medikamenten und ganzem Text. Danach fragt sie, ob du sie wirklich gesendet hast: Tippe auf **✅ Sì, inviata** (ja) oder **✖️ No, toglila** (nein, entfernen). Von Anhängen bleibt nur der Name.",
           "anfrage rezepte medikamente arzt ärztin whatsapp e-mail gesendet archiv verlauf", "Anfragen an den Arzt bleiben gespeichert", "Salute → Richieste inviate al medico"),
    "pt": ("📜 Rever os pedidos enviados ao médico", "Abra **Salute → 📜 Richieste inviate al medico**. Quando envia um pedido de medicamentos ou uma mensagem por **WhatsApp** ou **email**, a app guarda-o sozinha com dia, hora, medicamentos e texto completo. Ao voltar pergunta se o enviou mesmo: toque em **✅ Sì, inviata** (sim) ou **✖️ No, toglila** (não, retirar). Dos anexos fica só o nome.",
           "pedido receitas medicamentos médico doutora whatsapp email enviado arquivo histórico", "Os pedidos ao médico ficam guardados", "Salute → Richieste inviate al medico"),
    "ro": ("📜 Revezi cererile trimise medicului", "Deschide **Salute → 📜 Richieste inviate al medico**. Când trimiți o cerere de medicamente sau un mesaj prin **WhatsApp** sau **email**, aplicația îl salvează singură, cu ziua, ora, medicamentele și textul întreg. La întoarcere te întreabă dacă l-ai trimis cu adevărat: atinge **✅ Sì, inviata** (da) sau **✖️ No, toglila** (nu, scoate-o). Din atașamente se păstrează doar numele.",
           "cerere rețete medicamente medic doctoriță whatsapp email trimisă arhivă istoric", "Cererile către medic rămân salvate", "Salute → Richieste inviate al medico"),
    "ar": ("📜 مراجعة الطلبات المرسلة إلى الطبيب", "افتح **Salute → 📜 Richieste inviate al medico**. عندما ترسل طلب أدوية أو رسالة عبر **WhatsApp** أو **البريد** يحفظها التطبيق تلقائيًا مع اليوم والساعة والأدوية والنص الكامل. عند العودة يسألك هل أرسلتها فعلًا: اضغط **✅ Sì, inviata** (نعم) أو **✖️ No, toglila** (لا، احذفها). من المرفقات يُحفظ الاسم فقط.",
           "طلب وصفات أدوية طبيب طبيبة واتساب بريد مرسل أرشيف سجل", "طلبات الطبيب تبقى محفوظة", "Salute → Richieste inviate al medico"),
}


def _v2812_applica():
    it = _V2812["it"]
    GA_SCHEDE["x_richieste_medico"] = it[:3]
    GA_DOVE["x_richieste_medico"] = ("farmacia",)
    if not any(n[0] == "nv_richieste_medico" for n in GA_NOVITA):
        GA_NOVITA.append(("nv_richieste_medico", "📜", it[3], it[4]))
    _ga_applica()
    for lg, v in _V2812.items():
        if lg != "it":
            ga_traduci(lg, {"x_richieste_medico": v[:3]}, {"nv_richieste_medico": v[3:]})


if "rim_pagina" in globals():
    try:
        _v2812_applica()
    except Exception:
        pass
