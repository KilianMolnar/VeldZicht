# Zoekmodel en meetmethode

Het oorspronkelijke model 1.0.0 modelleert een zoekmissie in de fictieve wijk Veldmeer na een vliegtuigcrash. De eenheid van vergelijking is één volledige missie met vastgelegde begincondities. Beide meegeleverde strategieën zijn demonstratiealgoritmes. Er zijn geen operationele DSCE-algoritmes of vluchtgegevens gebruikt.

## Uitbreidingen in model 2.0

De drie ingebouwde locaties delen het metrische zoekraster. De woonwijk heeft woningen en flats, het centrum hogere gebouwen en het bergdal een afzonderlijke hoogtekaart. Bij een import bepalen de opgeslagen geometrie, basis en scenariopositie de wereld. Automatische zoekhoogte volgt het lokale maaiveld. Een extern waypoint gebruikt absolute Y boven het referentievlak. De rookconcentratie is verplaatst naar de ingestelde incidentlocatie. Het gebied heeft 36 sectoren en 576 mogelijke kaartcellen. De grondoppervlakte varieert met de ingestelde zijde.

Bij een helikopter- of vliegtuigcrash registreert de vloot gevonden personen. Bij de hulppost, het front en de aanslag worden ook de drie fictieve gezondheidstoestanden vastgelegd. Eigen zijde, tegenpartij, burger en onbekend worden bij hulppost en front afzonderlijk geregistreerd. Een geslaagde detectie levert in dit onderwijsmodel ook de bijbehorende kenmerken op. Dat is een aanname, geen getrainde medische of identiteitsclassificatie. Alle missies stoppen bij de tijdslimiet, bij uitputting van de inzetbare vloot of nadat het zoekwerk en de terugkeer zijn afgerond.

De verkenningskaart bewaart eerder gedeelde scans. Een scan per simulatieseconde gebruikt sensorafstand en zichtlijnen naar het midden van een cel, op het dak of het plaatselijke maaiveld. Een radioloze drone buffert waarnemingen tot contactherstel. De livekaart en de replay kunnen dezelfde cel als onbekend, eerder gezien of actueel zichtbaar tonen. Laagfrequente scans en rasterhoogten benaderen het zicht.

Op **Missie afbreken en terugkeren** vervallen zoektaken en gaan de beschikbare drones naar hun individuele startplaatsen. De klok loopt ook vanuit pauze door, tot de gebruiker opnieuw pauzeert of het laatste toestel is geland of uitgevallen. Bij een onbereikbaar pad wacht de drone met actief energieverbruik. Bij uitputting houdt zij op te bewegen en registreert het model uitval. De simulator modelleert geen noodlandingsdynamica. De eindreden blijft *Afgebroken door gebruiker*.

## Herkomst van de uitgangspunten

De schriftelijke opdracht vraagt om demonstreren en testen van groepsgedrag, een afgewogen platformkeuze, prototypes en verrijking. De samenvatting van de kennismaking noemt een buitenwijk met huizen, wrakstukken en circa 300–700 slachtoffers als mogelijke invulling. De concrete bediening, vergelijkfunctie en camerastanden komen uit de aanvullende gebruikersopdracht. De modelparameters hieronder zijn ontwerpkeuzes. De standaard van acht drones, 500 personen en een missie van zeven minuten is een reproduceerbare demonstratieconfiguratie. Het DSCE heeft hiervoor geen acceptatienorm vastgelegd.

## Wereld, tijd en informatie

Het maaiveld van 240 × 240 m is vlak. De oorsprong ligt bij het vliegtuigwrak. Positieve x is oost, positieve z is noord, positieve y is omhoog. Het heading-veld van een drone is in radialen en draait vanaf +z naar +x. Windrichting is de richting waar de wind naartoe waait in graden, met dezelfde nulrichting.

De generator maakt met de seed gebouwen binnen vaste kavels. Wegen, park, startplaatsen en grote wrakstukken liggen vast. Een afzonderlijke toevalsstroom genereert fictieve personen op vrije grond buiten de basis. Elke trekking komt met 40% kans uit een tweedimensionale normale verdeling rond het wrak, anders uit een uniforme verdeling over de wijk. Ongeldige locaties worden opnieuw getrokken. Personen zijn stilstaand, hebben een scenario-ID en geen persoonsgegevens. De twee weerpresets delen bij gelijke seed de geometrie en personen.

