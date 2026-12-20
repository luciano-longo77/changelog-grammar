"""Prove dell'ingresso deterministico (F5, estensione): un caso per ogni formato; nessun tipo senza una regola
tracciata nel rapporto; riconvertire l'uscita dà la stessa uscita.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import json, os, sys, tempfile, unittest
from lxml import etree

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
import converti_libero, valida  # noqa: E402

T = '{http://www.tei-c.org/ns/1.0}'; X = '{http://www.w3.org/XML/1998/namespace}'
REGOLE = ('sintassi della voce: ', 'mappa conventional-commits: ', 'mappa keep-a-changelog: ', 'presente nel documento')

LOG = ''.join('\x1e%s\x1f%s\x1f%s\x1f%s\n' % c for c in (
    ('2026-06-01', 'Luciano Longo', 'll@example.org', 'Initial commit'),
    ('2026-06-02', 'Luciano Longo', 'll@example.org', 'feat(validazione): grado complesso\n\nAggiunge le regole del §5.4.'),
    ('2026-06-02', 'github-actions[bot]', 'bot@example.org', 'docs: rigenera il dizionario dei dati'),
    ('2026-06-03', 'Luciano Longo', 'll@example.org', 'decisione(): la release segue i tipi delle voci\n\n'
                                                      'Questione: Come numerare le release?\nOpzione: A mano.\n'
                                                      'Opzione-scelta: Dai tipi delle voci.\nCriterio: Il numero deve essere verificabile.'),
))


def leggi(*p):
    with open(os.path.join(RADICE, *p), encoding='utf-8') as f:
        return f.read()


def mappa():
    return json.loads(leggi('esempi', 'mappe', 'mappa-esempio.json'))


def serializza(d):
    return etree.tostring(d, xml_declaration=True, encoding='UTF-8')


def errori(d):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, 'uscita.xml')
        with open(p, 'wb') as f:
            f.write(serializza(d))
        return {reg for ruolo, reg, _, _ in valida.valida('base', p) if ruolo != 'warning'}


# (nome, testo d'ingresso, formato atteso, agenti, regole d'errore attese al grado base)
CASI = [
    ('git log', LOG, 'git', (), {'attributi'}),
    ('Keep a Changelog', leggi('esempi', 'ingressi', 'CHANGELOG.md'), 'kac', ('Luciano Longo',), {'attributi', 'release-numero'}),
    ('txt', leggi('esempi', 'ingressi', 'note-di-lavoro.txt'), 'testo', ('Luciano Longo', 'Mario Rossi'), {'attributi', 'rinvii'}),
    ('md', leggi('esempi', 'ingressi', 'diario.md'), 'testo', ('Luciano Longo',), {'attributi'}),
    ('TEI con voci sciolte', leggi('esempi', 'castello', 'castello-anima-teiHeader-48f8e53.xml'), 'tei', (), {'attributi'}),
    ('TEI nella forma della grammatica', leggi('registro.xml'), 'tei', (), set()),
]


class Ingresso(unittest.TestCase):

    def test_ogni_formato(self):
        for nome, testo, formato, agenti, attesi in CASI:
            for m in (mappa(), None):
                with self.subTest(nome, mappa=m is not None):
                    d, rapporto, letto = converti_libero.converti(testo, mappa=m, agenti=agenti)
                    self.assertEqual(letto, formato)
                    voci = list(d.iter(T + 'change'))
                    self.assertEqual([c.get(X + 'id') for c in voci], [r[0] for r in rapporto])
                    # nessuna voce riceve un tipo senza una regola tracciata nel rapporto
                    for c, (xid, tipo, perche) in zip(voci, rapporto):
                        self.assertEqual(c.get('type'), tipo, xid)
                        self.assertEqual(bool(tipo), perche.startswith(REGOLE), (xid, perche))
                        if m is None and formato != 'tei':  # senza mappa, solo la sintassi della voce dà un tipo
                            self.assertEqual(bool(tipo), perche.startswith('sintassi della voce'), (xid, perche))
                    if m is not None:
                        self.assertEqual(errori(d), attesi)
                    # riconvertire l'uscita dà la stessa uscita
                    uscita = serializza(d)
                    d2, rapporto2, formato2 = converti_libero.converti(uscita.decode('utf-8'), mappa=m, agenti=agenti)
                    self.assertEqual(formato2, 'tei')
                    self.assertEqual(serializza(d2), uscita)
                    self.assertEqual([(x, t) for x, t, _ in rapporto2], [(x, t) for x, t, _ in rapporto])

    def test_git_log(self):
        d, rapporto, _ = converti_libero.converti(LOG, mappa=mappa())
        self.assertEqual([(x, t) for x, t, _ in rapporto], [
            ('ch-2026-06-03', 'decisione'), ('ch-2026-06-02-2', None), ('ch-2026-06-02', 'aggiunta'), ('ch-2026-06-01', None)])
        self.assertIn('«docs» senza tipo nella mappa', rapporto[1][2])
        voci = {c.get(X + 'id'): c for c in d.iter(T + 'change')}
        self.assertEqual(voci['ch-2026-06-02'].text, 'feat(validazione): grado complesso Aggiunge le regole del §5.4.')
        self.assertEqual(voci['ch-2026-06-02-2'].get('who'), '#github-actions-bot')
        self.assertIsNotNone(voci['ch-2026-06-03'].find(T + "list[@type='motivazione']"))
        org = [o for o in d.iter(T + 'org')]
        self.assertEqual([(o.get(X + 'id'), o.get('type')) for o in org], [('github-actions-bot', 'automatico')])
        self.assertEqual([i.text for i in d.iter(T + 'idno')], ['ll@example.org', 'bot@example.org'])

    def test_keep_a_changelog(self):
        d, rapporto, _ = converti_libero.converti(CASI[1][1], mappa=mappa(), agenti=('Luciano Longo',))
        rd = d.find('.//' + T + 'revisionDesc')
        self.assertEqual([(l.get('type'), l.get('n'), len(l.findall(T + 'change'))) for l in rd],
                         [('aperta', None, 1), ('release', '1.1.0', 2), ('release', '1.0.1', 1), ('release', '1.0.0', 2)])
        self.assertEqual(d.find('.//' + T + 'edition').get('n'), '1.1.0')
        self.assertEqual(d.find('.//' + T + 'title').text, 'Changelog')
        voci = {c.get(X + 'id'): c for c in d.iter(T + 'change')}
        self.assertEqual(voci['ch-2026-02-10'].text, 'Corretta la lettura delle date nei titoli scritti per esteso.')
        self.assertIsNone(voci['ch-senza-data'].get('when'))  # la voce non rilasciata non ha data

    def test_testo_libero(self):
        d, rapporto, _ = converti_libero.converti(CASI[2][1], mappa=mappa(), agenti=('Luciano Longo', 'Mario Rossi'))
        self.assertEqual(d.find('.//' + T + 'title').text, "Note di lavoro sull'edizione")
        self.assertEqual([(x, t) for x, t, _ in rapporto], [
            ('ch-2026-04-03-2', None), ('ch-2026-04-03', None),
            ('ch-2026-04-02-3', 'controllo'), ('ch-2026-04-02-2', 'aggiunta'), ('ch-2026-04-02', None)])
        voci = {c.get(X + 'id'): c for c in d.iter(T + 'change')}
        self.assertEqual(voci['ch-2026-04-03'].get('who'), '#mario-rossi')  # il nome compare nella voce
        self.assertIsNone(voci['ch-2026-04-02'].get('who'))  # due agenti dati, nessun nome nella voce
        self.assertEqual(voci['ch-2026-04-02'].get('target'), '#cap3')
        self.assertTrue(voci['ch-2026-04-03-2'].text.startswith('Riunione'))  # la data vale per i paragrafi che seguono

    def test_verso_del_file(self):
        """Un txt dalla più recente dà lo stesso registro dello stesso txt dalla più antica."""
        voci = ['2026-01-0%d: voce %d' % (i, i) for i in (1, 2, 3)]
        a = serializza(converti_libero.converti('\n'.join(voci), formato='testo')[0])
        b = serializza(converti_libero.converti('\n'.join(voci[::-1]), formato='testo')[0])
        self.assertEqual(a, b)

    def test_date(self):
        for s, attesa in (('2026-08-07 x', '2026-08-07'), ('07/08/2026 x', '2026-08-07'), ('7 agosto 2026: x', '2026-08-07'),
                          ('[2026-08-07] x', '2026-08-07'), ('2026-02-31 x', None), ('versione 2 x', None)):
            self.assertEqual(converti_libero.data_iniziale(s)[0], attesa, s)

    def test_mappa_con_tipo_fuori_dalla_lista(self):
        with self.assertRaises(ValueError):
            converti_libero.converti(LOG, mappa={'conventional-commits': {'feat': 'novità'}})

    def test_titolo_livello_due_con_data_non_si_perde(self):
        testo = '## 2026-05-06\n\n- Prima voce\n'
        self.assertEqual(converti_libero.data_iniziale('## 2026-05-06'), ('2026-05-06', ''))
        d, rapporto, _ = converti_libero.converti(testo, formato='testo')
        self.assertEqual(d.find('.//' + T + 'title').text, 'Registro delle modifiche')
        voce = d.find('.//' + T + 'change')
        self.assertEqual(voce.get('when'), '2026-05-06')
        self.assertEqual(voce.text, 'Prima voce')

    def test_edition_salta_release_senza_voci(self):
        kac = (
            '# Changelog\n\n'
            '## [2.0.0] - 2026-05-01\n\n'
            '## [1.0.0] - 2026-04-01\n'
            '### Added\n'
            '- Prima funzione\n'
        )
        d, _, _ = converti_libero.converti(kac, formato='kac', mappa=mappa())
        self.assertEqual(d.find('.//' + T + 'edition').get('n'), '1.0.0')
        self.assertEqual(d.find('.//' + T + "listChange[@type='release']").get('n'), '1.0.0')

    def test_agente_da_opzione_aggiorna_email_dal_commit(self):
        d, _, _ = converti_libero.converti(LOG, formato='git', mappa=mappa(), agenti=('Luciano Longo',))
        pers = [p for p in d.iter(T + 'person') if p.get(X + 'id') == 'luciano-longo'][0]
        idno = pers.find(T + 'idno')
        self.assertIsNotNone(idno)
        self.assertEqual(idno.text, 'll@example.org')


if __name__ == '__main__':
    unittest.main()
