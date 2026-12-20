"""Prove della specifica: schemi riproducibili dagli ODD, regole documentate, esempi validi.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import contextlib, io, os, re, subprocess, sys, tempfile, unittest
from lxml import etree

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
import odd2sch, valida  # noqa: E402

GRADI = ('base', 'genetico', 'complesso')
SCH = '{http://purl.oclc.org/dsdl/schematron}'


def percorso(*p):
    return os.path.join(RADICE, *p)


class Specifica(unittest.TestCase):

    def test_schemi_riproducibili_dagli_odd(self):
        for g in GRADI:
            with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
                out = os.path.join(tmp, g + '.sch')
                odd2sch.main(percorso('odd', 'changelog-%s.odd.xml' % g), out)
                with open(out, 'rb') as f:
                    nuovo = f.read()
            with open(percorso('schematron', g + '.sch'), 'rb') as f:
                self.assertEqual(nuovo, f.read(), 'schematron/%s.sch non coincide con la compilazione dell\'ODD' % g)

    def test_ogni_regola_e_documentata(self):
        with open(percorso('docs', 'regole.md'), encoding='utf-8') as f:
            doc = f.read()
        documentate = set(re.findall(r'^\| `([a-z0-9-]+)` \|', doc, re.M))
        ids = {p.get('id') for p in etree.parse(percorso('schematron', 'complesso.sch')).iter(SCH + 'pattern')}
        ids.add('rinvii')  # controllo di valida.py, fuori dallo Schematron
        self.assertEqual(ids - documentate, set(), 'regole senza riga in docs/regole.md')
        self.assertEqual(documentate - ids, set(), 'righe di docs/regole.md senza regola')

    def test_rilascia_documenta_lista_aperta_in_cima(self):
        with open(percorso('docs', 'regole.md'), encoding='utf-8') as f:
            righe = [r for r in f.read().splitlines() if r.startswith('| `rilascia.py` ')]
        self.assertEqual(len(righe), 1)
        self.assertIn('la lista aperta deve stare in cima al `revisionDesc`', righe[0])

    def test_esempio_valido_ai_gradi_genetico_e_complesso(self):
        for g in ('genetico', 'complesso'):
            self.assertEqual(valida.valida(g, percorso('esempi', 'esempio-complesso.xml')), [], g)

    def test_esempio_al_grado_base_ha_solo_l_errore_atteso(self):
        # le fasi dell'autore (type="genesi") esistono solo dal grado genetico
        esiti = valida.valida('base', percorso('esempi', 'esempio-complesso.xml'))
        self.assertEqual([(r, reg) for r, reg, _, _ in esiti], [('error', 'attributi')])
        self.assertIn('genesi', esiti[0][3])

    def test_registro_del_repository_valido_al_grado_base(self):
        self.assertEqual(valida.valida('base', percorso('registro.xml')), [])

    def test_odd2sch_solo_vallist_closed(self):
        odd = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>'
            '<schemaSpec ident="prova"><elementSpec ident="change"><attList>'
            '<attDef ident="type"><valList type="closed"><valItem ident="a"/></valList></attDef>'
            '<attDef ident="subtype"><valList type="open"><valItem ident="b"/></valList></attDef>'
            '</attList></elementSpec></schemaSpec></body></text></TEI>'
        )
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            src = os.path.join(tmp, 'prova.odd.xml')
            out = os.path.join(tmp, 'prova.sch')
            with open(src, 'w', encoding='utf-8') as f:
                f.write(odd)
            odd2sch.main(src, out)
            tests = [a.get('test') for a in etree.parse(out).iter(SCH + 'assert')]
        self.assertEqual(tests, ["not(@type) or @type = ('a')"])



class Versione(unittest.TestCase):
    """La versione del repository è il numero dell'ultima release di registro.xml (docs/pubblicazione.md)."""

    def test_stessa_versione_nel_registro_e_in_citation(self):
        T = '{http://www.tei-c.org/ns/1.0}'
        d = etree.parse(os.path.join(RADICE, 'registro.xml'))
        release = d.find('.//' + T + "listChange[@type='release']")
        n = release.get('n')
        self.assertEqual(d.find('.//' + T + 'editionStmt/' + T + 'edition').get('n'), n)
        self.assertTrue(release.get('corresp').endswith('/releases/tag/v' + n))
        with open(os.path.join(RADICE, 'CITATION.cff'), encoding='utf-8') as f:
            self.assertEqual(re.search(r'^version: "([^"]+)"$', f.read(), re.M).group(1), n)
        with open(os.path.join(RADICE, 'README.md'), encoding='utf-8') as f:
            self.assertIn('**Versione**: %s' % n, f.read())

class ControprovaObbligatoria(unittest.TestCase):
    """Con RICHIEDI_SAXON=1 (impostata nel workflow) la batteria non può saltare la controprova con Saxon."""

    def _regole_senza_saxonche(self, richiedi):
        # saxonche reso non importabile solo nel processo figlio; si caricano le sole prove delle regole
        codice = ("import sys, unittest; sys.modules['saxonche'] = None; "
                  "unittest.main(module=None, argv=['prove', 'discover', '-s', 'tests', '-p', 'test_regole.py'])")
        env = {k: v for k, v in os.environ.items() if k != 'RICHIEDI_SAXON'}
        if richiedi:
            env['RICHIEDI_SAXON'] = '1'
        return subprocess.run([sys.executable, '-X', 'utf8', '-c', codice], cwd=RADICE, env=env,
                              capture_output=True, text=True, encoding='utf-8')

    def test_senza_saxonche_la_batteria_si_ferma(self):
        r = self._regole_senza_saxonche(True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('la controprova con Saxon è obbligatoria', r.stderr)

    def test_in_locale_la_controprova_si_salta(self):
        r = self._regole_senza_saxonche(False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('skipped=1', r.stderr)


if __name__ == '__main__':
    unittest.main()
