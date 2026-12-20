"""Prove delle regole: casi negativi, controprova con Saxon, contesti, registro del Castello.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import collections, contextlib, io, json, os, re, sys, tempfile, unittest
from lxml import etree

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import valida, converti_castello  # noqa: E402
from casi_negativi import CASI  # noqa: E402

SCH = '{http://purl.oclc.org/dsdl/schematron}'
ESEMPIO = os.path.join(RADICE, 'esempi', 'esempio-complesso.xml')
CASTELLO = os.path.join(RADICE, 'esempi', 'castello')
try:
    from saxonche import PySaxonProcessor
    import sch2xsl
except ImportError:  # la controprova richiede saxonche (requirements.txt): facoltativa in locale, obbligatoria in CI
    if os.environ.get('RICHIEDI_SAXON') == '1':
        raise SystemExit('RICHIEDI_SAXON=1: la controprova con Saxon è obbligatoria, ma saxonche non è installato.')
    PySaxonProcessor = None


def percorso(*p):
    return os.path.join(RADICE, *p)


def scrivi_casi(tmp):
    with open(ESEMPIO, encoding='utf-8') as f:
        base = f.read()
    for i, (nome, a, b, atteso) in enumerate(CASI):
        assert a == '' or base.count(a) == 1, nome
        p = os.path.join(tmp, 'caso%02d.xml' % i)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(base.replace(a, b) if a else base)
        yield nome, p, atteso


def converti(tmp):
    out = os.path.join(tmp, 'castello-convertito.xml')
    with contextlib.redirect_stdout(io.StringIO()) as stampa:
        converti_castello.main(os.path.join(CASTELLO, 'castello-anima-teiHeader-48f8e53.xml'),
                               os.path.join(CASTELLO, 'mappa-categorie-castello.json'), out)
    return out, stampa.getvalue()


class Regole(unittest.TestCase):

    def test_casi_negativi(self):
        with tempfile.TemporaryDirectory() as tmp:
            for nome, p, atteso in scrivi_casi(tmp):
                with self.subTest(nome):
                    self.assertEqual({(r, reg) for r, reg, _, _ in valida.valida('complesso', p)}, atteso)

    def test_ogni_regola_ha_un_caso_negativo(self):
        ids = {p.get('id') for p in etree.parse(percorso('schematron', 'complesso.sch')).iter(SCH + 'pattern')} | {'rinvii'}
        coperte = {reg for _, _, _, atteso in CASI for _, reg in atteso}
        self.assertEqual(ids - coperte, set())

    def test_rinvio_storico_accettato_con_la_tabella_di_deprecazione(self):
        nome, a, b, _ = [c for c in CASI if c[0] == 'rinvio a un identificatore inesistente'][0]
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'storico.xml')
            with open(ESEMPIO, encoding='utf-8') as f:
                testo = f.read().replace(a, b)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(testo)
            with open(p + '.deprecazioni.json', 'w', encoding='utf-8') as f:
                json.dump({'impact-II': 'impact-I'}, f)
            self.assertEqual(valida.valida('complesso', p), [])

    def test_i_contesti_sono_pattern_di_percorso(self):
        # valida.py emula il contesto come //(contesto): è esatto per nomi e * uniti da / e //, con predicati, in unione con |
        passo = r'(?:tei:[\w-]+|\*)'
        percorso_ok = re.compile(r'^%s(?://?%s)*$' % (passo, passo))
        for g in ('base', 'genetico', 'complesso'):
            for r in etree.parse(percorso('schematron', g + '.sch')).iter(SCH + 'rule'):
                ctx, prec = r.get('context'), None
                while prec != ctx:  # toglie i predicati, dal più interno
                    prec, ctx = ctx, re.sub(r'\[[^\[\]]*\]', '', ctx)
                for ramo in ctx.split('|'):
                    with self.subTest(contesto=r.get('context')):
                        self.assertRegex(ramo.strip(), percorso_ok)

    @unittest.skipIf(PySaxonProcessor is None, 'saxonche non installato')
    def test_controprova_saxon(self):
        def saxon(grado, doc):
            with PySaxonProcessor(license=False) as proc:
                ex = proc.new_xslt30_processor().compile_stylesheet(stylesheet_text=sch2xsl.compila(percorso('schematron', grado + '.sch')))
                r = etree.fromstring(ex.transform_to_string(source_file=doc).encode())
            return sorted((e.get('ruolo'), e.get('dove'), ' '.join(''.join(e.itertext()).split())) for e in r)
        with tempfile.TemporaryDirectory() as tmp:
            documenti = [('complesso', p) for _, p, _ in scrivi_casi(tmp)]
            documenti += [(g, ESEMPIO) for g in ('base', 'genetico', 'complesso')]
            documenti += [('base', percorso('registro.xml'))]
            castello, _ = converti(tmp)
            documenti += [(g, castello) for g in ('base', 'genetico', 'complesso')]
            for grado, doc in documenti:
                with self.subTest(grado=grado, documento=os.path.basename(doc)):
                    nostri = sorted((r, d, m) for r, reg, d, m in valida.valida(grado, doc) if reg != 'rinvii')
                    self.assertEqual(nostri, saxon(grado, doc))

    def test_castello(self):
        # numeri del §5.4 e della fig. 23; release-edizione è una regola nuova (scarto 1), assente dalla fig. 23
        with tempfile.TemporaryDirectory() as tmp:
            castello, stampa = converti(tmp)
            for riga in ('voci: 103 (release 1.0.0: 76; lista aperta: 27)', 'tipo dalla categoria di fase: 79',
                         'senza @ana: tipo da assegnare a mano: 10', 'voce IA collegata alla validazione: 7',
                         'tipo dalla categoria di workflow (manca la categoria di fase): 14'):
                self.assertIn(riga, stampa)
            conta = {g: collections.Counter((r, reg) for r, reg, _, _ in valida.valida(g, castello))
                     for g in ('base', 'genetico', 'complesso')}
        E, W = 'error', 'warning'
        self.assertEqual(conta['base'], {(E, 'attributi'): 10, (E, 'release-edizione'): 1})
        self.assertEqual(conta['genetico'], {(E, 'attributi'): 10, (E, 'release-edizione'): 1,
                                             (E, 'due-tempi-4'): 11, (E, 'tempo-autore'): 1})
        self.assertEqual(conta['complesso'], {(E, 'attributi'): 10, (E, 'release-edizione'): 1,
                                              (E, 'due-tempi-4'): 11, (E, 'tempo-autore'): 1,
                                              (E, 'categoria-coerente'): 34,
                                              (W, 'operazione'): 20, (W, 'motivazione'): 11})

    def test_sch_name_con_prefisso(self):
        doc = etree.ElementTree(etree.fromstring(
            b'<tei:TEI xmlns:tei="http://www.tei-c.org/ns/1.0"><tei:text/></tei:TEI>'))
        sch = etree.fromstring(
            b'<sch:schema xmlns:sch="http://purl.oclc.org/dsdl/schematron">'
            b'<sch:pattern id="nome"><sch:rule context="tei:text">'
            b'<sch:assert test="false()">Elemento <sch:name/>.</sch:assert>'
            b'</sch:rule></sch:pattern></sch:schema>')
        esiti = valida.schematron(sch, doc)
        self.assertEqual(esiti, [('error', 'nome', 'text', 'Elemento tei:text.')])

    def test_riscrivi_variabili_per_nome_intero(self):
        prec = dict(valida._PERCORSI)
        try:
            valida._PERCORSI.clear()
            for i in range(11):
                valida._PERCORSI['//tei:p%d' % i] = '__assoluto%d' % i
            nuova, nomi = valida._riscrivi('count(//tei:p10) > 0')
            self.assertEqual(nuova, 'count($__assoluto10) > 0')
            self.assertEqual(nomi, ['__assoluto10'])
        finally:
            valida._PERCORSI.clear()
            valida._PERCORSI.update(prec)


if __name__ == '__main__':
    unittest.main()
