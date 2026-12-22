"""Converte un change log qualsiasi in un documento TEI minimo completo, con il registro nella forma della grammatica.
È un'estensione dichiarata: l'articolo prevede in ingresso solo il messaggio nella sintassi della voce (§5.5)
e il registro TEI (§5.4).

Usi:
  py -3.13 -X utf8 scripts/converti_libero.py <ingresso> <out.xml> [opzioni]
  py -3.13 -X utf8 scripts/converti_libero.py --git <cartella del repository> <out.xml> [opzioni]
Opzioni:
  --formato auto|git|kac|testo|tei   formato dell'ingresso (auto: riconosciuto dal contenuto)
  --mappa <mappa.json>               tabella dei tipi; nessuna è predefinita (esempio: esempi/mappe/)
  --agente "Nome"                    agente dichiarato (ripetibile); per i formati che non indicano l'autore
  --titolo "..."                     titolo del documento

Formati:
  git    uscita di genera_voce.COMANDO_GIT (o --git): data e autore dal commit;
  kac    Keep a Changelog (convenzione «tieni un registro delle modifiche»): versioni, sezioni, voci in elenco;
  testo  txt o md liberi: voci divise per date, titoli ed elenchi puntati;
  tei    un documento TEI: le voci sciolte entrano nella lista aperta, quelle senza identificatore lo ricevono.
I lettori restituiscono le voci dalla più antica alla più recente; nel registro, come in genera_voce.py,
la più recente sta in cima e, a parità di data, l'ordine si legge dal basso verso l'alto (decisione 0.4).
Un tipo si assegna solo con una regola che il rapporto nomina:
  - il messaggio segue la sintassi della voce (docs/sintassi-della-voce.md): il tipo è quello scritto;
  - una voce Conventional Commits (convenzione dei messaggi di commit tipizzati) o una sezione di
    Keep a Changelog ha il tipo che la mappa le dà.
Ogni altra voce resta senza tipo, e il grado base lo segnala come errore: il tipo è un giudizio di chi
cura l'edizione. Riconvertire l'uscita (formato tei) dà la stessa uscita.
"""
import argparse, datetime, json, re, subprocess, sys, unicodedata
from lxml import etree
import genera_voce
from genera_voce import T, X, TIPI

VOCE = re.compile(r'^(\w+)\(([^)]*)\): (.+)$')
CC = re.compile(r'^([a-z][\w-]*)(?:\(([^)]*)\))?(!)?: (.+)$')
MESI = {m: i + 1 for i, m in enumerate(('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre '
                                        'ottobre novembre dicembre').split())}
DATA = re.compile(r'(?<!\d)(?:(\d{4})-(\d{2})-(\d{2})|(\d{1,2})[/.](\d{1,2})[/.](\d{4})|(\d{1,2})º? (%s) (\d{4}))(?!\d)'
                  % '|'.join(MESI), re.I)
RIF = re.compile(r'(?<![\w&/])#([A-Za-z_][\w.-]*)')
PUNTO = re.compile(r'^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$')
VERSIONE = re.compile(r'^##\s+\[?(?:(Unreleased)|v?(\d+\.\d+\.\d+))\]?(?:\s*[-–—]\s*(\d{4}-\d{2}-\d{2}))?', re.I)


def _data(m):
    try:
        if m.group(1):
            g = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        elif m.group(4):
            g = datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        else:
            g = datetime.date(int(m.group(9)), MESI[m.group(8).lower()], int(m.group(7)))
    except ValueError:  # 2026-02-31 e simili non sono date
        return None
    return g.isoformat()


def data_iniziale(s):
    """(data, resto) se la riga comincia con una data, altrimenti (None, s)."""
    m = DATA.match(s.lstrip('#[(*_ '))
    d = _data(m) if m else None
    if not d:
        return None, s
    return d, s.lstrip('#[(*_ ')[m.end():].lstrip(')]*_ :–—-').strip()


def _voce(testo, data=None, autore=None, email=None, sezione=None, release=None):
    return {'testo': testo, 'data': data, 'autore': autore, 'email': email, 'sezione': sezione, 'release': release}


