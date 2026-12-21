"""Prove degli script di trasformazione e dei numeri che l'articolo dichiara (§5.4, §5.5).
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
from lxml import etree

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import converti_castello, converti_tei, esegui_registro, genera_voce, prova_negativa, rilascia, valida  # noqa: E402
from casi_negativi import CORREZIONE_LOCALE  # noqa: E402

T = '{http://www.tei-c.org/ns/1.0}'; X = '{http://www.w3.org/XML/1998/namespace}'
ESEMPIO = os.path.join(RADICE, 'esempi', 'esempio-complesso.xml')
CASTELLO = os.path.join(RADICE, 'esempi', 'castello')
TESTATA = os.path.join(CASTELLO, 'castello-anima-teiHeader-48f8e53.xml')
MAPPA = os.path.join(CASTELLO, 'mappa-categorie-castello.json')

# La voce della fig. 22, com'è stampata nell'articolo.
FIG22 = '''<change xmlns="http://www.tei-c.org/ns/1.0" xml:id="ch-2026-08-07" when="2026-08-07"
        who="#editor" type="decisione"
        ana="#fase-stabilizzazione-modello"
        target="#impact-I">
  Pesi dell'indice d'impatto derivati
  dal confronto a coppie.
  <list type="motivazione">
    <item n="questione">Come pesare necessità
      interpretativa, riduzione dell'ambiguità
      e funzione prudenziale?</item>
    <item n="opzione">Pesi fissati
      (0,40; 0,35; 0,25).</item>
    <item n="opzione" ana="#scelta">Pesi derivati
      dal confronto a coppie.</item>
    <item n="criterio">I pesi devono derivare da
      giudizi dichiarati e verificabili.</item>
  </list>
  <ptr type="sostituisce" target="#ch-2026-07-29"/>
</change>'''


def forma(e):
    """Albero confrontabile: tag, attributi, testi con gli spazi normalizzati."""
    return (e.tag, sorted(e.attrib.items()), ' '.join((e.text or '').split()),
            [forma(f) + (' '.join((f.tail or '').split()),) for f in e])


def converti(tmp, **config):
    out = os.path.join(tmp, 'convertito.xml')
    with contextlib.redirect_stdout(io.StringIO()) as stampa:
        if config.pop('castello', True):
            converti_castello.main(TESTATA, MAPPA, out)
        else:
            converti_tei.main(TESTATA, MAPPA, out, **config)
    return out, stampa.getvalue()


def irrisolte(d):
    """Voci del registro con un valore di @ana che non trova la sua categoria."""
    cat = {c.get(X + 'id') for c in d.iter(T + 'category')}
    return [c for c in d.find('.//' + T + 'revisionDesc').iter(T + 'change')
            if any(a[1:] not in cat for a in (c.get('ana') or '').split())]


class Articolo(unittest.TestCase):
    """I numeri dichiarati nell'articolo."""

    def test_otto_errori_su_otto(self):
        risultati = prova_negativa.prova()
        self.assertEqual(len(risultati), 8)
        self.assertEqual([n for n, segnalato, _ in risultati if not segnalato], [])

    def test_messaggio_fig24_produce_la_voce_fig22(self):
        with open(os.path.join(RADICE, 'esempi', 'messaggi', 'msg-2026-08-07.txt'), encoding='utf-8') as f:
            voce = genera_voce.genera(f.read(), '2026-08-07', '#editor')
        atteso = etree.fromstring(FIG22)
        self.assertEqual(forma(voce), forma(atteso))

    def test_manutenzione_del_6_maggio_22_3_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            conv, _ = converti(tmp)
            d = etree.parse(conv)
            # la voce del 6 maggio in forma eseguibile (fig. 25) e tre categorie riportate al prefisso fase_
            v = [c for c in d.iter(T + 'change') if c.get(X + 'id') == 'ch-2026-05-06'][0]
            v.set('target', '#fase')
            v.append(etree.fromstring('<list xmlns="http://www.tei-c.org/ns/1.0" type="operazione"><item n="azione">sostituisci-prefisso</item>'
                                      '<item n="attributo">xml:id</item><item n="da">fase_</item><item n="a">fase-</item></list>'))
            for c in d.iter(T + 'category'):
                if c.get(X + 'id') in ('fase-annotazione-campione', 'fase-armonizzazione-header', 'fase-quality-assurance'):
                    c.set(X + 'id', 'fase_' + c.get(X + 'id')[5:])
            guasto = os.path.join(tmp, 'guasto.xml'); d.write(guasto, xml_declaration=True, encoding='UTF-8')
            registro_prima = etree.tostring(etree.parse(guasto).find('.//' + T + 'revisionDesc'), method='c14n')
            self.assertEqual(len(irrisolte(etree.parse(guasto))), 22)

            corretto = os.path.join(tmp, 'corretto.xml')
            with contextlib.redirect_stdout(io.StringIO()):
                rapporto = esegui_registro.main(guasto, corretto)
            self.assertEqual([(x, n) for x, _, n, _ in rapporto], [('ch-2026-05-06', 3)])
            dopo = etree.parse(corretto)
            self.assertEqual(irrisolte(dopo), [])
            # le voci storiche non vengono riscritte: l'impronta del registro non cambia
            self.assertEqual(etree.tostring(dopo.find('.//' + T + 'revisionDesc'), method='c14n'), registro_prima)
            with open(corretto + '.deprecazioni.json', encoding='utf-8') as f:
                self.assertEqual(len(json.load(f)), 3)

            ancora = os.path.join(tmp, 'ancora.xml')
            with contextlib.redirect_stdout(io.StringIO()):
                rapporto = esegui_registro.main(corretto, ancora)
            self.assertEqual([n for _, _, n, _ in rapporto], [0])  # idempotente
            with open(corretto, 'rb') as a, open(ancora, 'rb') as b:
                self.assertEqual(a.read(), b.read())
            with open(ancora + '.deprecazioni.json', encoding='utf-8') as f:
                self.assertEqual(len(json.load(f)), 3)  # la tabella si conserva

    def test_release_1_0_0_di_76_voci_e_2_0_0_di_27(self):
        with tempfile.TemporaryDirectory() as tmp:
            conv, stampa = converti(tmp)
            self.assertIn('voci: 103 (release 1.0.0: 76; lista aperta: 27)', stampa)
            d = etree.parse(conv)
            prec, n, voci = rilascia.rilascia(d, '2026-12-14')
            self.assertEqual((prec, n, len(voci)), ('1.0.0', '2.0.0', 27))
            rd = d.find('.//' + T + 'revisionDesc')
            self.assertEqual([(l.get('type'), l.get('n'), len(l.findall(T + 'change'))) for l in rd.findall(T + 'listChange')],
                             [('release', '2.0.0', 27), ('release', '1.0.0', 76)])
            self.assertEqual(d.find('.//' + T + 'editionStmt/' + T + 'edition').get('n'), '2.0.0')
            p = os.path.join(tmp, 'rilasciato.xml'); d.write(p, xml_declaration=True, encoding='UTF-8')
            self.assertEqual({reg for _, reg, _, _ in valida.valida('base', p)}, {'attributi'})  # restano le 10 voci senza tipo