De server is eigenaar van één actieve missie. Elke stap duurt 0,25 simulatieseconde. Bij elke stap verwerkt het model radio, taakverdeling en beweging. Elke hele seconde volgt een sensorscan. De klok, het tempo waarin de browser beelden tekent en het tempo van HTTP-verzoeken zijn onafhankelijk. Een gepauzeerde missie verbruikt pas energie bij een uitdrukkelijk stapcommando of na hervatten.

| Informatielaag | Inhoud | Gebruiker |
|---|---|---|
| Scenariowerkelijkheid | Alle personen, obstakels en droneposities | Sensorberekening en expliciete instructeursweergave |
| Eigen kennis | Lokaal waargenomen ID’s en grondcellen, eigen toestand en opdracht | Drone en observation-API |
| Gedeelde kennis | Unie van daadwerkelijk verzonden waarnemingen, voltooide banen, gemelde taakstatus | Basis en verbonden drones |
| Evaluatie | Achteraf samenvoegbare lokale waarnemingen, werkelijke afgelegde weg en energie | Instructeur, metingen en resultatenexport |

Een externe strategie kan de waarnemingen van haar drone en de openbare scenariogeometrie opvragen. Bij radiostilte geeft de observation-API eigen waarnemingen en een onbeschikbare gedeelde kaart terug. De actuele centrale taakkaart en ongeziene personen zitten buiten de invoer van de planners. De scheiding van instructeurs- en observatieroutes is functioneel. De lokale server kent geen gebruikersrollen die een kwaadwillend script technisch tegenhouden om een instructeursroute aan te roepen.

## Taakverdeling

De wijk telt 36 sectoren van 40 × 40 m, met vier keerpunten op twee evenwijdige zoekbanen per sector. De vaste strategie wijst de sectoren rij voor rij om beurten toe aan de drone-ID’s. Een drone heeft deze lijst lokaal en kan bij radiostilte doorwerken. Het vrijkomen van een vaste baan leidt bij deze strategie niet tot herverdeling.

De coöperatieve basis reserveert een sector voor één verbonden drone tegelijk. Bij vrije sectoren telt de afstand tot het dichtstbijzijnde baaneinde mee, plus vier meter per grondcel die de basis daar al kent. De sector met de laagste score gaat voor. Dit is een eenvoudige heuristiek om de aanvlucht en dubbel onderzoek te beperken. Gesorteerde sectorvolgorde en vaste dronevolgorde maken gelijke keuzes herhaalbaar.

Een drone meldt voltooiing wanneer zij de vier keerpunten heeft aangedaan. Dit betekent dat de baan is gevlogen. Gebouwen, vlieghoogte en weersomstandigheden kunnen waarnemingen onderweg hebben verhinderd. Bij terugkeer of externe besturing komt de sector vrij na radiomelding. Zonder radio vervalt een reservering 15 s na het laatste statusbericht. Een andere drone kan de sector dan overnemen en begint de baan opnieuw. De oorspronkelijke drone vliegt haar al ontvangen baan nog af tot een nieuwe melding, een veiligheidsbesluit of voltooiing. Bij herstel van de verbinding hebben actuele taakberichten voorrang. Is de lokale coöperatieve taak af en de radio nog stil, dan vliegt de drone richting basis om opnieuw contact te zoeken.

## Beweging, omgeving en communicatie

