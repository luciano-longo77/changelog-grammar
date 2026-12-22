# Le regole della grammatica e il loro fondamento

Ogni regola rinvia al paragrafo che la afferma nello studio di Luciano Longo sull'epistemologia del
change log nelle edizioni digitali, in corso di pubblicazione (capp. 3 e 5). La colonna **Natura** distingue tre casi:

- **articolo**: la regola traduce un'affermazione esplicita dell'articolo;
- **precisazione**: l'articolo afferma la regola ma lascia aperto un dettaglio, che qui si fissa
  (quando il dettaglio è stato fissato con una decisione presa durante la progettazione, ne porta il
  numero; la tabella «Decisioni e voci del registro», in fondo, collega ogni numero alla voce di
  `registro.xml` che la registra);
- **estensione**: la regola non è nell'articolo.

L'identificatore è quello del `constraintSpec` negli ODD; nello Schematron compilato diventa
l'`@id` del pattern (con suffisso `-2`, `-3` quando un `constraintSpec` contiene più regole) e
compare in ogni esito di `scripts/valida.py`. Errore: il registro non è conforme al grado.
Avvertimento: la voce è conforme ma migliorabile (fig. 23).

## Grado base (`odd/changelog-base.odd.xml`)

| Regola | Che cosa verifica | Esito | Fondamento | Natura |
|---|---|---|---|---|
| `attributi` | ogni voce del registro ha `@when`, `@who`, `@type` | errore | §3.6; §5.4; fig. 21 | articolo |
| `attributi` | `@type` è uno dei sei tipi: decisione, aggiunta, correzione, manutenzione, controllo, dichiarazione | errore | §5.4 | articolo |
| `attributi` | `listChange/@type` vale `release` o `aperta` (al grado genetico anche `genesi`) | errore | §5.4 («lista aperta»), §5.5 | articolo; il valore `aperta` è una precisazione |
| `voce-identificata` | ogni voce ha `@xml:id` | errore | §5.4 («ogni voce vi porta un identificatore»); fig. 22 | articolo |
| `data` | `@when` di ogni voce del registro e la data di chiusura di ogni release sono date valide: `AAAA`, `AAAA-MM`, `AAAA-MM-GG` o data con l'ora | errore | — | estensione (voce `ch-2026-12-22`): la grammatica non valida il documento contro lo schema TEI, e la regola è più stretta del tipo di dato TEI di `@when` (`teidata.temporal.w3c`, in `att.datable.w3c`), che ammette anche date senza anno (`--MM-GG`, `--MM`, `---GG`) e l'ora sola (`hh:mm:ss`); la regola le rifiuta perché una voce del registro deve potersi collocare nel tempo, e su quella collocazione lavorano l'ordine di esecuzione delle manutenzioni, il confronto della decisione rivista con quella che sostituisce (`motivazione-2`) e la data di chiusura delle release |
| `release-forma` | la release ha `@n` nella forma maggiore.minore.correzione e la data di chiusura in `desc/date/@when` | errore | §3.6; §5.5 | articolo |
| `release-numero` | il numero di ogni release corrisponde ai tipi delle sue voci rispetto alla release precedente: almeno una decisione → maggiore; almeno un'aggiunta → minore; altrimenti → correzione | errore | §5.5; fig. 26 | articolo |
| `release-numero` | la prima release si confronta con 0.0.0 | errore | §5.5 | precisazione (decisione 0.7) |
| `registro-in-release` | nessuna voce sta sciolta nel registro: ciascuna appartiene a una release o alla lista aperta | errore | §5.4 | articolo |
| `registro-in-release` | il registro ha al massimo una lista aperta | errore | §5.4 | precisazione |
| `registro-in-release-2` | nessuna voce ha fra i suoi antenati un `listChange` senza `@type`, nemmeno quando sta in una release o nella lista aperta racchiusa in un contenitore senza tipo; un tipo non previsto lo segnala `attributi` | errore | §5.4 | articolo; il caso del `listChange` senza tipo è una precisazione (voce `ch-2026-12-22`) |
| `release-edizione` | il numero dell'ultima release (la prima del registro) coincide con `edition/@n` in `editionStmt` | errore | §5.6, quarta obiezione | articolo (decisione 0.2) |

## Grado genetico (`odd/changelog-genetico.odd.xml`, eredita il base)

