"""Falsificabilità delle regole: per ogni asserzione Schematron dei tre gradi (e per il controllo dei rinvii)
un caso negativo minimo che la viola e che il validatore deve respingere con il messaggio atteso, e un caso
positivo minimo che la rispetta. Il caso positivo è un documento costruito per questa prova, non l'esempio:
ogni contesto di regola vi seleziona almeno un nodo, così che il «valido» non sia vuoto.
Un'asserzione che nessun caso fa scattare è non falsificabile; una che scatta solo insieme ad altre è non
isolabile, ed è dichiarata in NON_ISOLABILI con il motivo.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import os, sys, tempfile, unittest
from lxml import etree

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
import valida  # noqa: E402
try:
    from saxonche import PySaxonProcessor
    import sch2xsl
except ImportError:  # come in test_regole: la controprova è obbligatoria solo con RICHIEDI_SAXON=1
    if os.environ.get('RICHIEDI_SAXON') == '1':
        raise SystemExit('RICHIEDI_SAXON=1: la controprova con Saxon è obbligatoria, ma saxonche non è installato.')
    PySaxonProcessor = None

S = '{http://purl.oclc.org/dsdl/schematron}'
GRADI = ('base', 'genetico', 'complesso')

# Il caso positivo minimo del grado complesso (vale anche al grado genetico). Al grado base si toglie
# creation, perché il grado base non ammette listChange type="genesi".
CREATION = '''
    <creation><listChange type="genesi" ordered="true">
      <change xml:id="genesi-1" type="genesi" who="#autrice">Prima stesura.</change>
    </listChange></creation>'''
MINIMO = '''<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <teiHeader>
    <fileDesc>
      <titleStmt><title>Caso positivo minimo</title></titleStmt>
      <editionStmt><edition n="1.0.0"/></editionStmt>
      <publicationStmt><p>Prova.</p></publicationStmt>
      <sourceDesc><p>Prova.</p></sourceDesc>
    </fileDesc>
    <encodingDesc><classDecl><taxonomy xml:id="fase">
      <category xml:id="fase-decisione"><category xml:id="fase-d"/></category>
      <category xml:id="fase-aggiunta"><category xml:id="fase-a"/></category>
      <category xml:id="fase-correzione"><category xml:id="fase-c"/></category>
      <category xml:id="fase-manutenzione"><category xml:id="fase-m"/></category>
      <category xml:id="fase-controllo"><category xml:id="fase-v"/></category>
      <category xml:id="fase-dichiarazione"><category xml:id="fase-s"/></category>
    </taxonomy></classDecl></encodingDesc>
    <profileDesc>@CREATION@
      <particDesc>
        <listPerson><person xml:id="editor"/><person xml:id="autrice"/></listPerson>
        <listOrg><org xml:id="ia" type="automatico"/></listOrg>
      </particDesc>
    </profileDesc>
    <revisionDesc>
      <listChange type="aperta">
        <change xml:id="ch-m" when="2026-03-05" who="#editor" type="manutenzione" ana="#fase-m" corresp="#ch-c">Applica la correzione.
          <list type="operazione"><item n="azione">sostituisci-valore</item><item n="attributo">ana</item><item n="da">#vecchio</item><item n="a">#nuovo</item></list></change>
        <change xml:id="ch-c" when="2026-03-04" who="#editor" type="correzione" ana="#fase-c" target="#p1">Valore errato nel paragrafo.</change>
        <change xml:id="ch-v" when="2026-03-03" who="#editor" type="controllo" ana="#fase-v">Validata la voce automatica.</change>
        <change xml:id="ch-ia" when="2026-03-02" who="#ia" type="aggiunta" ana="#fase-a" corresp="#ch-v">Voce prodotta dalla pipeline.</change>
        <change xml:id="ch-d2" when="2026-03-01" who="#editor" type="decisione" ana="#fase-d" target="#p1">Decisione rivista.
          <list type="motivazione"><item n="questione">Quale lezione?</item><item n="opzione">A</item><item n="opzione" ana="#scelta">B</item><item n="criterio">Il manoscritto.</item></list>
          <ptr type="sostituisce" target="#ch-d"/></change>
        <change xml:id="ch-s" when="2026-02-15" who="#editor" type="dichiarazione" ana="#fase-s">Dichiarati i criteri.</change>
      </listChange>
      <listChange type="release" n="1.0.0">
        <desc>Release <date when="2026-01-31">31 gennaio 2026</date></desc>
        <change xml:id="ch-d" when="2026-01-10" who="#editor" type="decisione" ana="#fase-d" target="#p1">Prima decisione.
          <list type="motivazione"><item n="questione">Quale lezione?</item><item n="opzione" ana="#scelta">A</item><item n="opzione">B</item><item n="criterio">La stampa.</item></list></change>
      </listChange>
    </revisionDesc>
  </teiHeader>
  <text><body>
    <p xml:id="p1" change="#ch-d" ana="#vecchio"><add change="#genesi-1">aggiunta dell'autrice</add></p>
    <p xml:id="p2" ana="#altro">Altro paragrafo.</p>
  </body></text>
</TEI>
'''


def minimo(grado):
    if grado == 'base':
        return MINIMO.replace('@CREATION@', '').replace('<add change="#genesi-1">', '<add>')
    return MINIMO.replace('@CREATION@', CREATION)


def asserzioni(grado):
    """{(pattern, indice): (ruolo, testo iniziale del messaggio)} dello schema del grado, nell'ordine dello schema."""
    sch = etree.parse(os.path.join(RADICE, 'schematron', grado + '.sch')).getroot()
    out = {}
    for p in sch.findall(S + 'pattern'):
        n = 0
        for r in p.findall(S + 'rule'):
            for a in r:
                if a.tag in (S + 'assert', S + 'report'):
                    out[(p.get('id'), n)] = (a.get('role', 'error'), ' '.join((a.text or '').split()))
                    n += 1
    out[('rinvii', 0)] = ('error', 'Il @target')
    return out