# ---------------------------------------------------------------- lettori: ingresso -> voci e release

def leggi_git(testo):
    return [_voce(msg, data, nome, email) for data, nome, email, msg in genera_voce.leggi_log(testo)], [], None


def leggi_kac(testo):
    voci, release = [], []
    dentro = False; corrente = None; sezione = None; ultima = None; titolo = None
    for riga in testo.splitlines():
        if titolo is None and not dentro and re.match(r'^#\s', riga):
            titolo = riga[1:].strip()
        m = VERSIONE.match(riga)
        if m:
            dentro = True; sezione = None; ultima = None
            corrente = None if m.group(1) else (m.group(2), m.group(3))
            if corrente:
                release.append(corrente)
            continue
        if not dentro or re.match(r'^\[[^\]]+\]:', riga):  # preambolo, collegamenti in fondo
            continue
        if riga.startswith('###'):
            sezione = riga.lstrip('#').strip(); ultima = None
            continue
        m = PUNTO.match(riga)
        if m and not m.group(1):
            ultima = _voce(m.group(2).strip(), corrente[1] if corrente else None, sezione=sezione, release=corrente)
            voci.append(ultima)
        elif riga.strip() and ultima is not None:  # continuazione o elenco annidato
            ultima['testo'] += ' ' + (m.group(2) if m else riga).strip()
        elif not riga.strip():
            ultima = None
    return voci[::-1], release, titolo  # il file elenca le versioni dalla più recente


def leggi_testo(testo):
    """Voci divise per date, titoli ed elenchi. Il titolo del documento è il primo titolo md di livello 1
    o, in un txt, la prima riga se è seguita da una riga vuota e non è una data né una voce in elenco."""
    voci = []; data = None; ultima = None; paragrafo = False; titolo = None
    righe = testo.splitlines()
    while righe and not righe[0].strip():
        righe.pop(0)
    if righe and re.match(r'^#\s', righe[0]):
        titolo = righe.pop(0)[1:].strip()
    elif len(righe) > 1 and not righe[1].strip() and not re.match(r'^#{1,6}\s', righe[0]) and not PUNTO.match(righe[0]) and not data_iniziale(righe[0].strip())[0]:
        titolo = righe.pop(0).strip()
    for riga in righe:
        s = riga.strip()
        if not s:
            ultima = None if paragrafo else ultima; paragrafo = False
            continue
        if re.match(r'^#{1,6}\s', s) or re.match(r'^[=-]{3,}$', s):  # titolo md o sottolineatura
            d, _ = data_iniziale(s.lstrip('#').strip())
            data = d or data; ultima = None
            continue
        m = PUNTO.match(riga)
        if m and not m.group(1):
            d, resto = data_iniziale(m.group(2).strip())
            ultima = _voce(resto, d or data); voci.append(ultima); paragrafo = False
            continue
        d, resto = data_iniziale(s)
        if not d and ultima is not None and (riga[:1].isspace() or paragrafo):  # una data apre sempre una voce
            ultima['testo'] += ' ' + (m.group(2) if m else s).strip()
            continue
        data = d or data  # una riga che comincia con una data vale anche per i paragrafi che seguono
        if d and not resto:  # riga di sola data
            ultima = None
            continue
        ultima = _voce(resto, data); voci.append(ultima); paragrafo = True
    return cronologico(voci), [], titolo


def cronologico(voci):
    """Le voci dalla più antica alla più recente. Un testo libero può elencarle nei due versi: se le date
    distinte, nell'ordine del file, non crescono mai e almeno una volta calano, il file va dalla più recente."""
    date = [v['data'] for v in voci if v['data']]
    salti = [(a, b) for a, b in zip(date, date[1:]) if a != b]
    return voci[::-1] if salti and all(a > b for a, b in salti) else voci


# ---------------------------------------------------------------- tipo, agenti, documento

