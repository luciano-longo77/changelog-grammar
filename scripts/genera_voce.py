"""Genera elementi <change> da messaggi scritti secondo la sintassi della voce (docs/sintassi-della-voce.md, §5.5).

Usi:
  py -3.13 -X utf8 scripts/genera_voce.py <messaggio.txt> <data AAAA-MM-GG> <agente, es. #editor> [<documento.xml>]
  py -3.13 -X utf8 scripts/genera_voce.py --git <cartella del repository> <documento.xml> [<intervallo, es. v1.0.0..HEAD>]
  py -3.13 -X utf8 scripts/genera_voce.py --log <log.txt> <documento.xml>

Con --git lo script legge il registro di Git (sola lettura) con il comando di COMANDO_GIT; con --log legge
l'uscita dello stesso comando salvata in un file (è la forma che usa l'interfaccia nel browser).
Dal commit ricava la data (data d'autore) e l'agente: l'autore del commit è l'agente dichiarato nella testata
la cui persName/orgName coincide con il nome, o il cui idno type="git" coincide con il nome o con l'email.
I commit il cui messaggio non segue la sintassi della voce si saltano; quelli già registrati (stessa voce,
identificatore a parte) non si registrano una seconda volta. Le voci entrano nella lista aperta.
"""
import re, subprocess, sys
from lxml import etree

T = '{http://www.tei-c.org/ns/1.0}'; X = '{http://www.w3.org/XML/1998/namespace}'
TIPI = ('decisione', 'aggiunta', 'correzione', 'manutenzione', 'controllo', 'dichiarazione')
FORMATO = '%x1e%ad%x1f%an%x1f%ae%x1f%B'
COMANDO_GIT = ['git', 'log', '--reverse', '--date=short', '--format=' + FORMATO]


def _frase(s):
    """Sintesi come prosa della voce (fig. 24): iniziale maiuscola, punto finale."""
    s = s.strip()
    s = s[:1].upper() + s[1:]
    return s if s.endswith(('.', '!', '?')) else s + '.'


def genera(msg, when, who, usati=()):
    righe = msg.strip().split('\n')
    m = re.match(r'^(\w+)\(([^)]*)\): (.+)$', righe[0])
    if not m or m.group(1) not in TIPI:
        raise ValueError('Intestazione non conforme alla sintassi della voce: ' + righe[0])
    tipo, bers, sintesi = m.groups()
    chiavi = ('Categoria', 'Collegata', 'Questione', 'Opzione', 'Opzione-scelta', 'Criterio', 'Sostituisce', 'Operazione')
    blocchi = [[r for r in b.splitlines() if r.strip()] for b in re.split(r'\n\s*\n', '\n'.join(righe[1:])) if b.strip()]
    ult = [re.match(r'^(' + '|'.join(chiavi) + r'): (.+)$', r) for r in blocchi[-1]] if blocchi else []
    if ult and all(ult) and (len(blocchi) > 1 or not righe[1].strip()):
        corpo, piede = [r.strip() for b in blocchi[:-1] for r in b if r.strip()], [p.groups() for p in ult]
    else:
        corpo, piede = [r.strip() for b in blocchi for r in b if r.strip()], []
    n = 1; xid = 'ch-' + when
    while xid in usati:
        n += 1; xid = 'ch-%s-%d' % (when, n)
    c = etree.Element(T + 'change', nsmap={None: T[1:-1]})
    c.set(X + 'id', xid); c.set('when', when); c.set('who', who); c.set('type', tipo)
    ana = [v for k, v in piede if k == 'Categoria']
    if ana:
        c.set('ana', ' '.join('#' + a.strip() for v in ana for a in v.split()))
    if bers.strip():
        c.set('target', ' '.join('#' + b.strip() for b in bers.split(',')))
    coll = [v for k, v in piede if k == 'Collegata']
    if coll:
        c.set('corresp', ' '.join('#' + v.strip() for v in coll))
    c.text = ' '.join([_frase(sintesi)] + corpo)
    rag = [(k, v) for k, v in piede if k in ('Questione', 'Opzione', 'Opzione-scelta', 'Criterio')]
    if rag:
        lista = etree.SubElement(c, T + 'list'); lista.set('type', 'motivazione')
        for k, v in rag:
            it = etree.SubElement(lista, T + 'item'); it.set('n', 'opzione' if k.startswith('Opzione') else k.lower()); it.text = v
            if k == 'Opzione-scelta':
                it.set('ana', '#scelta')
    for k, v in piede:
        if k == 'Sostituisce':
            p = etree.SubElement(c, T + 'ptr'); p.set('type', 'sostituisce'); p.set('target', '#' + v.strip())
        if k == 'Operazione':
            lista = etree.SubElement(c, T + 'list'); lista.set('type', 'operazione')
            for nome, val in zip(('azione', 'attributo', 'da', 'a'), v.split()):
                it = etree.SubElement(lista, T + 'item'); it.set('n', nome); it.text = val
    return c


