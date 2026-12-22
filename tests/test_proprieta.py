"""Proprietà delle trasformazioni.
- Determinismo: lo stesso ingresso dà la stessa uscita byte per byte, anche con un seme diverso per l'ordine
  degli insiemi di Python (PYTHONHASHSEED), che è la fonte più comune di uscite instabili.
- Idempotenza: ripetere una trasformazione sulla propria uscita non cambia nulla, oppure la trasformazione
  rifiuta di ripetersi senza toccare il file (rilascia.py).
- Andata e ritorno: nessuno script converte dal TEI verso un altro formato; il ritorno previsto è la
  riconversione dell'uscita in formato tei, che deve dare la stessa uscita (converti_libero.py, docstring).
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import os, shutil, subprocess, sys, tempfile, unittest

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
E = os.path.join(RADICE, 'esempi')
MAPPA = os.path.join(E, 'mappe', 'mappa-esempio.json')
CASTELLO = (os.path.join(E, 'castello', 'castello-anima-teiHeader-48f8e53.xml'),
            os.path.join(E, 'castello', 'mappa-categorie-castello.json'))
INGRESSI = [os.path.join(E, 'ingressi', n) for n in ('CHANGELOG.md', 'note-di-lavoro.txt', 'diario.md')] + \
           [os.path.join(E, 'esempio-complesso.xml'), CASTELLO[0]]


def guasto(cwd):
    """L'esempio con due categorie riportate al prefisso fase_: la manutenzione del 6 maggio ha qualcosa da fare."""
    with open(os.path.join(E, 'esempio-complesso.xml'), encoding='utf-8') as f:
        t = f.read()
    for c in ('fase-criteri-ecdotici', 'fase-stabilizzazione-modello'):
        t = t.replace('<category xml:id="%s"' % c, '<category xml:id="fase_%s"' % c[5:], 1)
    p = os.path.join(cwd, 'guasto.xml')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(t)
    return p


LOG = ('\x1e2026-12-20\x1fLuciano Longo\x1fll@example.org\x1fcontrollo(): prima prova\n\nCategoria: verifica\n'
       '\x1e2026-12-22\x1fLuciano Longo\x1fll@example.org\x1fcontrollo(): seconda prova\n\nCategoria: verifica\n')


