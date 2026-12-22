"""Converte una copia della testata del Castello nella grammatica: configurazione d'esempio di converti_tei.py.
Uso: py -3.13 -X utf8 scripts/converti_castello.py <teiHeader.xml> <mappa.json> <out.xml>
Il repository del Castello non viene modificato: lo script legge il file e scrive la copia altrove.

Configurazione propria del Castello (§5.4):
 - le voci della sperimentazione senza categoria di fase ricevono il tipo dalla categoria di workflow;
 - la pipeline #AI_controllata è un agente automatico e ogni sua voce si collega alla validazione che la segue;
 - le voci fino al 31 luglio 2026 (tag Git v1.0.0-beta) formano la release 1.0.0, le altre la lista aperta.
"""
import sys
from lxml import etree
import converti_tei

WORKFLOW = {'#workflow-validazione': 'controllo', '#workflow-aggiunta': 'aggiunta',
            '#workflow-rimozione': 'aggiunta', '#workflow-recupero-cancellature': 'aggiunta'}
CONFIGURAZIONE = dict(altre=WORKFLOW, automatici=('AI_controllata',), validazione='#workflow-validazione',
                      release=('1.0.0', '2026-07-31', ('31 luglio 2026', ' (tag Git v1.0.0-beta)')))


def main(src, mappa, out):
    converti_tei.main(src, mappa, out, **CONFIGURAZIONE)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    try:
        main(*sys.argv[1:4])
    except (etree.XMLSyntaxError, OSError, ValueError) as e:  # ingresso illeggibile: messaggio chiaro, nessuna uscita
        print('errore: %s' % e, file=sys.stderr)
        sys.exit(2)
