# Personen in beweging · Veldzicht 3.1

Kies in **Instellingen → Persoonsmodel** voor **Dynamisch** en laad een nieuwe missie. De standaard is **Statisch**. Beide varianten gebruiken dezelfde gegenereerde startposities, kenmerken, drone-uitrusting en seed. Elke hele seconde scannen de drones de wereld. Open **Beeldlagen → Instructeursweergave** en kies onder de minimap een persoonsnummer om positie, profiel, recent gelopen spoor en huidig doel te bekijken. Met de instructeurslaag uit toont de kaart de laatst gedeelde posities. Na vijf seconden vervaagt een markering. Bij de geselecteerde drone staat de ouderdom van de laatste positiemeting. Deze leeftijd loopt op met de simulatieklok, ook bij een uitgeschakelde sensor.

## Profielen en doelkeuze

| Profiel | Gedrag |
| --- | --- |
| deceased | Houdt de beginpositie de hele missie. |
| injured | Kruipt naar een vrije plek op 1–4 m. Bij elke beslissing kan de persoon rusten. Bij een nog lopende verplaatsing geldt daarnaast 10% kans op heroverweging. |
| healthy | Loopt via korte etappes naar het verzamelpunt bij de basis. Nabije groepjes en de eerdere looprichting wegen mee. |
| shelter | Civiele schuilplaatszoeker. Een vaste vrije terreincel nabij de basis is het verzameldoel. Dit vervangt het gevraagde drone-ontwijkende hostile-profiel. Er is geen detectieafhankelijke routeoptimalisatie. |

De tactische laag onderzoekt maximaal acht lokale trajecten vanuit de huidige richting. Een kandidaat krijgt punten voor vooruitgang naar het verzameldoel, continuïteit van richting en een nabij groepje. Afstand en hoogteverschil kosten punten. De rustkeuze gaat vooraf aan het vergelijken van de bereikbare kandidaatpunten. Dezelfde eigen toevalsstroom bepaalt de richtingsvariatie, rust en beslisintervallen in vaste persoonsvolgorde. Het beslisinterval heeft maximaal 25% positieve spreiding. Bij aankomst geldt minimaal twee seconden verblijf. Als alle kandidaten geblokkeerd zijn wacht de persoon. De lokale planner garandeert geen aankomst bij een ver verwijderd doel.

De operationele laag integreert de gewenste snelheid, afstoting van obstakels en nabije personen en een kleine zijwaartse verstoring. In symbolen is de versnelling **(gewenste snelheid × doelrichting − huidige snelheid) / 0,8 s + obstakelterm + persoonsterm + ruis**. De vaste stap is 0,25 s. De limieten voor versnelling en draaien zijn 1,4 m/s² en 1,6 rad/s voor lopers en 0,45 m/s² en 0,8 rad/s voor kruipers. Elke persoon reserveert rond de volgende positie voldoende ruimte om af te remmen. Personen liggen in ruimtelijke vakken van 4 m, zodat alleen buren worden geraadpleegd. Een eigen omgeving met terrein of gebouwen gebruikt tevens de bestaande hoogterasters. Hoogtesprongen boven 1,2 m gelden als belemmering. Obstakels en zonegrenzen leveren een conservatieve vrije afstand op halve-metertegels. De standaard lichaamsstraal is 20 cm. Dicht bij elkaar gegenereerde startparen krijgen kleinere stralen om hun historische startposities te behouden.

## Instellingen

Onderstaande waarden zijn simulatieaannames voor deze demonstratie. Er is geen empirische trajectkalibratie uitgevoerd. Alle persoonsinstellingen vereisen een nieuwe missie.

| API-veld | Standaard | Betekenis |
| --- | --- | --- |
| person_dynamics | static | static of dynamic |
| weight_deceased / weight_injured / weight_healthy / weight_shelter | 1 / 1 / 0,75 / 0,25 | Relatieve verdeling met vaste seed en afronding. Samen groter dan nul. In de bestaande status-scenario’s behoudt de standaardverdeling de oorspronkelijke gezondheidskenmerken en wordt een deel van de gezonde personen aan het schuilplaatsprofiel toegewezen. Andere gewichten passen de beginverdeling in beide varianten aan. |
| walk_speed / crawl_speed | 0,9 / 0,14 m/s | Snelheid bij vrije doorgang, instelbaar op 0,1–1,8 en 0,03–0,45 m/s |
| decision_interval | 12 s | Minimum tussen doelkeuzes, 3–45 s |
| rest_chance | 25% | Rustkans per beslissing, voor lopers 0,12 maal deze kans |
| social_radius | 3 m | Lokale waarnemingsafstand voor nabije mensen bij de doelkeuze, 1–8 m |
| shelter_preference | 75% | Gewicht van vooruitgang naar de vaste schuilplaats, 0–100% |
| motion_noise | 15% | Ruisschaal voor doelkeuze en lokale versnelling, 0–100% |

## Waarnemen en meten

