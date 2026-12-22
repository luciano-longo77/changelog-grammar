"""Converte il registro di un documento TEI nella forma della grammatica, con una tabella di mappatura dichiarata.
Uso: py -3.13 -X utf8 scripts/converti_tei.py <documento.xml> <mappa.json> <out.xml>
Il documento d'ingresso non viene modificato.

La mappa (JSON) colloca le categorie della tassonomia di fase (xml:id="fase") sotto i sei tipi:
  {"decisione": ["fase-..."], "aggiunta": [...], ..., "dichiarazione": [...]}
(le chiavi che cominciano con "_" sono note). La tabella è a sua volta una decisione da registrare (§5.4).

Che cosa fa in automatico (§5.4):
 - crea le sei categorie superiori fase-<tipo>, se mancano, e vi colloca le categorie della mappa;
   applicato alla propria uscita non cambia nulla;
 - dà un identificatore ch-AAAA-MM-GG[-n] alle voci che non lo hanno;
 - ricava il tipo di ogni voce dalla sua categoria di fase, o da altre categorie se la configurazione lo dice;
 - con la configurazione, dichiara gli agenti automatici e collega le loro voci alla validazione che le segue;
 - con la configurazione, chiude in una release le voci fino a una data; le altre vanno nella lista aperta.
Che cosa lascia a chi cura l'edizione: il tipo delle voci senza categoria utile, il @target delle decisioni,
le fasi di scrittura dell'autore, la motivazione.
"""
import collections, json, sys
from lxml import etree

T = '{http://www.tei-c.org/ns/1.0}'; X = '{http://www.w3.org/XML/1998/namespace}'
TIPI = ('decisione', 'aggiunta', 'correzione', 'manutenzione', 'controllo', 'dichiarazione')


def converti(d, mappa, altre=None, automatici=(), validazione=None, release=None):
    """Converte in place l'albero d. Restituisce il conteggio di ciò che è stato ricavato.
    altre: {"#categoria": tipo} per le voci senza categoria di fase;
    automatici: xml:id degli org da dichiarare type="automatico";
    validazione: categoria (con #) che segna le voci di validazione da collegare alle voci automatiche;
    release: (numero, data AAAA-MM-GG, testo che segue la data nella descrizione)."""
    altre = altre or {}
    tipo_di = {c: k for k, v in mappa.items() if not k.startswith('_') for c in v}
    tx = [t for t in d.iter(T + 'taxonomy') if t.get(X + 'id') == 'fase'][0]
    cats = {c.get(X + 'id'): c for c in tx.iter(T + 'category')}
    for k in TIPI:
        sup = cats.get('fase-' + k)  # già presente se il documento è stato convertito: non si duplica
        if sup is None:
            sup = etree.SubElement(tx, T + 'category'); sup.set(X + 'id', 'fase-' + k)
            etree.SubElement(sup, T + 'catDesc').text = k
        for c in mappa.get(k, []):
            sup.append(cats[c])
    for o in d.iter(T + 'org'):
        if o.get(X + 'id') in automatici:
            o.set('type', 'automatico')
    rd = d.find('.//' + T + 'revisionDesc')
    ch = rd.findall(T + 'change')
    stat = collections.Counter()
    usati = {e.get(X + 'id') for e in d.iter() if isinstance(e.tag, str) and e.get(X + 'id')}
    for c in ch:
        w = c.get('when')
        if not w:
            raise ValueError('Voce senza @when nel registro: %s' % (c.get(X + 'id') or ' '.join((c.text or '').split())[:40] or 'change'))
        if not c.get(X + 'id'):
            n = 1; xid = 'ch-' + w
            while xid in usati:
                n += 1; xid = 'ch-%s-%d' % (w, n)
            c.set(X + 'id', xid); usati.add(xid)
    for c in ch:
        ana = (c.get('ana') or '').split()
        fase = [a[1:] for a in ana if a[1:] in tipo_di]
        if fase:
            c.set('type', tipo_di[fase[0]]); stat['tipo dalla categoria di fase'] += 1
        elif any(a in altre for a in ana):
            c.set('type', [altre[a] for a in ana if a in altre][0]); stat['tipo dalla categoria di workflow (manca la categoria di fase)'] += 1
        elif ana:
            stat['con @ana ma senza categoria mappata: tipo da assegnare a mano'] += 1
        else:
            stat['senza @ana: tipo da assegnare a mano'] += 1
    if validazione:
        # la validazione segue nel tempo la voce automatica: si collega la prima non ancora usata
        cron = sorted(ch, key=lambda c: c.get('when'))
        usate = set()
        auto = {'#' + a for a in automatici}
        for i, c in enumerate(cron):
            if c.get('who') in auto:
                for v in cron[i + 1:]:
                    if validazione in (v.get('ana') or '').split() and id(v) not in usate:
                        c.set('corresp', '#' + v.get(X + 'id')); usate.add(id(v)); stat['voce IA collegata alla validazione'] += 1; break
    aperta = etree.Element(T + 'listChange'); aperta.set('type', 'aperta')
    rel = None
    if release:
        n, data, coda = release
        rel = etree.Element(T + 'listChange'); rel.set('type', 'release'); rel.set('n', n)
        desc = etree.SubElement(rel, T + 'desc'); desc.text = 'Release '
        dt = etree.SubElement(desc, T + 'date'); dt.set('when', data); dt.text = coda[0]; dt.tail = coda[1]
    for c in ch:
        (rel if rel is not None and c.get('when') <= release[1] else aperta).append(c)
    if len(aperta):  # un listChange vuoto non è valido in TEI
        rd.append(aperta)
    if rel is not None and len(rel.findall(T + 'change')):  # riconvertendo, nessuna voce resta sciolta
        rd.append(rel)
    righe = ['voci: %d (release %s: %d; lista aperta: %d)' % (len(ch), release[0] if release else '-',
             len(rel.findall(T + 'change')) if rel is not None else 0, len(aperta))]
    righe += ['  %s: %d' % (k, v) for k, v in stat.items()]
    return righe


def main(src, mappa, out, **config):
    d = etree.parse(src)
    with open(mappa, encoding='utf-8') as f:
        m = json.load(f)
    righe = converti(d, m, **config)
    d.write(out, xml_declaration=True, encoding='UTF-8')
    print('\n'.join(righe))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    try:
        main(*sys.argv[1:4])
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
