// Prova della pagina in un browser vero (Edge, pilotato da playwright-core). È facoltativa: la lancia
// tests/test_browser.py, oppure a mano: npm install in questa cartella, poi node tests/browser/prova_pagina.mjs
// 1. costruisce il sito in una cartella temporanea con pagina/costruisci.py e lo serve su 127.0.0.1;
// 2. per ogni caso usa la pagina solo da tastiera e confronta le uscite con la riga di comando;
// 3. carica gli ingressi guasti e le forme equivalenti di tests/test_tenuta.py: un guasto mostra l'errore e
//    nessun risultato; una forma equivalente dà le stesse uscite della riga di comando;
// 4. controlla etichette, tabulatore, scaricamento e che la pagina non chiami indirizzi diversi dal sito e da Pyodide.
// Esce con 77 (prova saltata) se mancano playwright-core o Edge, o se Pyodide non è raggiungibile.
// Non scrive nulla nel repository.
import { execFileSync, spawn } from 'node:child_process';
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, rmSync } from 'node:fs';
import { join, basename, resolve, dirname } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';

const SALTA = 77;
const R = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const TMP = mkdtempSync(join(tmpdir(), 'prova-pagina-'));
const SITO = join(TMP, '_site');
const PORTA = 8765;
const ORIGINE = `http://127.0.0.1:${PORTA}/`;
const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.29.5/full/';
// l'interprete: quello delle prove (CG_PYTHON) o py -3.13
const [PYEXE, ...PYARG] = process.env.CG_PYTHON ? [process.env.CG_PYTHON] : ['py', '-3.13'];
const PY = [...PYARG, '-X', 'utf8'];

let chromium;
try { ({ chromium } = await import('playwright-core')); }
catch { console.log('saltata: playwright-core non installato (npm install in tests/browser)'); process.exit(SALTA); }
try { await fetch(PYODIDE + 'pyodide.js', { method: 'HEAD', signal: AbortSignal.timeout(10000) }); }
catch { console.log('saltata: Pyodide non raggiungibile (la pagina lo carica da ' + PYODIDE + ')'); process.exit(SALTA); }
let browser;
try { browser = await chromium.launch({ channel: 'msedge', headless: true }); }
catch (e) { console.log('saltata: Edge non disponibile (' + e.message.split('\n')[0] + ')'); process.exit(SALTA); }

execFileSync(PYEXE, [...PY, join(R, 'pagina/costruisci.py'), SITO], { stdio: 'ignore' });

// un registro di Git d'esempio, con i separatori di genera_voce.COMANDO_GIT
const casi = join(TMP, 'casi');
mkdirSync(casi);
const scrivi = (nome, dati) => { const p = join(casi, nome); writeFileSync(p, dati); return p; };
const log = [
  ['2026-06-01', 'Luciano Longo', 'll@example.org', 'Initial commit'],
  ['2026-06-02', 'Luciano Longo', 'll@example.org', 'feat(validazione): grado complesso\n\nAggiunge le regole del §5.4.'],
  ['2026-06-02', 'github-actions[bot]', 'bot@example.org', 'docs: rigenera il dizionario dei dati'],
  ['2026-06-03', 'Luciano Longo', 'll@example.org', 'decisione(): la release segue i tipi delle voci\n\nQuestione: Come numerare le release?\nOpzione: A mano.\nOpzione-scelta: Dai tipi delle voci.\nCriterio: Il numero deve essere verificabile.'],
].map(c => '\x1e' + c.join('\x1f') + '\n').join('');

// gli ingressi di tests/test_tenuta.py
const ESEMPIO = readFileSync(join(R, 'esempi/esempio-complesso.xml'), 'utf-8');
const latin1 = s => Buffer.from([...s].map(c => c.charCodeAt(0) < 256 ? c.charCodeAt(0) : 63));
const GUASTI = [
  ['malformato.xml', Buffer.from('<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader>')],
  ['vuoto.md', Buffer.from('')],
  ['identificatori-duplicati.xml', Buffer.from(ESEMPIO.replace('xml:id="ch-2026-08-07"', 'xml:id="ch-2026-12-02"'))],
];
// un file che non è in UTF-8 si rifiuta già al caricamento, come dalla riga di comando
const NON_UTF8 = ['latin-1-senza-dichiarazione.xml', latin1(ESEMPIO.replace('Allineate', 'Allineate caff\u00e8'))];
const righe = ESEMPIO.split('\n');
const FORME = [
  ['bom.xml', Buffer.concat([Buffer.from([0xef, 0xbb, 0xbf]), Buffer.from(ESEMPIO)])],
  ['fine-riga-misti.xml', Buffer.from(righe.map((r, i) => r + (i % 2 ? '\r\n' : '\n')).join('').slice(0, -1))],
  ['non-nfc.xml', Buffer.from(ESEMPIO.normalize('NFD'))],
];
const voci = Array.from({ length: 2000 }, (_, i) => `<change xml:id="ch-x${i}" when="2026-12-04" who="#editor" type="controllo" ana="#fase-quality-assurance">Voce ${i}.</change>\n`).join('');
const GRANDE = ['grande.xml', Buffer.from(ESEMPIO.replace('<listChange type="aperta">', '<listChange type="aperta">' + voci))];