def chiavi(grado, testo):
    """Le asserzioni (pattern, indice) che il validatore fa scattare sul documento.
    Lo schema si esegue con il motore di valida.py, dopo aver marcato il messaggio di ogni asserzione:
    due asserzioni dello stesso pattern possono avere lo stesso messaggio (attributi: @type di change e di listChange)."""
    sch = etree.parse(os.path.join(RADICE, 'schematron', grado + '.sch')).getroot()
    for p in sch.findall(S + 'pattern'):
        n = 0
        for r in p.findall(S + 'rule'):
            for a in r:
                if a.tag in (S + 'assert', S + 'report'):
                    a.text = '[%s#%d] %s' % (p.get('id'), n, a.text or '')
                    n += 1
    doc = etree.fromstring(testo.encode('utf-8')).getroottree()
    trovate = set()
    for _, _, _, msg in valida.schematron(sch, doc):
        k = msg[1:msg.index(']')].rsplit('#', 1)
        trovate.add((k[0], int(k[1])))
    return trovate | {('rinvii', 0) for _ in valida.rinvii(doc)}


# (nome, sostituzioni [(testo, nuovo testo)], asserzioni attese). Il caso vale a ogni grado in cui
# tutte le asserzioni attese esistono; ATTESI_PER_GRADO corregge l'atteso dove un grado aggiunge regole.
CASI = [
    ('manca @type', [(' type="aggiunta" ana="#fase-a"', ' ana="#fase-a"')], {('attributi', 0)}),
    ('manca @when', [('when="2026-02-15" ', '')], {('attributi', 1)}),
    ('manca @who', [('who="#editor" type="dichiarazione"', 'type="dichiarazione"')], {('attributi', 2)}),
    ('tipo fuori dalla lista chiusa', [('type="dichiarazione" ana="#fase-s"', 'type="verifica" ana="#fase-s"'),
                                       ('<category xml:id="fase-dichiarazione">', '<category xml:id="fase-verifica">')],
     {('attributi', 3)}),
    ('tipo di listChange non previsto', [('<listChange type="aperta">', '<listChange type="sospesa">')], {('attributi', 4)}),
    ('voce senza identificatore', [('xml:id="ch-s" ', '')], {('voce-identificata', 0)}),
    ('data impossibile', [('when="2026-02-15"', 'when="2026-13-45"')], {('data', 0)}),
    ('giorno che il mese non ha', [('when="2026-02-15"', 'when="2026-02-30"')], {('data', 0)}),
    ('data di chiusura impossibile', [('<date when="2026-01-31">', '<date when="2026-01-32">')], {('data', 0)}),
    ('numero di release malformato', [('type="release" n="1.0.0"', 'type="release" n="1.0"'),
                                      ('<edition n="1.0.0"/>', '<edition n="1.0"/>')], {('release-forma', 0)}),
    ('release senza data di chiusura', [('<date when="2026-01-31">31 gennaio 2026</date>', '31 gennaio 2026')],
     {('release-forma', 1)}),
    ('numero di release incoerente con i tipi', [('type="release" n="1.0.0"', 'type="release" n="0.1.0"'),
                                                 ('<edition n="1.0.0"/>', '<edition n="0.1.0"/>')], {('release-numero', 0)}),
    ('voce sciolta nel registro', [('<revisionDesc>', '<revisionDesc><change xml:id="ch-x" when="2026-03-06" who="#editor"'
                                    ' type="controllo" ana="#fase-v">Sciolta.</change>')], {('registro-in-release', 0)}),
    ('due liste aperte', [('<revisionDesc>', '<revisionDesc><listChange type="aperta"/>')], {('registro-in-release', 1)}),
    ('voce in una lista senza tipo', [('<revisionDesc>', '<revisionDesc><listChange><change xml:id="ch-x" when="2026-03-06"'
                                       ' who="#editor" type="controllo" ana="#fase-v">In lista senza tipo.</change></listChange>')],
     {('registro-in-release-2', 0)}),
    ('lista aperta dentro un contenitore senza tipo', [('<revisionDesc>', '<revisionDesc><listChange><listChange type="aperta">'
                                       '<change xml:id="ch-x" when="2026-03-06" who="#editor" type="controllo" ana="#fase-v">'
                                       'In un contenitore senza tipo.</change></listChange></listChange>')],
     {('registro-in-release-2', 0)}),
    ('edizione diversa dall\'ultima release', [('<edition n="1.0.0"/>', '<edition n="9.9.9"/>')], {('release-edizione', 0)}),
    ('manca creation', [(CREATION, ''), ('<add change="#genesi-1">', '<add>')], {('tempo-autore', 0)}),
    ('genesi non ordinata', [(' ordered="true"', '')], {('tempo-autore-2', 0)}),
    ('fase dell\'autore senza identificatore', [('xml:id="genesi-1" ', ''), ('<add change="#genesi-1">', '<add>')],
     {('tempo-autore-3', 0)}),
    ('fase dell\'autore senza tipo genesi', [('type="genesi" who="#autrice"', 'who="#autrice"')], {('tempo-autore-3', 1)}),
    ('marcatura genetica che punta al registro', [('<add change="#genesi-1">', '<add change="#ch-d">')], {('due-tempi', 0)}),
    ('elemento che punta a una fase dell\'autore', [('<p xml:id="p1" change="#ch-d"', '<p xml:id="p1" change="#genesi-1"')],
     {('due-tempi-2', 0)}),
    ('tipo genesi nel registro', [('type="dichiarazione" ana="#fase-s"', 'type="genesi" ana="#fase-s"'),
                                  ('<category xml:id="fase-dichiarazione">', '<category xml:id="fase-genesi">')],
     {('due-tempi-3', 0)}),
    ('decisione senza @target', [('ana="#fase-d" target="#p1">Decisione rivista', 'ana="#fase-d">Decisione rivista')],
     {('due-tempi-4', 0)}),
    ('voce senza @ana', [(' ana="#fase-s"', '')], {('categoria-coerente', 0), ('categoria-coerente', 2)}),
    ('categoria non dichiarata', [('ana="#fase-s"', 'ana="#fase-s #fase-inesistente"')], {('categoria-coerente', 1)}),
    ('categoria sotto la superiore sbagliata', [('type="dichiarazione" ana="#fase-s"', 'type="dichiarazione" ana="#fase-v"')],
     {('categoria-coerente', 2)}),
    ('agente non dichiarato', [('who="#editor" type="dichiarazione"', 'who="#nessuno" type="dichiarazione"')], {('agenti', 0)}),
    ('voce automatica senza validazione collegata', [(' corresp="#ch-v"', '')], {('agenti-2', 0)}),
    ('voce automatica validata dalla stessa macchina', [('who="#editor" type="controllo"', 'who="#ia" type="controllo"')],
     {('agenti-2', 0)}),
    ('decisione senza motivazione', [('<list type="motivazione"><item n="questione">Quale lezione?</item><item n="opzione">A',
                                      '<list type="appunti"><item n="questione">Quale lezione?</item><item n="opzione">A')],
     {('motivazione', 0)}),
    ('due opzioni scelte', [('<item n="opzione">A</item><item n="opzione" ana="#scelta">B',
                             '<item n="opzione" ana="#scelta">A</item><item n="opzione" ana="#scelta">B')], {('motivazione', 1)}),
    ('sostituzione che punta a una voce inesistente', [('<ptr type="sostituisce" target="#ch-d"/>', '<ptr type="sostituisce" target="#ch-z"/>')],
     {('motivazione-2', 0)}),
    ('sostituzione che punta a una voce posteriore', [('<ptr type="sostituisce" target="#ch-d"/>', '<ptr type="sostituisce" target="#ch-m"/>')],
     {('motivazione-2', 0)}),
    ('manutenzione senza operazione', [('<list type="operazione">', '<list type="appunti">')], {('operazione', 0)}),
    ('azione che il motore non sa eseguire', [('<item n="azione">sostituisci-valore</item>', '<item n="azione">rinomina</item>')],
     {('operazione-2', 0)}),
    ('operazione senza attributo', [('<item n="attributo">ana</item>', '')], {('operazione-2', 1)}),
    ('operazione senza valore d\'arrivo', [('<item n="a">#nuovo</item>', '')], {('operazione-2', 2)}),
    ('correzione locale con il valore anche altrove', [('ana="#altro"', 'ana="#vecchio"')], {('correzione-locale', 0)}),
    ('rinvio a un identificatore inesistente', [('ana="#fase-d" target="#p1">Decisione rivista', 'ana="#fase-d" target="#p9">Decisione rivista')],
     {('rinvii', 0)}),
]
# Dove un grado aggiunge regole, la stessa alterazione ne fa scattare anche altre: l'atteso del grado.
ATTESI_PER_GRADO = {
    ('manca @type', 'complesso'): {('attributi', 0), ('categoria-coerente', 2)},
}
# Asserzioni che non scattano mai da sole, con il motivo verificato.
NON_ISOLABILI = {
    ('complesso', ('attributi', 0)):
        'una voce senza @type viola anche categoria-coerente: la categoria deve stare sotto fase-<tipo>, e senza tipo nessuna categoria vi sta',
    ('complesso', ('categoria-coerente', 0)):
        'una voce senza @ana viola anche la terza asserzione del pattern (categoria sotto fase-<tipo>), che la contiene',
}


