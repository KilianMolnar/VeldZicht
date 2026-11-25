# Dronebouwer · Veldzicht 3

De Dronebouwer is een aanvullende **gebruikerswens**, geen bevestigde Defensie-eis. De massa's, vermogens, beeldhoeken, sensorgevoeligheden en waarneembare oefenkenmerken zijn **ontwerpaannames**. Dit is een uitlegbaar demonstratiemodel, zonder gevalideerde aerodynamica, beeldherkenning of medische classificatie. Alle personen zijn fictief.

## Zelf een drone maken

1. Open **Dronebouwer**. Kies een voorbeeld: **Snelle verkenner**, **Zoeken bij weinig licht** of **Inspectie van dichtbij**.
2. Kies het frame en monteer sensoren. Voorzijde, onderzijde en achterzijde zijn afzonderlijke plaatsen. Het scherm controleert het aantal plaatsen, de geschiktheid en de totale sensorlast. Een ongeldige combinatie kan niet worden opgeslagen of in een missie worden gebruikt.
3. Sleep in het 3D-voorbeeld om de drone te draaien. Scroll om te zoomen; ook pijltjestoetsen en +/− werken. Het zware frame heeft zes rotoren. De camera's en LiDAR zijn als afzonderlijke onderdelen zichtbaar, zowel hier als in de missie.
4. Geef de configuratie een naam en kies **Opslaan**. Een voorbeeld wordt als een eigen configuratie opgeslagen. Een eigen configuratie kun je overschrijven, dupliceren of verwijderen. Opgeslagen keuzes staan lokaal in `gegevens/loadouts`.
5. Open **Instellingen → Drone-uitrusting**. Kies per drone een configuratie, of vink meerdere drones aan en wijs dezelfde configuratie toe. Kies daarna **Nieuwe missie laden**. Deze stap begint een nieuwe missie; hij wisselt geen onderdelen tijdens een vlucht.

Zonder eigen keuze krijgen alle drones een geldig licht frame met groothoekcamera. Bij uitbreiding van de vloot krijgen nieuwe drones deze standaard. Een reeds geladen missie behoudt een momentopname van haar uitrusting. Een later gewijzigde configuratie moet je opnieuw uit de keuzelijst toewijzen om die wijziging mee te nemen.

## Frames en sensoren

| Frame | Plaatsen | Leeggewicht | Sensorlast | Batterij | Kruissnelheid | Versnelling | Draaisnelheid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Licht | 1 | 1,20 kg | 0,36 kg | 45 Wh | 16 m/s | 6 m/s² | 2,4 rad/s |
| Middelgroot | 2 | 2,80 kg | 1,00 kg | 110 Wh | 11 m/s | 4,8 m/s² | 1,8 rad/s |
| Zwaar | 3 | 5,20 kg | 2,50 kg | 180 Wh | 8 m/s | 2,8 m/s² | 0,9 rad/s |

| Sensor | Massa | Vermogen | Volledige beeldhoek | Nominaal bereik | Detailbereik | Kijktijd | Montage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Groothoek | 0,18 kg | 6 W | 112° | 48 m | 13 m | 1 s | Alle plaatsen |
| Zoom | 0,32 kg | 11 W | 28° | 75 m | 38 m | 2 s | Alle plaatsen |
| Warmtebeeld | 0,48 kg | 14 W | 70° | 60 m | Geen | 1 s | Onder/achter |
| LiDAR | 0,75 kg | 18 W | 100° | 80 m | Geen | 1 s | Onder/achter |

De waarden staan in **`scenarios/droneonderdelen.json`**. Je kunt ze voor onderzoek aanpassen en daarna de server opnieuw starten. De bestandscontrole begrenst waarden en controleert of de drie voorbeelden nog geldig zijn. Behoud typen, functies en velden. Nieuwe missies leggen de exacte modelwaarden vast; oude exports en replays blijven hun opgeslagen waarden gebruiken.

De montage-instellingen bepalen de kijkrichting ten opzichte van de neus en de kanteling. 0° kanteling kijkt recht omlaag; 60° kijkt schuin. Bij een recht omlaag gerichte, ronde beeldkegel verandert draaien rond de verticale as het gebied niet. Tijdens een missie kun je deze instellingen aanpassen, een sensor selecteren voor de beeldlaag en elke sensor afzonderlijk uitschakelen. Selecteren schakelt de andere sensoren niet uit. De laatste bruikbare waarneming houdt haar eigen tijdstempel, ook wanneer de sensor daarna uit staat.

## Wat een sensor werkelijk ziet

De Python-simulatie beweegt elke 0,25 s en bemonstert sensoren elke hele seconde. De beeldsnelheid van de browser verandert dit niet. Een sensor werkt vanaf 4 m boven het lokale maaiveld. Een doel moet binnen bereik én beeldkegel liggen en een vrije zichtlijn hebben. Gebouwen, wrakstukken en geïmporteerd/bestaand terrein kunnen het zicht blokkeren. Geen sensortype kijkt door gebouwen.

