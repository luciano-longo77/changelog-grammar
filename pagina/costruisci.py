"""Costruisce il sito della pagina (GitHub Pages) in una cartella.
Uso: py -3.13 pagina/costruisci.py <cartella>
Copia la pagina, gli script e gli schemi che usa e gli esempi; scarica la ruota (wheel) di elementpath
nella versione di requirements.txt, che il sito serve da sé: così la pagina non chiama altri indirizzi
oltre a quelli di Pyodide. La cartella viene svuotata e riscritta.
"""
import json, os, re, shutil, subprocess, sys, html as html_lib

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# File da copiare così come sono
FILE = {  # percorso nel sito: percorso nel repository
'index.html': 'pagina/index.html', 
'stile.css': 'pagina/stile.css', 
'app.js': 'pagina/app.js',
'docs.html': 'pagina/docs.html',
'docs-loader.js': 'pagina/docs-loader.js',
'ponte.py': 'pagina/ponte.py', 
'LICENSE': 'LICENSE',
**{'caratteri/' + f: 'pagina/caratteri/' + f for f in (
    'inter-latin.woff2', 'inter-latin-ext.woff2',
    'cormorant-garamond-latin.woff2', 'cormorant-garamond-latin-ext.woff2',
    'cormorant-garamond-corsivo-latin.woff2', 'cormorant-garamond-corsivo-latin-ext.woff2',
    'OFL-inter.txt', 'OFL-cormorant-garamond.txt')},
'scripts/genera_voce.py': 'scripts/genera_voce.py', 
'scripts/converti_libero.py': 'scripts/converti_libero.py',
'scripts/valida.py': 'scripts/valida.py',
'schematron/base.sch': 'schematron/base.sch', 
'schematron/genetico.sch': 'schematron/genetico.sch', 
'schematron/complesso.sch': 'schematron/complesso.sch',
'esempi/ingressi/CHANGELOG.md': 'esempi/ingressi/CHANGELOG.md',
'esempi/ingressi/note-di-lavoro.txt': 'esempi/ingressi/note-di-lavoro.txt',
'esempi/ingressi/diario.md': 'esempi/ingressi/diario.md',
'esempi/esempio-complesso.xml': 'esempi/esempio-complesso.xml',
'esempi/mappe/mappa-esempio.json': 'esempi/mappe/mappa-esempio.json',
}

# File Markdown da convertire in HTML
MD_FILES = {
    'README.md': 'docs/readme.html',
    'docs/regole.md': 'docs/regole.html',
    'docs/sintassi-della-voce.md': 'docs/sintassi-della-voce.html',
    'docs/scheda.md': 'docs/scheda.html',
    'docs/pubblicazione.md': 'docs/pubblicazione.html',
    'docs/prove.md': 'docs/prove.html'
}

# Mappa per link interni
MD_TO_ANCHOR = {
    'README.md': '#readme',
    'docs/regole.md': '#regole',
    'docs/sintassi-della-voce.md': '#sintassi',
    'docs/scheda.md': '#scheda',
    'docs/pubblicazione.md': '#pubblicazione',
    'docs/prove.md': '#prove'
}

def slugify(text):
    """Genera un ID ancorabile secondo le regole GitHub."""
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text) # Rimuove punteggiatura
    text = re.sub(r'[\s_]+', '-', text) # Spazi e underscore in trattini
    return text.strip('-')

def resolve_path(base_path, link_path):
    """Risolve un percorso relativo rispetto alla cartella del file sorgente."""
    if link_path.startswith(('http://', 'https://', 'mailto:', '#')):
        return link_path
    
    base_dir = os.path.dirname(base_path)
    resolved = os.path.normpath(os.path.join(base_dir, link_path))
    # Normalizza per usare / invece di \
    resolved = resolved.replace('\\', '/')
    return resolved

def unisci_righe(righe):
    """Unisce le righe spezzate a capo dello stesso paragrafo o della stessa voce di elenco."""
    inizio_blocco = re.compile(r'^\s*(#{1,6}\s|[-*]\s|\d+\.\s|\||```|>)')
    uscita, in_codice = [], False
    for riga in righe:
        if riga.strip().startswith('```'):
            in_codice = not in_codice
            uscita.append(riga)
            continue
        if in_codice:
            uscita.append(riga)
            continue
        prec = uscita[-1] if uscita else ''
        if (riga.strip() and prec.strip() and not inizio_blocco.match(riga)
                and not re.match(r'^\s*(#{1,6}\s|\||```)', prec)):
            uscita[-1] = prec.rstrip() + ' ' + riga.strip()
        else:
            uscita.append(riga)
    return uscita

