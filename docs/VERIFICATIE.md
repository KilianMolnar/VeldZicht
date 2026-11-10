# Verificatie op de demonstratiecomputer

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
