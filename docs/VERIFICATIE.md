# Verificatie op de demonstratiecomputer

## Dynamisch persoonsmodel · versie 3.1 · 18 november 2026

De volledige Python-testsuite doorliep 39 tests. Zes nieuwe tests controleren onder meer stilstand van overledenen, bewegingsgrenzen van de drie mobiele profielen, onderlinge vrije ruimte, obstakels, terreinranden, herhaalbaarheid, zichtlijnen en het onderscheid tussen een laatste melding en de werkelijke positie. De dichtste testwereld bevat 700 personen op een terrein van 120 m breed. In een afzonderlijke regressieproef zijn 48 stappen van de statische simulatie naast de uitgegeven versie 3.0 gelegd. De bestaande meetwaarden, gedeelde vondsten en dronesporen kwamen voor beide seeds exact overeen. Er waren 164 respectievelijk 169 gedeelde vondsten bij seed 7 en 42.

De browsertest koos de dynamische variant, startte de missie, controleerde de ouderdom van sensorinformatie en de profielinformatie op de instructeurskaart, schakelde de kaart weer uit en opende de resultaten van de opgeslagen vergelijking. Dezelfde proef is vanuit een nieuw uitgepakte Veldzicht-3.1.zip uitgevoerd, inclusief het afsluiten van browser en testserver. [Browserproef](../tests/browser_personen.cjs)

### Bevestigde personen na 30 simulatieseconden

Veldmeer, acht drones en 500 personen. Beide strategieën gebruikten dezelfde vijf seeds (41–45). Het verschil is steeds dynamisch min statisch binnen dezelfde seed. De spreiding is de steekproefstandaardafwijking. P10 en P90 zijn geïnterpoleerde percentielen van deze vijf uitkomsten.

| Zoekstrategie | Persoonsmodel | Gemiddeld | Mediaan | Spreiding | P10 | P90 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Vaste banen | Statisch | 180,4 | 180 | 2,97 | 177,8 | 183,4 |
| Vaste banen | Dynamisch | 178,6 | 178 | 4,04 | 174,6 | 182,6 |
| Vaste banen | Gepaard verschil | −1,8 | −2 | 3,03 | −4,8 | 1,2 |
| Samenwerkend | Statisch | 305,6 | 301 | 7,23 | 300,0 | 313,6 |
| Samenwerkend | Dynamisch | 312,8 | 313 | 7,82 | 305,8 | 320,6 |
| Samenwerkend | Gepaard verschil | +7,2 | 6 | 5,45 | 2,0 | 12,8 |

Deze verschillen beschrijven deze korte oefenmissies met de gekozen sensoren en bewegingsaannames. De opgeslagen proef bevat ook de verdelingen van eerste detecties, herdetecties, verloren contacten en zichtbare persoonstijd. [Volledige proef met instellingen en individuele uitkomsten](persoonsproef.json)

### Belasting bij 30 drones en 700 bewegende of stilstaande personen

Op Windows 11 met een Intel Family 6 Model 140 en Python 3.12.14 kostten 120 stappen van 0,25 simulatieseconde samen 27,793 s rekentijd. Dat is gemiddeld 1,08 maal realtime. Met echte replay-opname elke simulatieseconde en serialisatie van de status na elke stap was het 95e percentiel 593 ms en de langzaamste stap 1.095 ms. Deze uitschieters kunnen merkbare vertraging geven bij maximale bezetting. De meting betreft de simulatiebackend. De grafische beeldsnelheid is voor versie 3.1 niet gemeten. [Meetbestand](persoonsbelasting.json) · [Herhaalbare belastingproef](../tests/benchmark_personen.py)

## Dronebouwer · versie 3.0.0 · 10 november 2026

De uitbreiding omvat de volledige keten: onderdelen kiezen, valideren, opslaan, vergelijken, aan de vloot toewijzen, vliegen met de gekozen eigenschappen, sensorbediening, kennisdeling, voorlopige statusinschatting, resultaten en historische replay. Er zijn geen nieuwe runtime-afhankelijkheden toegevoegd; Python-standaardbibliotheek en de reeds lokaal meegeleverde Three.js-bibliotheek blijven de basis.