const CASI = [  // file, agenti, grado
  [join(R, 'esempi/ingressi/CHANGELOG.md'), ['Luciano Longo'], 'base'],
  [join(R, 'esempi/ingressi/note-di-lavoro.txt'), ['Luciano Longo', 'Mario Rossi'], 'base'],
  [join(R, 'esempi/ingressi/diario.md'), [], 'genetico'],
  [join(R, 'esempi/esempio-complesso.xml'), [], 'complesso'],
  [join(R, 'esempi/castello/castello-anima-teiHeader-48f8e53.xml'), [], 'base'],
  [scrivi('git-log.txt', log), [], 'base'],
  ...FORME.map(([n, d]) => [scrivi(n, d), [], 'complesso']),
  [scrivi(...GRANDE), [], 'complesso'],
];

function rigaDiComando(file, agenti, grado) {
  const out = join(TMP, 'uscita.xml');
  const conv = execFileSync(PYEXE, [...PY, join(R, 'scripts/converti_libero.py'), file, out, '--mappa',
    join(R, 'esempi/mappe/mappa-esempio.json'), ...agenti.flatMap(a => ['--agente', a])], { encoding: 'utf-8' });
  let val;
  try { val = execFileSync(PYEXE, [...PY, join(R, 'scripts/valida.py'), grado, out], { encoding: 'utf-8' }); }
  catch (e) { val = e.stdout; }  // valida.py esce con 1 se il registro non è valido
  const riga = t => t.replace(/\r\n/g, '\n').replace(/\n$/, '');  // la console di Windows scrive \r\n
  return { tei: readFileSync(out, 'utf-8'), conversione: riga(conv), validazione: riga(val) };
}

