"""Costruisce il sito della pagina (GitHub Pages) in una cartella.
Uso: py -3.13 pagina/costruisci.py <cartella>
Copia la pagina, gli script e gli schemi che usa e gli esempi; scarica la ruota (wheel) di elementpath
nella versione di requirements.txt, che il sito serve da sé: così la pagina non chiama altri indirizzi
oltre a quelli di Pyodide. La cartella viene svuotata e riscritta.
"""
import json, os, re, shutil, subprocess, sys

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FILE = {  # percorso nel sito: percorso nel repository
    'index.html': 'pagina/index.html', 'stile.css': 'pagina/stile.css', 'app.js': 'pagina/app.js',
    'ponte.py': 'pagina/ponte.py', 'LICENSE': 'LICENSE',
    'scripts/genera_voce.py': 'scripts/genera_voce.py', 'scripts/converti_libero.py': 'scripts/converti_libero.py',
    'scripts/valida.py': 'scripts/valida.py',
    'schematron/base.sch': 'schematron/base.sch', 'schematron/genetico.sch': 'schematron/genetico.sch',
    'schematron/complesso.sch': 'schematron/complesso.sch',
    'esempi/ingressi/CHANGELOG.md': 'esempi/ingressi/CHANGELOG.md',
    'esempi/ingressi/note-di-lavoro.txt': 'esempi/ingressi/note-di-lavoro.txt',
    'esempi/ingressi/diario.md': 'esempi/ingressi/diario.md',
    'esempi/esempio-complesso.xml': 'esempi/esempio-complesso.xml',
    'esempi/mappe/mappa-esempio.json': 'esempi/mappe/mappa-esempio.json',
}


def costruisci(sito):
    if os.path.exists(sito):
        shutil.rmtree(sito)
    for dest, src in FILE.items():
        os.makedirs(os.path.dirname(os.path.join(sito, dest)) or sito, exist_ok=True)
        shutil.copyfile(os.path.join(RADICE, src), os.path.join(sito, dest))
    with open(os.path.join(RADICE, 'requirements.txt'), encoding='utf-8') as f:
        versione = re.search(r'^elementpath==(\S+)', f.read(), re.M).group(1)
    ruote = os.path.join(sito, 'ruote')
    subprocess.run([sys.executable, '-m', 'pip', 'download', 'elementpath==' + versione, '--no-deps',
                    '--only-binary=:all:', '--quiet', '--disable-pip-version-check', '-d', ruote], check=True)
    with open(os.path.join(ruote, 'elenco.json'), 'w', encoding='utf-8') as f:
        json.dump(sorted(n for n in os.listdir(ruote) if n.endswith('.whl')), f)
    open(os.path.join(sito, '.nojekyll'), 'w').close()


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    costruisci(sys.argv[1])