| Regola | Che cosa verifica | Esito | Fondamento | Natura |
|---|---|---|---|---|
| `tempo-autore` | la testata ha `profileDesc/creation` | errore | §5.4 | articolo |
| `tempo-autore-2` | `creation` contiene un `listChange type="genesi" ordered="true"` | errore | §5.4 | articolo |
| `tempo-autore-3` | ogni fase dell'autore ha `@xml:id` e `@type="genesi"` | errore | §5.4 | articolo; il tipo `genesi` sulla singola fase è una precisazione |
| `due-tempi` | `@change` su `add`, `del`, `subst`, `mod`, `restore` rinvia solo a una fase dell'autore | errore | §5.4 («come `<add>`, `<del>` e `<subst>`») | articolo; `mod` e `restore` sono una precisazione |
| `due-tempi-2` | `@change` su ogni altro elemento rinvia solo a una voce del registro | errore | §5.4 | articolo |
| `due-tempi-3` | il tipo `genesi` non compare nel registro di chi cura l'edizione | errore | §5.4 (i due tempi) | precisazione |
| `due-tempi-4` | ogni decisione ha `@target` | errore | §5.4; §3.6 | articolo |

## Grado complesso (`odd/changelog-complesso.odd.xml`, eredita il genetico)

| Regola | Che cosa verifica | Esito | Fondamento | Natura |
|---|---|---|---|---|
| `categoria-coerente` | ogni voce ha `@ana`; ogni valore rinvia a una categoria dichiarata; una categoria della tassonomia `fase` sta sotto la categoria superiore `fase-<tipo>` | errore | §5.4; fig. 21, 22 | articolo; il nome `fase` è normativo (decisione 0.5), gli identificatori `fase-<tipo>` sono una precisazione |
| `agenti` | ogni agente in `@who` è dichiarato in `listPerson` o `listOrg` | errore | §3.6; §5.4 | articolo |
| `agenti-2` | la voce di un agente automatico (`org type="automatico"`) rinvia con `@corresp` a una voce di controllo attribuita solo a persone | errore | §5.2 (quinto modello); §5.4 | articolo; `type="automatico"` è una precisazione |
| `motivazione` | la decisione ha `list type="motivazione"` con questione, almeno due opzioni e criterio | avvertimento | §5.2 (quarto modello); §5.4; fig. 22, 23 | articolo |
| `motivazione` | la motivazione indica esattamente un'opzione scelta (`ana="#scelta"`) | avvertimento | §5.4; fig. 22 | articolo (decisione 0.3) |
| `motivazione-2` | `ptr type="sostituisce"` rinvia a una voce esistente, non posteriore | errore | §3.6; §5.4; fig. 22 | articolo |
| `operazione` | la manutenzione ha `list type="operazione"` | avvertimento | §5.4; fig. 23 | articolo |
| `operazione-2` | l'azione è `sostituisci-prefisso`, `sostituisci-valore` o `rimuovi-valore`; sono dichiarati l'attributo e il valore di partenza | errore | §5.2 (terzo modello); §5.5 | articolo; i nomi degli elementi e delle azioni sono una precisazione |
| `operazione-2` | è dichiarato il valore d'arrivo (`item n="a"`), salvo la rimozione | errore | §5.2; §5.6, seconda obiezione | articolo (decisione `ch-2026-12-19-10`) |
| `correzione-locale` | una manutenzione collegata con `@corresp` a una correzione è eseguibile solo se il valore da sostituire o rimuovere compare nel solo luogo indicato dal `@target` della correzione | errore | §5.5 | articolo; il collegamento con `@corresp` è una precisazione |

## Controllo eseguito da `scripts/valida.py`, a ogni grado

| Regola | Che cosa verifica | Esito | Fondamento | Natura |
|---|---|---|---|---|
| `rinvii` | ogni `@target` locale (`#id`) di una voce del registro rinvia a un elemento del documento o a un identificatore dismesso della tabella di deprecazione | errore | §5.6, terza obiezione | articolo (decisione 0.1); il controllo dei soli rinvii locali è una precisazione |

La tabella di deprecazione è un file JSON accanto al documento (`<documento>.deprecazioni.json`),
che associa ogni identificatore dismesso al suo successore: `{"vecchio-id": "nuovo-id"}`.
La scrive `scripts/esegui_registro.py` quando rinomina gli identificatori.

