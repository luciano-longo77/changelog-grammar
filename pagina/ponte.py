"""Ponte fra la pagina e gli script: chiama le stesse funzioni della riga di comando e ne restituisce le
stesse uscite (il TEI scritto da converti_libero.py, il rapporto che stampa, il rapporto di valida.py).
Gira in Pyodide; le prove lo eseguono anche in CPython (tests/test_pagina.py).
"""
import json, os, tempfile
from lxml import etree
import converti_libero, valida


def esegui(testo, nome='testo incollato', formato='auto', mappa='', agenti='', titolo='', grado='base'):
    """Converte e valida. Restituisce un JSON: tei, conversione, validazione, valido; oppure errore."""
    try:
        testo = testo.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')  # come open(..., 'utf-8-sig')
        m = json.loads(mappa) if mappa.strip() else None
        nomi = [a.strip() for a in agenti.split('\n') if a.strip()]
        d, rapporto, formato = converti_libero.converti(testo, formato, m, nomi, titolo.strip() or None, nome)
        uscita = etree.tostring(d, xml_declaration=True, encoding='UTF-8')
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'uscita.xml')
            with open(p, 'wb') as f:
                f.write(uscita)
            esiti = valida.valida(grado, p)
    except (Exception, SystemExit) as e:  # l'errore va mostrato nella pagina, non deve fermare Pyodide
        return json.dumps({'errore': '%s: %s' % (type(e).__name__, e)}, ensure_ascii=False)
    return json.dumps({'tei': uscita.decode('utf-8'), 'formato': formato,
                       'conversione': converti_libero.testo_rapporto(rapporto, formato),
                       'validazione': valida.rapporto(esiti),
                       'valido': not any(e[0] != 'warning' for e in esiti)}, ensure_ascii=False)