def tipizza(v, mappa):
    """Elemento <change> della voce e regola che ne ha dato il tipo (None: senza tipo, con il motivo)."""
    testo = v['testo'].strip()
    prima = testo.split('\n')[0]
    m = VOCE.match(prima)
    if m and m.group(1) in TIPI:
        c = genera_voce.genera(testo, v['data'] or '', '')
        for k in ('when', 'who'):
            if not c.get(k):
                del c.attrib[k]
        return c, 'sintassi della voce: %s' % m.group(1), None
    c = etree.Element(T + 'change')
    if v['data']:
        c.set('when', v['data'])
    tipo = regola = None
    if v['sezione'] is not None:
        tipo = mappa.get('keep-a-changelog', {}).get(v['sezione'])
        regola = 'mappa keep-a-changelog: %s → %s' % (v['sezione'], tipo) if tipo else None
        motivo = 'sezione «%s» senza tipo nella mappa' % v['sezione']
        corpo = testo
    else:
        m = CC.match(prima)
        if m:
            tipo = mappa.get('conventional-commits', {}).get(m.group(1))
            regola = 'mappa conventional-commits: %s → %s' % (m.group(1), tipo) if tipo else None
            motivo = 'tipo Conventional Commits «%s» senza tipo nella mappa' % m.group(1)
        else:
            motivo = 'nessuna regola: il tipo va assegnato da chi cura l\'edizione'
        corpo = ' '.join(r.strip() for r in testo.split('\n') if r.strip())  # il testo resta quello d'ingresso
    if tipo:
        c.set('type', tipo)
    rif = list(dict.fromkeys(RIF.findall(corpo)))
    if rif:
        c.set('target', ' '.join('#' + r for r in rif))
    c.text = corpo
    return c, regola, None if regola else motivo


def _ident(nome):
    s = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'agente'
    return s if s[0].isalpha() else 'a-' + s


class Agenti:
    def __init__(self, nomi=()):
        self.dati = {}  # nome -> (xml:id, email, automatico)
        self.nomi = list(nomi)
        for n in nomi:
            self.aggiungi(n)

    def aggiungi(self, nome, email=None):
        if nome not in self.dati:
            ids = {i for i, _, _ in self.dati.values()}
            base = _ident(nome); xid = base; k = 2
            while xid in ids:
                xid = '%s-%d' % (base, k); k += 1
            self.dati[nome] = (xid, email, nome.endswith('[bot]'))  # i bot di GitHub sono agenti automatici
        elif email and not self.dati[nome][1]:
            xid, _, auto = self.dati[nome]
            self.dati[nome] = (xid, email, auto)
        return '#' + self.dati[nome][0]

    def nel_testo(self, testo):
        """Agenti dati il cui nome compare nella voce; se non ne compare nessuno e ne è dato uno solo, quello."""
        trovati = [n for n in self.nomi if n.lower() in testo.lower()]
        if not trovati and len(self.nomi) == 1:
            trovati = self.nomi
        return ' '.join(self.aggiungi(n) for n in trovati) or None

    def dichiara(self, profilo):
        if not self.dati:
            return
        pd = etree.SubElement(profilo, T + 'particDesc')
        persone = [(n, v) for n, v in self.dati.items() if not v[2]]
        org = [(n, v) for n, v in self.dati.items() if v[2]]
        for lista, nomi, el, nome_el in (('listPerson', persone, 'person', 'persName'), ('listOrg', org, 'org', 'orgName')):
            if nomi:
                l = etree.SubElement(pd, T + lista)
                for n, (xid, email, auto) in nomi:
                    e = etree.SubElement(l, T + el); e.set(X + 'id', xid)
                    if auto:
                        e.set('type', 'automatico')
                    etree.SubElement(e, T + nome_el).text = n
                    if email:
                        i = etree.SubElement(e, T + 'idno'); i.set('type', 'git'); i.text = email


