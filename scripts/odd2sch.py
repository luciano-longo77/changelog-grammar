"""Compila la catena di ODD della grammatica in un solo schema Schematron.
Uso: py -3.13 scripts/odd2sch.py <odd> <out.sch>
Segue @source di schemaSpec fino al grado base, poi raccoglie:
 - gli attributi obbligatori (attDef usage="req") come asserzioni;
 - le liste chiuse di valori (valList type="closed"), unite lungo la catena;
 - le regole Schematron dei constraintSpec.
"""
import sys, os, copy
from lxml import etree
T = '{http://www.tei-c.org/ns/1.0}'
S = 'http://purl.oclc.org/dsdl/schematron'
def chain(path):
    d = etree.parse(path); ss = d.find('.//' + T + 'schemaSpec')
    src = ss.get('source')
    up = chain(os.path.join(os.path.dirname(path), src)) if src else []
    return up + [ss]
def main(odd, out):
    specs = chain(odd)
    req = {}; vals = {}; rules = []
    for ss in specs:
        for es in ss.iter(T + 'elementSpec'):
            el = es.get('ident')
            for ad in es.iter(T + 'attDef'):
                a = ad.get('ident')
                if ad.get('usage') == 'req': req.setdefault(el, set()).add(a)
                for vl in ad.findall(T + "valList[@type='closed']"):
                    vals.setdefault((el, a), [])
                    for vi in vl.findall(T + 'valItem'):
                        if vi.get('ident') not in vals[(el, a)]: vals[(el, a)].append(vi.get('ident'))
            for cs in es.iter(T + 'constraintSpec'):
                for r in cs.iter('{%s}rule' % S): rules.append((cs.get('ident'), copy.deepcopy(r)))
    sch = etree.Element('{%s}schema' % S, nsmap={'sch': S}); sch.set('queryBinding', 'xslt2')
    ns = etree.SubElement(sch, '{%s}ns' % S); ns.set('prefix', 'tei'); ns.set('uri', T[1:-1])
    pat = etree.SubElement(sch, '{%s}pattern' % S); pat.set('id', 'attributi')
    for el in sorted(set(list(req) + [e for e, _ in vals])):
        ctx = 'tei:revisionDesc//tei:' + el if el == 'change' else 'tei:' + el
        r = etree.SubElement(pat, '{%s}rule' % S); r.set('context', ctx)
        for a in sorted(req.get(el, [])):
            x = etree.SubElement(r, '{%s}assert' % S); x.set('test', '@' + a)
            x.text = 'L\'attributo @%s è obbligatorio su %s.' % (a, el)
        for (e, a), v in vals.items():
            if e != el: continue
            x = etree.SubElement(r, '{%s}assert' % S)
            x.set('test', 'not(@%s) or @%s = (%s)' % (a, a, ', '.join("'%s'" % i for i in v)))
            x.text = 'Valore di @%s non previsto dalla grammatica: ' % a
            ve = etree.SubElement(x, '{%s}value-of' % S); ve.set('select', '@' + a); ve.tail = '.'
    # le regole con lo stesso contesto vanno in pattern distinti (Schematron applica una sola regola per nodo e pattern)
    # ogni pattern porta l'identificatore del suo constraintSpec, così ogni esito rinvia a docs/regole.md
    visti = {}
    for ident, r in rules:
        visti[ident] = visti.get(ident, 0) + 1
        p = etree.SubElement(sch, '{%s}pattern' % S); p.append(r)
        p.set('id', ident if visti[ident] == 1 else '%s-%d' % (ident, visti[ident]))
    etree.ElementTree(sch).write(out, xml_declaration=True, encoding='UTF-8', pretty_print=True)
    print('%s: %d asserzioni su attributi, %d regole dai constraintSpec' % (out, sum(len(r) for r in pat), len(rules)))
if __name__ == '__main__': main(*sys.argv[1:3])