class Script(unittest.TestCase):

    def test_generazione_da_git_log(self):
        log = ('\x1e2026-08-01\x1fLuciano Longo\x1fll@example.org\x1fPrimo commit\n'
               '\x1e2026-08-07\x1fLuciano Longo\x1fll@example.org\x1fcorrezione(seg-b3-c34p13): corretto un refuso\n\nCategoria: fase-revisione-integrale\n'
               '\x1e2026-08-08\x1fSconosciuto\x1fx@example.org\x1fcontrollo(impact-I): verificato l\'indice\n')
        d = etree.parse(ESEMPIO)
        registrate, saltate, presenti = genera_voce.da_log(d, log)
        self.assertEqual([(v.get(X + 'id'), v.get('when'), v.get('who'), v.get('type'), v.text) for v in registrate],
                         [('ch-2026-08-07-2', '2026-08-07', '#editor', 'correzione', 'Corretto un refuso.')])
        self.assertEqual([s[1] for s in saltate], ['Primo commit', "controllo(impact-I): verificato l'indice"])
        self.assertEqual(d.find('.//' + T + "listChange[@type='aperta']")[0], registrate[0])
        registrate, _, presenti = genera_voce.da_log(d, log)  # rieseguito: nessun doppione
        self.assertEqual((len(registrate), len(presenti)), (0, 1))
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'e.xml'); d.write(p, xml_declaration=True, encoding='UTF-8')
            self.assertEqual(valida.valida('complesso', p), [])

    def test_rilascio_di_correzione(self):
        d = etree.parse(ESEMPIO)
        self.assertEqual(rilascia.rilascia(d, '2026-12-19', 'https://example.org/tag/v2.0.1')[:2], ('2.0.0', '2.0.1'))
        rel = d.find('.//' + T + "listChange[@type='release']")
        self.assertEqual(rel.get('corresp'), 'https://example.org/tag/v2.0.1')
        self.assertIsNone(d.find('.//' + T + "listChange[@type='aperta']"))  # nessun listChange vuoto

    def test_correzione_locale(self):
        with open(ESEMPIO, encoding='utf-8') as f:
            base = f.read()
        for target, interventi, nota in (('#seg-b3-c34p13', 1, ''), ('#impact-I', 0, 'non eseguita')):
            testo = base.replace('<listChange type="aperta">', CORREZIONE_LOCALE.replace('#seg-b3-c34p13', target))
            d = etree.ElementTree(etree.fromstring(testo.encode('utf-8')))
            rapporto, _ = esegui_registro.esegui(d)
            r = [x for x in rapporto if x[0] == 'ch-2026-12-03-2'][0]
            self.assertEqual(r[2], interventi)
            self.assertTrue(r[3].startswith(nota))

    def test_conversione_senza_configurazione(self):
        with tempfile.TemporaryDirectory() as tmp:
            conv, stampa = converti(tmp, castello=False)
            self.assertIn('voci: 103 (release -: 0; lista aperta: 103)', stampa)
            self.assertIn('tipo dalla categoria di fase: 79', stampa)
            self.assertIn('senza @ana: tipo da assegnare a mano: 10', stampa)
            self.assertIn('con @ana ma senza categoria mappata: tipo da assegnare a mano: 14', stampa)
            self.assertNotIn('collegata', stampa)

    def test_sostituisci_prefisso_solo_con_cancelletto(self):
        xml = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            '<teiHeader><revisionDesc><listChange type="aperta">'
            '<change xml:id="ch-1" when="2026-05-06" type="manutenzione">'
            '<list type="operazione">'
            '<item n="azione">sostituisci-prefisso</item>'
            '<item n="attributo">xml:id</item>'
            '<item n="da">fase_</item>'
            '<item n="a">fase-</item>'
            '</list></change></listChange></revisionDesc></teiHeader>'
            '<text><body>'
            '<div xml:id="fase_a" ana="xfase_a #fase_a"/>'
            '</body></text></TEI>'
        )
        d = etree.ElementTree(etree.fromstring(xml.encode('utf-8')))
        rapporto, dep = esegui_registro.esegui(d)
        div = d.find('.//' + T + 'div')
        self.assertEqual(div.get(X + 'id'), 'fase-a')
        self.assertEqual(div.get('ana'), 'xfase_a #fase-a')
        self.assertEqual(dep, {'fase_a': 'fase-a'})
        self.assertEqual(rapporto, [('ch-1', 'sostituisci-prefisso', 2, '')])

    def test_sostituisci_prefisso_rifiutato_con_prefissi_sovrapposti(self):
        # fase → fase-: rieseguita, l'operazione darebbe fase--1; il motore non la esegue
        xml = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            '<teiHeader><revisionDesc><listChange type="aperta">'
            '<change xml:id="ch-1" when="2026-05-06" type="manutenzione">'
            '<list type="operazione">'
            '<item n="azione">sostituisci-prefisso</item>'
            '<item n="attributo">xml:id</item>'
            '<item n="da">fase</item>'
            '<item n="a">fase-</item>'
            '</list></change></listChange></revisionDesc></teiHeader>'
            '<text><body>'
            '<div xml:id="fase1" ana="#fase1"/>'
            '</body></text></TEI>'
        )
        d = etree.ElementTree(etree.fromstring(xml.encode('utf-8')))
        for _ in range(2):
            rapporto, dep = esegui_registro.esegui(d)
            div = d.find('.//' + T + 'div')
            self.assertEqual((div.get(X + 'id'), div.get('ana')), ('fase1', '#fase1'))
            self.assertEqual(dep, {})
            self.assertEqual(rapporto[0][:3], ('ch-1', 'sostituisci-prefisso', 0))
            self.assertIn('non eseguita', rapporto[0][3])

    def test_sostituisci_prefisso_aggiorna_wit(self):
        xml = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            '<teiHeader><revisionDesc><listChange type="aperta">'
            '<change xml:id="ch-1" when="2026-05-06" type="manutenzione">'
            '<list type="operazione">'
            '<item n="azione">sostituisci-prefisso</item>'
            '<item n="attributo">xml:id</item>'
            '<item n="da">ms_</item>'
            '<item n="a">ms-</item>'
            '</list></change></listChange></revisionDesc></teiHeader>'
            '<text><body>'
            '<listWit><witness xml:id="ms_A"/><witness xml:id="ms_B"/></listWit>'
            '<p><app><rdg wit="#ms_A #ms_B">lezione</rdg></app></p>'
            '</body></text></TEI>'
        )
        d = etree.ElementTree(etree.fromstring(xml.encode('utf-8')))
        rapporto, dep = esegui_registro.esegui(d)
        self.assertEqual(d.find('.//' + T + 'rdg').get('wit'), '#ms-A #ms-B')
        self.assertEqual(dep, {'ms_A': 'ms-A', 'ms_B': 'ms-B'})
        self.assertEqual(rapporto, [('ch-1', 'sostituisci-prefisso', 3, '')])

    def test_xml_id_rifiutato_senza_sostituisci_prefisso(self):
        for az, voce_a in (('sostituisci-valore', '<item n="a">nuovo</item>'), ('rimuovi-valore', '')):
            with self.subTest(azione=az):
                xml = (
                    '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
                    '<teiHeader><revisionDesc><listChange type="aperta">'
                    '<change xml:id="ch-1" when="2026-05-06" type="manutenzione">'
                    '<list type="operazione">'
                    '<item n="azione">%s</item>'
                    '<item n="attributo">xml:id</item>'
                    '<item n="da">vecchio</item>%s'
                    '</list></change></listChange></revisionDesc></teiHeader>'
                    '<text><body>'
                    '<div xml:id="vecchio" target="#vecchio"/>'
                    '</body></text></TEI>' % (az, voce_a)
                )
                d = etree.ElementTree(etree.fromstring(xml.encode('utf-8')))
                rapporto, dep = esegui_registro.esegui(d)
                div = d.find('.//' + T + 'div')
                self.assertEqual(div.get(X + 'id'), 'vecchio')
                self.assertEqual(dep, {})
                self.assertEqual(rapporto[0][2], 0)
                self.assertIn('sostituisci-prefisso', rapporto[0][3])

    def test_genera_voce_log_senza_documento_mostra_uso(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, 'log.txt')
            with open(log, 'w', encoding='utf-8') as f:
                f.write('')
            r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(RADICE, 'scripts', 'genera_voce.py'), '--log', log],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn('IndexError', r.stderr)
            self.assertIn('Usi:', r.stderr)

    def test_genera_voce_piedi_solo_dopo_riga_vuota_e_chiavi_ammesse(self):
        msg = (
            'correzione(seg-1): corretto refuso\n\n'
            'Nota: questa riga resta nel corpo\n'
            'Categoria: non-e-un-piede\n\n'
            'Categoria: fase-revisione-integrale'
        )
        c = genera_voce.genera(msg, '2026-08-07', '#editor')
        self.assertEqual(c.get('ana'), '#fase-revisione-integrale')
        self.assertEqual(c.text, 'Corretto refuso. Nota: questa riga resta nel corpo Categoria: non-e-un-piede')

        msg_senza_piedi = (
            'correzione(seg-1): corretto refuso\n\n'
            'Nota: resta nel corpo'
        )
        c2 = genera_voce.genera(msg_senza_piedi, '2026-08-07', '#editor')
        self.assertIsNone(c2.get('ana'))
        self.assertEqual(c2.text, 'Corretto refuso. Nota: resta nel corpo')

        msg_chiave_sconosciuta = (
            'correzione(seg-1): corretto refuso\n\n'
            'Corpo della voce.\n\n'
            'Nota: chiave non ammessa'
        )
        c3 = genera_voce.genera(msg_chiave_sconosciuta, '2026-08-07', '#editor')
        self.assertEqual(c3.text, 'Corretto refuso. Corpo della voce. Nota: chiave non ammessa')

        msg_senza_riga_vuota = (
            'correzione(seg-1): corretto refuso\n'
            'Categoria: fase-revisione-integrale'
        )
        c4 = genera_voce.genera(msg_senza_riga_vuota, '2026-08-07', '#editor')
        self.assertIsNone(c4.get('ana'))
        self.assertEqual(c4.text, 'Corretto refuso. Categoria: fase-revisione-integrale')

    def test_converti_tei_evita_id_esistenti_e_segnala_when_mancante(self):
        xml = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            '<teiHeader><encodingDesc><classDecl><taxonomy xml:id="fase">'
            '<category xml:id="c1"><catDesc>c1</catDesc></category>'
            '</taxonomy></classDecl></encodingDesc>'
            '<revisionDesc>'
            '<change when="2026-05-06" ana="#c1">Prima</change>'
            '<change xml:id="ch-2026-05-06" when="2026-05-06" ana="#c1">Gia identificata</change>'
            '</revisionDesc></teiHeader>'
            '<text><body><p/></body></text></TEI>'
        )
        d = etree.ElementTree(etree.fromstring(xml.encode('utf-8')))
        converti_tei.converti(d, {'correzione': ['c1']})
        ids = [c.get(X + 'id') for c in d.iter(T + 'change')]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {'ch-2026-05-06', 'ch-2026-05-06-2'})

        xml_senza_when = (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            '<teiHeader><encodingDesc><classDecl><taxonomy xml:id="fase">'
            '<category xml:id="c1"><catDesc>c1</catDesc></category>'
            '</taxonomy></classDecl></encodingDesc>'
            '<revisionDesc>'
            '<change ana="#c1">Senza data</change>'
            '</revisionDesc></teiHeader>'
            '<text><body><p/></body></text></TEI>'
        )
        for kwargs in ({'validazione': '#val'}, {'release': ('1.0.0', '2026-05-06', ('2026-05-06', ''))}):
            with self.subTest(kwargs=kwargs):
                d2 = etree.ElementTree(etree.fromstring(xml_senza_when.encode('utf-8')))
                with self.assertRaisesRegex(ValueError, '@when'):
                    converti_tei.converti(d2, {'correzione': ['c1']}, **kwargs)


if __name__ == '__main__':
    unittest.main()