**Eindcontrole geslaagd: 33 Python-tests en beide browserflows.** De Dronebouwer-browserproef is ook vanuit een nieuw uitgepakte `Veldzicht-3.0.zip` uitgevoerd. Het pakket startte op een eigen lokale poort en doorliep dezelfde opslag-, toewijzings-, sensor- en replaycontroles, het nieuwe Python-voorbeeld en de twintig schermbreedte/pagina-combinaties. De teamtabel toont per drone de configuratie, het frame, de sensoren en de actieve rol; selectie vanuit deze tabel is eveneens gecontroleerd.

**Model en API:** de bestaande 23 Python-tests zijn opnieuw uitgevoerd, aangevuld met 10 Dronebouwer-tests. Deze controleren montageplaatsen en sensorlast, groothoek versus zoom, zichtbaar detail zonder toegang tot verborgen gezondheid, kandidaat/bevestiging/status, warmtebeeld bij weinig licht, gebouw- en bergocclusie, LiDAR zonder persoonsdekking, richting/snelheid/kijktijd, massa en actief vermogen, werkelijke energie-/kaartverandering bij uitschakelen, radio-afhankelijke inspectietaak en onveranderlijke hardware in replays. Een configuratie wordt tijdens een proef aangepast én verwijderd; de lopende missie en latere replay houden de oorspronkelijke uitrusting. Een test controleert de numerieke JSON-rondreis tussen Python en browser. De twee oudere tests die een specifieke voltooiingsuitkomst en de oude batterijcalibratie aannamen, zijn aangepast aan de nieuwe kegel-/kijktijdregels en een expliciet uitgeputte drone; ze blijven volledige voltooiing en batterijretour/taakovername toetsen.

**Werkende browserflow:** `tests/browser_dronebouwer.cjs` bedient de drie frames, ongeschikte en te zware combinaties, 3D-draaien/zoomen, opslaan/dupliceren/verwijderen, vergelijking, bulk- en individuele toewijzing, sensorselectie/uitschakeling, missie-einde, replay op begin/einde en reset. Vier pagina's worden op 320, 390, 768, 1024 en 1440 pixels op horizontale overloop gecontroleerd. Een gevonden navigatie-overloop bij 320 pixels is hersteld. Het nieuwe zelfstandige Python-voorbeeld wordt tegen de zichtbare toepassing uitgevoerd. De oorspronkelijke `tests/browser.cjs` is eveneens geslaagd met 3D-selectie, alle camera's, overlays, externe Python-waypoints, start/pauze/stap/reset, scenario's, strategieproef en JSON/CSV-download. Screenshots van de bouwer, missie en replay zijn visueel beoordeeld.

**Prestaties:** Chrome **157.0.8103.39**, Intel **Iris Xe** via **ANGLE / Direct3D 11**, browservenster 1440 × 960, 8 standaarddrones, 500 personen, wijk, seed 42, snelheid 1×. Tijdens de volledige bedieningstest zijn **212 beeldintervallen in 10,0165 s** gemeten: **21,2 FPS**, mediaan **33,4 ms**, p95 **50,5 ms**, canvas 1062 × 454. Het voorlopige doel van 30 FPS werd in deze ronde niet gehaald.

Een aanvullende meting met `tests/performance.cjs`, na vijf seconden aanloop per kwaliteitsniveau, gaf:

| Beeldkwaliteit | Canvas | Intervallen / meetduur | Gemiddeld | Mediaan | p95 |
| --- | --- | --- | --- | --- | --- |
| Laag | 743 × 317 | 329 / 10,0165 s | 32,8 FPS | 33,3 ms | 33,8 ms |
| Normaal | 1062 × 454 | 319 / 10,0333 s | 31,8 FPS | 33,3 ms | 49,8 ms |

