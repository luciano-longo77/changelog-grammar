# changelog-grammar

Grammatica TEI del change log (registro delle modifiche) in tre gradi cumulativi: base,
genetico, complesso. È la proposta del cap. 5 dell'articolo di Luciano Longo «Il miraggio della
trasparenza: epistemologia delle Digital Humanities, etica del change log e produzione di
verità situate (situated truth)» (in preparazione), di cui questo repository è il deposito
degli ODD e degli script.

La grammatica restringe elementi che la TEI già possiede (`<revisionDesc>`, `<listChange>`,
`<change>`, `<list>`, `<ptr>`) senza introdurne di nuovi: un registro conforme resta un
documento TEI. Fissa quali informazioni ogni voce deve contenere, in quale forma e con quali
legami al testo, così che uno strumento possa accertare che la voce sia completa e un lettore
possa risalire dalla voce alla scelta che registra. Le Guidelines di riferimento sono TEI P5,
versione 4.12.0, quella citata dall'articolo.

**Versione**: 1.0.0, del 20 dicembre 2026. È la prima release del registro del repository
([registro.xml](registro.xml)), numerata secondo la grammatica stessa: la stessa versione compare in
`CITATION.cff`, in `editionStmt` e nell'etichetta Git `v1.0.0`. Comprende la specifica (ODD e
Schematron), la validazione, gli script di generazione, esecuzione, rilascio e conversione, anche di
change log non TEI, e l'interfaccia nel browser (`pagina/`).

## I tre gradi

| Grado | Per chi | Che cosa aggiunge |
|---|---|---|
| base | progetti di trascrizione | ogni voce ha identificatore, data, agente e uno dei sei tipi (decisione, aggiunta, correzione, manutenzione, controllo, dichiarazione); le voci stanno in release numerate o nella lista aperta |
| genetico | edizioni del lavoro d'autore | separa il tempo dell'autore (`<creation>`) da quello di chi cura l'edizione (`<revisionDesc>`); ogni decisione dichiara in `@target` che cosa tocca |
| complesso | edizioni che annotano un'interpretazione | categoria di fase coerente con il tipo, agenti dichiarati, voce automatica legata alla validazione di una persona, motivazione strutturata, manutenzione eseguibile |

Le regole, una per una, con il paragrafo dell'articolo che le fonda: [docs/regole.md](docs/regole.md).
La sintassi del messaggio da cui si genera una voce: [docs/sintassi-della-voce.md](docs/sintassi-della-voce.md).
La scheda descrittiva del repository (implementazione, controllo di qualità, disponibilità, riuso): [docs/scheda.md](docs/scheda.md).

## Contenuto

- `odd/`: i tre ODD in catena (`schemaSpec/@source`), base → genetico → complesso.
- `schematron/`: gli schemi compilati dagli ODD con `scripts/odd2sch.py`, uno per grado. Sono generati: non si modificano a mano.
- `scripts/`:
  - `odd2sch.py` compila un ODD della catena in Schematron;
  - `valida.py` valida un registro a un grado;
  - `sch2xsl.py` esegue lo stesso Schematron con Saxon, come controprova;
  - `genera_voce.py` genera le voci da messaggi scritti secondo la [sintassi della voce](docs/sintassi-della-voce.md), anche dal registro di Git (`--git`), ricavando data e agente dal commit;
  - `esegui_registro.py` esegue le voci di manutenzione;
  - `rilascia.py` chiude la lista aperta in una release;
  - `converti_tei.py` converte il registro di un documento TEI nella forma della grammatica, con una tabella di mappatura;
  - `converti_castello.py` è la configurazione d'esempio di `converti_tei.py` per la testata del *Castello* (§5.4);
  - `prova_negativa.py` riproduce gli otto errori del §5.4;
  - `converti_libero.py` converte i change log nei formati che riconosce (uscita di `git log`, Keep a Changelog, Conventional Commits, txt o md) in un documento TEI minimo completo; il tipo di ogni voce dipende dalla tabella dei tipi fornita da chi cura l'edizione, o dalla sintassi della voce quando il messaggio la segue (**estensione**).
- `pagina/`: l'interfaccia nel browser (**estensione**). Converte e valida con gli stessi script, eseguiti da Pyodide (Python nel browser); il testo non lascia il browser e la pagina carica da fuori solo Pyodide. `pagina/costruisci.py` prepara il sito; `.github/workflows/pages.yml` lo pubblica su GitHub Pages, ma parte solo a mano.
- `esempi/ingressi/` e `esempi/mappe/`: change log d'esempio per `converti_libero.py` e una tabella dei tipi d'esempio. La tabella non è un valore predefinito: ogni mappatura è una decisione di chi cura l'edizione.
- `esempi/messaggi/`: messaggi d'esempio per `genera_voce.py`, fra cui quello della fig. 24.
- `esempi/esempio-complesso.xml`: un registro d'esempio, costruito con voci del *Castello dell'anima* e valido ai gradi genetico e complesso. Al grado base dà un errore atteso: contiene le fasi `genesi`, che solo il grado genetico ammette.
- `registro.xml`: il registro delle decisioni di questo repository, tenuto secondo la grammatica (grado base).
- `esempi/castello/`: la testata TEI del *Castello dell'anima* al commit 48f8e53 del repository [castello-anima-TEI-IA](https://github.com/luciano-longo77/castello-anima-TEI-IA) (CC BY 4.0), letta senza modificarla, e la tabella che colloca le sue 42 categorie di fase sotto i sei tipi. Servono come esempio e come prova, non fanno parte della grammatica. Lo schema `tei_all.rng` dichiarato nel file della testata appartiene al repository di origine e non è incluso qui.
- `tests/`: prove della specifica e delle regole: un caso negativo per ogni regola (`tests/casi_negativi.py`), la controprova con Saxon (obbligatoria in CI, `RICHIEDI_SAXON=1`), la conversione e la validazione del *Castello*, i numeri che l'articolo dichiara (`tests/test_trasformazioni.py`) e l'ingresso libero (`tests/test_ingresso.py`).

