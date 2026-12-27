/**
 * VitaMemo - avvisi a ora precisa (dosi, visite, raccolta differenziata, prodotti).
 * Gira nell'account Google di Leo, gratis. Non contiene password: le riceve dall'app al primo collegamento
 * e le tiene nelle proprieta' riservate di questo progetto.
 * Ogni 5 minuti «controlla» manda i messaggi arrivati alla loro ora. Riceve dall'app solo i messaggi gia' pronti, mai l'archivio.
 * Per ricominciare da capo: esegui «ricomincia» e poi ricollega dall'app.
 */
var OGNI_MINUTI = 5, TENTATIVI = 6, PEZZO = 8000;

function doGet() { return risposta_({ ok: true, programma: 'VitaMemo avvisi' }); }

function doPost(e) {
  var q;
  try { q = JSON.parse(e.postData.contents); } catch (x) { return risposta_({ ok: false, errore: 'richiesta' }); }
  var P = PropertiesService.getScriptProperties(), L = LockService.getScriptLock();
  if (!L.tryLock(25000)) return risposta_({ ok: false, errore: 'occupato' });
  try {
    var segreto = P.getProperty('segreto');
    if (!segreto) {                                            // primo collegamento: da qui in poi vale solo questo segreto
      if (q.azione !== 'collega' || String(q.segreto || '').length < 32) return risposta_({ ok: false, errore: 'da collegare' });
      P.setProperties({ segreto: String(q.segreto), dal: String(Date.now()) });
    } else if (String(q.segreto) !== segreto) return risposta_({ ok: false, errore: 'segreto' });

    if (q.azione === 'collega' && q.token) P.setProperty('token', String(q.token));
    if (q.azione === 'spegni') { azzera_(); return risposta_({ ok: true, spento: true }); }
    if (q.azione === 'battito' || q.da === 'github') P.setProperty('battito', String(Date.now()));
    if (q.pacchetto) {
      var ora = Number(P.getProperty('creato') || 0);
      if (Number(q.pacchetto.creato) >= ora) {                 // uno piu' vecchio arrivato in ritardo non deve coprire il nuovo
        scrivi_('pacchetto', q.pacchetto);
        P.setProperty('creato', String(q.pacchetto.creato));
      }
    }
    if (q.azione !== 'battito') innesca_();
    var r = stato_();
    if (q.azione === 'prova') r.esiti = prova_();
    return risposta_(r);
  } catch (x) {
    return risposta_({ ok: false, errore: String(x && x.message || x).slice(0, 200) });
  } finally { L.releaseLock(); }
}

/** Il controllo automatico. */
function controlla() {
  var P = PropertiesService.getScriptProperties(), L = LockService.getScriptLock();
  if (!P.getProperty('segreto') || !L.tryLock(20000)) return;
  try {
    var ora = Date.now(), p = leggi_('pacchetto'), dal = Number(P.getProperty('dal') || 0);
    P.setProperty('ultimo_giro', String(ora));
    if (!p) return;
    var fatti = leggi_('fatti') || {}, cambiato = false;
    Object.keys(fatti).forEach(function (k) { if (ora - fatti[k].t > 3 * 864e5) { delete fatti[k]; cambiato = true; } });
    p.eventi.forEach(function (ev) {
      if (ev.t > ora || ev.t < dal || ora - ev.t > ev.s * 60000) return;
      var f = fatti[ev.k] || { t: ev.t, n: 0, c: [] };
      var mancano = ev.c.filter(function (c) { return f.c.indexOf(c) < 0; });
      if (!mancano.length || f.n >= TENTATIVI) return;
      f.n++;
      mancano.forEach(function (c) {
        var esito = manda_(c, p.gente[ev.u] || {}, ev.o, ev.x);
        if (esito === 'ok') f.c.push(c); else console.warn(c + ': ' + esito);
      });
      fatti[ev.k] = f;
      scrivi_('fatti', fatti);                                 // subito: se il programma si ferma a meta' non rimanda quelli gia' partiti
      cambiato = false;
    });
    if (cambiato) scrivi_('fatti', fatti);
    guardiano_(P, p, ora);
  } finally { L.releaseLock(); }
}

/** Avvisa se GitHub non parte da piu' di 30 ore (di giorno, al massimo ogni 3 giorni) o se i messaggi pronti stanno per finire. */
function guardiano_(P, p, ora) {
  var h = Number(Utilities.formatDate(new Date(ora), 'Europe/Rome', 'H')), g = Utilities.formatDate(new Date(ora), 'Europe/Rome', 'yyyy-MM-dd');
  if (h < 14 || h > 20) return;
  var capo = p.gente.admin || {};
  var avvisa = function (nome, testo) {
    if (ora - Number(P.getProperty(nome) || 0) < 3 * 864e5 - 36e5) return;
    var a = manda_('telegram', capo, '', testo), b = a === 'ok' ? '' : manda_('email', capo, 'VitaMemo: avvisi fermi', testo);
    if (a === 'ok' || b === 'ok') P.setProperty(nome, String(ora));
  };
  var b = Number(P.getProperty('battito') || 0);
  if (g >= p.guardia_dal && ora - Math.max(b, Number(P.getProperty('dal') || 0)) > 30 * 36e5)
    avvisa('detto_github', '⚠️ VitaMemo: gli avvisi di GitHub sono fermi' + (b ? ' dal ' + Utilities.formatDate(new Date(b), 'Europe/Rome', 'dd/MM') : '') +
      '.\nNon arrivano bollette, auto, documenti, scorte, compleanni e riepilogo famiglia: guardali nell\'app.\nDosi e visite continuano ad arrivare da Google.');
  if (p.fino - ora < 14 * 864e5)
    avvisa('detto_fine', '⚠️ VitaMemo: apri l\'app, così preparo i prossimi avvisi di dosi e visite. Quelli pronti finiscono fra meno di 14 giorni.');
}

