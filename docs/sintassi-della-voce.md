# Sintassi della voce

Una voce del registro nasce da un messaggio scritto secondo questa sintassi (§5.5, fig. 24), sul
modello di Conventional Commits 1.0.0 (convenzione dei messaggi di commit tipizzati) e dei
*trailer* di Git (righe chiave-valore in coda al messaggio). Il generatore `genera_voce.py`
trasforma il messaggio in un elemento `<change>` conforme alla grammatica.

```
voce          ::= intestazione LF LF ( corpo LF LF )? piede*
intestazione  ::= tipo "(" bersagli ")" ": " sintesi
tipo          ::= "decisione" | "aggiunta" | "correzione"
                | "manutenzione" | "controllo" | "dichiarazione"
bersagli      ::= identificatore ( "," identificatore )*        -> @target
sintesi       ::= testo di una riga                             -> prosa della voce
piede         ::= chiave ": " valore LF
chiave        ::= "Categoria"                                   -> @ana (uno o più valori)
                | "Collegata"                                   -> @corresp
                | "Questione" | "Opzione" | "Opzione-scelta" | "Criterio"
                                                                -> <list type="motivazione">
                | "Sostituisce"                                 -> <ptr type="sostituisce">
                | "Operazione"                                  -> <list type="operazione">
```

`Operazione` vale `azione attributo da [a]`, separati da spazi, per esempio
`Operazione: sostituisci-prefisso xml:id fase_ fase-`.

## Fondamento

| Elemento della sintassi | Fondamento | Natura |
|---|---|---|
| intestazione `tipo(bersagli): sintesi` | §5.5; fig. 24 | articolo |
| `Categoria`, `Questione`, `Opzione`, `Opzione-scelta`, `Criterio`, `Sostituisce` | §5.5; fig. 24 | articolo |
| più bersagli separati da virgola | — | precisazione |
| `Collegata` (voce di un agente automatico → voce di controllo, §5.4) | §5.4 | precisazione: la chiave non compare nella fig. 24 |
| `Operazione` (manutenzione eseguibile, §5.5) | §5.5 | precisazione: la chiave non compare nella fig. 24 |

## Data, agente e identificatore

Data (`@when`) e agente (`@who`) non si scrivono nel messaggio: l'articolo li ricava dal commit
(§5.5). L'identificatore segue la convenzione `ch-AAAA-MM-GG`, con suffisso `-2`, `-3`… per le
voci dello stesso giorno (decisione 0.6: convenzione degli script, nessuna regola la verifica).

`genera_voce.py --git <repository> <documento.xml>` legge il registro di Git in sola lettura e,
per ogni commit, ricava la data (data d'autore) e l'agente: l'autore del commit è l'agente della
testata il cui `persName`/`orgName` coincide con il nome, o il cui `idno type="git"` coincide con
il nome o con l'email (precisazione: la didascalia della fig. 24 dice soltanto che data e agente
vengono dal commit). I commit che non seguono questa sintassi si saltano; una voce già presente
nel registro non si registra una seconda volta. Le voci entrano in cima alla lista aperta.

La sintesi diventa la prima frase della voce con l'iniziale maiuscola e il punto finale, come
nella fig. 24 («pesi dell'indice…» → «Pesi dell'indice… coppie.»). Esempi di messaggi in
`esempi/messaggi/`.
