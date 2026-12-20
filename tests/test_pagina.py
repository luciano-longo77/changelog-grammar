"""Prove della pagina (F6, estensione) eseguibili senza browser: il ponte dà le stesse uscite della riga di
comando; ogni campo ha un'etichetta; la pagina carica da fuori solo Pyodide; il sito contiene ciò che la pagina usa.
La prova nel browser (Edge, playwright-core) sta fuori dal repository.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import json, os, re, subprocess, sys, tempfile, unittest
from lxml import html

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
sys.path.insert(0, os.path.join(RADICE, 'pagina'))
import ponte, costruisci  # noqa: E402

PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.29.5/full/'
MAPPA = os.path.join('esempi', 'mappe', 'mappa-esempio.json')
# (file d'ingresso, agenti, grado)
CASI = [
    (os.path.join('esempi', 'ingressi', 'CHANGELOG.md'), ['Luciano Longo'], 'base'),
    (os.path.join('esempi', 'ingressi', 'note-di-lavoro.txt'), ['Luciano Longo', 'Mario Rossi'], 'base'),
    (os.path.join('esempi', 'ingressi', 'diario.md'), [], 'genetico'),
    (os.path.join('esempi', 'esempio-complesso.xml'), [], 'complesso'),
    (os.path.join('esempi', 'castello', 'castello-anima-teiHeader-48f8e53.xml'), [], 'base'),
]


def riga_di_comando(ingresso, agenti, grado, tmp):
    out = os.path.join(tmp, 'uscita.xml')
    args = [sys.executable, '-X', 'utf8', os.path.join('scripts', 'converti_libero.py'), ingresso, out, '--mappa', MAPPA]
    for a in agenti:
        args += ['--agente', a]
    conv = subprocess.run(args, cwd=RADICE, capture_output=True, text=True, encoding='utf-8', check=True).stdout
    val = subprocess.run([sys.executable, '-X', 'utf8', os.path.join('scripts', 'valida.py'), grado, out],
                         cwd=RADICE, capture_output=True, text=True, encoding='utf-8').stdout
    with open(out, encoding='utf-8') as f:
        return f.read(), conv.rstrip('\n'), val.rstrip('\n')


class Pagina(unittest.TestCase):

    def test_stesse_uscite_della_riga_di_comando(self):
        with open(os.path.join(RADICE, MAPPA), encoding='utf-8') as f:
            mappa = f.read()
        for ingresso, agenti, grado in CASI:
            with self.subTest(ingresso), tempfile.TemporaryDirectory() as tmp:
                tei, conv, val = riga_di_comando(ingresso, agenti, grado, tmp)
                with open(os.path.join(RADICE, ingresso), encoding='utf-8') as f:
                    r = json.loads(ponte.esegui(f.read(), os.path.basename(ingresso), 'auto', mappa, '\n'.join(agenti), '', grado))
                self.assertNotIn('errore', r)
                self.assertEqual((r['tei'], r['conversione'], r['validazione']), (tei, conv, val))

    def test_errori_mostrati_non_sollevati(self):
        for args in (('<TEI', 'x.xml', 'tei'), ('voce', 'x', 'auto', '{"keep-a-changelog": {"Added": "novità"}}'),
                     ('voce', 'x', 'auto', '{non json'), ('<TEI xmlns="http://www.tei-c.org/ns/1.0"/>', 'x.xml')):
            self.assertIn('errore', json.loads(ponte.esegui(*args)))

    def test_ogni_campo_ha_un_etichetta(self):
        doc = html.parse(os.path.join(RADICE, 'pagina', 'index.html'))
        etichette = {l.get('for') for l in doc.iter('label')}
        for el in doc.xpath('//input | //select | //textarea'):
            self.assertIn(el.get('id'), etichette, el.get('id'))
        for b in doc.iter('button'):
            self.assertTrue(b.text_content().strip(), b.get('id'))

    def test_risorse_esterne_solo_pyodide(self):
        doc = html.parse(os.path.join(RADICE, 'pagina', 'index.html'))
        risorse = doc.xpath('//script/@src | //link/@href | //img/@src | //iframe/@src')
        with open(os.path.join(RADICE, 'pagina', 'app.js'), encoding='utf-8') as f:
            js = f.read()
        esterne = [u for u in risorse + re.findall(r"https?://[^'\"\s)]+", js) if re.match(r'https?:', u)]
        self.assertTrue(esterne)
        self.assertEqual([u for u in esterne if not u.startswith(PYODIDE)], [])

    def test_il_sito_contiene_cio_che_la_pagina_usa(self):
        with open(os.path.join(RADICE, 'pagina', 'app.js'), encoding='utf-8') as f:
            js = f.read()
        doc = html.parse(os.path.join(RADICE, 'pagina', 'index.html'))
        usati = set(re.findall(r"'((?:scripts|esempi)/[^']+)'", js)) | {'ponte.py'}
        usati |= {'schematron/%s.sch' % g for g in ('base', 'genetico', 'complesso')}
        usati |= set(doc.xpath('//option/@value[contains(., "/")]'))
        usati |= {u for u in doc.xpath('//script/@src | //link/@href') if not u.startswith('http')}
        self.assertEqual(usati - set(costruisci.FILE), set())
        for src in costruisci.FILE.values():
            self.assertTrue(os.path.exists(os.path.join(RADICE, src)), src)

    def test_distrugge_proxy_ponte(self):
        app_js = os.path.join(RADICE, 'pagina', 'app.js')
        script = (
            "const fs=require('fs'),vm=require('vm');"
            "const els={};const el=id=>(els[id]||(els[id]={value:'',textContent:'',className:'',hidden:false,disabled:false,addEventListener(){},focus(){}}));"
            "let ponteDistrutto=0,fnDistrutto=0;"
            "const mockPy={globals:{get(k){if(k!=='ponte')throw new Error(k);return{esegui:{callKwargs:()=>JSON.stringify({validazione:'ok',valido:true,conversione:'',tei:''}),destroy(){fnDistrutto++;}},destroy(){ponteDistrutto++;}};}}};"
            "const ctx={console,setTimeout,document:{getElementById:el},loadPyodide:()=>new Promise(()=>{}),fetch:()=>new Promise(()=>{})};"
            "vm.createContext(ctx);"
            "vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);"
            "vm.runInContext('py = __mockPy',Object.assign(ctx,{__mockPy:mockPy}));"
            "ctx.esegui({preventDefault(){}}).then(()=>{if(ponteDistrutto!==1||fnDistrutto!==1){console.error(JSON.stringify({ponteDistrutto,fnDistrutto}));process.exit(1);}});"
        )
        r = subprocess.run(['node', '-e', script, app_js], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
