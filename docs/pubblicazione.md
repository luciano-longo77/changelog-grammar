# Pubblicazione

I passi, nell'ordine, per pubblicare il repository su GitHub, la pagina su GitHub Pages e il
deposito su Zenodo. Li esegue Luciano Longo. Nessun passo richiede diritti di amministratore sul
computer: si lavora nel browser e con Git nella propria cartella utente. Su GitHub e su Zenodo
servono solo i permessi di proprietario del proprio account.

La versione da pubblicare è **1.0.0**. È il numero della prima release di `registro.xml`, chiusa
con `scripts/rilascia.py`, e compare identico in quattro punti: `editionStmt` di `registro.xml`,
`version` in `CITATION.cff`, il README e l'etichetta Git `v1.0.0`. Una prova
(`tests/test_specifica.py`, classe `Versione`) controlla che i numeri coincidano.

## 1. Controlli prima del primo commit

1. Nella cartella `changelog-grammar`, esegui le prove:
   ```
   py -3.13 -X utf8 -m unittest discover -s tests -v
   ```
   Devono passare tutte.
2. Lancia `/verifica` in Claude Code e valuta i rilievi sul file prima del commit.
3. Porta `date-released` in `CITATION.cff` alla data in cui la release esce. La data in
   `registro.xml` resta quella in cui la release è stata chiusa.

## 2. Creazione del repository su GitHub

1. Vai su https://github.com/new.
2. Proprietario `luciano-longo77`, nome `changelog-grammar`, visibilità **Public**. Zenodo e
   GitHub Pages gratuito richiedono un repository pubblico.
3. Non aggiungere README, licenza o `.gitignore`: il repository deve nascere vuoto.

## 3. Primo commit e push

Dalla cartella `changelog-grammar`:
```
git init -b main
git add .
git status
git commit -m "Prima versione della grammatica del change log (1.0.0)"
git remote add origin https://github.com/luciano-longo77/changelog-grammar.git
git push -u origin main
```
- **Prima di `git add`.** Controlla con `git status` che non compaiano `_site/` o `__pycache__/`:
  `.gitignore` li esclude.
- **Dopo il push.** Su GitHub, in **Actions**, il workflow `prove` deve chiudersi in verde. In CI la
  controprova con Saxon è obbligatoria.

## 4. Collegamento Zenodo–GitHub (prima della release)

Zenodo archivia solo le release pubblicate **dopo** l'attivazione del collegamento. Per questo il
collegamento va attivato prima del passo 6.

1. Accedi a https://zenodo.org con l'account GitHub, alla voce *Log in with GitHub*. Collega
   anche l'ORCID dal profilo, se non è già collegato.
2. Apri **Account → GitHub** (https://zenodo.org/account/settings/github/) e premi **Sync now**.
3. Attiva l'interruttore accanto a `luciano-longo77/changelog-grammar`.

Zenodo prende titolo, autori con ORCID, descrizione, versione, licenze e parole chiave da
`CITATION.cff`.

## 5. Etichetta

```
git tag -a v1.0.0 -m "changelog-grammar 1.0.0"
git push origin v1.0.0
```
Il nome dell'etichetta è `v` seguito dal numero della release di `registro.xml`. La release del
registro rinvia già a questa etichetta con `@corresp`.

## 6. Release su GitHub

1. Apri **Releases → Draft a new release** e scegli l'etichetta `v1.0.0`.
2. Titolo: `changelog-grammar 1.0.0`.
3. Note: un riassunto delle 19 voci della release 1.0.0 di `registro.xml`, per esempio:
   - specifica in tre gradi (ODD e Schematron), con le precisazioni marcate in `docs/regole.md`;
   - validazione con elementpath, con controprova Saxon;
   - generazione delle voci (anche da `git log`), esecuzione delle manutenzioni, rilascio, conversione TEI;
   - conversione di change log non TEI e interfaccia nel browser (estensioni);
   - prove dei numeri dell'articolo.
4. Premi **Publish release**.

GitHub aggiunge alla release lo zip del codice e Zenodo lo deposita entro pochi minuti. Sul
deposito Zenodo assegna due DOI:
- il DOI della versione, che indica la sola 1.0.0;
- il *concept DOI*, che indica tutte le versioni.

## 7. Controllo del deposito su Zenodo

Apri il deposito da **Account → GitHub** e controlla:
- **Autore e ORCID.**
- **Licenze.** `CITATION.cff` dichiara solo la MIT, perché Zenodo legge in quel file una sola
  licenza. Aggiungi sul deposito la CC BY 4.0, che vale per specifica, documentazione ed esempi,
  con **Edit** e poi **Publish**.
- **Lavoro collegato.** Quando l'articolo uscirà, aggiungilo fra i *Related works* con la
  relazione *is supplement to* e il suo DOI.

## 8. Attivazione di GitHub Pages

1. In **Settings → Pages → Build and deployment**, scegli **Source: GitHub Actions**.
2. Apri **Actions → pagina → Run workflow** sul ramo `main`. Il workflow esegue le prove, costruisce
   il sito con `pagina/costruisci.py` e lo pubblica.
3. Controlla la pagina su https://luciano-longo77.github.io/changelog-grammar/. Lo stato deve
   passare da «Caricamento di Pyodide in corso…» a «Pronto.»; prova uno degli esempi.

Il workflow parte solo a mano. Per pubblicare a ogni push su `main` aggiungi `push: branches: [main]`
sotto `on:` in `.github/workflows/pages.yml`, come spiega il commento in testa al file.

## 9. Inserimento del DOI nel README e in CITATION.cff

Passo eseguito il 20 dicembre 2026 con il commit `98c0fe1`. Il deposito su Zenodo ha il DOI di tutte
le versioni (*concept DOI*) `10.5281/zenodo.25444125` e il DOI della versione 1.0.0
`10.5281/zenodo.25444126`; i punti che seguono registrano ciò che è stato fatto.

Usa il **concept DOI**, che resta valido per le versioni successive: `10.5281/zenodo.25444125`.

1. Nel README, sezione «Citazione», sostituisci la frase sul DOI futuro con:
   ```
   DOI: [10.5281/zenodo.25444125](https://doi.org/10.5281/zenodo.25444125)
   ```
2. In `CITATION.cff`, dopo `version`, aggiungi:
   ```yaml
   doi: "10.5281/zenodo.25444125"
   identifiers:
     - type: doi
       value: "10.5281/zenodo.25444125"
       description: "DOI di tutte le versioni (concept DOI) su Zenodo"
   ```
   e controlla che il file sia valido:
   ```
   %APPDATA%\Python\Python313\Scripts\cffconvert.exe --validate
   ```
3. Registra la modifica nel registro con un messaggio nella sintassi della voce, per esempio in
   `messaggio.txt`:
   ```
   dichiarazione(): DOI di Zenodo nel README e in CITATION.cff
   ```
   ```
   py -3.13 -X utf8 scripts/genera_voce.py messaggio.txt <data AAAA-MM-GG> "#llongo" registro.xml
   ```
   La voce entra nella nuova lista aperta: la 1.0.0 resta chiusa.
4. Esegui le prove, lancia `/verifica` prima del commit, poi esegui commit e push.

Lo zip della 1.0.0 su Zenodo non conterrà il DOI, perché il DOI nasce con il deposito. Lo
conterrà la release successiva, che si chiude con `scripts/rilascia.py` e si pubblica ripartendo
dal passo 5 con il nuovo numero.
