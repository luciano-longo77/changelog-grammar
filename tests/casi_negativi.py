"""Casi negativi: ogni caso altera esempi/esempio-complesso.xml con una sostituzione testuale
e dichiara gli esiti attesi al grado complesso, come insieme di (ruolo, regola).
Ogni regola di docs/regole.md ha almeno un caso.
"""
VOCE_SCIOLTA = ('<change xml:id="ch-2026-12-05" when="2026-12-05" who="#editor" type="controllo"'
                ' ana="#fase-quality-assurance">Voce fuori da ogni lista.</change>')
CORREZIONE_LOCALE = '''<listChange type="aperta">
        <change xml:id="ch-2026-12-03-2" when="2026-12-03" who="#editor" type="manutenzione"
                ana="#fase-riorganizzazione-tassonomie" corresp="#ch-2026-12-03">Applicata la correzione.
          <list type="operazione"><item n="azione">sostituisci-valore</item><item n="attributo">change</item>
            <item n="da">#ch-2026-02-21-val</item><item n="a">#ch-2026-12-03</item></list></change>
        <change xml:id="ch-2026-12-03" when="2026-12-03" who="#editor" type="correzione"
                ana="#fase-revisione-integrale" target="#seg-b3-c34p13">Rinvio errato nel segmento.</change>'''
CREATION = '''      <creation>
        <listChange type="genesi" ordered="true">
          <change xml:id="genesi-T1" type="genesi" who="#autrice">Prima stesura dell'autografo.</change>
          <change xml:id="genesi-T3" type="genesi" who="#autrice">Glosse tarde a inchiostro scuro.</change>
        </listChange>
      </creation>
'''
E, W = 'error', 'warning'