function manda_(canale, chi, oggetto, testo) {
  try {
    if (canale === 'telegram') {
      var token = PropertiesService.getScriptProperties().getProperty('token');
      if (!token || !chi.telegram) return 'saltato: manca il bot o il Chat ID';
      var r = UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/sendMessage', { method: 'post', payload: { chat_id: chi.telegram, text: testo }, muteHttpExceptions: true });
      return r.getResponseCode() === 200 ? 'ok' : 'errore: Telegram risponde ' + r.getResponseCode();
    }
    if (canale === 'email') {
      if (!chi.email) return 'saltato: manca l\'indirizzo';
      MailApp.sendEmail({ to: chi.email, subject: oggetto, body: testo, name: 'VitaMemo' });
      return 'ok';
    }
    if (canale === 'whatsapp') {
      if (!chi.whatsapp || !chi.chiave_wa) return 'saltato: manca il numero o la chiave';
      if (testo.length > 1500) testo = testo.slice(0, 1450) + '…\n(apri l\'app per il resto)';
      Utilities.sleep(7000);                                   // CallMeBot blocca le richieste troppo vicine
      var w = UrlFetchApp.fetch('https://api.callmebot.com/whatsapp.php?phone=' + encodeURIComponent(chi.whatsapp) + '&text=' + encodeURIComponent(testo) +
        '&apikey=' + encodeURIComponent(chi.chiave_wa), { muteHttpExceptions: true });
      var t = w.getContentText();
      return w.getResponseCode() === 200 && /queued|message\s+sent|sent\s+to/i.test(t) && !/error|invalid|not\s+registered|wrong/i.test(t) ? 'ok' : 'errore: CallMeBot risponde ' + w.getResponseCode();
    }
    return 'saltato: canale sconosciuto';
  } catch (x) { return 'errore: ' + String(x && x.message || x).replace(/bot[^\/]+\//g, 'bot…/').slice(0, 120); }
}

function prova_() {
  var p = leggi_('pacchetto'), chi = p && p.gente.admin || {}, r = {};
  ['telegram', 'email'].forEach(function (c) {
    if (chi[c]) r[c] = manda_(c, chi, 'Prova riuscita - VitaMemo', '✅ Prova riuscita! Dosi, visite e avvisi a ora precisa arrivano da Google.');
  });
  return r;
}

function stato_() {
  var P = PropertiesService.getScriptProperties(), p = leggi_('pacchetto'), ora = Date.now(), dopo = p ? p.eventi.filter(function (e) { return e.t > ora; }) : [];
  return { ok: true, ultimo_giro: Number(P.getProperty('ultimo_giro') || 0), dal: Number(P.getProperty('dal') || 0), battito: Number(P.getProperty('battito') || 0),
    token: !!P.getProperty('token'), eventi: dopo.length, prossimo: dopo.length ? { t: dopo[0].t, tipo: dopo[0].k.split('|')[0] } : null };
}

function innesca_() {
  var c = ScriptApp.getProjectTriggers().filter(function (t) { return t.getHandlerFunction() === 'controlla'; });
  if (!c.length) ScriptApp.newTrigger('controlla').timeBased().everyMinutes(OGNI_MINUTI).create();
}

/** Da eseguire a mano solo per ricominciare: ferma tutto e dimentica dati e password. */
function ricomincia() { azzera_(); }

function azzera_() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  PropertiesService.getScriptProperties().deleteAllProperties();
}

/* Le proprieta' di Google tengono al massimo 9 KB ciascuna: i dati si comprimono e si dividono in pezzi. */
function scrivi_(nome, dati) {
  var P = PropertiesService.getScriptProperties(), prima = Number(P.getProperty(nome + '_n') || 0), nuove = {};
  var s = Utilities.base64Encode(Utilities.gzip(Utilities.newBlob(JSON.stringify(dati), 'application/json')).getBytes()), n = Math.ceil(s.length / PEZZO);
  for (var i = 0; i < n; i++) nuove[nome + '_' + i] = s.substr(i * PEZZO, PEZZO);
  nuove[nome + '_n'] = String(n);
  P.setProperties(nuove);
  for (var j = n; j < prima; j++) P.deleteProperty(nome + '_' + j);
}

function leggi_(nome) {
  var T = PropertiesService.getScriptProperties().getProperties(), n = Number(T[nome + '_n'] || 0), s = '';
  if (!n) return null;
  for (var i = 0; i < n; i++) s += T[nome + '_' + i];
  return JSON.parse(Utilities.ungzip(Utilities.newBlob(Utilities.base64Decode(s), 'application/x-gzip')).getDataAsString('UTF-8'));
}

function risposta_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
