# Prove di falsificabilità e tenuta

Queste prove mettono alla prova la grammatica e gli script dall'esterno: cercano il caso che una regola
dovrebbe respingere, l'ingresso reale che non è stato scritto per la grammatica, il file guasto, la
trasformazione ripetuta. Si aggiungono alle prove della specifica e delle regole (`tests/test_specifica.py`,
`tests/test_regole.py`, `tests/test_trasformazioni.py`, `tests/test_ingresso.py`, `tests/test_pagina.py`) e
girano con loro. Gli esiti riportati qui sono quelli del 22 dicembre 2026.

## Come si lanciano

Tutte le prove, senza rete:

```
py -3.13 -X utf8 -m unittest discover -s tests -v
```

Un solo gruppo, per esempio la falsificabilità:

```
py -3.13 -X utf8 -m unittest tests.test_falsificabilita -v
```

La prova nel browser è facoltativa. Richiede Node.js, Microsoft Edge e la rete, perché la pagina carica
Pyodide da cdn.jsdelivr.net. Una volta sola, nella cartella `tests/browser`:

```
npm install
```

Da quel momento `tests/test_browser.py` la esegue insieme alle altre; si può lanciare anche da sola con
`node tests/browser/prova_pagina.mjs`. Se manca uno dei tre requisiti la prova si salta e lo dice
(codice d'uscita 77 dello script). Non scrive nulla nel repository: il sito si costruisce in una cartella
temporanea.

## Che cosa provano

| File | Che cosa prova |
|---|---|
| `tests/test_falsificabilita.py` | Per ogni grado un caso positivo minimo, costruito per la prova, in cui ogni contesto di regola seleziona almeno un nodo, così che il «valido» non sia vuoto. Per ogni asserzione Schematron dei tre gradi (14 al grado base, 22 al genetico, 35 al complesso) e per il controllo dei rinvii, un caso negativo minimo che altera il caso positivo e deve far scattare quell'asserzione e nessun'altra. Ogni caso si esegue anche con Saxon, e gli esiti dei due motori devono coincidere. |
| `tests/test_reali.py` | Due testate TEI di edizioni pubbliche (ELTeC, CC BY 4.0; DraCor, CC0), con fonte, commit, data di consultazione e licenza in `esempi/reali/README.md`: validazione così come sono e dopo la conversione libera, con gli esiti attesi fissati e spiegati. |
| `tests/test_tenuta.py` | Ogni script davanti a XML malformato, file vuoto, latin-1 senza dichiarazione e identificatori duplicati: codice d'uscita 2, messaggio «errore: …» senza traccia Python, nessun blocco (limite di 120 secondi), nessuna uscita scritta e nessun file riscritto. Una data impossibile è un errore della regola `data` a ogni grado; un ingresso senza voci si rifiuta; una voce datata con l'ora riceve un identificatore valido. Gli stessi contenuti con BOM, fine riga misti, caratteri non NFC, latin-1 dichiarato e UTF-16 danno gli stessi esiti della forma UTF-8. Un registro di cinquemila voci in più, generato nella prova e non salvato, si valida entro il limite. |
| `tests/test_proprieta.py` | Determinismo: ogni trasformazione (conversioni, esecuzione del registro, rilascio, generazione delle voci, compilazione degli ODD, validazione) dà la stessa uscita byte per byte con due semi diversi di `PYTHONHASHSEED`. Idempotenza: esecuzione del registro, generazione dallo stesso registro di Git e riconversione dell'uscita libera non cambiano nulla alla seconda volta; il secondo rilascio si rifiuta senza toccare il file. Andata e ritorno: nessuno script converte dal TEI verso un altro formato, e il ritorno previsto è la riconversione dell'uscita in formato tei, che deve restare identica. |
| `tests/test_browser.py`, `tests/browser/prova_pagina.mjs` | La pagina in Edge, usata solo da tastiera: stesse uscite della riga di comando sugli esempi, su un registro di Git, sulle forme equivalenti e su un registro di duemila voci in più; gli ingressi guasti mostrano l'errore e nessun risultato da scaricare, e un file che non è in UTF-8 si rifiuta già al caricamento; etichette, tabulatore, scaricamento, nessuna chiamata di rete oltre al sito e a Pyodide. |

Ogni difetto trovato è corretto, e ogni correzione ha una prova che falliva prima e passa dopo.

## Esiti

**Regole non falsificabili.** Nessuna: ogni asserzione dei tre gradi ha un caso negativo che la fa scattare.

**Regole non isolabili.** Due asserzioni del grado complesso non scattano mai da sole:

- `categoria-coerente`, «Ogni voce dichiara in @ana la propria categoria di fase»: una voce senza `@ana` viola
  anche la terza asserzione dello stesso pattern (la categoria sta sotto `fase-<tipo>`), che la contiene;
- `attributi`, «L'attributo @type è obbligatorio»: al grado complesso una voce senza tipo viola anche
  `categoria-coerente`, perché nessuna categoria sta sotto `fase-` seguito da un tipo vuoto.

**Messaggi uguali per regole diverse.** Nel pattern `attributi` il valore non previsto di `@type` ha lo
stesso messaggio su `<change>` e su `<listChange>`; chi legge l'esito li distingue solo dal luogo indicato.

**Difetti corretti** (voce `ch-2026-12-22` di `registro.xml`). Sui file del commit precedente le prove
nuove davano, per le correzioni da 1 a 5, 39 fallimenti dalla riga di comando e 2 nella pagina; per la 6,
un fallimento; per la 7, sette (sei sulla testata di DraCor e uno nei casi negativi), più quattro per il contenitore senza tipo. Dopo, nessuno.

1. **Tracce Python al posto dei messaggi.** I sette script dell'uso, davanti a un ingresso che non si può
   leggere (XML malformato, file vuoto, codifica sbagliata, file mancante, identificatori duplicati),
   uscivano con una traccia Python e, per `valida.py`, con lo stesso codice 1 di un registro non valido. Ora
   scrivono «errore: …» ed escono con il codice 2, senza scrivere uscite.
2. **Uscita vuota su un ingresso senza voci.** `converti_libero.py` scriveva un registro vuoto ed usciva con
   0; ora rifiuta l'ingresso, dalla riga di comando e nella pagina.
3. **Date impossibili.** La grammatica non verificava `@when`: `2026-13-45` passava a tutti i gradi, e
   `2026-02-30` nella voce sostituita di una decisione fermava la validazione con una traccia. La nuova regola
   `data` del grado base (`docs/regole.md`) chiede che `@when` delle voci e la data di chiusura delle release
   siano date valide; il confronto di `motivazione-2` lavora sul giorno e lascia alla regola `data` le date
   che non si possono confrontare.
4. **Data con l'ora nella conversione libera.** Da `@when="2014-07-18T00:00:00Z"`, trovata nella testata
   dell'*Iliade* di Perseus, la conversione ricavava un `xml:id` non valido e il documento convertito non si
   poteva più leggere; ora l'identificatore prende il giorno.
5. **Codifica nella pagina.** La pagina leggeva il file come UTF-8 con caratteri sostitutivi, e un file
   latin-1 senza dichiarazione veniva convertito; ora lo rifiuta al caricamento, come la riga di comando.

6. **Conversione TEI ripetuta.** `converti_tei.py` applicato alla propria uscita aggiungeva di nuovo le
   categorie superiori, e il documento che ne usciva aveva identificatori duplicati. Ora le categorie
   superiori già presenti si riusano, e la seconda conversione dà la stessa uscita byte per byte
   (`tests/test_proprieta.py`).
7. **Lista senza tipo.** La grammatica controllava le voci sciolte solo fra i figli diretti di
   `<revisionDesc>`: le voci racchiuse in un `<listChange>` senza `@type`, come in DraCor, non stavano né in
   una release né nella lista aperta e passavano senza segnalazione. La nuova regola `registro-in-release-2`
   del grado base le segnala una per una, anche quando la lista senza tipo fa da contenitore a una release
   o alla lista aperta: la prima forma della regola, che si accontentava di un antenato tipizzato, lasciava
   passare il contenitore, come ha mostrato la revisione di Codex, e il caso negativo relativo falliva con
   quella forma e passa con l'attuale. Un `<listChange>` con un tipo non previsto resta all'asserzione di
   `attributi`, così che ogni asserzione scatti da sola.

**Esiti del Castello.** La conversione e la validazione dell'esempio del Castello danno su questa copia
gli stessi esiti di v1.0.0, confrontati riga per riga: 103 voci (76 nella release 1.0.0, 27 nella lista
aperta), 79 tipi dalla categoria di fase, 14 dalla categoria di workflow, 10 da assegnare a mano, 7 voci
dell'IA collegate alla validazione, e gli stessi errori e avvertimenti per grado (fig. 23). Le regole
`data` e `registro-in-release-2` non vi trovano nulla da segnalare.

**Osservazioni senza prova.** Ai gradi base e genetico `@who` deve solo esserci, e un nome scritto per
esteso passa; la grammatica non controlla l'ordine delle voci; il tempo della validazione al grado
complesso cresce più che linearmente (duemila voci in più 2,9 secondi, diecimila 32 secondi dalla riga
di comando; duemila voci 15 secondi nella pagina).
