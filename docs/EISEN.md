# Eisenmatrix

**Herkomst.** O = schriftelijke DSCE-opdracht (PDF, p. 1–2). G = toelichting uit de gesprekssamenvatting van 14 oktober 2026. U = aanvullende wensen en acceptatiepunten in de bouwopdracht. A = invulling gekozen voor dit prototype. Het onderzoeksdocument en de eerdere eisenanalyse geven context. Formele acceptatie door het DSCE heeft nog niet plaatsgevonden.

## Dynamisch persoonsmodel · versie 3.1

Aanvullende gebruikerswens U. Profielwaarden en krachten zijn ontwerpaannames A. Implementatie, verificatie, prestatiemeting en afwijking bij het vierde profiel staan in [Persoonsmodel](PERSOONSMODEL.md).

## Dronebouwer · versie 3

Herkomst **U**: de afzonderlijke Dronebouwer-opdracht. De concrete frame-/sensorwaarden en classificatiekenmerken zijn **A**, geen bevestigde Defensie-eisen.

| Wens | Implementatie | Verificatie |
| --- | --- | --- |
| Drie frames, montage, payload en CRUD | `sim/equipment.py`, lokaal onderdelenbestand, Dronebouwer met 3D-voorbeeld, voorbeelden en configuratiebibliotheek | Modeltest op verkeerde plaats/aantal/gewicht; browser slaat op, dupliceert en verwijdert |
| Eigen functie per sensor | Kegel, kijkrichting, bereik, kijktijd, rook/licht, zichtlijn, uitschakelen | Groothoek/zoom, snelheid/dwell, duisternis/thermisch, gebouw/berg en LiDAR afzonderlijk getest |
| Kandidaten, bevestiging en voorlopige status | Afgeschermde waarheid; cue-only classifier; lokale en gedeelde kennis | Onbekend → bevestigd → beoordeeld; tegenstrijdig verborgen statusveld; warmte/stilstand geeft geen overlijden |
| Werkelijke missiekoppeling | Per-drone en bulktoewijzing, framebeweging, massa/vermogen, zoominspectie gedeelde vondst | Browser controleert toegewezen hardware en schakelstanden; model controleert inspectietaak, radiobuffering en verschillende vliegeigenschappen |
| Verschillende dekkingsmaten | Terreincellen versus optisch bekeken vrije grond; unieke beoordeelde ID's | LiDAR geeft terrein maar geen persoonsdekking; meetaccumulatoren gecontroleerd |
| Vergelijking en resultaten | Gelijke condities in bouwer, eigen missie herhalen, per-drone meettabel, JSON/CSV | Browservergelijking, reproduceerbaarheid, energieformule en exports gecontroleerd |
| Historische uitrusting en waarnemingen | Volledige snapshots; sensorcommando's en kennis in replayframes | Bibliotheekconfiguratie aangepast én verwijderd terwijl missie blijft bestaan; begin/eind replay teruggelezen |
| Bestaande missie blijft werken | Geldige standaarduitrusting, bestaande schermen/API en camera's | Volledige standaardruns, bestaande 23 Python-tests en browserregressie opnieuw uitgevoerd |

Zie [sensorregels en expliciete beperkingen](DRONEBOUWER.md) en [uitgevoerde controles](VERIFICATIE.md). Er is geen afzonderlijke thermische videoweergave gebouwd; de gewone dronecamera blijft een gesimuleerd terreinbeeld.

## Aanvullende gebruikerswensen voor versie 2

Alle onderstaande uitbreidingen hebben herkomst **U**. Rasterresoluties, formaatgrenzen, lokale opslag en de beperkte regelinterpreter zijn ontwerpkeuzes **A**.