Een persoon kan fysiek bewegen terwijl de laatst bekende positie gelijk blijft. De sensor controleert bereik, beeldkegel, terrein en obstakels voor hij een positie kan bijwerken. De beweging kent de droneplanning en de verborgen sensorinstellingen niet. De eerste zichtbare statusaanwijzingen blijven synthetische oefenkenmerken. Iemands loopprofiel komt nooit als waarneming uit de classifier. Bij een gemiste kans binnen de beeldkegel wordt geen verliesepisode geteld. Bij verlaten van de beeldkegel, werkelijk geblokkeerde zichtlijn, uitgeschakelde sensor of onvoldoende effectief bereik kan dat wel. Een schuilplaats verleent geen onzichtbaarheid.

- **first_contacts** telt unieke personen met een geslaagd eerste sensorsignaal, inclusief een onbevestigde kandidaat. De bestaande maat **found** telt visueel bevestigde personen.
- **lost_contacts** telt hoe vaak een eerder gedetecteerde persoon tijdens een hele scan buiten het gezamenlijke geometrische persoonsensorbeeld valt. LiDAR telt niet mee. **redetections** telt het eerste geslaagde sensorsignaal na zo’n verliesepisode. Doorgaand contact telt één keer. Deze evaluatie combineert ook lokale waarnemingen van tijdelijk onbereikbare drones.
- **redetection_delay_s** is de gemiddelde tijd tussen de allereerste detectie en een latere herdetectie van hetzelfde ID. Bij meerdere herdetecties van één persoon zijn er meerdere intervallen. Zonder herdetectie is de waarde null.
- **visible_person_time_pct** is de som van alle zichtbare persoonseconden als percentage van alle gesimuleerde persoonseconden. **unseen_person_time_pct** is de aanvulling tot 100%. **ever_visible_pct** is het percentage personen dat ten minste eenmaal in het geometrische sensorbeeld kwam. Vóór de eerste scan zijn deze verhoudingen null.
- **person_profiles** in de resultaten geeft per profiel het aantal personen en de totaal afgelegde horizontale afstand in meters. **person_events** bevat first_contact, lost, reacquired en stale_search met persoons-ID en simulatietijd. Stale_search betreft een nieuwe inspectieopdracht naar een positie van minstens vijf seconden oud. Profielafstanden en episodeaantallen zijn evaluatie-uitkomsten.

De drone-API levert lokale en via de verbinding gedeelde metingen. In de dynamische variant horen **last_seen** en **position_sensor** bij de laatst gemeten positie. **time**, **sensor** en **reason** horen bij de oorspronkelijke of verbeterde classificatie. De replay bewaart de kennis per opgenomen tijdstip, zodat het terugspoelen van de normale kaart ook de ouderdom terugzet. De actuele waarheid met **profile**, **route**, **target**, **x**, **y**, **z** wordt uitsluitend via de instructeursroute opgehaald. Het getoonde spoor bewaart maximaal 32 verschillende recente secondemetingen. De instructeursroute is een aparte lokale demonstratie-interface, zonder gebruikersauthenticatie.

## Vergelijking herhalen

De gemeten verschillen per zoekstrategie, de testuitkomsten en de belasting bij 30 drones en 700 personen staan in het [verificatierapport](VERIFICATIE.md).

**Vergelijken → Toon proefresultaten** toont een opgeslagen reeks van 20 missies. Voor elke strategie en seed is de volledige beginwaarheid op gelijkheid gecontroleerd. De reeks gebruikt Veldmeer, de standaardvloot met acht groothoekcamera’s, 500 personen en 30 simulatieseconden per missie. Seeds 41–45 worden in elk van de vier combinaties gebruikt. De statistiek gebruikt steekproefstandaardafwijking en lineair geïnterpoleerde percentielen. De gepaarde verschillen worden eerst per seed berekend. Vijf werelden en een korte observatieperiode geven geen algemene rangorde voor echte reddingsoperaties.

Vanuit de projectmap kun je dezelfde reeks opnieuw berekenen met:

```shell
py -3 examples/vergelijk_personen.py --seeds 41 42 43 44 45 --seconds 30 --output mijn-proef.json
```

Met `--config mijn-export.json` gebruik je de oorspronkelijke instellingen uit een eerdere missie. De proef vervangt de seed, strategie, persoonsmodus en tijdslimiet. [Volledige meetreeks in JSON](persoonsproef.json)

## Onderzoeksbasis

Het bewegingsmodel volgt het principe van doelgerichte versnelling en lokale interacties van Helbing en Molnár. De concrete krachten, snelheidsgrenzen, rustkansen en gewichten zijn eigen vereenvoudigingen. [Social Force Model for Pedestrian Dynamics](https://arxiv.org/abs/cond-mat/9805244)

Doelkeuze op een langere tijdschaal en het uitvoeren van lokale stappen volgen de gebruikelijke scheiding tussen tactisch en operationeel voetgangersgedrag. [Campanella, Microscopic modelling of walking behaviour](https://pure.tudelft.nl/ws/portalfiles/portal/8366131/Mario_Campanella_2016_Microscopic_modelling_of_walking_behaviour_Thesis.pdf)

De geometrische definitie van zicht gebruikt het idee dat obstakels een zichtlijn kunnen onderbreken. Dat uitgangspunt komt ook voor in het werk over visibility-based pursuit-evasion. [Guibas et al., Visibility-based pursuit-evasion in a polygonal environment](https://experts.illinois.edu/en/publications/visibility-based-pursuit-evasion-in-a-polygonal-environment/)