| Bediening | Berekening in het model |
|---|---|
| Drones, slachtoffers | Wijzigen het aantal afzonderlijke toestellen en gegenereerde personen bij een reset. Instelbaar op respectievelijk 1–30 en 300–700. |
| Gewenste vlieghoogte | Autonome drones krijgen de ingestelde hoogte plus 0 tot 1,35 m spreiding op basis van ID. De routecontrole anticipeert op daken en wrakstukken. |
| Zoeksnelheid | Basis voor de gewenste grondsnelheid naar het volgende doel. Remweg, versnelling, separatie en wind begrenzen de werkelijk gemeten snelheid. |
| Windsnelheid en richting | Snelheid langs de route is ten minste 1,3 m/s, met een toeslag van 0,28 maal de windcomponent in de vliegrichting. Sterkere wind verhoogt tevens energiegebruik en verschuift de rookzone benedenwinds. |
| Windgrens | Bij overschrijding wordt de terugkeer onherroepelijk ingezet. De drone nadert de basis op zoekhoogte en daalt boven de eigen startplaats. |
| Batterij | Verbruik per seconde is de ingestelde procentpunten per minuut gedeeld door 60, vermenigvuldigd met (1+0,038W+0,012v+0,055v_{stijg}). Hierbij is W de windsnelheid, v de werkelijk afgelegde 3D-weg per seconde en telt alleen positieve stijgsnelheid mee. |
| Batterijreserve | De terugkeerdrempel is 12 procentpunten plus een conservatieve schatting voor terugweg, afdaling en vier extra seconden. Een drone keert terug zodra de resterende lading deze grens bereikt. |
| Zichtafstand, rook, licht en sensorbereik | Bepalen het schuine bereik en de detectiekans volgens de regels hieronder. |
| Communicatiebereik | Bepaalt een directe bolvormige radioverbinding met de basisantenne op 2 m hoogte. Er is één basis. De radio simuleert geen gebouwverzwakking of pakketoverdracht tussen drones. |
| Tijdelijke verbindingsuitval | Per hele seconde en per drone wordt de ingestelde kans getoetst wanneer geen eerdere storing meer loopt. Een storing duurt vier simulatieseconden. Nieuwe waarnemingen blijven lokaal bewaard en worden bij eerstvolgend contact gedeeld. |
| Simulatiesnelheid | Schaalt de klok in echte tijd. De vaste stapgrootte en de volgorde binnen een stap blijven gelijk. |
| Missieduur | Stopt de missie bij de eerste vaste stap op of na de ingestelde tijdlimiet. |

Het bewegingsmodel begrenst horizontale versnelling tot 4,8 m/s², verticale snelheid tot 4 m/s en verticale versnelling tot 3 m/s². De heading draait geleidelijk. De drone kijkt voor hoogteaanpassing tot 7 m vooruit. In een horizontaal veiligheidsprofiel rond een te laag benaderd dak blijft ze horizontaal wachten totdat de doorgang vrij is. Nabije drones oefenen een horizontale uitwijkreactie uit. Een laatste discrete controle houdt een verplaatsing tegen wanneer de volgende positie binnen 1,55 m van een andere drone valt. Deze vereenvoudiging kan bij drukte tot wachten leiden. De bijgewerkte posities worden in vaste ID-volgorde verwerkt. Er is geen gevalideerde continue botsings- of aerodynamicasimulatie.

Een extern waypoint geeft de externe bestuurder exclusief eigenaarschap van de navigatie. Bij aankomst blijft de drone ter plekke totdat een nieuw waypoint of vrijgave volgt. Veiligheidsregels voor wind, obstakels, separatie en batterij blijven actief. Een opdracht aan een onbereikbare, terugkerende of gelande drone wordt afgewezen. De zoekmissie eindigt na voltooiing en landing, op de tijdlimiet, of als alle toestellen geland of uitgevallen zijn. Na uitval door volledig energieverlies registreert het model de laatste positie. Een noodlandingstraject, opladen en een nieuwe inzet vallen buiten dit model.

## Sensorscan

Een sensor scant rondom de drone, eenmaal per simulatieseconde en vanaf 4 m hoogte. De doelhoogte is 0,8 m. De rookconcentratie (C) is maximaal de ingestelde rookfractie bij het centrum en neemt gaussiaans af met een spreiding van 32 m. Het centrum ligt benedenwinds op maximaal 24 m van het wrak. Het effectieve schuine bereik in meters is het kleinste van de zichtafstand en

```text
sensor × (0,4 + 0,6 × lichtfractie) × (0,43 + 0,57 × min(1, zichtafstand / 235)) × (1 − 0,63 × C).
```