Quando rinomina gli identificatori con `sostituisci-prefisso`, `scripts/esegui_registro.py` aggiorna
i rinvii locali (`#id`) in dieci attributi, fuori dal registro: `@ana`, `@target`, `@corresp`,
`@change`, `@ref`, `@who`, `@hand`, `@resp`, `@source` e `@wit`. Gli altri attributi della TEI che
contengono puntatori, per esempio `@facs`, `@rendition`, `@sameAs`, `@copyOf`, `@prev`, `@next` e
`@spanTo`, restano invariati, come le voci del registro; un rinvio in uno di essi si aggiorna
a mano. La rinomina non si esegue quando il prefisso d'arrivo comincia con quello di
partenza (da `fase` a `fase-`), perché una seconda esecuzione rinominerebbe di nuovo gli stessi
identificatori (`fase--1`); il rapporto la segnala come non eseguita.

## Convenzioni degli script (nessuna regola)

| Convenzione | Fondamento | Natura |
|---|---|---|
| Identificatore della voce `ch-AAAA-MM-GG`, con suffisso `-2`, `-3`… per le voci dello stesso giorno | fig. 22, 24 | precisazione (decisione 0.6) |
| Le manutenzioni si eseguono dalla più antica alla più recente; a parità di data, secondo la posizione nel registro letto dal basso verso l'alto | §5.6, seconda obiezione | precisazione del verso (decisione 0.4) |
| `rilascia.py` numera da 0.0.0 e aggiorna `edition/@n`; non lascia una lista aperta vuota (non sarebbe valida in TEI): la nuova nasce con la prossima voce; la lista aperta deve stare in cima al `revisionDesc` | §5.5; §5.6 | articolo (decisione 0.2); la numerazione da 0.0.0 è una precisazione (decisione 0.7), come la gestione della lista aperta |
| `genera_voce.py` ricava data e agente dal commit; l'agente è riconosciuto dal nome o da `idno type="git"` | §5.5, fig. 24 | precisazione |
| `esegui_registro.py` esegue una manutenzione collegata a una correzione solo se il valore compare nel solo luogo indicato dalla correzione; altrimenti la segnala come non eseguita | §5.5 («soltanto quando il valore da sostituire compare nel solo luogo indicato») | precisazione (regola `correzione-locale`) |
| `esegui_registro.py` riprende la tabella di deprecazione del documento d'ingresso e la estende | §5.6, terza obiezione | articolo (decisione 0.1) |
| `converti_tei.py` converte con una tabella di mappatura dichiarata; `converti_castello.py` ne è una configurazione d'esempio | §5.4 | articolo; la separazione fra motore e configurazione è implementazione |
| Il grado è un parametro di `valida.py`, non una dichiarazione nel documento | — | precisazione (decisione 0.8) |
| Lo Schematron è eseguito da elementpath; Saxon (`sch2xsl.py`) è la controprova: le prove esigono esiti identici sui due motori | §5.4 («Le regole sono eseguite dalla libreria Python elementpath, e un secondo processore XML, Saxon, ripete la validazione per controprova») | articolo; il confronto degli esiti è implementazione |
| Il contesto di una regola si valuta come `//(contesto)`; le prove verificano che ogni contesto sia un pattern di percorso (nomi e `*` uniti da `/` e `//`, con predicati, in unione con `\|`), per il quale l'emulazione è esatta | — | implementazione |
| I percorsi assoluti di soli nomi (per esempio `//tei:category`) si calcolano una volta per documento: il risultato non dipende dal nodo di contesto | — | implementazione |

## Ingresso libero (`scripts/converti_libero.py`, estensione)

L'articolo prevede in ingresso il messaggio nella sintassi della voce (§5.5) e il registro TEI (§5.4).
La conversione di altri change log è un'**estensione** (decisioni 0.12, 0.13): nessuna di queste
convenzioni è una regola della grammatica, e l'uscita si valida con le stesse regole.

