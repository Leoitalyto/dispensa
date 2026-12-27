// Prova di avvisi_google.gs fuori da Google: finti servizi di Apps Script e orologio finto.
// Uso (lo lancia prova_avvisi_google.py): node prova_avvisi_google.js pacchetto.json
const fs = require('fs'), vm = require('vm'), zlib = require('zlib'), path = require('path');
let ora = 0, tot = 0, male = 0;
const v = (c, t) => { tot++; if (!c) male++; console.log((c ? 'OK      ' : 'FALLITO ') + t); };
function mondo() {
  const prop = {}, inviati = [], innesti = []; const stato = { rotto: '' };
  const P = { getProperty: k => (k in prop ? prop[k] : null), setProperty: (k, x) => { if (String(x).length > 9216) throw Error('proprieta troppo grande'); prop[k] = String(x); },
    setProperties: o => Object.entries(o).forEach(([k, x]) => P.setProperty(k, x)), getProperties: () => ({ ...prop }), deleteProperty: k => delete prop[k], deleteAllProperties: () => Object.keys(prop).forEach(k => delete prop[k]) };
  const blob = b => ({ getBytes: () => b, getDataAsString: () => Buffer.from(b).toString('utf8') });
  class D extends Date { constructor(...a) { a.length ? super(...a) : super(ora); } static now() { return ora; } }
  const c = { console: { warn() {} }, Date: D, PropertiesService: { getScriptProperties: () => P }, LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) },
    Utilities: { sleep() {}, gzip: b => blob(zlib.gzipSync(Buffer.from(b.getBytes()))), ungzip: b => blob(zlib.gunzipSync(Buffer.from(b.getBytes()))), newBlob: x => blob(typeof x === 'string' ? Buffer.from(x, 'utf8') : x),
      base64Encode: b => Buffer.from(b).toString('base64'), base64Decode: s => Buffer.from(s, 'base64'),
      formatDate: (d, z, f) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: z, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hour12: false }).formatToParts(d).map(x => [x.type, x.value]));
        return f === 'H' ? String(+p.hour) : f === 'dd/MM' ? p.day + '/' + p.month : `${p.year}-${p.month}-${p.day}`; } },
    UrlFetchApp: { fetch: (u, o) => { const tg = u.includes('telegram'); if (stato.rotto === 'telegram' && tg) return { getResponseCode: () => 500, getContentText: () => '' };
      inviati.push({ c: tg ? 'telegram' : 'whatsapp', t: ora, x: tg ? o.payload.text : decodeURIComponent(u.split('&text=')[1].split('&')[0]) }); return { getResponseCode: () => 200, getContentText: () => 'Message queued' }; } },
    MailApp: { sendEmail: o => inviati.push({ c: 'email', t: ora, x: o.body }) },
    ScriptApp: { getProjectTriggers: () => innesti.slice(), deleteTrigger: t => innesti.splice(innesti.indexOf(t), 1), newTrigger: h => ({ timeBased: () => ({ everyMinutes: n => ({ create: () => innesti.push({ getHandlerFunction: () => h, n }) }) }) }) },
    ContentService: { MimeType: { JSON: 1 }, createTextOutput: s => ({ setMimeType: () => s }) } };
  vm.createContext(c); vm.runInContext(fs.readFileSync(path.join(__dirname, 'avvisi_google.gs'), 'utf8'), c);
  return { c, prop, inviati, innesti, stato, post: o => JSON.parse(c.doPost({ postData: { contents: JSON.stringify(o) } })), giri: (da, a) => { for (ora = da; ora <= a; ora += 300000) c.controlla(); } };
}
const pac = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), S = 's'.repeat(43), G = 864e5, inizio = pac.eventi.find(e => e.k.startsWith('dose')).t - 36e5;
pac.creato = inizio;
let m = mondo(); ora = inizio;
v(m.post({ azione: 'dati', segreto: S, pacchetto: pac }).errore === 'da collegare', 'prima del collegamento non accetta dati');
const r = m.post({ azione: 'collega', segreto: S, token: 'T:1', pacchetto: pac });
v(r.ok && r.token && r.prossimo && m.innesti.length === 1 && m.innesti[0].n === 5, 'collegamento: chiave, bot, messaggi e controllo ogni 5 minuti');
v(m.post({ azione: 'stato', segreto: 'x'.repeat(43) }).errore === 'segreto', 'chi non ha la chiave viene rifiutato');
m.post({ azione: 'stato', segreto: S }); v(m.innesti.length === 1, 'un solo controllo automatico, anche richiamandolo');
m.giri(inizio, inizio + 2 * G);
const attesi = pac.eventi.filter(e => e.t >= inizio && e.t <= ora - 300000);
v(attesi.length && attesi.every(e => e.c.every(c => m.inviati.filter(i => i.c === c && i.x === e.x && i.t >= e.t && i.t - e.t < 300000).length === 1)) && m.inviati.filter(i => !i.x.includes('GitHub')).length === attesi.reduce((n, e) => n + e.c.length, 0), `in 2 giorni: ${attesi.length} avvisi, ciascuno una volta sola per canale, entro 5 minuti`);
// dose registrata: il ritardo non parte
m = mondo(); ora = inizio; m.post({ azione: 'collega', segreto: S, token: 'T', pacchetto: pac });
const rit = pac.eventi.find(e => e.k.startsWith('ritardo') && e.t > inizio), dopo = { ...pac, creato: inizio + 2 * 36e5, eventi: pac.eventi.filter(e => e !== rit) };
m.giri(inizio, rit.t - 600000); m.post({ azione: 'dati', segreto: S, pacchetto: dopo }); m.post({ azione: 'dati', segreto: S, pacchetto: pac });
m.giri(rit.t - 300000, rit.t + 36e5); v(!m.inviati.some(i => i.x === rit.x), 'dose registrata in tempo: niente «Dose non registrata», anche se arriva dopo un pacchetto vecchio');
// Telegram non risponde
m = mondo(); ora = inizio; m.post({ azione: 'collega', segreto: S, token: 'T', pacchetto: pac }); const d1 = pac.eventi.find(e => e.k.startsWith('dose') && e.t > inizio);
m.stato.rotto = 'telegram'; m.giri(d1.t, d1.t + 600000); m.stato.rotto = ''; m.giri(d1.t + 900000, d1.t + 1500000);
v(m.inviati.filter(i => i.x === d1.x && i.c === 'email').length === 1 && m.inviati.filter(i => i.x === d1.x && i.c === 'telegram').length === 1, 'Telegram fermo per 10 minuti: riprova, senza ripetere la email');
// collegato dopo l'ora: niente avvisi vecchi
m = mondo(); ora = d1.t + 36e5; m.post({ azione: 'collega', segreto: S, token: 'T', pacchetto: pac }); m.c.controlla(); v(!m.inviati.some(i => i.x === d1.x), 'al collegamento non manda gli avvisi gia passati');
// guardiano di GitHub
m = mondo(); ora = Date.parse(pac.guardia_dal + 'T00:00:00Z') - 5 * G; const vuoto = { ...pac, creato: ora, eventi: [], fino: ora + 100 * G }, t0 = ora; m.post({ azione: 'collega', segreto: S, token: 'T', pacchetto: vuoto });
const git = () => m.inviati.filter(i => i.x.includes('GitHub sono fermi'));
m.giri(t0, t0 + 5 * G - 300000); v(git().length === 0, 'prima del ' + pac.guardia_dal + ' nessun allarme su GitHub (fermo previsto)');
m.giri(t0 + 5 * G, t0 + 6 * G); v(git().length === 1, 'GitHub ancora fermo dopo quella data: un avviso su Telegram');
m.giri(t0 + 6 * G, t0 + 8 * G - 36e5 * 12); v(git().length === 1, 'non lo ripete ogni giorno');
for (let g = 8; g < 14; g++) { ora = t0 + g * G; m.post({ azione: 'battito', segreto: S }); m.giri(ora, ora + G - 300000); } v(git().length === 1, 'con GitHub vivo nessun allarme');
m.post({ azione: 'spegni', segreto: S }); v(m.innesti.length === 0 && Object.keys(m.prop).length === 0, 'Scollega: controllo fermo e dati cancellati');
console.log(`Google: ${tot - male}/${tot}`); process.exit(male ? 1 : 0);