# (nome, testo da sostituire, sostituto, esiti attesi); una sostituzione vuota lascia l'esempio com'è
CASI = [
    ('manca @when', ' when="2026-12-02"', '', {(E, 'attributi')}),
    ('tipo fuori dalla lista chiusa', 'type="controllo"\n                ana="#fase-quality-assurance">Allineate',
     'type="verifica"\n                ana="#fase-quality-assurance">Allineate', {(E, 'attributi'), (E, 'categoria-coerente')}),
    ('tipo di listChange non previsto', '<listChange type="aperta">', '<listChange type="sospesa">', {(E, 'attributi')}),
    ('data impossibile', 'when="2026-12-02"', 'when="2026-13-45"', {(E, 'data')}),
    ('voce senza identificatore', 'xml:id="ch-2026-12-02" ', '', {(E, 'voce-identificata')}),
    ('numero di release malformato', 'type="release" n="1.0.0"', 'type="release" n="1.0"', {(E, 'release-forma')}),
    ('release senza data di chiusura', '<date when="2026-07-31">31 luglio 2026</date>', '', {(E, 'release-forma')}),
    ('numero di release incoerente con i tipi', 'type="release" n="2.0.0"', 'type="release" n="1.1.0"',
     {(E, 'release-numero'), (E, 'release-edizione')}),
    ('prima release incoerente con 0.0.0', 'type="release" n="1.0.0"', 'type="release" n="0.1.0"', {(E, 'release-numero')}),
    ('voce sciolta nel registro', '<revisionDesc status="published">', '<revisionDesc status="published">' + VOCE_SCIOLTA,
     {(E, 'registro-in-release')}),
    ('voce in una lista senza tipo', '<revisionDesc status="published">',
     '<revisionDesc status="published"><listChange>' + VOCE_SCIOLTA + '</listChange>', {(E, 'registro-in-release-2')}),
    ('lista aperta dentro un contenitore senza tipo', '<revisionDesc status="published">',
     '<revisionDesc status="published"><listChange><listChange type="aperta">' + VOCE_SCIOLTA + '</listChange></listChange>',
     {(E, 'registro-in-release-2')}),
    ('due liste aperte', '<revisionDesc status="published">', '<revisionDesc status="published"><listChange type="aperta"/>',
     {(E, 'registro-in-release')}),
    ('edizione diversa dall\'ultima release', 'edition n="2.0.0"', 'edition n="1.0.0"', {(E, 'release-edizione')}),
    ('manca creation', CREATION, '', {(E, 'tempo-autore'), (E, 'due-tempi')}),
    ('genesi non ordinata', 'ordered="true"', '', {(E, 'tempo-autore-2')}),
    ('fase dell\'autore senza tipo genesi', 'xml:id="genesi-T1" type="genesi"', 'xml:id="genesi-T1"', {(E, 'tempo-autore-3')}),
    ('marcatura genetica che punta al registro', '<add change="#genesi-T3">', '<add change="#ch-2026-05-06">', {(E, 'due-tempi')}),
    ('segmento che punta a una fase dell\'autore', '<seg xml:id="seg-b3-c34p13" change="#ch-2026-02-21-val">',
     '<seg xml:id="seg-b3-c34p13" change="#genesi-T3">', {(E, 'due-tempi-2')}),
    ('tipo genesi nel registro', 'type="controllo"\n                ana="#fase-quality-assurance">Allineate',
     'type="genesi"\n                ana="#fase-quality-assurance">Allineate', {(E, 'due-tempi-3'), (E, 'categoria-coerente')}),
    ('decisione senza @target', 'ana="#fase-stabilizzazione-modello" target="#impact-I"', 'ana="#fase-stabilizzazione-modello"',
     {(E, 'due-tempi-4')}),
    ('categoria sotto la superiore sbagliata', 'type="manutenzione"\n                ana="#fase-riorganizzazione-tassonomie"',
     'type="manutenzione"\n                ana="#fase-quality-assurance"', {(E, 'categoria-coerente')}),
    ('categoria non dichiarata', 'ana="#fase-quality-assurance">Allineate', 'ana="#fase-inesistente">Allineate',
     {(E, 'categoria-coerente')}),
    ('agente non dichiarato', 'who="#editor" type="controllo"\n                ana="#fase-quality-assurance">Allineate',
     'who="#llongo" type="controllo"\n                ana="#fase-quality-assurance">Allineate', {(E, 'agenti')}),
    ('voce automatica senza validazione collegata', '\n                corresp="#ch-2026-02-21-val"', '', {(E, 'agenti-2')}),
    ('decisione senza motivazione', '<list type="motivazione">\n            <item n="questione">Come pesare',
     '<list type="appunti">\n            <item n="questione">Come pesare', {(W, 'motivazione')}),
    ('due opzioni scelte', '<item n="opzione">Pesi fissati', '<item n="opzione" ana="#scelta">Pesi fissati', {(W, 'motivazione')}),
    ('sostituzione che punta a una voce inesistente', '#ch-2026-07-29"/>', '#ch-2026-07-30"/>', {(E, 'motivazione-2')}),
    ('manutenzione senza operazione', '<list type="operazione">', '<list type="appunti">', {(W, 'operazione')}),
    ('azione che il motore non sa eseguire', '<item n="azione">sostituisci-prefisso</item>', '<item n="azione">rinomina</item>',
     {(E, 'operazione-2')}),
    ('operazione senza valore d\'arrivo', '<item n="a">fase-</item>', '', {(E, 'operazione-2')}),
    ('correzione locale con il valore nel solo luogo indicato', '<listChange type="aperta">', CORREZIONE_LOCALE, set()),
    ('correzione locale con il valore anche altrove', '<listChange type="aperta">',
     CORREZIONE_LOCALE.replace('#seg-b3-c34p13', '#impact-I'), {(E, 'correzione-locale')}),
    ('rinvio a un identificatore inesistente', 'target="#impact-I">\n          Pesi', 'target="#impact-II">\n          Pesi',
     {(E, 'rinvii')}),
]
