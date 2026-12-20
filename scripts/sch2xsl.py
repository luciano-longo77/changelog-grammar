"""Compila uno schema Schematron (queryBinding xslt2) in un foglio XSLT ed esegue la validazione con Saxon (saxonche).
Uso: python3 sch2xsl.py <schema.sch> <documento.xml>
Ogni pattern diventa una modalità: per ogni nodo si applica la prima regola che corrisponde, come prescrive Schematron.
"""
import sys, collections
from lxml import etree
from saxonche import PySaxonProcessor
S = '{http://purl.oclc.org/dsdl/schematron}'
XSL = 'http://www.w3.org/1999/XSL/Transform'
def compila(sch):
    s = etree.parse(sch).getroot()
    x = etree.Element('{%s}stylesheet' % XSL, nsmap={'xsl': XSL, 'tei': 'http://www.tei-c.org/ns/1.0', 'xs': 'http://www.w3.org/2001/XMLSchema'}); x.set('version', '3.0')
    root = etree.SubElement(x, '{%s}template' % XSL); root.set('match', '/'); out = etree.SubElement(root, 'esiti')
    pats = s.findall(S + 'pattern')
    for i, p in enumerate(pats):
        a = etree.SubElement(out, '{%s}apply-templates' % XSL); a.set('select', '//(*|@*)'); a.set('mode', 'p%d' % i)
        for r in p.findall(S + 'rule'):
            t = etree.SubElement(x, '{%s}template' % XSL); t.set('match', r.get('context')); t.set('mode', 'p%d' % i); t.set('priority', str(1000 - len(t.getparent())))
            for ch in r:
                if ch.tag == S + 'let':
                    v = etree.SubElement(t, '{%s}variable' % XSL); v.set('name', ch.get('name')); v.set('select', ch.get('value'))
            for ch in r:
                if ch.tag in (S + 'assert', S + 'report'):
                    test = ch.get('test') if ch.tag == S + 'report' else 'not(%s)' % ch.get('test')
                    f = etree.SubElement(t, '{%s}if' % XSL); f.set('test', test)
                    e = etree.SubElement(f, 'esito'); e.set('ruolo', ch.get('role', 'error'))
                    l = etree.SubElement(e, '{%s}attribute' % XSL); l.set('name', 'dove'); l.set('select', "string((@xml:id, ancestor::*[@xml:id][1]/@xml:id, local-name())[1])")
                    if ch.text: etree.SubElement(e, '{%s}text' % XSL).text = ch.text
                    for k in ch:
                        if k.tag == S + 'value-of': vo = etree.SubElement(e, '{%s}value-of' % XSL); vo.set('select', k.get('select'))
                        elif k.tag == S + 'name': vo = etree.SubElement(e, '{%s}value-of' % XSL); vo.set('select', 'name()')
                        if k.tail: etree.SubElement(e, '{%s}text' % XSL).text = k.tail
        d = etree.SubElement(x, '{%s}template' % XSL); d.set('match', 'node()|@*'); d.set('mode', 'p%d' % i); d.set('priority', '-10')
    return etree.tostring(x, encoding='unicode')
def valida(sch, doc, dettaglio=False):
    with PySaxonProcessor(license=False) as proc:
        xp = proc.new_xslt30_processor()
        ex = xp.compile_stylesheet(stylesheet_text=compila(sch))
        res = ex.transform_to_string(source_file=doc)
    r = etree.fromstring(res.encode())
    err = [e for e in r if e.get('ruolo') != 'warning']; war = [e for e in r if e.get('ruolo') == 'warning']
    print('esito:', 'valido' if not err else 'NON valido', '· %d errori, %d avvertimenti' % (len(err), len(war)))
    for lab, L in (('errore', err), ('avvertimento', war)):
        for txt, n in collections.Counter(' '.join(''.join(e.itertext()).split()) for e in L).most_common():
            print('  %s ×%d: %s' % (lab, n, txt))
            if dettaglio: print('     ', ', '.join(e.get('dove') for e in L if ' '.join(''.join(e.itertext()).split()) == txt)[:400])
    return err, war
if __name__ == '__main__': valida(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