Het effectieve schuine bereik is:

```text
min(zichtafstand, nominaal bereik × instelling sensorbereik / 42)
× (1 − lichtgevoeligheid × (1 − lichtfractie))
× (1 − rookgevoeligheid × lokale rookfractie)
```

De rookfractie neemt gaussiaans af rondom het benedenwindse incidentcentrum. Groothoek en zoom hebben lichtgevoeligheid 0,90 en 0,85; warmtebeeld en LiDAR 0. Rookgevoeligheid is respectievelijk 0,65 / 0,65 / 0,30 / 0,50. Rook en zicht beperken dus ook warmtebeeld en LiDAR.

In dit prototype horen de mogelijke warmtebronnen bij de fictieve scenario-personen; warme voertuigen, dieren en andere valse alarmen worden nog niet gegenereerd. Een gedetecteerde locatie heeft geen toegevoegde plaatsfout. Deze vereenvoudigingen maken de samenwerking zichtbaar, maar beperken de voorspellende waarde van zoekresultaten.

Een zichtbare persoon bouwt per opeenvolgende scan `1 / (1 + snelheid / 5)` seconden effectieve kijktijd op. Onderbreking wist de aaneengesloten kijktijd. Na de vereiste kijktijd wordt een seedgestuurde trekking gedaan, met kans `(0,98 − 0,35 × (afstand / bereik)²) × omgevingsfactor`. Een groothoekcamera ziet meer grond; de zoomcamera levert op grotere afstand bruikbaar detail. Dit zijn aannemelijke demonstratieregels, geen gemeten detectieprestaties.

Terrein wordt bemonsterd op 24 × 24 celcentra, op het dak of maaiveld. Optische persoonsdekking gebruikt uitsluitend vrije grondcellen en een zichtlijn naar 0,8 m boven de grond. Warmtebeeld telt als warmtezoekwerk en terreinscan, maar niet als **visueel op personen gescand**. LiDAR levert alleen terreinkennis en nooit persoonswaarnemingen. Bij uitschakeling stopt de bijdrage van die sensor; eerder verkregen kennis blijft bewaard.

De beeldlaag **Detectiegebieden** tekent een geschatte voetafdruk op vlak terrein. De minimap markeert daarnaast de werkelijk zichtbare cellen van de geselecteerde sensor. In de verkenningsmodus komen terrein en obstakels uitsluitend vanuit gedeelde scans beschikbaar. Er is geen speciale warmtevideo: **Meekijken** blijft een gesimuleerd 3D-camerabeeld. Kandidaten zijn gemarkeerde punten, bevestigde personen zijn schematische mensfiguren.

## Waarnemen, bevestigen en voorzichtig inschatten

Een eerste bruikbare camera- of warmtewaarneming is een **kandidaat**. Een volgende optische waarneming kan dezelfde locatie bevestigen als persoon. Warmte alleen bevestigt geen persoon en kent nooit identiteit of gezondheid toe. Alle waarnemingen houden hetzelfde scenario-ID, zodat een bevestigde persoon in het missietotaal één keer meetelt.

In de persoonsstatusscenario's (hulppost, front en aanslag) volgt pas daarna een eventuele voorlopige status. Dit vereist optisch detailbereik, minstens één extra seconde effectieve kijktijd, snelheid maximaal 3 m/s en kanteling maximaal 45°. De classifier krijgt uitsluitend zichtbare oefenkenmerken:

| Meldtekst | Benodigde kenmerken |
| --- | --- |
| Persoon gedetecteerd, status onbekend | Persoon bevestigd, onvoldoende onderscheidend detail |
| Levend, geen zichtbaar letsel | Beweging gezien en bij voldoende detail geen letselmarkering zichtbaar |
| Mogelijk gewond | Gesimuleerde letselmarkering zichtbaar |
| Mogelijk overleden | Liggende houding én een specifieke fictieve oefenmarkering voor overlijden |

Die laatste oefenmarkering is bewust een kunstmatige aanwijzing voor een trainingsscenario. Zij is geen realistisch diagnostisch kenmerk. Bij een deel van de liggende oefenpersonen ontbreekt zij; hun status blijft onbekend. Stilstand, stilte en afwezigheid van warmte worden nooit als bewijs van overlijden gebruikt. Personen verplaatsen niet werkelijk; het bewegingskenmerk is een gesimuleerde zichtbare activiteit. Er worden geen letseldetails afgebeeld.

De verborgen gezondheidscategorie staat alleen in de scenariowerkelijkheid. De classifier leest dit veld niet. Een test geeft bewust een tegenstrijdige verborgen status en zichtbare kenmerken om deze scheiding te bewijzen. Ook verborgen partij-/identiteitsvelden worden niet aan gewone waarnemingen toegevoegd. Crashscenario's beperken zich tot kandidaten en bevestigde personen; daar volgen geen extra gezondheidsinschattingen.

