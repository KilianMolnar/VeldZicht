# Onderbouwing van Veldzicht

## Wat de bronnen vragen

De oorspronkelijke opdracht (aangeleverde PDF, p. 1–2) vraagt om onderzoek naar platformen en wereldgeneratoren, een prototype om samenwerking zichtbaar te maken, verrijking en scriptgestuurde aansturing via een API. Python is het genoemde uitgangspunt. De opdracht beschrijft ook het testen van algoritmen.

De gesprekssamenvatting van 14 oktober 2026 beschrijft een stedelijke crash, huizen, wrakstukken en ruwweg 300–700 slachtoffers. De gesprekspartner vindt eenvoudig nagebootst gedrag voor een eerste demonstratie aanvaardbaar. De samenvatting is geen formele vaststelling van prestatie-eisen. Het onderzoeksdocument van 27 oktober onderzoekt onder meer Unity, AirSim, Unreal, Gazebo, Blender en Cesium. De bestaande uitwerking van deelvraag 1 onderscheidt bronuitspraken en voorstellen voor acceptatie. Er stond geen implementatie in het oorspronkelijke project. Een uitgebreider, door het DSCE goedgekeurd crashscenario of een bestaand DSCE-algoritme was niet meegeleverd.

De Nederlandstalige bediening, vier camera's, schuifjes, exports, twee strategieën en gespecificeerde metingen komen uit de aanvullende bouwopdracht. De wijk Veldmeer, het zoekvierkant van 240 m, het rooster, de batterij- en sensormodellen en de standaardseed zijn eigen invullingen. Acht drones en 500 fictieve personen zijn een democonfiguratie. Dertig beelden per seconde is een ontwerpdoel op de demonstratiecomputer.

## Platformafweging

De onderstaande vergelijking is een ontwerpafweging. Alleen de gekozen implementatie is op deze computer gemeten.

| Gezichtspunt | Browser met Three.js en lokale Python-kern | Unity 6, eventueel met AirSim | Gazebo Harmonic met SDF, eventueel met aparte viewer |
| --- | --- | --- | --- |
| Visueel | Eigen materialen, schaduwen en instancing. De browser heeft WebGL 2 nodig. | Editor, materiaalbewerking, belichting en import van gedetailleerde modellen. | Scène, robotmodellen en sensoren zijn beschikbaar. Een publieksinterface vergt aanvullend ontwerp. |
| Ontwikkeling en Python | Regels zijn zonder browser rechtstreeks in Python te testen. JSON via HTTP verbindt elke client. | Aanvullende runtimebrug voor een extern Python-algoritme. Microsoft beschrijft de Unity-integratie van AirSim als experimenteel. | Python-fixtures kunnen een wereld laden en doorstappen. ROS/PX4 en geavanceerde sensoren kunnen later relevant zijn. |
| Herhaling en prestaties | Vaste tijdstap, vaste seed, losse renderlus. Herhaalde geometrie wordt gebundeld. | Een vaste fysicastap is in te richten. Voor een eerlijke proef moeten ook tijd, toeval en invoer vastliggen. | Werelden en fysieke parameters zijn te bewaren. Complexe sensoren en grafische uitvoer vergroten de meetlast. |
| Licentie | Three.js is MIT. Python gebruikt de PSF-licentie. Er worden geen betaalde diensten aangeroepen. | Propriëtaire licentie. De geschiktheid van Personal voor de uiteindelijke organisatie moet apart worden vastgesteld. | Gazebo Sim is Apache 2.0. Modellen en eventuele extra pakketten hebben eigen voorwaarden. |
| Installatie | Eén lokale Python-server plus browser. De meegeleverde client heeft geen bouwstap. | Bij ontwikkeling is een passende editor met modules nodig. Een gebouwde speler kan afzonderlijk worden verspreid. | De combinatie van distributie, plugins en Python-bindings moet worden afgestemd. De officiële Harmonic-handleiding noemt Windows-ondersteuning experimenteel. |

