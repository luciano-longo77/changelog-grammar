# Ingressi reali

Due testate TEI di edizioni pubbliche con licenza aperta, scelte perché il loro `<revisionDesc>` non è
stato scritto per questa grammatica. Servono alle prove di `tests/test_reali.py`: ogni testata si valida
così com'è e dopo la conversione libera, e gli esiti attesi sono fissati nella prova.

Ogni file è un estratto: il `<teiHeader>` copiato senza modifiche dal file d'origine, dentro l'elemento
`<TEI>` d'origine; il `<text>` è omesso. Data di consultazione: 22 dicembre 2026. Ogni file resta sotto la
licenza dell'edizione da cui proviene, dichiarata nel file stesso (`availability/licence`).

| File | Fonte | Licenza |
|---|---|---|
| `eltec-ENG18400_Trollope-teiHeader.xml` | ELTeC, European Literary Text Collection (COST Action CA16204), collezione inglese, livello 1: Frances Trollope, *The Life and Adventures of Michael Armstrong*. Repository [COST-ELTeC/ELTeC-eng](https://github.com/COST-ELTeC/ELTeC-eng), file [`level1/ENG18400_Trollope.xml`](https://github.com/COST-ELTeC/ELTeC-eng/blob/3db3b6738a836f0e1b276b6c9703e42f4297f978/level1/ENG18400_Trollope.xml) al commit `3db3b67` | CC BY 4.0, con attribuzione al progetto ELTeC |
| `dracor-gogol-revizor-teiHeader.xml` | RusDraCor, Russian Drama Corpus (DraCor): Nikolaj Gogol', *Revizor*. Repository [dracor-org/rusdracor](https://github.com/dracor-org/rusdracor), file [`tei/gogol-revizor.xml`](https://github.com/dracor-org/rusdracor/blob/0b64c170d23ed49c8f6677ed2d687eceaa200770/tei/gogol-revizor.xml) al commit `0b64c17` | CC0 1.0 per la codifica TEI; il testo è di pubblico dominio |

Una terza testata, dell'*Iliade* della Perseus Digital Library, è stata provata e poi esclusa: la sua
licenza CC BY-SA 4.0 obbligherebbe a ridistribuire l'estratto con la stessa licenza, diversa da quelle del
repository. Il difetto che aveva mostrato (una data con l'ora, vedi sotto) è provato in `tests/test_tenuta.py`
con un ingresso costruito.

## Esiti, e perché

Nessuna delle due testate è conforme alla grammatica, a nessun grado. È l'esito atteso: la grammatica chiede
informazioni che queste edizioni non registrano. Gli errori si spiegano tutti così:

- **tipo** (`attributi`, `@type`): nessuna voce ha un tipo; assegnarlo è un giudizio di chi cura l'edizione,
  e né la validazione né la conversione lo inventano;
- **agente** (`attributi`, `@who`): nessuna delle due dichiara chi ha fatto la modifica; DraCor lo scrive
  nel testo della voce con le iniziali fra parentesi («(ff) formalities»), che nessuna regola può leggere;
- **identificatore** e **voci sciolte**: le voci non hanno `xml:id`, e in ELTeC stanno direttamente in
  `<revisionDesc>`; la conversione libera risolve entrambe le cose;
- **lista senza tipo** (`registro-in-release-2`): in DraCor le nove voci stanno in un `<listChange>` senza
  `@type`, che non è né una release né la lista aperta; la conversione libera non le sposta, perché solo chi
  cura l'edizione sa se quella lista è una release chiusa (e con quale numero) o la lista aperta;
- **creation** (grado genetico): nessuna testata separa le fasi di scrittura dell'autore;
- **categoria** (grado complesso): nessuna voce ha `@ana`.

## Che cosa hanno messo in crisi

- **Lista senza tipo**, corretta. In DraCor le voci stanno in un `<listChange>` senza `@type`. La
  grammatica controllava le voci sciolte solo fra i figli diretti di `<revisionDesc>`, e queste voci, che non
  stanno né in una release né nella lista aperta, passavano senza segnalazione. La regola
  `registro-in-release-2` del grado base ora le segnala, una per voce.
- **Data con l'ora**, corretta. Perseus data una voce `2014-07-18T00:00:00Z`; la conversione libera ne
  ricavava l'identificatore `ch-2014-07-18T00:00:00Z`, che contiene «:» e non è un `xml:id` valido, e il
  documento convertito non si poteva più leggere. Ora l'identificatore prende il solo giorno.
- **Ordine**. Perseus elencava le voci in un ordine che non è cronologico; la grammatica non controlla
  l'ordine delle voci.