def parse_markdown_to_html(md_content, source_path):
    """
    Converte Markdown in HTML usando solo la libreria standard.
    Supporta: Titoli (#), Paragrafi, Liste (-, *, 1.) anche annidate, Codice (```, `), Grassetto (**),
    Corsivo (*), Link ([]()), Tabelle (|).
    Un elenco resta aperto fino alla prima riga non rientrata che non ne fa parte: un blocco di codice
    o un paragrafo rientrati sotto una voce stanno dentro quella voce, e la numerazione continua.
    """
    lines = unisci_righe(md_content.split('\n'))
    html_lines = []
    in_code_block = False
    code_buffer = []
    code_indent = 0
    in_table = False
    table_rows = []
    # Pila degli elenchi aperti: (tipo, rientro della voce, rientro del contenuto)
    liste = []

    def rientro(riga):
        return len(riga) - len(riga.lstrip(' '))

    def chiudi_liste(fino_a=0):
        """Chiude gli elenchi della pila finché ne restano fino_a."""
        while len(liste) > fino_a:
            tipo = liste.pop()[0]
            html_lines.append(f'</li></{tipo}>')

    def dentro_voce(riga):
        """True se la riga, per rientro, continua la voce di elenco aperta."""
        return bool(liste) and rientro(riga) >= liste[-1][2]

    i = 0
    while i < len(lines):
        line = lines[i]

        # Gestione blocchi di codice
        if line.strip().startswith('```'):
            if in_code_block:
                # Fine blocco
                html_lines.append('<pre><code>' + html_lib.escape('\n'.join(code_buffer)) + '</code></pre>')
                code_buffer = []
                in_code_block = False
            else:
                # Inizio blocco: dentro la voce aperta se è rientrato sotto di essa
                if liste and not dentro_voce(line):
                    chiudi_liste()
                if in_table:
                    html_lines.append('</tbody></table>')
                    in_table = False
                    table_rows = []
                code_indent = rientro(line)
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            # Toglie il rientro del blocco, non quello interno al codice
            togli = min(code_indent, rientro(line))
            code_buffer.append(line[togli:])
            i += 1
            continue

        # Righe vuote: non chiudono gli elenchi, che restano aperti fino alla riga successiva
        if not line.strip():
            if in_table:
                html_lines.append('</tbody></table>')
                in_table = False
                table_rows = []
            i += 1
            continue

        ul_match = re.match(r'^(\s*)([-*])\s+(.*)$', line)
        ol_match = re.match(r'^(\s*)(\d+)\.\s+(.*)$', line)

        # Liste
        if ul_match or ol_match:
            if ul_match:
                tipo, ind, contenuto = 'ul', len(ul_match.group(1)), ul_match.group(3)
                ind_contenuto = ind + len(ul_match.group(2)) + 1
                numero = None
            else:
                tipo, ind, contenuto = 'ol', len(ol_match.group(1)), ol_match.group(3)
                ind_contenuto = ind + len(ol_match.group(2)) + 2
                numero = int(ol_match.group(2))
            # Chiude gli elenchi più rientrati di questa voce
            while liste and ind < liste[-1][1]:
                chiudi_liste(len(liste) - 1)
            apri = True
            if liste and ind < liste[-1][2]:
                # Stesso livello: la voce continua l'elenco, salvo che cambi il tipo
                if liste[-1][0] == tipo:
                    html_lines.append('</li>')
                    apri = False
                else:
                    chiudi_liste(len(liste) - 1)
            if apri:
                # Nuovo elenco, di primo livello o annidato nella voce aperta
                inizio = f' start="{numero}"' if numero not in (None, 1) else ''
                html_lines.append(f'<{tipo}{inizio}>')
                liste.append((tipo, ind, ind_contenuto))
            html_lines.append(f'<li>{process_inline(contenuto, source_path)}')
            i += 1
            continue

        # Paragrafo rientrato sotto una voce: resta nella voce
        if dentro_voce(line):
            html_lines.append(f'<p>{process_inline(line.strip(), source_path)}</p>')
            i += 1
            continue

        # Ogni altra riga chiude gli elenchi aperti
        chiudi_liste()

        # Titoli
        title_match = re.match(r'^(#{1,6})\s+(.*)$', line)
        if title_match:
            level = len(title_match.group(1))
            text = title_match.group(2).strip()
            anchor_id = slugify(text)
            # Processa inline markdown nel titolo
            text_html = process_inline(text, source_path)
            html_lines.append(f'<h{level} id="{anchor_id}">{text_html}</h{level}>')
            i += 1
            continue

        # Tabelle
        if line.strip().startswith('|') and line.strip().endswith('|'):
            if not in_table:
                in_table = True
                html_lines.append('<table>')

            cells = [c.strip() for c in line.strip('|').split('|')]

            # Controlla se è la riga separatore (---)
            if all(re.match(r'^:?-+:?$', c) for c in cells if c):
                # Header row detected previously
                if len(table_rows) > 0:
                    # Renderizza header
                    html_lines.append('<thead><tr>')
                    for cell in table_rows[0]:
                        html_lines.append(f'<th>{process_inline(cell, source_path)}</th>')
                    html_lines.append('</tr></thead><tbody>')
                    table_rows = [] # Reset per body
                i += 1
                continue

            if '<tbody>' in html_lines[-1] or html_lines[-1] == '</tr>':
                # Riga del corpo della tabella
                html_lines.append('<tr>')
                for cell in cells:
                    html_lines.append(f'<td>{process_inline(cell, source_path)}</td>')
                html_lines.append('</tr>')
            else:
                table_rows.append(cells)
            i += 1
            continue
        elif in_table:
            # Fine tabella
            html_lines.append('</tbody></table>')
            in_table = False
            # Non continuare, processa la riga corrente come normale

        # Paragrafo normale
        html_lines.append(f'<p>{process_inline(line, source_path)}</p>')
        i += 1

    # Chiusure eventuali
    chiudi_liste()
    if in_table:
        html_lines.append('</tbody></table>')

    return '\n'.join(html_lines)

