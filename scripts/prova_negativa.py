"""Gli otto errori del §5.4: introduce un errore alla volta nel registro d'esempio e verifica che la
grammatica, al grado complesso, lo segnali con la regola attesa.
Uso: py -3.13 -X utf8 scripts/prova_negativa.py
Lavora in una cartella temporanea; non scrive nel repository. Esce con 1 se un errore sfugge.
(La batteria completa, un caso per ogni regola, è in tests/casi_negativi.py.)
"""
import os, sys, tempfile
import valida

ESEMPIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'esempi', 'esempio-complesso.xml')
# (descrizione, testo da sostituire, sostituto, regola che deve segnalarlo)
CASI = [
    ('decisione senza @target', 'ana="#fase-criteri-ecdotici" target="#impact-I"', 'ana="#fase-criteri-ecdotici"', 'due-tempi-4'),
    ('numero di release incoerente con i tipi', 'type="release" n="2.0.0"', 'type="release" n="1.1.0"', 'release-numero'),
    ('voce IA senza validazione collegata', '\n                corresp="#ch-2026-02-21-val"', '', 'agenti-2'),
    ('marcatura genetica che punta al registro', '<add change="#genesi-T3">', '<add change="#ch-2026-05-06">', 'due-tempi'),
    ('categoria sotto la superiore sbagliata', 'type="manutenzione"\n                ana="#fase-riorganizzazione-tassonomie"',
     'type="manutenzione"\n                ana="#fase-quality-assurance"', 'categoria-coerente'),
    ('tipo fuori dalla lista chiusa', 'type="controllo"\n                ana="#fase-quality-assurance">Allineate',
     'type="verifica"\n                ana="#fase-quality-assurance">Allineate', 'attributi'),
    ('agente non dichiarato', 'who="#editor" type="controllo"\n                ana="#fase-quality-assurance">Allineate',
     'who="#llongo" type="controllo"\n                ana="#fase-quality-assurance">Allineate', 'agenti'),
    ('sostituzione che punta a una voce inesistente', '#ch-2026-07-29"/>', '#ch-2026-07-30"/>', 'motivazione-2'),
]


def prova():
    """[(descrizione, segnalato, esiti)] per gli otto casi."""
    with open(ESEMPIO, encoding='utf-8') as f:
        base = f.read()
    risultati = []
    with tempfile.TemporaryDirectory() as tmp:
        for nome, a, b, regola in CASI:
            assert base.count(a) == 1, nome
            p = os.path.join(tmp, 'neg.xml')
            with open(p, 'w', encoding='utf-8') as f:
                f.write(base.replace(a, b))
            esiti = valida.valida('complesso', p)
            risultati.append((nome, any(r != 'warning' and reg == regola for r, reg, _, _ in esiti), esiti))
    return risultati


if __name__ == '__main__':
    risultati = prova()
    for nome, segnalato, esiti in risultati:
        print('## %s: %s' % (nome, 'segnalato' if segnalato else 'NON SEGNALATO'))
        print(valida.rapporto(esiti))
    print('errori segnalati: %d su %d' % (sum(s for _, s, _ in risultati), len(risultati)))
    sys.exit(0 if all(s for _, s, _ in risultati) else 1)