def costruisci(voci, release, mappa, agenti, titolo, fonte, formato):
    """Documento TEI minimo completo e rapporto [(xml:id, tipo, regola o motivo)]."""
    gruppi = {None: []}
    for r in release:
        gruppi[r] = []
    for v in voci:
        c, regola, motivo = tipizza(v, mappa)
        if v['autore']:
            c.set('who', agenti.aggiungi(v['autore'], v['email']))
        elif not c.get('who'):
            who = agenti.nel_testo(v['testo'])
            if who:
                c.set('who', who)
        gruppi[v['release']].append((c, regola, motivo))
    for k in gruppi:  # i lettori danno le voci dalla più antica: il registro le elenca dalla più recente
        gruppi[k] = sorted(gruppi[k][::-1], key=lambda x: x[0].get('when') or '', reverse=True)
    ordine = [x for k in [None] + release for x in gruppi[k]]
    usati = {}
    for c, regola, motivo in reversed(ordine):  # identificatori in ordine cronologico, come genera_voce.py
        w = c.get('when') or 'senza-data'
        usati[w] = usati.get(w, 0) + 1
        c.set(X + 'id', 'ch-%s%s' % (w, '' if usati[w] == 1 else '-%d' % usati[w]))
        attr = dict(c.attrib); c.attrib.clear()  # ordine degli attributi come in genera_voce.py
        for k in (X + 'id', 'when', 'who', 'type', 'ana', 'target', 'corresp'):
            if k in attr:
                c.set(k, attr.pop(k))

    tei = etree.Element(T + 'TEI', nsmap={None: T[1:-1]})
    th = etree.SubElement(tei, T + 'teiHeader')
    fd = etree.SubElement(th, T + 'fileDesc')
    etree.SubElement(etree.SubElement(fd, T + 'titleStmt'), T + 'title').text = titolo
    release = [r for r in release if gruppi[r]]
    if release:
        ed = etree.SubElement(etree.SubElement(fd, T + 'editionStmt'), T + 'edition'); ed.set('n', release[0][0])
        ed.text = 'Versione ' + release[0][0]
    etree.SubElement(etree.SubElement(fd, T + 'publicationStmt'), T + 'p').text = \
        'Registro convertito con converti_libero.py (formato %s): documento non pubblicato.' % formato
    etree.SubElement(etree.SubElement(fd, T + 'sourceDesc'), T + 'p').text = 'Convertito da: %s.' % fonte
    if agenti.dati:
        agenti.dichiara(etree.SubElement(th, T + 'profileDesc'))
    rd = etree.SubElement(th, T + 'revisionDesc')
    for k in [None] + release:
        if not gruppi[k]:
            continue
        lc = etree.SubElement(rd, T + 'listChange')
        if k is None:
            lc.set('type', 'aperta')
        else:
            lc.set('type', 'release'); lc.set('n', k[0])
            desc = etree.SubElement(lc, T + 'desc'); desc.text = 'Release'
            if k[1]:
                desc.text = 'Release '
                dt = etree.SubElement(desc, T + 'date'); dt.set('when', k[1]); dt.text = k[1]
        for c, _, _ in gruppi[k]:
            lc.append(c)
    etree.SubElement(etree.SubElement(etree.SubElement(tei, T + 'text'), T + 'body'), T + 'p')
    etree.indent(tei, space='  ')
    return etree.ElementTree(tei), [(c.get(X + 'id'), c.get('type'), regola or motivo) for c, regola, motivo in ordine]


def normalizza_tei(d):
    """Ingresso TEI: le voci sciolte entrano nella lista aperta, quelle senza identificatore lo ricevono."""
    rd = d.find('.//' + T + 'revisionDesc')
    if rd is None:
        raise SystemExit('Il documento TEI non ha <revisionDesc>.')
    sciolte = rd.findall(T + 'change')
    if sciolte:
        ap = rd.find(T + "listChange[@type='aperta']")
        if ap is None:
            ap = etree.Element(T + 'listChange'); ap.set('type', 'aperta'); rd.insert(0, ap)
        for c in sciolte:
            ap.append(c)
    usati = {}
    voci = list(rd.iter(T + 'change'))
    for c in voci:
        if c.get(X + 'id'):
            usati[c.get(X + 'id')] = 1
    for c in reversed(voci):
        if not c.get(X + 'id'):
            # dalla data si tiene il giorno: l'ora («T00:00:00Z») renderebbe l'xml:id non valido
            w = re.sub(r'[^\w.-]', '-', (c.get('when') or 'senza-data')[:10]); n = 1; xid = 'ch-' + w
            while xid in usati:
                n += 1; xid = 'ch-%s-%d' % (w, n)
            c.set(X + 'id', xid); usati[xid] = 1
    return [(c.get(X + 'id'), c.get('type'), 'presente nel documento' if c.get('type') else
             'nessuna regola: il tipo va assegnato da chi cura l\'edizione') for c in voci]