De grondcirkel volgt uit de stelling van Pythagoras met het verschil in hoogte tussen drone en doel. De zichtlijn wordt op snijpunten met vereenvoudigde driedimensionale obstakeldozen getest. Gebouwen blokkeren tot hun nokhoogte. Bij het wrak blokkeren romp, vleugelzone en grote brokstukken. Bomen, decoratieve scherven en geveldetaillering hebben geen eigen sensorvolume. De rand van de getekende sensorcirkel is dus een uiterste afstand. Daarbinnen kunnen obstakels waarneming verhinderen.

Een zichtbaar persoon wordt per scan gedetecteerd met kans ((0,97-0,48d²/R²)(1-0,45C)), waarin d de werkelijke schuine afstand is en R het effectieve bereik. Iedere trekking wordt afgeleid van seed, hele seconde, drone-ID en persoon-ID. Radiotrekkingen gebruiken een afzonderlijke onderwerpscode. Daardoor verschuift de toevalsreeks van een andere drone niet wanneer één strategie extra kandidaatdoelen bezoekt. De kansen zijn ontworpen voor de demonstratie en hebben geen empirische calibratie.

## Meetwaarden en vergelijking

| Maat | Eenheid en definitie |
|---|---|
| Uniek gevonden | Aantal verschillende persoon-ID’s in de unie van alle lokale waarnemingen, inclusief nog onverzonden data. Elk ID telt maximaal één keer. |
| Gedeeld | Aantal verschillende ID’s dat de basis heeft ontvangen. Alleen deze locaties komen standaard op de kaart. |
| Eerste vondst | Simulatietijd in seconden van de eerste lokale detectie. `null` betekent dat nog geen vindmoment gemeten is. |
| Gebiedsdekking | Percentage van de vrije celcentra die ooit in een geslaagde bereik- en zichtlijntest vielen. Er zijn 24 × 24 cellen van 10 m. Centra binnen obstakels vallen vooraf uit de noemer. Bron is de unie van lokale scans. De compacte kaart gebruikt uitsluitend de naar de basis verzonden cellen en kan tijdelijk achterlopen. |
| Overlap | Van alle bekeken vrije celcentra het percentage dat minstens twee verschillende drones zagen. Meerdere passages van hetzelfde toestel tellen één keer. Zonder bekeken cel is de verhouding niet van toepassing, weergegeven als `null`. |
| Afgelegde afstand | Som van de werkelijk geïntegreerde 3D-verplaatsingen, per toestel opgeteld in meters, inclusief opstijgen en retourvlucht. |
| Energiegebruik | Som van de verbruikte batterijprocentpunten van alle drones. Bij acht volle beginaccu’s kan deze maat van 0 tot 800 lopen. Er is geen omrekening naar Wh. |
| Beschikbaar | Aantal toestellen in autonome of externe zoekmodus. Radiostilte sluit een toestel met lokale opdracht niet uit. Terugkerende, gelande en uitgevallen toestellen vallen buiten deze telling. |

De afzonderlijke vergelijkfunctie draait beide strategieën met dezelfde initiële omgeving, doelen, parameters en toevalssleutels. Het verschil in route maakt de feitelijke blootstelling aan rook, wind en doelposities verschillend. Een verandering van een instelling na de start of een extern commando markeert de interactieve run als gewijzigd. Parameterwijzigingen voor de start worden begincondities. Een vergelijkpaar herbegint vanuit deze vastgelegde startconfiguratie en verwerkt latere handmatige ingrepen niet.

## Grenzen aan interpretatie

Het veld, de toestellen, de sensor en de personen zijn fictief. Het programma rekent geen letsel, overlevingstijd, hulpverlening of menselijke beslissingen door. Een gedetecteerd ID is geen gered leven. Eén seed, één prestatiedoel of één gunstige missieduur rechtvaardigt geen conclusie over inzet van een algoritme bij een werkelijke ramp. Voor onderzoek buiten dit demonstratiemodel zijn onder meer doelgerichte validatie, geijkte sensoren en een meetplan met meerdere onafhankelijke werelden nodig.