def applica(testo, sostituzioni):
    for a, b in sostituzioni:
        if testo.count(a) != 1:
            return None
        testo = testo.replace(a, b)
    return testo


def casi(grado):
    """(nome, documento, atteso) per i casi che valgono al grado."""
    presenti = set(asserzioni(grado))
    for nome, sost, atteso in CASI:
        if not atteso <= presenti:
            continue
        doc = applica(minimo(grado), sost)
        assert doc is not None, 'sostituzione non univoca nel caso %r al grado %s' % (nome, grado)
        yield nome, doc, ATTESI_PER_GRADO.get((nome, grado), atteso)


class Falsificabilita(unittest.TestCase):

    def test_caso_positivo_minimo_valido(self):
        for g in GRADI:
            with self.subTest(grado=g):
                self.assertEqual(chiavi(g, minimo(g)), set())

    def test_caso_positivo_non_vuoto(self):
        """Ogni contesto di regola seleziona almeno un nodo del caso positivo: la regola è messa alla prova."""
        for g in GRADI:
            sch = etree.parse(os.path.join(RADICE, 'schematron', g + '.sch')).getroot()
            doc = etree.fromstring(minimo(g).encode('utf-8')).getroottree()
            sel = valida._valutatore(doc)
            for p in sch.findall(S + 'pattern'):
                for r in p.findall(S + 'rule'):
                    with self.subTest(grado=g, pattern=p.get('id'), contesto=r.get('context')[:60]):
                        self.assertTrue(sel('//(%s)' % r.get('context')))

    def test_casi_negativi_minimi(self):
        for g in GRADI:
            for nome, doc, atteso in casi(g):
                with self.subTest(grado=g, caso=nome):
                    self.assertEqual(chiavi(g, doc), atteso)

    def test_ogni_asserzione_falsificabile(self):
        """Ogni asserzione di ogni grado ha almeno un caso negativo che la fa scattare."""
        for g in GRADI:
            coperte = set().union(*(atteso for _, _, atteso in casi(g)))
            mancanti = sorted(set(asserzioni(g)) - coperte)
            with self.subTest(grado=g):
                self.assertEqual(mancanti, [], 'asserzioni non falsificabili con i casi dichiarati')

    def test_isolabilita_dichiarata(self):
        """Le asserzioni che scattano solo insieme ad altre sono esattamente quelle dichiarate in NON_ISOLABILI."""
        trovate = set()
        for g in GRADI:
            sole = {next(iter(a)) for _, _, a in casi(g) if len(a) == 1}
            insieme = set().union(*(a for _, _, a in casi(g) if len(a) > 1))
            trovate |= {(g, k) for k in insieme - sole}
        self.assertEqual(trovate, set(NON_ISOLABILI))

    @unittest.skipIf(PySaxonProcessor is None, 'saxonche non installato')
    def test_controprova_saxon(self):
        with PySaxonProcessor(license=False) as proc, tempfile.TemporaryDirectory() as tmp:
            for g in GRADI:
                ex = proc.new_xslt30_processor().compile_stylesheet(
                    stylesheet_text=sch2xsl.compila(os.path.join(RADICE, 'schematron', g + '.sch')))
                for nome, doc, _ in [('positivo', minimo(g), None)] + list(casi(g)):
                    p = os.path.join(tmp, 'caso.xml')
                    with open(p, 'w', encoding='utf-8') as f:
                        f.write(doc)
                    with self.subTest(grado=g, caso=nome):
                        r = etree.fromstring(ex.transform_to_string(source_file=p).encode())
                        saxon = sorted((e.get('ruolo'), e.get('dove'), ' '.join(''.join(e.itertext()).split())) for e in r)
                        nostri = sorted((ru, d, m) for ru, reg, d, m in valida.valida(g, p) if reg != 'rinvii')
                        self.assertEqual(nostri, saxon)


if __name__ == '__main__':
    unittest.main()
