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
</sch:schema>