De cijfers meten echte `requestAnimationFrame`-intervallen, geen verzonnen indicator. De computer was niet gereserveerd voor een geïsoleerde benchmark; andere activiteiten en variërende belasting kunnen invloed hebben. 30 FPS is dus een voorlopig ontwerpdoel en geen gegarandeerde prestatie. Dertig drones, maximale imports en andere computers hebben voor deze uitbreiding geen aparte FPS-meting.

**Beperkingen:** sensoren zijn analytische kegels met vereenvoudigde zichtlijnen en seedgestuurde detectie, geen echte beeldenanalyse. Statuskenmerken zijn fictieve oefensignalen; de specifieke markering voor mogelijk overlijden is bewust kunstmatig. Warmtebeeld krijgt geen gezondheidsclassificatie. Er is geen aparte thermische videoweergave. Opnames uit versie 2 hebben geen uitrustingsgegevens. De importflow is in versie 3 niet opnieuw met externe Cesium-diensten doorlopen; de eerdere importverificatie hieronder blijft als historische controle staan.

De exacte sensorregels, energieformule, configuratievelden en aannames staan in [Dronebouwer](DRONEBOUWER.md). De oorspronkelijke verificaties hieronder horen bij hun genoemde oudere versies.

## Vernieuwde interface · 10 november 2026

De interface gebruikt nu het officiële Rijkslint, ministerieblauw, een witte logostrook en rechte panelen. De cameraknoppen staan boven het 3D-beeld. De wijzigingen beperken zich tot HTML, CSS, het logo en de bijbehorende documentatie. Een bestandsvergelijking met het eerdere opleverpakket bevestigde dat alle 31 Python- en JavaScript-bronbestanden, inclusief tests en voorbeeldscripts, byte voor byte gelijk zijn gebleven.

De bestaande Chrome-browsertest is opnieuw volledig geslaagd. Daarbij zijn onder meer dronekeuze, camera's, beeldlagen, externe Python-aansturing, scenarioselectie, vergelijking, pauze, reset en exports bediend. Een aanvullende visuele controle doorliep 42 schermtoestanden op breedtes van 320, 390, 768, 1024 en 1440 pixels. Deze controle omvatte de vier hoofdpagina's, de importvoorvertoning, het algoritmevenster, het replayvenster en het menu Beeldlagen. Er waren geen JavaScript-fouten of horizontale overschrijdingen van de scherm- en dialooggrenzen. Het menu Beeldlagen is na een gevonden overschrijding bij 320 pixels aangepast en opnieuw gecontroleerd. Desktop-, tablet- en mobiele schermafbeeldingen zijn visueel beoordeeld.

Tijdens de bedieningstest registreerde Chrome 156.0.8078.80 met Intel Iris Xe via ANGLE Direct3D 11 gemiddeld 33,0 FPS over 331 intervallen in 10,0165 s, met een WebGL-canvas van 1062 × 454 pixels. Het 95e percentiel was 33,5 ms. Deze meting heeft andere schermmaten en systeembelasting dan de eerdere proef hieronder.

![De vernieuwde interface in Defensiestijl](interface-defensie.png)

## Versie 2.0.0 · 4 november 2026

**23 Python-tests geslaagd.** De oorspronkelijke 19 model- en HTTP-tests zijn herhaald. Vier aanvullende tests doorliepen alle 18 combinaties van locatie en scenariopreset, vergeleken gebiedsmaten, controleerden een afgeschermde zichtlijn en een vlucht rond een niet-vliegbare zone, en toetsten afbreken, lokaal opnemen, terugspoelen en een eigen strategie.

