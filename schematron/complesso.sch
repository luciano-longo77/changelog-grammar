<?xml version='1.0' encoding='UTF-8'?>
<sch:schema xmlns:sch="http://purl.oclc.org/dsdl/schematron" queryBinding="xslt2">
  <sch:ns prefix="tei" uri="http://www.tei-c.org/ns/1.0"/>
  <sch:pattern id="attributi">
    <sch:rule context="tei:revisionDesc//tei:change">
      <sch:assert test="@type">L'attributo @type è obbligatorio su change.</sch:assert>
      <sch:assert test="@when">L'attributo @when è obbligatorio su change.</sch:assert>
      <sch:assert test="@who">L'attributo @who è obbligatorio su change.</sch:assert>
      <sch:assert test="not(@type) or @type = ('decisione', 'aggiunta', 'correzione', 'manutenzione', 'controllo', 'dichiarazione', 'genesi')">Valore di @type non previsto dalla grammatica: <sch:value-of select="@type"/>.</sch:assert>
    </sch:rule>
    <sch:rule context="tei:listChange">
      <sch:assert test="not(@type) or @type = ('release', 'aperta', 'genesi')">Valore di @type non previsto dalla grammatica: <sch:value-of select="@type"/>.</sch:assert>
    </sch:rule>
  </sch:pattern>
  <sch:pattern id="voce-identificata"><sch:rule context="tei:revisionDesc//tei:change">
                <sch:assert test="@xml:id">Ogni voce del registro ha un identificatore (xml:id), che permette al testo di puntarvi con @change.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="data"><sch:rule context="tei:revisionDesc//tei:change[@when] | tei:revisionDesc/tei:listChange/tei:desc/tei:date[@when]">
                <sch:assert test="@when castable as xs:date or @when castable as xs:dateTime or @when castable as xs:gYearMonth or @when castable as xs:gYear">La data <sch:value-of select="@when"/> non è una data valida: @when ha la forma AAAA, AAAA-MM, AAAA-MM-GG o AAAA-MM-GGThh:mm:ss.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="release-forma"><sch:rule context="tei:revisionDesc/tei:listChange[@type='release']">
                <sch:assert test="matches(@n, '^\d+\.\d+\.\d+$')">La release dichiara in @n un numero nella forma maggiore.minore.correzione.</sch:assert>
                <sch:assert test="tei:desc/tei:date/@when">La release dichiara la data di chiusura in desc/date/@when.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="release-numero"><sch:rule context="tei:revisionDesc/tei:listChange[@type='release'][matches(@n, '^\d+\.\d+\.\d+$')]">
                <!-- la prima release si confronta con 0.0.0 (decisione 0.7) -->
                <sch:let name="prec" value="(following-sibling::tei:listChange[@type='release'][1]/@n, '0.0.0')[1]"/>
                <sch:let name="v" value="for $x in tokenize(@n, '\.') return xs:integer($x)"/>
                <sch:let name="p" value="for $x in tokenize($prec, '\.') return xs:integer($x)"/>
                <sch:assert test="if (tei:change[@type='decisione']) then ($v[1] eq $p[1] + 1 and $v[2] eq 0 and $v[3] eq 0) else if (tei:change[@type='aggiunta']) then ($v[1] eq $p[1] and $v[2] eq $p[2] + 1 and $v[3] eq 0) else ($v[1] eq $p[1] and $v[2] eq $p[2] and $v[3] eq $p[3] + 1)">Il numero della release <sch:value-of select="@n"/> deve corrispondere ai tipi delle voci che contiene (release precedente <sch:value-of select="$prec"/>).</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="registro-in-release"><sch:rule context="tei:revisionDesc">
                <sch:assert test="every $c in tei:change satisfies false()">Le voci non stanno sciolte nel registro: ciascuna appartiene a una release o alla lista aperta.</sch:assert>
                <sch:assert test="count(tei:listChange[@type='aperta']) le 1">Il registro ha al massimo una lista aperta.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="registro-in-release-2"><sch:rule context="tei:revisionDesc//tei:listChange//tei:change">
                <sch:assert test="not(ancestor::tei:listChange[not(@type)])">La voce sta in un listChange senza @type, o dentro un contenitore senza @type: ciascuna voce appartiene a una release o alla lista aperta, che stanno direttamente nel registro.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="release-edizione"><sch:rule context="tei:revisionDesc[tei:listChange[@type='release']]">
                <sch:let name="ultima" value="tei:listChange[@type='release'][1]/@n"/>
                <sch:assert test="ancestor::tei:teiHeader/tei:fileDesc/tei:editionStmt/tei:edition/@n = $ultima">Il numero dell'ultima release (<sch:value-of select="$ultima"/>) deve coincidere con edition/@n in editionStmt.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="tempo-autore"><sch:rule context="tei:teiHeader">
                <sch:assert test="tei:profileDesc/tei:creation">Il grado genetico richiede la sezione creation con le fasi di scrittura dell'autore.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="tempo-autore-2"><sch:rule context="tei:creation">
                <sch:assert test="tei:listChange[@type='genesi'][@ordered='true']">Le fasi di scrittura dell'autore stanno in un listChange type="genesi" ordered="true".</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="tempo-autore-3"><sch:rule context="tei:creation//tei:change">
                <sch:assert test="@xml:id">Ogni fase di scrittura ha un identificatore.</sch:assert>
                <sch:assert test="@type = 'genesi'">Una fase dell'autore porta il tipo genesi e nessun tipo editoriale: il tempo dell'autore non si confonde con quello di chi cura l'edizione.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="due-tempi"><sch:rule context="tei:add[@change] | tei:del[@change] | tei:subst[@change] | tei:mod[@change] | tei:restore[@change]">
                <sch:assert test="every $t in tokenize(@change, '\s+') satisfies //tei:creation//tei:change[concat('#', @xml:id) = $t]">La marcatura genetica (<sch:name/>) punta con @change a una fase di scrittura dell'autore, non a una voce del registro.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="due-tempi-2"><sch:rule context="*[@change][not(self::tei:add or self::tei:del or self::tei:subst or self::tei:mod or self::tei:restore)]">
                <sch:assert test="every $t in tokenize(@change, '\s+') satisfies //tei:revisionDesc//tei:change[concat('#', @xml:id) = $t]">L'elemento <sch:name/> punta con @change a una voce del registro di chi cura l'edizione.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="due-tempi-3"><sch:rule context="tei:revisionDesc//tei:change">
                <sch:assert test="not(@type = 'genesi')">Il tipo genesi vale solo per le fasi dell'autore in creation.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="due-tempi-4"><sch:rule context="tei:revisionDesc//tei:change[@type='decisione']">
                <sch:assert test="@target">Ogni decisione dichiara in @target le parti del testo o le fasi di scrittura che tocca.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="categoria-coerente"><sch:rule context="tei:revisionDesc//tei:change">
                <sch:let name="tipo" value="@type"/>
                <sch:assert test="@ana">Ogni voce dichiara in @ana la propria categoria di fase.</sch:assert>
                <sch:assert test="every $t in tokenize(@ana, '\s+') satisfies //tei:category[concat('#', @xml:id) = $t]">Ogni valore di @ana corrisponde a una categoria dichiarata.</sch:assert>
                <sch:assert test="some $t in tokenize(@ana, '\s+') satisfies //tei:taxonomy[@xml:id='fase']//tei:category[concat('#', @xml:id) = $t]/ancestor-or-self::tei:category/@xml:id = concat('fase-', $tipo)">La categoria di fase sta sotto la categoria superiore fase-<sch:value-of select="$tipo"/>, che corrisponde al tipo della voce.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="agenti"><sch:rule context="tei:revisionDesc//tei:change">
                <sch:assert test="every $t in tokenize(@who, '\s+') satisfies (//tei:person | //tei:org)[concat('#', @xml:id) = $t]">Ogni agente in @who è dichiarato in listPerson o listOrg.</sch:assert>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="agenti-2"><sch:rule context="tei:revisionDesc//tei:change[some $t in tokenize(@who, '\s+') satisfies //tei:org[@type='automatico'][concat('#', @xml:id) = $t]]">
                <sch:let name="corr" value="tokenize(@corresp, '\s+')"/>
                <sch:assert test="some $v in //tei:revisionDesc//tei:change[@type='controllo'][concat('#', @xml:id) = $corr] satisfies (every $w in tokenize($v/@who, '\s+') satisfies //tei:person[concat('#', @xml:id) = $w])">La voce prodotta da un agente automatico punta con @corresp alla voce di controllo con cui una persona la valida.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="motivazione"><sch:rule context="tei:revisionDesc//tei:change[@type='decisione']">
                <sch:report test="not(tei:list[@type='motivazione'][tei:item[@n='questione']][count(tei:item[@n='opzione']) ge 2][tei:item[@n='criterio']])" role="warning">La decisione dovrebbe dichiarare la motivazione: una questione, almeno due opzioni, il criterio che ha prevalso.</sch:report>
                <sch:report test="tei:list[@type='motivazione'][count(tei:item[@n='opzione'][tokenize(@ana, '\s+') = '#scelta']) ne 1]" role="warning">La motivazione deve indicare esattamente un'opzione scelta (item n="opzione" ana="#scelta").</sch:report>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="motivazione-2"><sch:rule context="tei:revisionDesc//tei:ptr[@type='sostituisce']">
                <sch:let name="tg" value="@target"/>
                <sch:let name="prec" value="//tei:revisionDesc//tei:change[concat('#', @xml:id) = $tg]"/>
                <sch:assert test="$prec and (if (substring($prec/@when, 1, 10) castable as xs:date and substring(ancestor::tei:change/@when, 1, 10) castable as xs:date) then xs:date(substring($prec/@when, 1, 10)) le xs:date(substring(ancestor::tei:change/@when, 1, 10)) else true())">La decisione rivista punta a una voce precedente che resta nel registro.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="operazione"><sch:rule context="tei:revisionDesc//tei:change[@type='manutenzione']">
                <sch:report test="not(tei:list[@type='operazione'])" role="warning">La manutenzione dovrebbe descrivere l'operazione in forma eseguibile (list type="operazione").</sch:report>
              </sch:rule>
              </sch:pattern>
  <sch:pattern id="operazione-2"><sch:rule context="tei:list[@type='operazione']">
                <sch:assert test="tei:item[@n='azione'] = ('sostituisci-prefisso', 'sostituisci-valore', 'rimuovi-valore')">L'azione è una di quelle che il motore del registro sa eseguire.</sch:assert>
                <sch:assert test="tei:item[@n='attributo'] and tei:item[@n='da']">L'operazione dichiara l'attributo su cui agisce e il valore di partenza.</sch:assert>
                <sch:assert test="tei:item[@n='a'] or tei:item[@n='azione'] = 'rimuovi-valore'">L'operazione deve dichiarare il valore d'arrivo (item n="a"), salvo la rimozione di un valore.</sch:assert>
              </sch:rule>
            </sch:pattern>
  <sch:pattern id="correzione-locale"><sch:rule context="tei:revisionDesc//tei:change[@type='manutenzione'][some $c in tokenize(@corresp, '\s+') satisfies //tei:revisionDesc//tei:change[@type='correzione'][concat('#', @xml:id) = $c]]/tei:list[@type='operazione'][tei:item[@n='azione'] = ('sostituisci-valore', 'rimuovi-valore')]">
                <sch:let name="att" value="string(tei:item[@n='attributo'])"/>
                <sch:let name="da" value="string(tei:item[@n='da'])"/>
                <sch:let name="corr" value="tokenize(../@corresp, '\s+')"/>
                <sch:let name="luogo" value="for $c in //tei:revisionDesc//tei:change[@type='correzione'][concat('#', @xml:id) = $corr] return tokenize($c/@target, '\s+')"/>
                <sch:let name="occorrenze" value="//*[not(ancestor-or-self::tei:revisionDesc)][@*[name() = $att][tokenize(., '\s+') = $da]]"/>
                <sch:assert test="every $o in $occorrenze satisfies (some $a in $o/ancestor-or-self::*[@xml:id] satisfies concat('#', $a/@xml:id) = $luogo)">Perché la correzione locale sia eseguibile, il valore <sch:value-of select="$da"/> di @<sch:value-of select="$att"/> deve comparire nel solo luogo indicato dalla correzione (@target).</sch:assert>
              </sch:rule>
            </sch:pattern>
</sch:schema>