const server = spawn(PYEXE, [...PYARG, '-m', 'http.server', String(PORTA), '--bind', '127.0.0.1', '--directory', SITO], { stdio: 'ignore' });
const fallimenti = [];
const verifica = (cond, msg) => { if (!cond) fallimenti.push(msg); console.log((cond ? 'ok   ' : 'NO   ') + msg); };
try {
  await new Promise(r => setTimeout(r, 800));
  const ctx = await browser.newContext({ acceptDownloads: true, viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const richieste = [];
  page.on('request', r => richieste.push(r.url()));
  const errori = [];
  page.on('pageerror', e => errori.push(e.message));
  const t0 = Date.now();
  await page.goto(ORIGINE);
  await page.waitForFunction(() => document.getElementById('stato').textContent === 'Pronto.', null, { timeout: 180000 });
  console.log(`pagina pronta in ${((Date.now() - t0) / 1000).toFixed(1)} s`);

  // etichette e ordine del tabulatore
  const controlli = await page.$$eval('input, select, textarea, button',
    els => els.filter(e => !e.closest('[hidden]')).map(e => ({ id: e.id, etichetta: e.labels?.length ? e.labels[0].textContent.trim() : (e.textContent.trim() || e.getAttribute('aria-label')) })));
  verifica(controlli.every(c => c.etichetta), 'ogni controllo visibile ha un\'etichetta o un testo (' + controlli.length + ' controlli)');
  const raggiunti = [];
  await page.focus('body');
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press('Tab');
    raggiunti.push(await page.evaluate(() => document.activeElement.id || document.activeElement.className || document.activeElement.tagName));
  }
  const mancanti = controlli.map(c => c.id).filter(id => !raggiunti.includes(id));
  verifica(mancanti.length === 0, 'il tabulatore raggiunge ogni controllo' + (mancanti.length ? ' (mancano: ' + mancanti + ')' : ''));
  verifica(raggiunti[0] === 'salta', 'il primo tasto Tab porta al collegamento «Vai al modulo»');

  // la tabella d'esempio, inserita da tastiera
  await page.focus('#carica-mappa'); await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.getElementById('mappa').value.includes('keep-a-changelog'));

  async function carica(file, agenti, grado, formato = 'auto') {
    await page.fill('#testo', '');
    await page.setInputFiles('#file', file);
    if (readFileSync(file).length)
      await page.waitForFunction(() => document.getElementById('testo').value.length > 0);
    await page.focus('#agenti'); await page.keyboard.press('Control+A'); await page.keyboard.press('Delete');
    if (agenti.length) await page.keyboard.type(agenti.join('\n'));
    await page.selectOption('#formato', formato);
    await page.focus('#grado'); await page.selectOption('#grado', grado);
    await page.focus('#esegui');
    const t = Date.now();
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => /^(Fatto|Errore)/.test(document.getElementById('stato').textContent) &&
      !document.getElementById('esegui').disabled, null, { timeout: 180000 });
    const s = (Date.now() - t) / 1000;
    return { s, ...await page.evaluate(() => ({
      stato: document.getElementById('stato').textContent,
      errore: document.getElementById('errore').hidden ? null : document.getElementById('errore').textContent,
      risultati: !document.getElementById('risultati').hidden,
      tei: document.getElementById('tei').value,
      conversione: document.getElementById('conversione').textContent,
      validazione: document.getElementById('validazione').textContent,
      fuoco: document.activeElement.id,
    })) };
  }

  for (const [file, agenti, grado] of CASI) {
    const atteso = rigaDiComando(file, agenti, grado);
    const o = await carica(file, agenti, grado);
    const uguali = o.risultati && o.tei === atteso.tei && o.conversione === atteso.conversione && o.validazione === atteso.validazione;
    verifica(uguali, `${basename(file)} (${grado}): stesse uscite della riga di comando · ${atteso.validazione.split('\n')[0]} · ${o.s.toFixed(1)} s`);
    if (!uguali) console.log(JSON.stringify({ atteso, ottenuto: o }).slice(0, 3000));
    verifica(o.fuoco === 'titolo-esito', '  dopo l\'esecuzione il fuoco va al titolo «Esito»');
    await page.evaluate(() => window.scrollTo(0, 0));
  }

  // ingressi guasti: errore mostrato, nessun risultato da scaricare
  for (const [n, d] of GUASTI) {
    const o = await carica(scrivi(n, d), [], 'base');
    verifica(o.stato === 'Errore.' && o.errore && !o.risultati, `${n}: errore mostrato (${(o.errore || '').slice(0, 90)}), nessun risultato`);
  }
  {
    const [n, d] = NON_UTF8;
    await page.evaluate(() => { document.getElementById('errore').hidden = true; });
    await page.setInputFiles('#file', scrivi(n, d));
    await page.waitForFunction(() => !document.getElementById('errore').hidden, null, { timeout: 15000 }).catch(() => {});
    const o = await page.evaluate(() => ({ stato: document.getElementById('stato').textContent, testo: document.getElementById('testo').value,
      errore: document.getElementById('errore').textContent, risultati: !document.getElementById('risultati').hidden }));
    verifica(o.stato === 'Errore.' && o.testo === '' && !o.risultati, `${n}: rifiutato al caricamento (${o.errore})`);
  }

  // scaricamento del TEI, da tastiera, dopo un caso riuscito
  await carica(CASI[0][0], CASI[0][1], CASI[0][2]);
  await page.focus('#scarica');
  const [dl] = await Promise.all([page.waitForEvent('download'), page.keyboard.press('Enter')]);
  const scaricato = readFileSync(await dl.path(), 'utf-8');
  verifica(scaricato === await page.inputValue('#tei'), 'il TEI scaricato coincide con quello mostrato (' + dl.suggestedFilename() + ')');

  const esterne = [...new Set(richieste.filter(u => !u.startsWith(ORIGINE) && !u.startsWith(PYODIDE) && !/^(data|blob):/.test(u)))];
  verifica(esterne.length === 0, `nessuna chiamata di rete oltre al sito e a Pyodide (${richieste.length} richieste` +
    (esterne.length ? '; esterne: ' + esterne.join(', ') : '') + ')');
  verifica(errori.length === 0, 'nessun errore JavaScript' + (errori.length ? ': ' + errori.join(' | ') : ''));
} finally {
  await browser.close();
  server.kill();
  rmSync(TMP, { recursive: true, force: true });
}
console.log(fallimenti.length ? `\n${fallimenti.length} verifiche NON superate` : '\ntutte le verifiche superate');
process.exit(fallimenti.length ? 1 : 0);