def process_inline(text, source_path):
    """Processa formattazione inline: bold, italic, code, links."""
    # Estrai codice inline e sostituisci con placeholder
    code_blocks = []
    def extract_code(match):
        code_blocks.append(match.group(1))
        return f'\x00CODICE{len(code_blocks)-1}\x00'
    
    text = re.sub(r'`([^`]+)`', extract_code, text)
    
    # Escape HTML del testo rimanente
    text = html_lib.escape(text)
    
    # Bold **text** or __text__
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'__(.*?)__', r'<strong>\1</strong>', text)
    
    # Italic *text* or _text_
    text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', text)
    text = re.sub(r'(?<!\w)_(.*?)_(?!\w)', r'<em>\1</em>', text)
    
    # Links [text](url)
    def replace_link(match):
        txt = match.group(1)
        url = match.group(2)
        
        # Ancore interne (#titolo)
        if url.startswith('#'):
            return f'<a href="{url}">{txt}</a>'
        
        # Link esterni (http, https, mailto)
        if url.startswith(('http://', 'https://', 'mailto:')):
            return f'<a href="{url}">{txt}</a>'
        
        # Risolvi percorso relativo
        resolved = resolve_path(source_path, url)
        
        # Controlla se è uno dei 5 file .md documentati
        if resolved in MD_TO_ANCHOR:
            # Link interno alla pagina docs
            anchor = MD_TO_ANCHOR[resolved]
            return f'<a href="{anchor}">{txt}</a>'
        
        # Altri file non .md -> GitHub
        if not resolved.endswith('.md'):
            github_url = 'https://github.com/luciano-longo77/changelog-grammar/blob/main/' + resolved
            return f'<a href="{github_url}">{txt}</a>'
        
        # Altri file .md non documentati -> GitHub
        github_url = 'https://github.com/luciano-longo77/changelog-grammar/blob/main/' + resolved
        return f'<a href="{github_url}">{txt}</a>'
        
    text = re.sub(r'\[(.*?)\]\((.*?)\)', replace_link, text)
    
    # Reinserisci i blocchi di codice inline
    for idx, code in enumerate(code_blocks):
        escaped_code = html_lib.escape(code)
        text = text.replace(f'\x00CODICE{idx}\x00', f'<code>{escaped_code}</code>')
    
    return text

def costruisci(sito):
    if os.path.exists(sito):
        shutil.rmtree(sito)
    
    # Copia file statici
    for dest, src in FILE.items():
        os.makedirs(os.path.dirname(os.path.join(sito, dest)) or sito, exist_ok=True)
        src_path = os.path.join(RADICE, src)
        if os.path.exists(src_path):
            shutil.copyfile(src_path, os.path.join(sito, dest))
        else:
            print(f"Avvertenza: File sorgente mancante {src}")

    # Converti Markdown in HTML
    docs_dir = os.path.join(sito, 'docs')
    os.makedirs(docs_dir, exist_ok=True)
    
    for src_md, dest_html in MD_FILES.items():
        src_path = os.path.join(RADICE, src_md)
        dest_path = os.path.join(sito, dest_html)
        
        if not os.path.exists(src_path):
            print(f"Avvertenza: File MD mancante {src_md}")
            continue
            
        with open(src_path, encoding='utf-8') as f:
            md_content = f.read()
        
        html_content = parse_markdown_to_html(md_content, src_md)
        
        # Wrappa in un div per facilitare l'iniezione nel viewer
        wrapped_html = f"<div class='doc-section'>{html_content}</div>"
        
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write(wrapped_html)

    # Download wheels
    with open(os.path.join(RADICE, 'requirements.txt'), encoding='utf-8') as f:
        versione = re.search(r'^elementpath==(\S+)', f.read(), re.M).group(1)
    ruote = os.path.join(sito, 'ruote')
    os.makedirs(ruote, exist_ok=True)
    subprocess.run([sys.executable, '-m', 'pip', 'download', 'elementpath==' + versione, '--no-deps',
        '--only-binary=:all:', '--quiet', '--disable-pip-version-check', '-d', ruote], check=True)
    with open(os.path.join(ruote, 'elenco.json'), 'w', encoding='utf-8') as f:
        json.dump(sorted(n for n in os.listdir(ruote) if n.endswith('.whl')), f)
        
    open(os.path.join(sito, '.nojekyll'), 'w').close()

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    costruisci(sys.argv[1])