| Wens | Uitwerking | Controle |
| --- | --- | --- |
| Keuze uit woonwijk, centrum en bergdal | Afzonderlijke wereldgeometrie, terrein en obstakels | 18 combinaties van locatie en scenariopreset tot de eindconditie uitgevoerd |
| Incidenten en herkenbare personen | Vliegtuig, helikopter, hulppost, front en aanslag met eigen inrichting, poses en toepasselijke kenmerken | Scenario- en positietests, visuele beoordeling van het bergdal met instructeurslaag |
| Verkenningskaart en legenda | Gedeelde scans in 3D en op de minimap, actuele tegenover eerder bezochte cellen, scenarioafhankelijke legenda | Controle van lege en gevulde kennisframes, modeltest met geblokkeerde zichtlijn, replay teruggespoeld |
| Kaartbron kiezen | Schematische kaart, ontoegankelijke Google Maps-optie met uitleg | Interface en geokoppeling beoordeeld. Er is geen Google Maps-laag geactiveerd |
| Afbreken met terugkeer | Toestanden terugkerend, geland en uitgevallen, eigen eindreden | Modeltest en browserproef vanuit pauze met opgeslagen replay |
| Eigen algoritme | Regelinterpreter, test en toevoeging via +, inhoudsversie in opnamen | Test op geweigerde expressie, eigen route in model en geselecteerde strategie in browser |
| Gebiedsgrootte en herstel | Zijde, hectares, sectoren, populatie en celmaten veranderen. Herstelknop vraagt om bevestiging bij voortgang | Twee gebiedsmaten vergeleken. Standaardstrategie, tijd nul en behoud van locatie en opname in Chrome gecontroleerd |
| Replay met keuze van drone en POV | Opnames op schijf, tijdlijn, snelheid, keuzes voor drone en camera | Opname via browser heropend, naar eind en begin gesprongen, POV geselecteerd |
| Blender en lokale bestandspakketten | GLB, glTF met losse buffers en textures, ZIP, transformaties en voorbeeld | Echte Blender-export, binaire variant, ontbrekende texture, voorbeeld en opslag doorlopen |
| Cesium | Kleine expliciete tilesets via URL, lokaal pakket en ion-endpointcontract | Officiële Cesium-voorbeeldbron rechtstreeks via publieke HTTPS, lokaal via HTTP met bearer-token en als ZIP. Ion-endpoint nagebootst |
| Import als simulatielocatie | Gedeelde schaal, hoogtekaarten, zichtlijnen, handmatige verboden zones, kaart en replay | Geïmporteerde obstakelhoogte, route om een zone, herstel uit bibliotheek, missie en replay gecontroleerd |
| Bronrechten en geheimen | Lokale momentopname, zichtbare tekstcredits, scheiding van token en lokale opslag | Testcredits behouden en controle op afwezigheid van testtokens in locatie, export en replayarchief |

## Oorspronkelijke opdracht en gebruikerswensen

De testnamen verwijzen naar uitvoerbare proeven in `tests/test_model.py`, `tests/test_api.py` en `tests/browser.cjs`. De resultaten en meetomstandigheden staan in [Verificatie](VERIFICATIE.md).

