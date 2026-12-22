"""Chiude la lista aperta del registro in una release, con il numero calcolato dai tipi delle voci (§5.5).
Uso: py -3.13 -X utf8 scripts/rilascia.py <documento.xml> <data AAAA-MM-GG> [<URI del tag Git>]
Regola: una decisione apre una versione maggiore; un'aggiunta una versione minore; ogni altro tipo una
correzione. La prima release si conta da 0.0.0. Aggiorna edition/@n in editionStmt con il numero della
nuova release (creandoli se mancano); con l'URI del tag Git, la release vi rinvia con @corresp.
Il file viene riscritto. La nuova lista aperta nasce con la prossima voce (genera_voce.py), perché un
listChange vuoto non è valido in TEI.
"""
import sys
from lxml import etree

T = '{http://www.tei-c.org/ns/1.0}'


def prossimo(prec, tipi):
    M, m, p = (int(x) for x in prec.split('.'))
    if 'decisione' in tipi:
        return '%d.0.0' % (M + 1)
    if 'aggiunta' in tipi:
        return '%d.%d.0' % (M, m + 1)
    return '%d.%d.%d' % (M, m, p + 1)


def rilascia(d, when, tag=None):
    """Chiude la lista aperta dell'albero d. Restituisce (numero precedente, nuovo numero, voci rilasciate)."""
    rd = d.find('.//' + T + 'revisionDesc')
    ap = rd.find(T + "listChange[@type='aperta']")
    voci = ap.findall(T + 'change') if ap is not None else []
    if not voci:
        raise SystemExit('Nessuna voce da rilasciare.')
    rel = rd.find(T + "listChange[@type='release']")
    prec = rel.get('n') if rel is not None else '0.0.0'
    n = prossimo(prec, {c.get('type') for c in voci})
    ap.set('type', 'release'); ap.set('n', n)
    if tag:
        ap.set('corresp', tag)
    desc = etree.Element(T + 'desc'); desc.text = 'Release '
    dt = etree.SubElement(desc, T + 'date'); dt.set('when', when); dt.text = when
    ap.insert(0, desc)
    fd = d.find('.//' + T + 'fileDesc')
    ed = fd.find(T + 'editionStmt/' + T + 'edition')
    if ed is None:
        es = fd.find(T + 'editionStmt')
        if es is None:
            es = etree.Element(T + 'editionStmt'); fd.find(T + 'titleStmt').addnext(es)
        ed = etree.SubElement(es, T + 'edition')
    ed.set('n', n)
    return prec, n, voci


def main(f, when, tag=None):
    d = etree.parse(f)
    prec, n, voci = rilascia(d, when, tag)
    d.write(f, xml_declaration=True, encoding='UTF-8')
    tipi = sorted({c.get('type') or 'senza tipo' for c in voci})
    print('release %s → %s (%d voci; tipi: %s)' % (prec, n, len(voci), ', '.join(tipi)))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    try:
        main(*sys.argv[1:4])
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