def esegui(cwd, *args, seme='0', ok=True):
    r = subprocess.run([sys.executable, '-X', 'utf8'] + list(args), cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', timeout=300, env=dict(os.environ, PYTHONHASHSEED=seme))
    if ok and r.returncode:
        raise AssertionError(' '.join(args) + '\n' + r.stdout + r.stderr)
    return r


def leggi(p):
    with open(p, 'rb') as f:
        return f.read()


def s(nome):
    return os.path.join(RADICE, 'scripts', nome)


def trasformazioni(cwd, seme):
    """Esegue ogni trasformazione nella cartella cwd e restituisce {nome: byte prodotti, stdout compreso}."""
    shutil.copy(os.path.join(E, 'esempio-complesso.xml'), os.path.join(cwd, 'rilascio.xml'))
    shutil.copy(os.path.join(E, 'esempio-complesso.xml'), os.path.join(cwd, 'voce.xml'))
    shutil.copy(os.path.join(RADICE, 'registro.xml'), os.path.join(cwd, 'registro.xml'))
    with open(os.path.join(cwd, 'log.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(LOG)
    passi = [('converti_castello', [s('converti_castello.py'), *CASTELLO, 'castello.xml'], ['castello.xml']),
             ('esegui_registro', [s('esegui_registro.py'), guasto(cwd), 'eseguito.xml'],
              ['eseguito.xml', 'eseguito.xml.deprecazioni.json']),
             ('rilascia', [s('rilascia.py'), 'rilascio.xml', '2026-12-22'], ['rilascio.xml']),
             ('genera_voce', [s('genera_voce.py'), os.path.join(E, 'messaggi', 'msg-2026-05-06.txt'), '2026-12-22',
                              '#editor', 'voce.xml'], ['voce.xml']),
             ('genera_voce --log', [s('genera_voce.py'), '--log', 'log.txt', 'registro.xml'], ['registro.xml']),
             ('valida', [s('valida.py'), 'complesso', 'castello.xml'], [])]
    passi += [('converti_libero %s' % os.path.basename(i), [s('converti_libero.py'), i, 'libero-%d.xml' % n, '--mappa',
               MAPPA, '--agente', 'Luciano Longo'], ['libero-%d.xml' % n]) for n, i in enumerate(INGRESSI)]
    passi += [('odd2sch %s' % g, [s('odd2sch.py'), os.path.join(RADICE, 'odd', 'changelog-%s.odd.xml' % g), g + '.sch'],
               [g + '.sch']) for g in ('base', 'genetico', 'complesso')]
    uscite = {}
    for nome, args, file in passi:
        r = esegui(cwd, *args, seme=seme, ok=nome != 'valida')
        uscite[nome] = r.stdout.encode('utf-8') + b''.join(leggi(os.path.join(cwd, f)) for f in file)
    return uscite


class Determinismo(unittest.TestCase):

    def test_stessa_uscita_byte_per_byte(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            prima, seconda = trasformazioni(a, '0'), trasformazioni(b, '4242')
            self.assertEqual(sorted(prima), sorted(seconda))
            for nome in prima:
                with self.subTest(nome):
                    self.assertEqual(prima[nome], seconda[nome])


class Idempotenza(unittest.TestCase):

    def test_converti_libero_riconvertito(self):
        """Andata e ritorno: l'uscita riconvertita in formato tei resta identica."""
        with tempfile.TemporaryDirectory() as tmp:
            for n, i in enumerate(INGRESSI):
                with self.subTest(os.path.basename(i)):
                    esegui(tmp, s('converti_libero.py'), i, 'uno.xml', '--mappa', MAPPA, '--agente', 'Luciano Longo')
                    esegui(tmp, s('converti_libero.py'), 'uno.xml', 'due.xml', '--formato', 'tei')
                    self.assertEqual(leggi(os.path.join(tmp, 'due.xml')), leggi(os.path.join(tmp, 'uno.xml')))

    def test_esegui_registro_due_volte(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = esegui(tmp, s('esegui_registro.py'), guasto(tmp), 'uno.xml')
            self.assertIn('sostituisci-prefisso', r.stdout)
            esegui(tmp, s('esegui_registro.py'), 'uno.xml', 'due.xml')
            self.assertEqual(leggi(os.path.join(tmp, 'due.xml')), leggi(os.path.join(tmp, 'uno.xml')))
            self.assertEqual(leggi(os.path.join(tmp, 'due.xml.deprecazioni.json')),
                             leggi(os.path.join(tmp, 'uno.xml.deprecazioni.json')))

    def test_rilascia_due_volte(self):
        """La seconda chiusura non trova voci: rifiuta con un messaggio e non tocca il file."""
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'r.xml')
            shutil.copy(os.path.join(E, 'esempio-complesso.xml'), p)
            esegui(tmp, s('rilascia.py'), 'r.xml', '2026-12-22')
            prima = leggi(p)
            r = esegui(tmp, s('rilascia.py'), 'r.xml', '2026-12-23', ok=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('Nessuna voce da rilasciare', r.stderr)
            self.assertEqual(leggi(p), prima)

    def test_genera_voce_dallo_stesso_registro_di_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(os.path.join(RADICE, 'registro.xml'), os.path.join(tmp, 'r.xml'))
            with open(os.path.join(tmp, 'log.txt'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(LOG)
            esegui(tmp, s('genera_voce.py'), '--log', 'log.txt', 'r.xml')
            prima = leggi(os.path.join(tmp, 'r.xml'))
            r = esegui(tmp, s('genera_voce.py'), '--log', 'log.txt', 'r.xml')
            self.assertIn('voci registrate: 0; già presenti: 2', r.stdout)
            self.assertEqual(leggi(os.path.join(tmp, 'r.xml')), prima)

    def test_converti_tei_sulla_propria_uscita(self):
        """Riconvertire la testata già convertita non cambia nulla. Prima della correzione le categorie superiori
        (fase-decisione…) si aggiungevano di nuovo, e il documento aveva identificatori duplicati."""
        with tempfile.TemporaryDirectory() as tmp:
            esegui(tmp, s('converti_castello.py'), *CASTELLO, 'uno.xml')
            esegui(tmp, s('converti_castello.py'), 'uno.xml', CASTELLO[1], 'due.xml')
            self.assertEqual(leggi(os.path.join(tmp, 'due.xml')), leggi(os.path.join(tmp, 'uno.xml')))


if __name__ == '__main__':
    unittest.main()
