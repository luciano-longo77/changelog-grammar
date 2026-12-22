// Interfaccia nel browser: Pyodide esegue gli stessi script della riga di comando (pagina/ponte.py).
// Le sole risorse esterne sono quelle di Pyodide (cdn.jsdelivr.net); tutto il resto viene dallo stesso sito.
'use strict';

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.29.5/full/';
const SCRIPT = ['scripts/genera_voce.py', 'scripts/converti_libero.py', 'scripts/valida.py', 'ponte.py'];
const SCHEMI = ['base', 'genetico', 'complesso'];

const $ = id => document.getElementById(id);
let py = null;
let nome = 'testo incollato';  // nome della fonte, come il nome del file sulla riga di comando

function stato(msg) { $('stato').textContent = msg; }

async function testo(percorso) {
  const r = await fetch(percorso);
  if (!r.ok) throw new Error('Impossibile leggere ' + percorso + ' (' + r.status + ')');
  return r.text();
}

async function avvia() {
  py = await loadPyodide({ indexURL: PYODIDE });
  stato('Caricamento di lxml…');
  await py.loadPackage('lxml');
  stato('Caricamento di elementpath…');
  for (const ruota of JSON.parse(await testo('ruote/elenco.json'))) {
    const r = await fetch('ruote/' + ruota);
    py.unpackArchive(await r.arrayBuffer(), 'wheel');
  }
  py.FS.mkdirTree('/app/scripts');
  py.FS.mkdirTree('/app/schematron');
  for (const s of SCRIPT) py.FS.writeFile('/app/scripts/' + s.split('/').pop(), await testo(s));
  for (const g of SCHEMI) py.FS.writeFile('/app/schematron/' + g + '.sch', await testo('schematron/' + g + '.sch'));
  py.runPython("import sys; sys.path.insert(0, '/app/scripts'); import ponte");
  $('esegui').disabled = false;
  stato('Pronto.');
}

async function esegui(ev) {
  ev.preventDefault();
  if (!py) return;
  $('esegui').disabled = true;
  stato('Conversione e validazione in corso…');
  await new Promise(r => setTimeout(r, 0));  // lascia aggiornare la pagina prima del calcolo
  const ponte = py.globals.get('ponte');
  const esegui = ponte.esegui;
  let r;
  try {
    r = JSON.parse(esegui.callKwargs({
      testo: $('testo').value, nome, formato: $('formato').value, mappa: $('mappa').value,
      agenti: $('agenti').value, titolo: $('titolo').value, grado: $('grado').value,
    }));
  } finally {
    esegui.destroy();
    ponte.destroy();
  }
  $('esito').hidden = false;
  $('errore').hidden = !r.errore;
  $('risultati').hidden = !!r.errore;
  if (r.errore) {
    $('errore').textContent = 'La conversione non è riuscita. ' + r.errore;
    stato('Errore.');
  } else {
    $('validazione').textContent = r.validazione;
    $('validazione').className = r.valido ? 'valido' : 'non-valido';
    $('conversione').textContent = r.conversione;
    $('tei').value = r.tei;
    stato('Fatto: ' + r.validazione.split('\n')[0] + '.');
  }
  $('esegui').disabled = false;
  $('titolo-esito').focus();
}

function scarica() {
  const blob = new Blob([$('tei').value], { type: 'application/xml' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = nome.replace(/\.[^.]*$/, '') + '.tei.xml';
  a.click();
  URL.revokeObjectURL(a.href);
}

$('file').addEventListener('change', async () => {
  const f = $('file').files[0];
  if (!f) return;
  nome = f.name;
  try {  // come la riga di comando: un file che non è in UTF-8 si rifiuta, non si legge con caratteri sostitutivi
    $('testo').value = new TextDecoder('utf-8', { fatal: true }).decode(await f.arrayBuffer());
  } catch {
    $('testo').value = '';
    $('esito').hidden = false;
    $('risultati').hidden = true;
    $('errore').hidden = false;
    $('errore').textContent = 'Il file ' + f.name + ' non è in UTF-8: salvalo in UTF-8 e caricalo di nuovo.';
    stato('Errore.');
  }
});
$('carica-esempio').addEventListener('click', async () => {
  const p = $('esempio').value;
  $('testo').value = await testo(p);
  nome = p.split('/').pop();
  $('testo').focus();
});
$('carica-mappa').addEventListener('click', async () => {
  $('mappa').value = await testo('esempi/mappe/mappa-esempio.json');
});
$('testo').addEventListener('input', () => { nome = 'testo incollato'; });
$('modulo').addEventListener('submit', esegui);
$('scarica').addEventListener('click', scarica);

avvia().catch(e => {
  stato('Pyodide non si è caricato: ' + e.message);
});