## Uso

Richiede Python 3.13; nessun diritto di amministratore.

```
py -3.13 -m pip install --user -r requirements.txt
py -3.13 -X utf8 scripts/valida.py complesso esempi/esempio-complesso.xml
py -3.13 -X utf8 scripts/odd2sch.py odd/changelog-complesso.odd.xml schematron/complesso.sch
py -3.13 -X utf8 scripts/genera_voce.py --git . registro.xml
py -3.13 -X utf8 scripts/prova_negativa.py
py -3.13 -X utf8 scripts/converti_libero.py esempi/ingressi/CHANGELOG.md uscita.xml --mappa esempi/mappe/mappa-esempio.json --agente "Nome Cognome"
py -3.13 -X utf8 -m unittest discover -s tests -v
```

L'opzione `-X utf8` evita che su Windows i messaggi accentati escano nella codifica della console.

I numeri di versione di un change log esterno vengono confrontati con la numerazione della grammatica
(§5.5: una decisione apre una versione maggiore, un'aggiunta una minore, ogni altro tipo una correzione),
che è diversa da quella del software: lo scarto segnalato dalla regola `release-numero` è atteso.

Per provare la pagina in locale: `py -3.13 pagina/costruisci.py _site` e poi
`py -3.13 -m http.server -d _site`; la pagina è su http://localhost:8000/.

Nella pagina lxml è la versione 6.0.2 di Pyodide 0.29.5; dalla riga di comando è la 6.2.1 di
`requirements.txt`. Le uscite sono identiche sui casi di prova.

## Fedeltà all'articolo

Il repository implementa ciò che l'articolo afferma. Dove l'articolo lascia aperto un dettaglio,
la scelta è marcata come **precisazione** in [docs/regole.md](docs/regole.md); quando è stata fissata
con una decisione di progettazione, ne porta il numero, e la tabella in fondo a docs/regole.md collega
ogni numero alla voce di `registro.xml` che la registra. Ciò che l'articolo non afferma è dichiarato come **estensione**.

Estensioni implementate: l'interfaccia nel browser e la conversione di change log non TEI
(uscita di `git log`, Keep a Changelog, Conventional Commits, testo libero in txt o md).

## Estensioni possibili (non implementate)

- Evidenza strutturata nella motivazione: un elemento `<item n="evidenza">`, per il SHOULD della norma del decision layer (§3.6).
- Collegamento fra il registro delle esecuzioni di una sperimentazione (per esempio `logs/runs.tsv` del *Castello*) e le decisioni sul metodo (§4.2).
- Schema RELAX NG generato dagli ODD e validazione rispetto a tei_all.
- Proposte di un modello linguistico per il tipo e il bersaglio delle voci di un change log libero, dichiarate e validate secondo la grammatica stessa.

## Licenze

- Script e pagina (`scripts/`, `tests/`, `pagina/`): MIT, vedi [LICENSE](LICENSE).
- ODD, schemi Schematron, documentazione ed esempi: CC BY 4.0, vedi [LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt).
- Registro delle decisioni e metadati di citazione (`registro.xml`, `CITATION.cff`): CC BY 4.0, vedi
  [LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt). Il campo `license` di `CITATION.cff` dichiara la sola
  MIT perché Zenodo vi legge una licenza soltanto (vedi [docs/pubblicazione.md](docs/pubblicazione.md), passo 7).
- Caratteri della pagina (`pagina/caratteri/`: Cormorant Garamond e Inter, gli stessi file che il sito
  luciano-longo77.github.io carica da Google Fonts): SIL Open Font License 1.1, vedi
  [OFL-cormorant-garamond.txt](pagina/caratteri/OFL-cormorant-garamond.txt) e
  [OFL-inter.txt](pagina/caratteri/OFL-inter.txt).

## Citazione

Vedi [CITATION.cff](CITATION.cff).

DOI: [10.5281/zenodo.25444125](https://doi.org/10.5281/zenodo.25444125)

## Summary (English)

A TEI grammar for change logs, in three cumulative grades (basic, genetic, complex), written as
three chained ODD customisations that restrict existing TEI elements without adding new ones.
It turns a revision log into a decision layer: every entry is dated, attributed, typed against
a closed list of six types, linked to the parts of the edition it affects, and, at the complex
grade, carries a structured rationale (question, options, criterion). The rules compile to
Schematron and are validated by a pure-Python engine that also runs in the browser. This
repository is the deposit of the ODD files and scripts proposed in chapter 5 of Luciano Longo's
article «Il miraggio della trasparenza» (forthcoming). Version 1.0.0; TEI P5 Guidelines 4.12.0.
Documentation is in Italian.