Neutraal/? betekent onbekend, groen/oranje/rood met ~ betekent een voorlopige inschatting. De waarnemingenlijst toont sensor, drone, tijd en reden. Meldingen worden via de bestaande verbinding met de basis gedeeld. Zonder verbinding blijven ze lokaal. De dynamische strategie stuurt een beschikbare zoomdrone naar een gedeelde kandidaat of onbekende persoon. Zij reserveert die inspectie, houdt gericht positie en hervat vervolgens zoekwerk. De planner gebruikt alleen gedeelde waarnemingen, niet de verborgen personenlijst. Een inspectiepoging duurt maximaal aanvluchtschatting + 16 s; elke drone probeert een vondst hoogstens eenmaal. Externe waypointbesturing behoudt voorrang; batterij, wind en obstakels behouden hun veiligheidsrol.

## Batterij en metingen

Met leeggewicht `m`, sensorlast `l`, framevermogen `P`, werkelijk gemeten snelheid `v` en positieve stijgsnelheid `vz`:

```text
vluchtvermogen = P × (1 + l/m)^1,5 × (1 + 0,038 × wind + 0,012 × v + 0,055 × vz)
totaalvermogen = (vluchtvermogen + som vermogen ingeschakelde sensoren) × verbruiksindex / 7
verbruikte Wh = totaalvermogen × tijdstap / 3600
```

Uitgeschakelde sensoren blijven gewicht toevoegen. De oude batterijregeling is nu **Verbruiksfactor**: index 7 is nominaal, 14 verdubbelt het verbruik. Vergelijk geen oude procent-per-minuutwaarden rechtstreeks met versie 3. De framecapaciteit zet Wh om naar batterijprocenten. Voor terugkeer gelden 12 procentpunten basisreserve plus een conservatieve schatting van de terugweg.

De bouwer vergelijkt massa, vermogen, vliegtijd, scanbreedte/oppervlakte per sensor en mogelijkheden bij dezelfde getoonde omstandigheden. De oppervlakken worden niet opgeteld: beeldvelden kunnen overlappen. De schatting gebruikt vlak terrein en de volledige opgegeven rookintensiteit; in een missie varieert de lokale rook. Vliegtijd is tijd tot leeg, terwijl missies eerder terugkeren. Resterende vliegtijd gebruikt het huidige vermogen en is dus geen belofte.

Per drone worden terreinoppervlakte, visueel gescande oppervlakte, eigen unieke bevestigde personen, aantal voorlopige statusinschattingen en verbruikte Wh geteld. De missietotalen ontdubbelen personen en kaartcellen tussen drones. Overlap blijft het aandeel visuele grondcellen dat meerdere drones waarnamen. Een begonnen inspectietaak is geen geslaagde statusinschatting.

## Herhalen, exporteren en replay

Om uitrusting A en B te vergelijken: voltooi/exporteer de eerste run, kies bij **Instellingen** andere configuraties, behoud scenario, seed, strategie en condities en laad opnieuw. Bij gelijkblijvende seed blijven wereld en personen gelijk. De pagina **Vergelijken** blijft de twee zoekstrategieën vergelijken, nu met dezelfde vastgelegde vloot.

Elke missie bewaart volledige frames, sensoren, oorspronkelijke schakelstanden, richtingen en modelwaarden met inhoudsversie. JSON en CSV bevatten deze momentopname, energiegegevens en sensorwijzigingen/-meldingen. Veranderde sensoren markeren een run als handmatig gewijzigd. De replay bewaart toestanden elke seconde en na bedieningscommando's: actief/gekozen sensor, lokale en gedeelde kennis en statusupdates kloppen met dat tijdstip. Terugspoelen leest opgeslagen frames en berekent niets opnieuw met de huidige bibliotheek. Opnames uit versie 2 blijven te openen, maar bevatten vanzelfsprekend geen uitrustingsgegevens.

## Korte demonstratie

- **0:00–1:00:** open de bouwer, draai het model, vergelijk groothoek en zoom en probeer een ongeschikte sensor op het lichte frame.
- **1:00–2:00:** sla een eigen configuratie op; wijs warmtebeeld en inspectiedrones toe aan een aanslagscenario. Behoud seed 42.
- **2:00–3:30:** start op 8×. Toon gedeelde kandidaten, inspectietaken en waarnemingsredenen. Verlaag licht om het verschil met warmtebeeld te tonen; dit markeert de run als gewijzigd.
- **3:30–4:15:** selecteer een drone, schakel een sensor uit en bekijk verbruik, laatste waarneming, de dekkingskaart en het verschil tussen terrein en visueel zoeken.
- **4:15–5:00:** breek af en laat terugkeren of wacht op de tijdslimiet. Open Replay, kies dezelfde drone en spring tussen begin en einde. Toon JSON/CSV en de oorspronkelijke uitrusting.

Voor programmeurs: [API](API.md) en het uitvoerbare `examples/dronebouwer.py`. Uitgevoerde controles staan in [Verificatie](VERIFICATIE.md).