def leggi_log(testo):
    """Commit dall'uscita di COMANDO_GIT: [(data, nome, email, messaggio)]."""
    commit = []
    for rec in testo.split('\x1e'):
        if rec.strip():
            data, nome, email, msg = rec.split('\x1f', 3)
            commit.append((data.strip(), nome.strip(), email.strip(), msg.strip()))
    return commit


def agente(d, nome, email):
    for e in list(d.iter(T + 'person')) + list(d.iter(T + 'org')):
        nomi = {' '.join(''.join(n.itertext()).split()) for n in e.iter(T + 'persName', T + 'orgName')}
        git = {(i.text or '').strip() for i in e.iter(T + 'idno') if i.get('type') == 'git'}
        if nome in nomi or nome in git or email in git:
            return '#' + e.get(X + 'id')
    raise ValueError('Autore del commit non dichiarato come agente nella testata: %s <%s>' % (nome, email))


def _forma(e, voce=True):
    """Forma confrontabile di una voce: identificatore e spazi esclusi."""
    attr = sorted((k, v) for k, v in e.attrib.items() if not (voce and k == X + 'id'))
    coda = '' if voce else ' '.join((e.tail or '').split())
    return (e.tag, tuple(attr), ' '.join((e.text or '').split()), tuple(_forma(f, False) for f in e), coda)


def registra(d, voce):
    """Mette la voce in cima alla lista aperta, creandola se manca."""
    rd = d.find('.//' + T + 'revisionDesc')
    ap = rd.find(T + "listChange[@type='aperta']")
    if ap is None:
        ap = etree.Element(T + 'listChange'); ap.set('type', 'aperta'); rd.insert(0, ap)
    ap.insert(0, voce)


def da_log(d, testo):
    """Registra nell'albero d le voci ricavate dai commit. Restituisce (registrate, saltate, già presenti)."""
    esistenti = {_forma(c) for c in d.iter(T + 'change')}
    usati = {c.get(X + 'id') for c in d.iter(T + 'change')}
    registrate, saltate, presenti = [], [], []
    for data, nome, email, msg in leggi_log(testo):
        try:
            voce = genera(msg, data, '', usati)  # prima la sintassi, poi l'agente
            voce.set('who', agente(d, nome, email))
        except ValueError as err:
            saltate.append((data, msg.split('\n')[0], str(err))); continue
        if _forma(voce) in esistenti:
            presenti.append(voce); continue
        registra(d, voce); usati.add(voce.get(X + 'id')); esistenti.add(_forma(voce)); registrate.append(voce)
    return registrate, saltate, presenti


def _rapporto(registrate, saltate, presenti):
    print('voci registrate: %d; già presenti: %d; commit saltati: %d' % (len(registrate), len(presenti), len(saltate)))
    for v in registrate:
        print('  + %s %s' % (v.get(X + 'id'), v.get('type')))
    for data, testa, err in saltate:
        print('  - %s %s (%s)' % (data, testa, err))


if __name__ == '__main__':
    try:
        a = sys.argv[1:]
        if len(a) >= 3 and a[0] in ('--git', '--log'):
            if a[0] == '--git':
                testo = subprocess.run(['git', '-C', a[1]] + COMANDO_GIT[1:] + a[3:4], capture_output=True, text=True,
                                       encoding='utf-8', check=True).stdout
            else:
                with open(a[1], encoding='utf-8') as f:
                    testo = f.read()
            d = etree.parse(a[2])
            esito = da_log(d, testo)
            d.write(a[2], xml_declaration=True, encoding='UTF-8')
            _rapporto(*esito)
        elif len(a) >= 3:
            with open(a[0], encoding='utf-8') as f:
                msg = f.read()
            if len(a) > 3:
                d = etree.parse(a[3])
                c = genera(msg, a[1], a[2], {e.get(X + 'id') for e in d.iter(T + 'change')})
                registra(d, c)
                d.write(a[3], xml_declaration=True, encoding='UTF-8')
            else:
                c = genera(msg, a[1], a[2])
            print(etree.tostring(c, encoding='unicode', pretty_print=True))
        else:
            raise SystemExit(__doc__)
    except (etree.XMLSyntaxError, OSError, ValueError, subprocess.CalledProcessError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