**Browserproef.** Een afzonderlijke Chrome-sessie met een tijdelijke missie heeft een glTF met externe BIN en PNG geïmporteerd. De ontbrekende PNG gaf een leesbare fout en liet de bestaande locatie actief. Daarna volgden een echte glTF-export met generator `Khronos glTF Blender I/O v1.1.45`, een apart GLB, een lokale 3D Tiles-ZIP en een expliciete 3D Tiles-bron met een via CORS bereikbare URL en verplicht bearer-token. De test controleerde positieve obstakelhoogten, het herladen van de opgeslagen locatie en het openen van de lokale GLB. Voor ion werd het endpointantwoord nagebootst, inclusief tijdelijke tokenuitwisseling en bronvermelding. Er is geen betaalde dienst of persoonlijk ion-account gebruikt. De voorvertoning en de instructeursweergave van het frontscenario in het bergdal zijn visueel bekeken. [Blender-testmodel](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/IridescenceSuzanne) · [Externe texture](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/BoxTextured) · [CesiumGS-testbron](https://github.com/CesiumGS/3d-tiles-samples/tree/main/1.1/BoundingBoxTests)

De browserproef wisselde tussen de verkenningskaart en de volledige kaart, vroeg terugkeer aan vanuit pauze, opende de opgeslagen missie en koos drone-POV. Na terugspoelen naar het begin stond het aantal gedeelde vondsten weer op nul. De geheime testwaarde is gezocht in de opgeslagen locatiedata, de JSON-export en in alle gedecomprimeerde leden van het replayarchief. Ook de toevoegflow van een eigen algoritme en het terugzetten van standaardwaarden zijn doorlopen. De afzonderlijke regressieproef herhaalde de camerabediening, selectie, beeldlagen, externe Python-aansturing, export en de vier pagina's bij een smalle vensterbreedte.

**FPS in 2.0.** Bij 8 drones, 500 personen, wijk, seed 42 en normale beeldkwaliteit registreerde Chrome 156.0.8078.80 op Intel Iris Xe via ANGLE Direct3D 11 **601 beeldintervallen in 10,0161 s**, gemiddeld **60,0 FPS**, mediaan **16,7 ms** en 95e percentiel **16,8 ms**. Het WebGL-canvas was 1012 × 575 pixels. Dit geldt voor de ingebouwde standaardmissie. Een maximale import, een druk stadscentrum en andere GPU's hebben geen afzonderlijke FPS-meting.

**Rechtstreekse openbare bron.** Vanuit een vers uitgepakte distributie heeft Chrome het openbare CesiumGS-manifest en de bijbehorende GLB-tegel rechtstreeks via HTTPS opgehaald. De toepassing verwerkte de data, bewaarde de locatie en leverde het genormaliseerde model via de lokale server terug. Dit pad is dus ook buiten de lokale tegeldienst beproefd. De private ion-accountflow is uitsluitend met het nagebootste endpoint gecontroleerd. [Getest openbaar manifest](https://raw.githubusercontent.com/CesiumGS/3d-tiles-samples/main/1.1/BoundingBoxTests/0_0_0-1_1_2/tileset.json)

**Aanvullende pakketproef.** De meegeleverde Oefenwerf is via het importvenster als GLB en als 3D Tiles-ZIP geladen. Beide weigerden een basisplaats in een loods en accepteerden de vrije basisplaats. De opgeslagen hoogtekaart bevatte gebouwen van meer dan 8 m. Ook een glTF-ZIP met een texture in dezelfde submap en een geconstrueerde 3D Tiles 1.0-tegel met een b3dm-container en ingebed GLB zijn via de volledige importflow gecontroleerd.

**Importproef herhalen.** Voer `python tests/importbronnen.py <testmap>` uit met netwerktoegang. Het script controleert de voorbeeldbestanden op SHA-256. Zet `VELDZICHT_FIXTURES` op het absolute pad naar deze map en start `node tests/imports.cjs` met Playwright en Chromium. Geef desgewenst `VELDZICHT_BROWSER`, `VELDZICHT_PYTHON` en `VELDZICHT_IMAGES` op zoals bij de regressieproef. De proef gebruikt een eigen server, eigen bibliotheek en een lokale, afgeschermde tegeldienst. Met `VELDZICHT_PUBLIEKE_TILES_URL` op de hierboven vermelde manifest-URL voert dezelfde test aanvullend de openbare HTTPS-import uit. De upstreammodellen worden niet met de software verspreid.

## Historische verificatie van versie 1.0.0

De cijfers, voorbeelden en schermafbeelding hieronder betreffen de oorspronkelijke versie, getest op 4 november 2026.

## Testomgeving en methode

| Onderdeel | Gemeten of ingesteld |
| --- | --- |
| Computer | Windows 11, build 26300, Intel Core i7-1165G7 @ 2,80 GHz, 8 logische processors, 8 GiB geïnstalleerd geheugen |
| Grafisch pad | Intel Iris Xe, Chrome 156.0.8078.80, ANGLE Direct3D 11 met WebGL 2 |
| Backend | CPython 3.12.14, standaardbibliotheek, gebonden aan de loopbackinterface |
| Browserproef | Afzonderlijke geautomatiseerde Chrome-sessie, venster 1440 × 960 CSS-pixels, pixeldichtheid 1. Het 3D-canvas was 1012 × 414 pixels. |
| Belastingsprofiel | Wijk Veldmeer, seed 42, dynamische taakverdeling, 8 drones, 500 personen, normaal grafisch niveau, standaardlagen en snelheid 1× |

De browserproef wachtte op een getekend beeld en een echte eerste detectie. Vervolgens telde de test opeenvolgende `requestAnimationFrame`-intervallen terwijl de missie liep. De 3D-viewer renderde bij ieder interval. In **10,0164 s** zijn **601 intervallen** gemeten, gemiddeld **60,0 FPS**, mediaan **16,7 ms**, 95e percentiel **16,8 ms**. De meetreeks volgde na de installatie van de laatste wrak- en vegetatiegeometrie. De eerste beeldopbouw, schermwissels en browserdownloads vielen buiten dit venster. Dit is een meting van de renderlus, geen afzonderlijke GPU-timestampmeting. Het gekozen doel van 30 FPS werd onder deze omstandigheden gehaald.

## Uitgevoerde controles

- **Windows-start.** De eindversie is via `Start Veldzicht.cmd` gestart met de lokaal aanwezige Python-runtime. De server antwoordde op poort 8765 met model 1.0.0, status ready en missietijd nul.
- **15 modeltests.** Dezelfde seed geeft een identiek volledig resultaat. Beide strategieën krijgen gelijke werelden en kiezen aantoonbaar verschillende taken. Gecontroleerd zijn detectieafstand, gebouwocclusie, licht en rook, hoogte, snelheid, windrichting, verbruik, obstakelvrijloop, onderlinge afstand, radio-uitval en bufferherstel. De proeven controleren ook taakovername, batterijretour, windgrens, tijdslimiet, externe besturing, numerieke invoer en de nul-/leegwaarden van de metingen.
- **4 HTTP-integratietests.** Een echte server op een tijdelijke poort doorloopt start, pauze, stap, parametermutatie, gevalideerde reset, export en gepaarde strategieproeven. Een weigering van een ongeldige verandering houdt de eerdere configuratie intact. CSV is als tabel ingelezen. Lokale hostgrenzen, toegang tot bestanden en de scheiding van scenario-waarheid zijn gecontroleerd.
- **Browser en Python.** De 3D-labelklik op D02 en selectie van D03 uit de lijst zijn gecontroleerd. Alle vier de camera's, de vier overlays, de instructeurslaag en de kwaliteitskeuze werden bediend. De browser ontving JSON en CSV. Het meegeleverde zelfstandige Python-script gaf twee waypointopdrachten terwijl het bedieningsscherm open stond. De externe taak verscheen op de geselecteerde drone. Na vrijgave werd het toestel weer autonoom bestuurd.
- **Schuifjes en leesbaarheid.** De 16 schuifjes zijn via de browser afzonderlijk bediend en hun waarden op de backend gecontroleerd. De herstartwaarden voor vlootgrootte en personen werden na laden van de nieuwe missie gecontroleerd. De vier pagina's zijn op breedtes van 320, 375, 768, 1024 en 1365 px bekeken op horizontale overloop. Desktop- en mobiele schermafbeeldingen zijn visueel beoordeeld. De initiële wrakgeometrie is na beoordeling aangepast met duidelijker gescheiden rompdelen, breukranden en losse vleugeldelen.
- **Kennis tijdens radiostilte.** In een aanvullende browsertest toonde de basiskaart bij volledige radio-uitval op t = 13 s nul verbonden drones en 206 bevestigde locaties. De evaluatieteller registreerde op dat moment 208 lokaal gevonden personen.
- **Grenzen van de belasting.** Het model beëindigde ook een volledige run met 30 drones en 700 personen bij seed 42. De FPS-proef betreft uitsluitend de standaardconfiguratie.

![Terreinbeeld tijdens de uitgevoerde standaardmissie](terreinbeeld.jpg)

## Gemeten missies

Voor elke kolom is een nieuwe simulatie gemaakt en zonder browser doorlopen tot haar eigen eindconditie. Alleen de strategie verschilde. De afstand omvat opstijgen en terugkeer. De volledige modelrun vanaf de start kostte in deze meting respectievelijk 0,54 s en 0,40 s rekentijd op de klok, inclusief normale procesplanning. Deze tijdsduur varieert met de belasting van de computer.

| Seed 42, 8 drones, 500 personen | Vaste banen | Dynamische taakverdeling |
| --- | ---: | ---: |
| Uniek gevonden / gedeeld | 500 / 500 | 500 / 500 |
| Eerste vondst | 2,00 s | 2,00 s |
| Einde inclusief landing | 139,50 s | 110,50 s |
| Doorzoekbare grondcellen gezien | 97,87% | 97,87% |
| Overlap door ten minste twee verschillende drones | 97,03% | 97,43% |
| Totale 3D-afstand | 7.842,24 m | 5.854,40 m |
| Verbruik van de vloot | 144,547 procentpunt | 119,332 procentpunt |
| Inzetbaar op het eindmoment | 0 | 0 |

Bij deze seed legde de dynamische strategie 1.987,84 m minder af. De sensorvelden overlapten iets méér. De strategie reserveert taken en bevoordeelt beperkt bekeken sectoren. Grote sensorvoetafdrukken en de gezamenlijke vertrekplaats verklaren mede waarom verschillende toestellen toch veel dezelfde grond zien.

**Twee reproduceerbare gebeurtenissen.** Met batterijverbruik 40 %/min nam drone 7 op t = 74,75 s sector A6 over toen drone 5 terugkeerde wegens lage batterij. Bij de rookpreset verviel op t = 37,25 s de reservering van drone 6 en nam drone 8 sector E5 over. In de rookpreset werden uiteindelijk 222 van 500 personen bevestigd en alle zoekbanen afgewerkt.

## Zelf herhalen

Start in de projectmap met `py -3 -m unittest discover -s tests -v` (of `python3` op een ander platform). Gebruik **Vergelijken** voor de twee complete missies met de standaardconfiguratie.

De aanvullende browsertest in `tests/browser.cjs` start een eigen server op een vrije poort en sluit die daarna af. Alleen voor deze ontwikkeltest zijn Node.js, Playwright en Chromium nodig. In een ontwikkelomgeving met Playwright op het modulepad en een geïnstalleerde Playwright-browser volstaat `node tests/browser.cjs`. Geef zo nodig met `VELDZICHT_PYTHON` en `VELDZICHT_BROWSER` de volledige paden naar de uitvoerbare bestanden. Wijst `VELDZICHT_IMAGES` naar een map, dan bewaart de test schermafbeeldingen. De toepassing zelf start zonder deze testsoftware.

## Grenzen van de verificatie

Het model en de eindresultaten zijn op deze Windows-computer gecontroleerd. Er is geen afzonderlijke prestatierun op macOS, Linux, een telefoon of in andere browsers uitgevoerd. De smalle weergaven zijn met vensterbreedtes in Chrome beproefd. Vlucht- en sensorprestaties zijn niet met fysieke drones of gemeten slachtofferscenario's gevalideerd. Er is ook geen gebruikersacceptatietest met een vertegenwoordiger van het DSCE uitgevoerd.