Officiële primaire bronnen, geraadpleegd op 4 november 2026. [Three.js-installatie](https://threejs.org/manual/pages/installation.html), [WebGLRenderer en WebGL 2](https://threejs.org/docs/pages/WebGLRenderer.html), [Three.js r180](https://github.com/mrdoob/three.js/tree/r180), [Unity 6-systeemeisen](https://docs.unity3d.com/6000.0/Documentation/Manual/system-requirements.html), [Unity Personal](https://unity.com/products/unity-personal), [AirSim in Unity](https://github.com/microsoft/AirSim/blob/main/docs/Unity.md), [Gazebo Python-interface](https://gazebosim.org/api/sim/8/python_interfaces.html), [Gazebo op Windows](https://gazebosim.org/docs/harmonic/install_windows/), [Gazebo Sim en licentie](https://github.com/gazebosim/gz-sim).

### Keuze van wereldgenerator

De lokale generator plaatst wegvakken, gebouwen, startplaatsen, wrakobstakels en zoeksectoren in één assenstelsel. De seed bepaalt onder andere de huisvariatie en verdeling van personen. De renderer leest de voor het model relevante vorm en positie uit dezelfde wereld. Decoratieve details zoals kozijnen en groen mogen daardoor veranderen zonder het zoekexperiment te wijzigen.

Een **SDF-wereld** is aantrekkelijk voor ontwikkeling in Gazebo, waar één wereldbeschrijving modellen, licht en fysica kan combineren. Voor deze interface zou een tweede vertaling naar de webviewer nodig zijn. **CesiumJS** kan bestaande 3D Tiles en geografische terreinen laden. Dat heeft meerwaarde bij onderzoek aan een echte locatie. Voor een fictieve oefenwijk zouden hoogtegegevens, datalicenties en een crashspecifieke objectlaag extra afhankelijkheden worden. De gekozen generator kan volledig offline met een nieuwe seed draaien. [SDF-wereld bouwen](https://gazebosim.org/docs/harmonic/sdf_worlds/), [CesiumJS en ondersteunde gegevens](https://cesium.com/platform/cesiumjs/).

### Gekozen afhankelijkheden

De applicatie levert Three.js **0.180.0 (r180)** lokaal mee. Kern en renderer komen uit dezelfde npm-uitgave. Hierdoor hangen demonstraties niet af van een CDN, een npm-installatie of een automatisch veranderende versie. De server gebruikt Python-standaardmodules voor HTTP, JSON, CSV, tijdmeting en synchronisatie. De dienst luistert uitsluitend op `127.0.0.1`. Voor uitrol als netwerkdienst zou een andere server- en toegangsarchitectuur nodig zijn. [Three.js-installatie](https://threejs.org/manual/pages/installation.html), [Python HTTP-server](https://docs.python.org/3.12/library/http.server.html).

## Verdeling van verantwoordelijkheden

1. **Python** bewaart de wereld, de missietijd en de enige gezaghebbende toestand. De scheduler vraagt vaste stappen van 0,25 s. Pauze stopt die stappen. Een browser kan zonder gevolgen voor het model worden gesloten of herladen.
2. **Besluitvorming** ontvangt terreinkennis, eigen telemetrie, lokale voortgang en de toegestane gedeelde informatie. De generator en de detectielaag beheren de verborgen verdeling.
3. **Beweging en waarneming** verwerken opdrachten tot posities, detecties en verbruik. Een externe waypointopdracht verwerft de besturing van één drone. Veiligheidsregels uit het model blijven gelden.
4. **Weergave** leest momentopnamen. Camerabeweging, kwaliteit en beeldlagen hebben geen terugkoppeling naar de simulatietijd. De instructeurslaag is een apart verzoek.
5. **Registratie** bewaart begincondities, wijzigingen, gebeurtenissen en meetwaarden. Versie 2 schrijft bij missie-einde een geïndexeerde replay naar schijf. Losse resultaten kunnen als JSON of CSV worden bewaard. Nieuwe vergelijkingen starten met een kopie van de begincondities en hebben een eigen simulatieobject per strategie.

## Herkomst van beelden en licenties

De Dronebouwer in versie 3 voegt geen externe assets of afhankelijkheden toe. De lichte, middelgrote en zware frames, camera's en LiDAR-behuizing zijn procedurele uitbreidingen van `makeDrone` in `web/geometry.js`. De bouwer en missie gebruiken hetzelfde model. Onderdelen en modelwaarden staan apart in `sim/equipment.py` en `scenarios/droneonderdelen.json`; `sim/perception.py` verzorgt sensorkegels en alleen op waarneembare kenmerken gebaseerde voorlopige classificatie. `web/builder.js` verzorgt de bediening en 3D-voorvertoning. Zie [Dronebouwer](DRONEBOUWER.md) voor de gekozen afwegingen en beperkingen.

Het wijkontwerp, het wrak, de drones, gebouwen, objecten, interface-iconen en lokaal berekende materialen zijn procedureel voor dit project gemaakt. De bron voor deze assets zit in `web/`. De ingebouwde 3D-scène bevat fictieve locaties en personen. De naam Veldzicht hoort bij het prototype.

### Interface in Defensiestijl · 10 november 2026

De aanvullende gebruikerswens voor een professionelere interface is verwerkt in de schermopmaak. De witte logostrook, ministerieblauw `#154273`, blauwe navigatie, rechte panelen en rustige grijze achtergronden zijn gebaseerd op de officiële Defensiewebsite. De camerabediening staat boven het terreinbeeld en het droneteam heeft op grote schermen een eigen scrollbaar paneel. Op smallere schermen staan de panelen onder elkaar. [Defensiewebsite](https://www.defensie.nl/) · [Gebruikte officiële stylesheet](https://www.defensie.nl/assets/RenderContextHandler.DjOlzHUk.css)

Het complete Rijkslint staat lokaal in `web/assets/defensie-lint.svg`. Dit bestand is ongewijzigd overgenomen van Defensie.nl en wordt op wit met het tekstuele woordmerk Ministerie van Defensie getoond. Het logo valt onder het auteursrecht van de Rijksoverheid, met de toepasselijke regels voor gebruik binnen een Rijksopdracht. De CC0-vermelding voor de zelfgemaakte oefenwerf betreft uitsluitend die oefenwerf. De interface gebruikt het lokaal beschikbare Arial met systeemfontfallback. [Bronbestand van het logo](https://www.defensie.nl/assets/beeldmerk-rijksoverheid-desktop.JEWDfcGh_Z1nfWON.svg) · [Logorichtlijn](https://www.rijkshuisstijl.nl/publiek/modules/product/DigitalStyleGuide/default/index.aspx?ItemId=10480) · [Auteursrecht](https://www.rijkshuisstijl.nl/publiek/modules/product/DigitalStyleGuide/default/index.aspx?ItemId=6756)

De browser gebruikt Three.js 0.180.0 met de GLTFLoader, GLTFExporter en BufferGeometryUtils uit dezelfde uitgave. Voor ZIP wordt de in die uitgave opgenomen fflate gebruikt. De MIT-licentie van fflate staat in `web/vendor/libs/LICENSE-fflate.txt`. De distributiebestanden in `web/vendor/` bevatten de eigen auteursvermelding. De volledige MIT-tekst staat in `web/vendor/LICENSE`. Ze zijn afkomstig uit [uitgave 0.180.0](https://github.com/mrdoob/three.js/tree/r180). Python en de browser worden afzonderlijk geïnstalleerd.

## Locaties en kaartbronnen in versie 2

De twee oefenwerfbestanden zijn voor dit project gegenereerd uit dezelfde geometrie en vrijgegeven onder CC0 1.0. De generator staat naast de bestanden in `examples`. Andere geïmporteerde assets houden de licentie van hun maker. De import gebruikt een beperkte lokale kopie om dezelfde geometrie beschikbaar te houden voor de Python-simulatie en latere replays. Het eigen raster is een benadering van terrein en gebouwen. De browser kan een extern tileset ophalen tijdens de import.

Een ondersteunde Google Maps-integratie vereist onder meer passende API-toegang, bronvermelding en correcte geografische positionering. Veldzicht bewaart lokale oefencoördinaten zonder gevalideerde kaartregistratie. Daarom biedt de minimap de schematische weergave en is de Google Maps-optie uitgeschakeld. [Google Maps JavaScript API](https://developers.google.com/maps/documentation/javascript/overview) · [Gebruiksvoorwaarden en bronvermelding](https://developers.google.com/maps/documentation/javascript/policies)

## Maatschappelijke afbakening

Een fictief slachtoffer is een anonieme locatie met een scenario-ID. De simulatietijd tot detectie meet gedrag onder gekozen aannames. Een uitkomst biedt geen grond voor uitspraken over de overlevingskans van een persoon of voor prioritering bij een echte ramp. Een instructeur kan laten zien hoe een andere zichtafstand, radioverbinding of sectorstrategie een rangorde verandert. Eén run met één seed geeft geen onzekerheidsinterval. Voor uitspraken over een algoritme zijn meerdere seeds, gevoeligheidsanalyse, representatieve sensorgegevens en beoordeling door domeinexperts nodig.
