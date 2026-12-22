"""Esegue le voci di manutenzione del registro, in ordine di data, su un documento TEI (§5.5).
Uso: py -3.13 -X utf8 scripts/esegui_registro.py <documento.xml> [<out.xml>]
Senza <out.xml> si limita a dire che cosa farebbe.

Ordine: dalla voce più antica alla più recente; a parità di data, secondo la posizione nel registro
letto dal basso verso l'alto (il registro elenca le voci dalla più recente alla più antica).
Azioni: sostituisci-prefisso (rinomina gli identificatori xml:id e aggiorna i puntatori negli attributi
di PUNT), sostituisci-valore, rimuovi-valore (su un attributo, in tutto il file).
Una manutenzione collegata con @corresp a una correzione ne applica la correzione locale: si esegue
solo se il valore compare nel solo luogo indicato dal @target della correzione, altrimenti resta
registrata e la sua applicazione è affidata a chi cura l'edizione.
Le voci del registro non vengono riscritte: gli identificatori rinominati finiscono nella tabella di
deprecazione <out.xml>.deprecazioni.json, che riprende quella del documento d'ingresso e la estende.
L'esecuzione è idempotente: rieseguita su un file già corretto non cambia nulla. Per questo
sostituisci-prefisso non si esegue quando il prefisso d'arrivo comincia con quello di partenza (fase →
fase-): una seconda esecuzione rinominerebbe di nuovo gli stessi identificatori (fase--1).
Le operazioni non eseguite restano nel rapporto con una nota.
"""
import json, os, sys
from lxml import etree

T = '{http://www.tei-c.org/ns/1.0}'; X = '{http://www.w3.org/XML/1998/namespace}'
PUNT = ('ana', 'target', 'corresp', 'change', 'ref', 'who', 'hand', 'resp', 'source', 'wit')


def nel_registro(e):
    return any(a.tag == T + 'revisionDesc' for a in e.iterancestors())


def _fuori_registro(d):
    return [e for e in d.iter() if isinstance(e.tag, str) and not nel_registro(e)]


def _luogo_della_correzione(d, voce):
    """Elementi indicati dalle correzioni a cui la voce rinvia con @corresp (None se non è collegata)."""
    corr = {t[1:] for t in (voce.get('corresp') or '').split() if t.startswith('#')}
    correzioni = [c for c in d.iter(T + 'change') if c.get('type') == 'correzione' and c.get(X + 'id') in corr]
    if not correzioni:
        return None
    ids = {t[1:] for c in correzioni for t in (c.get('target') or '').split() if t.startswith('#')}
    return {x for e in d.iter() if isinstance(e.tag, str) and e.get(X + 'id') in ids for x in e.iter()}


def esegui(d):
    """Esegue le manutenzioni. Restituisce [(xml:id, azione, interventi, nota)] e gli identificatori rinominati."""
    rd = d.find('.//' + T + 'revisionDesc')
    voci = [c for c in rd.iter(T + 'change') if c.get('type') == 'manutenzione' and c.find(T + "list[@type='operazione']") is not None]
    ops = [c for _, c in sorted(enumerate(voci), key=lambda ic: (ic[1].get('when'), -ic[0]))]
    rapporto = []; dep = {}
    for c in ops:
        it = {i.get('n'): (i.text or '').strip() for i in c.find(T + "list[@type='operazione']")}
        az, att, da, a = it.get('azione'), it.get('attributo'), it.get('da'), it.get('a', '')
        chiave = X + 'id' if att == 'xml:id' else att
        n, nota = 0, ''
        if az == 'sostituisci-prefisso' and att == 'xml:id' and a != da and a.startswith(da or ''):
            nota = 'non eseguita: il prefisso d\'arrivo comincia con quello di partenza; una seconda esecuzione rinominerebbe di nuovo gli identificatori'
        elif az == 'sostituisci-prefisso' and att == 'xml:id':
            mappa = {}
            for e in _fuori_registro(d):
                v = e.get(X + 'id')
                if v and v.startswith(da):
                    nuovo = a + v[len(da):]; e.set(X + 'id', nuovo); mappa[v] = nuovo; n += 1
            for e in _fuori_registro(d):
                for k in PUNT:
                    v = e.get(k)
                    if v and any(('#' + o) in v.split() for o in mappa):
                        e.set(k, ' '.join('#' + mappa[t[1:]] if t.startswith('#') and t[1:] in mappa else t for t in v.split())); n += 1
            dep.update(mappa)
        elif az in ('sostituisci-valore', 'rimuovi-valore') and att == 'xml:id':
            nota = 'non eseguita: %s su xml:id non aggiorna i puntatori; usa sostituisci-prefisso' % az
        elif az in ('sostituisci-valore', 'rimuovi-valore'):
            trovati = [e for e in _fuori_registro(d) if da in (e.get(chiave) or '').split()]
            luogo = _luogo_della_correzione(d, c)
            if luogo is not None and any(e not in luogo for e in trovati):
                nota = 'non eseguita: il valore compare fuori dal luogo indicato dalla correzione'
                trovati = []
            for e in trovati:
                nv = [a if t == da else t for t in e.get(chiave).split()] if az == 'sostituisci-valore' else [t for t in e.get(chiave).split() if t != da]
                if nv:
                    e.set(chiave, ' '.join(nv))
                else:
                    del e.attrib[chiave]
                n += 1
        else:
            nota = 'non eseguita: azione o attributo che il motore non sa trattare'
        rapporto.append((c.get(X + 'id'), az, n, nota))
    return rapporto, dep


def main(src, out=None):
    d = etree.parse(src)
    rapporto, dep = esegui(d)
    for xid, az, n, nota in rapporto:
        print('%s · %s · %d interventi%s' % (xid, az, n, ' · ' + nota if nota else ''))
    if out:
        tabella = {}
        if os.path.exists(src + '.deprecazioni.json'):
            with open(src + '.deprecazioni.json', encoding='utf-8') as f:
                tabella = json.load(f)
        tabella.update(dep)
        d.write(out, xml_declaration=True, encoding='UTF-8')
        if tabella:
            with open(out + '.deprecazioni.json', 'w', encoding='utf-8') as f:
                json.dump(tabella, f, ensure_ascii=False, indent=1)
    return rapporto


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    try:
        main(*sys.argv[1:3])
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