| Convenzione | Natura |
|---|---|
| L'uscita è un documento TEI minimo completo (`titleStmt`, `publicationStmt`, `sourceDesc`, agenti in `particDesc`, `revisionDesc`) | estensione (decisione 0.13) |
| Un tipo si assegna solo con una regola che il rapporto nomina: la sintassi della voce, oppure una tabella dei tipi data da chi converte (Conventional Commits, sezioni di Keep a Changelog). Nessuna tabella è predefinita; ogni altra voce resta senza tipo e il grado base la segnala | estensione (decisione 0.12) |
| Una voce Conventional Commits conserva il testo d'ingresso; solo il messaggio nella sintassi della voce si trasforma come in `genera_voce.py` | estensione |
| Le versioni di Keep a Changelog diventano release con il loro numero, che la regola `release-numero` confronta con i tipi; la sezione `Unreleased` diventa la lista aperta; `edition/@n` è l'ultima versione | estensione |
| Data e autore di un commit vengono dal commit; un autore il cui nome finisce in `[bot]` è un `org type="automatico"`; l'email diventa `idno type="git"`, che `genera_voce.py` riconosce | estensione |
| Nei formati senza autore, l'agente è quello dato il cui nome compare nella voce, o l'unico dato; altrimenti la voce resta senza `@who` | estensione |
| Nel testo libero una data apre una voce e vale per i paragrafi che la seguono; i titoli con una data la fissano; i riferimenti `#id` diventano `@target` | estensione |
| Le voci si ordinano dalla più recente; a parità di data, il registro si legge dal basso verso l'alto. Il verso di un testo libero si ricava dalle date | precisazione (decisione 0.4) |
| La pagina (`pagina/`) chiama le stesse funzioni della riga di comando attraverso `pagina/ponte.py` e ne mostra le stesse uscite | estensione |
| Un ingresso TEI si normalizza: le voci sciolte entrano nella lista aperta e ricevono l'identificatore. Riconvertire l'uscita dà la stessa uscita | estensione |

## Principi che nessuno strumento applica

Restano a chi cura l'edizione e al lettore che la discute; la grammatica ne verifica soltanto la forma.

- Stabilire il tipo di un evento (decisione, correzione, manutenzione, dichiarazione) è un giudizio (§5.4; §5.6, sesta obiezione).
- Stabilire se una decisione è interpretativa, e quindi va motivata, è un giudizio (§3.6).
- Nessuna regola valuta la bontà di una motivazione (§5.6, prima obiezione).
- La granularità di `@target` è «proporzionata» alla portata della decisione (§3.6).
- Il criterio di selezione degli eventi registrati è una scelta del progetto (§3.5).
- Una voce mista va scomposta in decisioni e correzioni (§5.5).
- Il grado adatto dipende dalla densità interpretativa dell'edizione (§5.4).
- Le voci registrate non si riscrivono: la regola è di metodo; la storia di Git e il deposito la rendono controllabile, nessuno strumento la impone (§5.6, terza obiezione).
- Anche le scelte sul registro vanno registrate (§5.6, sesta obiezione): questo repository lo fa in `registro.xml`.

## Decisioni e voci del registro

I numeri delle decisioni vengono dalla progettazione; `registro.xml` registra le decisioni con
l'identificatore della voce.

| Decisione | Voce di `registro.xml` | Tipo della voce | Che cosa fissa |
|---|---|---|---|
| 0.1 | `ch-2026-12-19-4` | decisione | la tabella di deprecazione resta in JSON; il controllo dei rinvii lo esegue `valida.py` |
| 0.2 | `ch-2026-12-19-6` | decisione | il numero dell'ultima release coincide con `edition/@n` |
| 0.3 | `ch-2026-12-19-5` | decisione | la motivazione indica esattamente un'opzione scelta |
| 0.4 | `ch-2026-12-19-8` | decisione | il verso di lettura del registro a parità di data |
| 0.5 | `ch-2026-12-19-3` | decisione | il nome della tassonomia `fase` è normativo |
| 0.6 | `ch-2026-12-19-3` | decisione | l'identificatore `ch-AAAA-MM-GG[-n]` è una convenzione degli script |
| 0.7 | `ch-2026-12-19-7` | decisione | la numerazione delle release parte da 0.0.0 |
| 0.8 | `ch-2026-12-19-3` | decisione | il grado è un parametro dello strumento |
| 0.12 | `ch-2026-12-19-15` | decisione | nessuna tabella dei tipi è predefinita per l'ingresso libero |
| 0.13 | `ch-2026-12-19-16` | aggiunta | l'ingresso libero produce un documento TEI minimo completo |
| senza numero | `ch-2026-12-19-10` | decisione | la manutenzione dichiara il valore d'arrivo, salvo la rimozione |

Le decisioni 0.5, 0.6 e 0.8 sono registrate in una sola voce. La 0.13 non ha una voce di tipo
decisione: la registra la voce che aggiunge `converti_libero.py`. I numeri 0.9, 0.10 e 0.11 non sono usati
nel repository. La decisione sul valore d'arrivo non ha numero: le regole la citano con
l'identificatore della voce.
