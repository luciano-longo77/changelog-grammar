"""Tenuta degli ingressi: ogni script, davanti a un ingresso che non si può leggere (XML malformato, file
vuoto, codifica non UTF-8 senza dichiarazione, identificatori duplicati), esce con il codice 2 e un messaggio
«errore: …» senza traccia Python, entro il tempo limite, e non scrive uscite: nessun file nuovo, e il file
riscritto sul posto resta com'era. Una data impossibile è un errore della regola data a ogni grado.
Gli ingressi corretti in forma diversa (BOM, fine riga misti, caratteri non NFC, latin-1 dichiarato, UTF-16)
danno gli stessi esiti della forma UTF-8. Un registro molto grande, generato nella prova, si valida entro il limite.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import os, shutil, subprocess, sys, tempfile, unicodedata, unittest

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ESEMPIO = os.path.join(RADICE, 'esempi', 'esempio-complesso.xml')
MAPPA_CASTELLO = os.path.join(RADICE, 'esempi', 'castello', 'mappa-categorie-castello.json')
LIMITE = 120  # secondi: oltre, lo script è considerato bloccato

with open(ESEMPIO, encoding='utf-8') as _f:
    TESTO = _f.read()
GUASTI = {
    'malformato': b'<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader>',
    'vuoto': b'',
    'latin-1 senza dichiarazione': TESTO.replace('Allineate', 'Allineate caff\u00e8', 1).encode('latin-1', 'replace'),
    'identificatori duplicati': TESTO.replace('xml:id="ch-2026-08-07"', 'xml:id="ch-2026-12-02"', 1).encode('utf-8'),
}


def esegui(*args, cwd=None):
    return subprocess.run([sys.executable, '-X', 'utf8'] + [str(a) for a in args], cwd=cwd or RADICE,
                          capture_output=True, text=True, encoding='utf-8', timeout=LIMITE)


def script(nome):
    return os.path.join(RADICE, 'scripts', nome)


class Guasti(unittest.TestCase):

    def assertErroreChiaro(self, r):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertTrue(r.stderr.startswith('errore: '), r.stderr)
        self.assertNotIn('Traceback', r.stderr)

    def test_ogni_script_su_ogni_ingresso_guasto(self):
        for nome, dati in GUASTI.items():
            with tempfile.TemporaryDirectory() as tmp:
                ing = os.path.join(tmp, 'ingresso.xml')
                with open(ing, 'wb') as f:
                    f.write(dati)
                out = os.path.join(tmp, 'uscita.xml')
                msg = os.path.join(tmp, 'msg.txt')
                with open(msg, 'w', encoding='utf-8') as f:
                    f.write('controllo(): prova\n\nCategoria: quality-assurance\n')
                comandi = {
                    'valida.py': [script('valida.py'), 'base', ing],
                    'converti_tei.py': [script('converti_tei.py'), ing, MAPPA_CASTELLO, out],
                    'converti_castello.py': [script('converti_castello.py'), ing, MAPPA_CASTELLO, out],
                    'converti_libero.py': [script('converti_libero.py'), ing, out],
                    'esegui_registro.py': [script('esegui_registro.py'), ing, out],
                    'rilascia.py': [script('rilascia.py'), ing, '2026-12-22'],
                    'genera_voce.py': [script('genera_voce.py'), msg, '2026-12-22', '#editor', ing],
                }
                for s, args in comandi.items():
                    with self.subTest(ingresso=nome, script=s):
                        r = esegui(*args)
                        self.assertErroreChiaro(r)
                        self.assertEqual(sorted(os.listdir(tmp)), ['ingresso.xml', 'msg.txt'], 'uscita scritta')
                        with open(ing, 'rb') as f:
                            self.assertEqual(f.read(), dati, 'ingresso riscritto')

    def test_date_impossibili(self):
        """Una data impossibile è un errore della regola data, a ogni grado, anche dove entra in un confronto
        di date (la voce sostituita di motivazione-2): prima della correzione la prima passava e la seconda
        fermava la validazione con una traccia Python."""
        for vecchia, nuova in (('when="2026-12-02"', 'when="2026-13-45"'), ('when="2026-07-29"', 'when="2026-02-30"')):
            with tempfile.TemporaryDirectory() as tmp:
                ing = os.path.join(tmp, 'ingresso.xml')
                with open(ing, 'w', encoding='utf-8') as f:
                    f.write(TESTO.replace(vecchia, nuova, 1))
                for g in ('base', 'genetico', 'complesso'):
                    with self.subTest(nuova, grado=g):
                        r = esegui(script('valida.py'), g, ing)
                        self.assertEqual(r.returncode, 1, r.stderr)
                        self.assertIn('errore [data]', r.stdout)
                        self.assertIn(nuova[6:-1] + ' non è una data valida', r.stdout)

    def test_ingresso_senza_voci(self):
        with tempfile.TemporaryDirectory() as tmp:
            for nome, testo in (('vuoto.md', ''), ('solo-titolo.md', '# Registro\n'),
                                ('tei.xml', TESTO[:TESTO.index('<revisionDesc')] + '<revisionDesc/></teiHeader></TEI>')):
                with self.subTest(nome):
                    ing = os.path.join(tmp, nome)
                    with open(ing, 'w', encoding='utf-8') as f:
                        f.write(testo)
                    r = esegui(script('converti_libero.py'), ing, os.path.join(tmp, 'uscita.xml'))
                    self.assertErroreChiaro(r)
                    self.assertFalse(os.path.exists(os.path.join(tmp, 'uscita.xml')))


    def test_data_con_l_ora_nella_conversione(self):
        """Una voce datata con l'ora (when="2014-07-18T00:00:00Z", come in Perseus) riceve un identificatore
        valido: prima della correzione converti_libero.py ne ricavava ch-2014-07-18T00:00:00Z, che non è un
        xml:id, e il documento convertito non si poteva più leggere."""
        with open(os.path.join(RADICE, 'esempi', 'reali', 'eltec-ENG18400_Trollope-teiHeader.xml'), encoding='utf-8') as f:
            testo = f.read().replace('<change when="2019-11-09">', '<change when="2014-07-18T00:00:00Z">', 1)
        with tempfile.TemporaryDirectory() as tmp:
            ing, out = os.path.join(tmp, 'ingresso.xml'), os.path.join(tmp, 'uscita.xml')
            with open(ing, 'w', encoding='utf-8') as f:
                f.write(testo)
            r = esegui(script('converti_libero.py'), ing, out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('ch-2014-07-18 ', r.stdout)
            r = esegui(script('valida.py'), 'base', out)
            self.assertEqual(r.returncode, 1, r.stderr)  # valido no: mancano tipo e agente; leggibile sì
            self.assertNotIn('non è una data valida', r.stdout)


class FormeEquivalenti(unittest.TestCase):
    """Lo stesso contenuto in forme diverse dà gli stessi esiti."""

    FORME = {
        'BOM': lambda t: b'\xef\xbb\xbf' + t.encode('utf-8'),
        'fine riga misti': lambda t: ''.join(r + ('\r\n' if i % 2 else '\n') for i, r in enumerate(t.split('\n'))).encode('utf-8'),
        'non NFC': lambda t: unicodedata.normalize('NFD', t).encode('utf-8'),
        'latin-1 dichiarato': lambda t: t.replace('encoding="UTF-8"', 'encoding="ISO-8859-1"', 1).encode('latin-1'),
        'UTF-16': lambda t: t.replace('encoding="UTF-8"', 'encoding="UTF-16"', 1).encode('utf-16'),
    }

    def test_validazione(self):
        self.assertIn('encoding="UTF-8"', TESTO)
        guasto = TESTO.replace('ana="#fase-stabilizzazione-modello" target="#impact-I"', 'ana="#fase-stabilizzazione-modello"')
        with tempfile.TemporaryDirectory() as tmp:
            for testo in (TESTO, guasto):
                rif = os.path.join(tmp, 'rif.xml')
                with open(rif, 'w', encoding='utf-8') as f:
                    f.write(testo)
                atteso = esegui(script('valida.py'), 'complesso', rif)
                for nome, forma in self.FORME.items():
                    with self.subTest(forma=nome, valido=testo is TESTO):
                        p = os.path.join(tmp, 'forma.xml')
                        with open(p, 'wb') as f:
                            f.write(forma(testo))
                        r = esegui(script('valida.py'), 'complesso', p)
                        self.assertEqual((r.returncode, r.stdout), (atteso.returncode, atteso.stdout), r.stderr)

    def test_conversione_libera(self):
        with open(os.path.join(RADICE, 'esempi', 'ingressi', 'CHANGELOG.md'), encoding='utf-8') as f:
            testo = f.read()
        mappa = os.path.join(RADICE, 'esempi', 'mappe', 'mappa-esempio.json')
        with tempfile.TemporaryDirectory() as tmp:
            def converti(dati, nome):
                os.makedirs(os.path.join(tmp, nome))  # stesso nome del file: la fonte entra nel TEI
                ing = os.path.join(tmp, nome, 'CHANGELOG.md')
                with open(ing, 'wb') as f:
                    f.write(dati)
                out = os.path.join(tmp, nome, 'uscita.xml')
                r = esegui(script('converti_libero.py'), ing, out, '--mappa', mappa, '--agente', 'Luciano Longo',
                           '--titolo', 'Prova')
                self.assertEqual(r.returncode, 0, r.stderr)
                with open(out, 'rb') as f:
                    return f.read()
            atteso = converti(testo.encode('utf-8'), 'rif')
            for nome in ('BOM', 'fine riga misti'):
                with self.subTest(forma=nome):
                    self.assertEqual(converti(self.FORME[nome](testo), nome), atteso)


class Grande(unittest.TestCase):

    def test_registro_molto_grande(self):
        """Cinquemila voci in più (circa 0,6 MB), generate nella prova e non salvate: la validazione finisce entro
        il limite e dà gli stessi esiti dell'esempio. Misura del 22/12/2026: 2000 voci 2,9 s, 10000 voci 32 s
        al grado complesso, cioè una crescita più che lineare."""
        voci = ''.join('<change xml:id="ch-x%d" when="2026-12-04" who="#editor" type="controllo" '
                       'ana="#fase-quality-assurance">Voce %d.</change>\n' % (i, i) for i in range(5000))
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'grande.xml')
            with open(p, 'w', encoding='utf-8') as f:
                f.write(TESTO.replace('<listChange type="aperta">', '<listChange type="aperta">' + voci, 1))
            r = esegui(script('valida.py'), 'complesso', p)
            self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, 'esito: valido · 0 errori, 0 avvertimenti'))
            shutil.copy(p, os.path.join(tmp, 'copia.xml'))
            r = esegui(script('esegui_registro.py'), p, os.path.join(tmp, 'uscita.xml'))
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
