"""Valida un registro TEI secondo un grado della grammatica del change log.
Uso: py -3.13 -X utf8 scripts/valida.py <base|genetico|complesso> <documento.xml> [<deprecazioni.json>]

Esegue lo schema schematron/<grado>.sch con elementpath (XPath 2, puro Python: gira anche in Pyodide).
Semantica di Schematron: in ogni pattern un nodo è preso dalla prima regola il cui contesto lo seleziona.
Aggiunge il controllo dei rinvii (§5.6): ogni @target di una voce del registro che punta a un
identificatore locale (#id) deve trovare un elemento del documento o un identificatore dismesso
della tabella di deprecazione (JSON: {"vecchio-id": "nuovo-id"}), per default <documento>.deprecazioni.json.
Esce con 1 se ci sono errori.
"""
import json, os, re, sys
from lxml import etree
import elementpath
from elementpath import XPath2Parser

S = '{http://purl.oclc.org/dsdl/schematron}'
T = '{http://www.tei-c.org/ns/1.0}'
X = '{http://www.w3.org/XML/1998/namespace}'
NS = {'tei': T[1:-1], 'xs': 'http://www.w3.org/2001/XMLSchema'}
GRADI = ('base', 'genetico', 'complesso')
SCHEMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'schematron')
_ESPR = {}
# Percorso assoluto di soli nomi (//tei:a//tei:b), non seguito da un predicato posizionale: il suo valore
# non dipende dal nodo di contesto, quindi si calcola una volta per documento e si passa come variabile.
_ASSOLUTO = re.compile(r"(?<![\w)\].@/:$-])(//tei:[\w-]+(?://tei:[\w-]+)*)(?![\w-])(?!\s*\[\s*\d)")
_PERCORSI = {}  # percorso assoluto -> nome della variabile


def _riscrivi(expr):
    def var(m):
        return '$' + _PERCORSI.setdefault(m.group(1), '__assoluto%d' % len(_PERCORSI))
    nuova = _ASSOLUTO.sub(var, expr)
    return nuova, [n for p, n in _PERCORSI.items() if re.search(r'\$' + re.escape(n) + r'(?![\w-])', nuova)]


def _valutatore(doc):
    albero = elementpath.get_node_tree(doc, namespaces=NS)  # costruito una volta per documento
    assoluti = {}

    def valuta(expr, item, variables):
        tok = _ESPR.get(expr) or _ESPR.setdefault(expr, XPath2Parser(namespaces=NS).parse(expr))
        return tok.get_results(elementpath.XPathContext(albero, namespaces=NS, item=item, variables=variables))

    def sel(expr, item=None, variables=None):
        nuova, nomi = _riscrivi(expr)
        var = dict(variables or {})
        for p, n in _PERCORSI.items():
            if n in nomi:
                if n not in assoluti:
                    assoluti[n] = valuta(p, None, {})
                var[n] = assoluti[n]
        return valuta(nuova, item, var)
    return sel


def _messaggio(sel, msg, nodo, var):
    parti = [msg.text or '']
    for k in msg:
        if k.tag == S + 'value-of':
            v = sel(k.get('select'), nodo, var)
            parti.append(' '.join(str(x) for x in (v if isinstance(v, list) else [v])))
        elif k.tag == S + 'name':
            parti.append('%s:%s' % (nodo.prefix, etree.QName(nodo).localname) if nodo.prefix else etree.QName(nodo).localname)
        parti.append(k.tail or '')
    return ' '.join(''.join(parti).split())


def schematron(sch, doc):
    """Esiti (ruolo, regola, dove, messaggio) dello schema sul documento."""
    sel = _valutatore(doc)
    esiti = []
    for pat in sch.findall(S + 'pattern'):
        presi = set()
        for r in pat.findall(S + 'rule'):
            # shortcut: il contesto (pattern XSLT) è emulato come //(contesto); vale per i pattern di percorso degli ODD
            for nodo in sel('//(%s)' % r.get('context')):
                if nodo in presi:
                    continue
                presi.add(nodo)
                var = {}
                for ch in r:
                    if ch.tag == S + 'let':
                        var[ch.get('name')] = sel(ch.get('value'), nodo, var)
                for ch in r:
                    if ch.tag in (S + 'assert', S + 'report') and \
                            (sel('boolean(%s)' % ch.get('test'), nodo, var) is True) == (ch.tag == S + 'report'):
                        dove = sel("string((@xml:id, ancestor::*[@xml:id][1]/@xml:id, local-name())[1])", nodo)
                        esiti.append((ch.get('role', 'error'), pat.get('id', ''), str(dove), _messaggio(sel, ch, nodo, var)))
    return esiti


def rinvii(doc, deprecati=()):
    """Controllo dei rinvii (§5.6): @target locali delle voci del registro."""
    ids = {e.get(X + 'id') for e in doc.iter() if isinstance(e.tag, str) and e.get(X + 'id')}
    esiti = []
    for c in doc.iter(T + 'change'):
        if not any(a.tag == T + 'revisionDesc' for a in c.iterancestors()):
            continue
        for t in (c.get('target') or '').split():
            # shortcut: si controllano solo i rinvii locali (#id); quelli ad altri file restano a chi cura l'edizione
            if t.startswith('#') and t[1:] not in ids and t[1:] not in deprecati:
                esiti.append(('error', 'rinvii', c.get(X + 'id') or 'change',
                              "Il @target %s deve rinviare a un elemento del documento o a un identificatore dismesso della tabella di deprecazione." % t))
    return esiti


def valida(grado, doc_path, dep_path=None):
    if grado not in GRADI:
        raise SystemExit('Grado sconosciuto: %s (ammessi: %s)' % (grado, ', '.join(GRADI)))
    doc = etree.parse(doc_path)
    dep_path = dep_path or doc_path + '.deprecazioni.json'
    deprecati = {}
    if os.path.exists(dep_path):
        with open(dep_path, encoding='utf-8') as f:
            deprecati = json.load(f)
    sch = etree.parse(os.path.join(SCHEMI, grado + '.sch')).getroot()
    return sorted(schematron(sch, doc) + rinvii(doc, deprecati))


def rapporto(esiti):
    err = [e for e in esiti if e[0] != 'warning']
    righe = ['esito: %s · %d errori, %d avvertimenti' % ('valido' if not err else 'NON valido', len(err), len(esiti) - len(err))]
    righe += ['  %s [%s] %s: %s' % ('avvertimento' if r == 'warning' else 'errore', reg, dove, msg) for r, reg, dove, msg in esiti]
    return '\n'.join(righe)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    try:
        esiti = valida(*sys.argv[1:4])
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
    print(rapporto(esiti))
    sys.exit(1 if any(e[0] != 'warning' for e in esiti) else 0)