def riconosci(testo):
    s = testo.lstrip('\ufeff \t\r\n')
    if s.startswith('<'):
        return 'tei'
    if '\x1e' in testo and '\x1f' in testo:
        return 'git'
    if any(VERSIONE.match(r) for r in testo.splitlines()):
        return 'kac'
    return 'testo'


def converti(testo, formato='auto', mappa=None, agenti=(), titolo=None, fonte='ingresso'):
    """Restituisce (albero TEI, rapporto, formato). Il rapporto ha una riga per voce: (xml:id, tipo, regola o motivo)."""
    mappa = mappa or {}
    for sezione, tabella in mappa.items():
        if not sezione.startswith('_'):
            for k, v in tabella.items():
                if v not in TIPI:  # la mappa è un ingresso: un tipo fuori dalla lista chiusa si rifiuta
                    raise ValueError('Mappa: %s → %s non è uno dei sei tipi.' % (k, v))
    if formato == 'auto':
        formato = riconosci(testo)
    if formato == 'tei':
        d = etree.ElementTree(etree.fromstring(testo.encode('utf-8') if isinstance(testo, str) else testo))
        rapporto = normalizza_tei(d)
        if not rapporto:
            raise ValueError('Nessuna voce nel <revisionDesc> del documento TEI.')
        return d, rapporto, formato
    voci, release, titolo_letto = {'git': leggi_git, 'kac': leggi_kac, 'testo': leggi_testo}[formato](testo)
    if not voci:
        raise ValueError('Nessuna voce riconosciuta nell\'ingresso (formato %s).' % formato)
    d, rapporto = costruisci(voci, release, mappa, Agenti(agenti), titolo or titolo_letto or 'Registro delle modifiche',
                             fonte, formato)
    return d, rapporto, formato


def testo_rapporto(rapporto, formato):
    """Il rapporto come lo stampano la riga di comando e la pagina."""
    tipizzate = sum(1 for _, t, _ in rapporto if t)
    righe = ['formato: %s; voci: %d (con tipo: %d; senza tipo: %d)' % (formato, len(rapporto), tipizzate, len(rapporto) - tipizzate)]
    righe += ['  %s · %s · %s' % (xid, tipo or 'senza tipo', perche) for xid, tipo, perche in rapporto]
    return '\n'.join(righe)


def scrivi(d, out):
    d.write(out, xml_declaration=True, encoding='UTF-8')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('ingresso'); ap.add_argument('out')
    ap.add_argument('--git', action='store_true', help='ingresso è la cartella di un repository Git (sola lettura)')
    ap.add_argument('--formato', default='auto', choices=('auto', 'git', 'kac', 'testo', 'tei'))
    ap.add_argument('--mappa'); ap.add_argument('--agente', action='append', default=[]); ap.add_argument('--titolo')
    a = ap.parse_args(argv)
    if a.git:
        testo = subprocess.run(['git', '-C', a.ingresso] + genera_voce.COMANDO_GIT[1:], capture_output=True,
                               text=True, encoding='utf-8', check=True).stdout
        a.formato = 'git'
    else:
        with open(a.ingresso, encoding='utf-8-sig') as f:
            testo = f.read()
    mappa = None
    if a.mappa:
        with open(a.mappa, encoding='utf-8') as f:
            mappa = json.load(f)
    d, rapporto, formato = converti(testo, a.formato, mappa, a.agente, a.titolo, a.ingresso.replace('\\', '/').split('/')[-1] or a.ingresso)
    scrivi(d, a.out)
    print(testo_rapporto(rapporto, formato))
    return rapporto


if __name__ == '__main__':
    try:
        main()
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
