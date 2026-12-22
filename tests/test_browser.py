"""Prova facoltativa della pagina in Edge (tests/browser/prova_pagina.mjs, playwright-core).
Si salta se manca node, se playwright-core non è installato (npm install in tests/browser), se Edge non c'è o
se Pyodide non è raggiungibile: la pagina lo carica dalla rete, quindi offline la prova non può girare.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import os, shutil, subprocess, sys, unittest

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SALTA = 77  # codice d'uscita con cui prova_pagina.mjs dice che non può girare


class Browser(unittest.TestCase):

    @unittest.skipUnless(shutil.which('node'), 'node non installato')
    def test_pagina_in_edge(self):
        r = subprocess.run(['node', os.path.join(RADICE, 'tests', 'browser', 'prova_pagina.mjs')], cwd=RADICE,
                           capture_output=True, text=True, encoding='utf-8', timeout=900,
                           env=dict(os.environ, CG_PYTHON=sys.executable))
        if r.returncode == SALTA:
            self.skipTest(r.stdout.strip().splitlines()[-1])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