| Onderwerp | Herkomst | Implementatie | Verificatie |
| --- | --- | --- | --- |
| Platformen en wereldgeneratoren onderzoeken | O | Vergelijking van browser, Unity/AirSim en Gazebo. Eigen wereldgenerator afgewogen tegen SDF en Cesium. | [Ontwerp en primaire bronnen](ONTWERP.md). Werkende lokale toepassing getest op Windows. |
| Gedrag van een groep begrijpelijk demonstreren en testen | O, G | Zichtbare voortgang per toestel en sector, log met aanleiding van opdrachtwissels, kaart en twee strategieën. | Standaardmissies van beide strategieën uitgevoerd. Draaiboek verwijst naar aantoonbare momenten. |
| Verrijking met condities en scenario's | O, U | Veldmeer en Veldmeer bij rook hebben verschillende condities. Live wijzigingen worden toegepast in de rekencores. | Browserproef van de scenariowissel en modelproeven voor omgevingsinvloeden. |
| Stedelijke crash na de impact | O (voorbeeld), G, U | Wijk met wegen, huizen, bomen, park, begrensd zoekgebied, basis en uiteengebroken vliegtuig met losse delen, rook en kleine brandhaarden. | Beginbeeld en volgcamera visueel bekeken. Gebouwen en grote wrakdelen zijn in de obstakelindex opgenomen. |
| Omvang van de missie | G (ca. 300–700 personen), U, A | Standaard 8 drones en 500 anonieme stilstaande personen. Bereiken 1–30 en 300–700. | Ondergrenzen in `test_input_contract_is_atomic`. 30/700 in beweging en als volledige modelmissie uitgevoerd. |
| Eén simulatietoestand, beeldtempo onafhankelijk | U, A | Serverklok, vaste stappen van 0,25 s, gescheiden Python-model en browserlus. De viewer interpoleert posities. | `test_speed_multiplier_changes_only_wall_clock`, `test_mission_clock_export_and_reset`. |
| Verschillende zoekalgoritmen | O, U | Vaste zoekbanen per ID en dynamische uitgifte van vrije sectoren. Invoerobject van de planner bevat openbare geometrie en voortgang. | `test_two_strategies_same_world_different_actions`, `test_perception_does_not_reveal_hidden_people`. |
| Werkelijke kennisdeling en taakovername | U | Eén gezamenlijke kaart bij de basis. Radiostilte buffert lokaal. Uitstaande taken vervallen na 15 s zonder taakstatus of worden bij terugkeer vrijgegeven. | `test_offline_buffer_reconnect_and_duplicate_accounting`, `test_radio_noise_and_lease_expiry` en `test_battery_returns_and_transfers_job`. |
| Vliegen, obstakels en onderlinge afstand | U, A | Versnellingsbegrenzing, geleidelijke hoogte- en richtingsverandering, dakvrijloop, lokale uitwijking en minimale scheiding per tijdstap. | `test_obstacle_clearance_and_fleet_separation` controleert elk paar tijdens een proef met 30 drones. |
| Missieverloop en eindcondities | U | Vertrek, detectie, herplanning, terugkeer en landing. Eindredenen onderscheiden alle personen bevestigd, banen afgewerkt, tijdslimiet en geen inzetbare toestellen. | Volledige runs en `test_wind_abort_and_time_limit`. |
| Gedetailleerde, lokaal beschikbare 3D-scène | U | Procedurele romp, breukranden, vleugels, motoren, huizen en ramen, terreintexturen, rotorarmen en rotors. Schaduwen en mist ondersteunen diepte. | Beeldcontrole in overzicht en van nabij. Assetherkomst in [Ontwerp](ONTWERP.md). |
| Start, pauze, hervatten, reset en tempo | U | Eén lokale missie met dezelfde bediening via UI en API. Reset bouwt de wereld opnieuw en wist de runregistratie. | HTTP-test controleert stilstaande batterij/klok en herstel. Browserproef bedient start, pauze, stap en reset. |
| Dronelijst, selectie en vier camera's | U | Lijst en 3D-hitgebieden gebruiken het echte drone-ID. Inspectie toont taak, snelheid, hoogte, batterij, radio, sector en eigen detecties. | Browserproef klikt een getekend D02-label, kiest D03 in de lijst, bedient alle camerastanden en keert terug naar overzicht. |
| Weergavelagen en instructeur | U | Routes, sectoren, sensorcirkels en labels zijn apart schakelbaar. Alleen de expliciet geactiveerde instructeurslaag haalt de volledige verdeling op. | Browserproef schakelt de lagen en het instructeursopschrift. Modelproef controleert lege voorkennis. |
| Sliders met bereik, waarde, eenheid en timing | U | 16 regelingen uit dezelfde schemadefinities als de servervalidatie. Grootte van de vloot en aantal personen vereisen herstart. | Alle 16 afzonderlijk bediend en tegen serverwaarde gecontroleerd. Grenzen en ongeldige combinaties in modeltests. |
| Wind, licht, zicht, rook, sensorafstand | U, A | Wind wijzigt grondsnelheid, verbruik en rookcentrum. Licht, rook, zicht en afstand bepalen de sensorscan. Instelbare windgrens activeert retour. | `test_weather_sensor_effects_and_lighting`, `test_direction_speed_altitude_and_consumption`, `test_real_sensor_with_building_and_range`. |
| Batterij, communicatiebereik en uitval | U, A | Retourreserve volgt afstand, hoogte en vliegcondities. Het radiomodel gebruikt 3D-afstand tot de basis en seedgestuurde tijdelijke uitval. | Verlies, buffer, herstel, lage batterij en overname afzonderlijk uitgelokt. |
| Fictieve waarheid, eigen waarnemingen en gedeelde vondsten | U | Gescheiden endpoints en verzamelingen, blijvende locatie-ID's. De operationele interface toont bevestigde locaties en verklaart het verschil met de evaluatieteller. | Brongegevens, waarnemingen en normale wereld vergeleken. Inclusief twee drones met overlappende vondsten. |
| Alle gevraagde meetwaarden, lege waarden en definities | U, A | Lokale en gedeelde unieke ID's, eerste detectietijd, dekking, overlap, afstand, verbruik en inzetbaarheid. | `test_metrics_from_real_accumulators`, start- en eindstanden, definities in [Model](MODEL.md). |
| Gecontroleerde vergelijking en herhaalbaarheid | U | Zelfde beginconfiguratie en toevalssleutels per paar. Wijzigingen en externe commando's hebben een tijdstempel. De actieve missie blijft beschikbaar. | `test_seed_zero_and_state_reproducibility` en `test_paired_runs_ignore_live_edits_and_leave_mission_in_place`. |
| Resultaten, configuratie en exports | U | JSON en CSV voor de zichtbare missie met instellingen, modelversie, seed en log. JSON voor het proefpaar. Starten met een eerdere JSON-export wordt ondersteund. | CSV ontleed en velden vergeleken met JSON. Beide downloadknoppen in de browser bediend. |
| Besturen via script en API | O (Python als uitgangspunt), U | HTTP-API voor scenario, klok, stappen, waarnemingen, parameters, resultaten, waypoints en teruggave van besturing. | Echte HTTP-tests en meegeleverd Python-script uitgevoerd met zichtbare externe taak in de browser. |
| Prestaties en beeldkwaliteit | U, A | Kwaliteitsniveaus, grafische instancing, verzamelde geometrie, ruimtelijke index en lokale distributie. Ontwerpdoel 30 FPS bij 8/500. | [Apparatuur, FPS, intervalmetingen en modeluitkomsten](VERIFICATIE.md). |
| Fouten en betrouwbaarheid | U | Foutresponses bij ongeldige opdrachten, atomische updates, bereikcontroles, lokale hosttoets en zichtbare status bij fouten. | HTTP 400/403/404 en herstel van pauze/reset getest. Testmissies draaiden op aparte poorten. |
| Overdraagbaarheid en maatschappelijk gebruik | O, G, U | Startbestand, broncode, API-voorbeeld, uitleg, demo, assetlicentie en interpretatiegrenzen. | Bestandsoverzicht en koppelingen gecontroleerd. Geen persoonlijke of operationele gegevens in de softwaredistributie. |
