"""Ingressi reali, non costruiti per la grammatica: due testate TEI di edizioni pubbliche con licenza aperta
(esempi/reali/, fonti e licenze nel README della cartella). Ogni testata si valida così com'è e dopo la
conversione libera (formato tei); gli esiti attesi sono fissati qui e spiegati nel README.
Dove un ingresso reale ha messo in crisi la grammatica o la conversione, la correzione ha la sua prova qui o in test_tenuta.py.
Esecuzione: py -3.13 -X utf8 -m unittest discover -s tests -v
"""
import collections, os, subprocess, sys, tempfile, unittest

if not sys.flags.utf8_mode:
    raise SystemExit('Eseguire le prove con py -3.13 -X utf8: su Windows i messaggi accentati cambierebbero codifica.')

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(RADICE, 'scripts'))
import valida  # noqa: E402

REALI = os.path.join(RADICE, 'esempi', 'reali')
ELTEC = os.path.join(REALI, 'eltec-ENG18400_Trollope-teiHeader.xml')
DRACOR = os.path.join(REALI, 'dracor-gogol-revizor-teiHeader.xml')

# Abbreviazioni delle uscite: (regola, inizio del messaggio)
TIPO = ('attributi', "L'attributo @type")
CHI = ('attributi', "L'attributo @who")
ID = ('voce-identificata', 'Ogni voce del registro')
SCIOLTE = ('registro-in-release', 'Le voci non stanno sciolte')
SENZA_TIPO = ('registro-in-release-2', 'La voce sta in un listChange')
CREATION = ('tempo-autore', 'Il grado genetico richiede')
ANA = ('categoria-coerente', 'Ogni voce dichiara in @ana')
SOTTO = ('categoria-coerente', 'La categoria di fase sta sotto')


def conta(grado, p):
    c = collections.Counter()
    for _, reg, _, msg in valida.valida(grado, p):
        k = [k for k in (TIPO, CHI, ID, SCIOLTE, SENZA_TIPO, CREATION, ANA, SOTTO) if k[0] == reg and msg.startswith(k[1])]
        c[k[0] if k else (reg, msg)] += 1
    return dict(c)


def aggiungi(base, **altro):
    return {**base, **{globals()[k]: v for k, v in altro.items()}}


# n voci; sciolte: le voci stanno direttamente in revisionDesc; senza_tipo: in un listChange senza @type
def attesi(n, sciolte=False, senza_tipo=False):
    base = {TIPO: n, CHI: n, ID: n, **({SCIOLTE: 1} if sciolte else {}), **({SENZA_TIPO: n} if senza_tipo else {})}
    genetico = {**base, CREATION: 1}
    return {'base': base, 'genetico': genetico, 'complesso': {**genetico, ANA: n, SOTTO: n}}


ORIGINALI = {ELTEC: attesi(2, sciolte=True), DRACOR: attesi(9, senza_tipo=True)}


def converti(p, tmp):
    out = os.path.join(tmp, os.path.basename(p))
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(RADICE, 'scripts', 'converti_libero.py'), p, out],
                       capture_output=True, text=True, encoding='utf-8', timeout=120)
    return r, out


class Reali(unittest.TestCase):

    def test_fonti_documentate(self):
        with open(os.path.join(REALI, 'README.md'), encoding='utf-8') as f:
            readme = f.read()
        for p in ORIGINALI:
            with self.subTest(os.path.basename(p)):
                self.assertIn(os.path.basename(p), readme)

    def test_originali(self):
        """Le testate così come sono: nessuna è conforme, e ogni errore ha una causa nominata nel README."""
        for p, gradi in ORIGINALI.items():
            for g, atteso in gradi.items():
                with self.subTest(os.path.basename(p), grado=g):
                    self.assertEqual(conta(g, p), atteso)

    def test_conversione(self):
        """La conversione libera dà a ogni voce un identificatore e mette le sciolte nella lista aperta:
        restano gli errori che solo chi cura l'edizione può risolvere (tipo, agente, categoria, creation)."""
        with tempfile.TemporaryDirectory() as tmp:
            for p in (ELTEC, DRACOR):
                r, out = converti(p, tmp)
                self.assertEqual(r.returncode, 0, r.stderr)
                for g, atteso in ORIGINALI[p].items():
                    with self.subTest(os.path.basename(p), grado=g):
                        atteso = {k: v for k, v in atteso.items() if k not in (ID, SCIOLTE)}
                        self.assertEqual(conta(g, out), atteso)


if __name__ == '__main__':
    unittest.main()
