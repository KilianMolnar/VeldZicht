# Lokale HTTP-API

Start de server zoals beschreven in de README. De standaardbasis is `http://127.0.0.1:8768/api`. Gebruik `Content-Type: application/json` bij een POST met gegevens. Een leesverzoek gebruikt GET. De uitvoerbare voorbeelden `examples/externe_piloot.py` en `examples/dronebouwer.py` hebben alleen Python nodig.

## Bewegende personen in 3.1

POST `/reset` accepteert bijvoorbeeld `{"person_dynamics":"dynamic","walk_speed":0.9,"seed":42}`. Alle persoonsparameters uit `/schema` worden bij een nieuwe missie ingesteld. Een export uit 3.0 zonder modelkeuze start statisch. Stuur `{"person_dynamics":"static"}` bij een reset om de beginconfiguratie met stilstaande personen te herhalen.

De gewone waarnemingen en de replay bevatten laatst gemeten posities met `last_seen` in simulatieseconden. Alleen `GET /instructor/truth` geeft per persoon profiel, actuele positie, doel en recent spoor. `GET /results` en de exports bevatten profielafstanden en contactepisodes. `GET /person-study` leest de meegeleverde gepaarde proef. De velddefinities, eenheden en instructies voor het uitvoeren van andere proeven staan in [Persoonsmodel](PERSOONSMODEL.md).

## Dronebouwer in model 3.0

| Methode / route | Bericht en antwoord |
| --- | --- |
| GET `/equipment` | `frames`, `sensors`, `presets`, `saved` en modelversie. Opgeslagen configuraties worden op ID geadresseerd. |
| POST `/equipment/preview` | `{"loadout":"inspect","conditions":{"altitude":18,"light":85}}`. `loadout` mag ook een configuratieobject zijn. Antwoord bevat gevalideerde `loadout` met modelmomentopname en `estimate`: massa kg, vermogen W, minuten, snelheid m/s en scanoppervlak m²/breedte m per sensor, plus gebruikte condities. Niet opgegeven condities krijgen standaardwaarden. |
| POST `/equipment/save` | `{"name":"Mijn drone","frame":"medium","sensors":[{"type":"zoom","slot":"front","enabled":true,"yaw":0,"tilt":0}]}`. Antwoord bevat `id`. Geef een bestaand eigen `id` mee om te bewerken; laat het weg om een kopie op te slaan. |
| POST `/equipment/delete` | `{"id":"opgeslagen-ID"}`. Alleen een eigen bibliotheekconfiguratie wordt verwijderd. Missiemomentopnamen en replays blijven geldig. |
| POST `/reset` | Extra veld `fleet`, bijvoorbeeld `{"fleet":["night","inspect"],"drones":8}`. Elke positie hoort bij drone-ID index+1. Overige drones krijgen `scout`. Elementen mogen preset-ID, opgeslagen ID, volledig configuratieobject of een eerder geëxporteerde momentopname zijn. Alle configuraties worden gecontroleerd vóór vervanging van de missie. |
| POST `/drones/1/sensor` | `{"slot":"front","enabled":false}` of `{"slot":"front","select":true,"yaw":30,"tilt":20}`. Gehele validatie vooraf; verbinding en inzetbaarheid vereist. `select` bepaalt de getoonde voetafdruk, niet welke andere sensoren aan staan. De wijziging wordt met simulatietijd vastgelegd. |

Frame-IDs: `light`, `medium`, `heavy`. Sensortypen: `wide`, `zoom`, `thermal`, `lidar`. Montageplaatsen: `front`, `belly`, `rear`. `yaw` is −180..180° relatief aan de droneheading; `tilt` is 0..60° vanaf recht omlaag. Ontbrekende sensoropties zijn `enabled=true`, `yaw=0`, `tilt=0`. Massa kg, capaciteit/energie Wh, vermogen W, bereik/detail m, volledige kegelbeeldhoek graden, effectieve kijktijd seconden, versnelling m/s² en draaibegrenzing rad/s. De gewone `sensor`-regelaar vermenigvuldigt catalogusbereik met `sensor/42`. `battery` is vanaf versie 3 een verbruiksindex met nominaal 7.

`state.drones[]` en de observation-API bevatten `loadout` (onveranderlijke beginsnapshot), `sensors` (huidige standen en laatste bruikbare waarneming), `active_sensor`, `sensor_footprints`, `power_w`, `energy_wh`, `remaining_minutes`, `terrain_m2`, `searched_m2`, `assessments` en de twintig recentste eigen meldingen. `/drones/{id}/observations.observed` bevat alle eigen meldingen. `shared` bevat de gedeelde kandidaten en bevestigingen uitsluitend bij een actieve verbinding. `state.found` is de gedeelde kenniskaart; niet elk element is al een bevestigde persoon. Gebruik `stage=="person"` of `metrics.shared` voor de bevestigde telling.

Elke melding heeft `id,x,y,z,stage,status,label,provisional,sensor,sensor_type,drone,time,reason,rank`. Stages: `candidate`, `person`. Statussen: `unknown`, `alive`, `injured`, `deceased`. `health` is alleen een compatibele kleurcode van deze **waarneming**, nooit een kopie van de verborgen waarheid. `rank` 1/2/3 betekent kandidaat/bevestigd/voorlopig beoordeeld. API-algoritmes horen uitsluitend `/observations` te gebruiken; `/instructor/truth` is de gescheiden instructeursroute. De demo leert geen gezondheid uit warmte of stilstand.

`results` bevat alle `sensor_events`, `observations`, tijdgestempelde `changes`, frame-/sensormodelmomentopnamen en de nieuwe meetwaarden. De snapshot bevat een inhoudsdigest; willekeurig gewijzigde snapshots worden geweigerd. Bewerk een normale configuratie via `/equipment/save` voor een nieuwe inzet. De API-bodylimiet is 512 KiB, behalve voor de bestaande importfunctie. Ongeldige onderdelen of ongeschikte combinaties geven HTTP 400 en een Nederlandstalige uitleg, zonder de lopende missie te vervangen.

Replayframes bewaren plaats, kennis, actieve sensoren en complete uitrusting. Modelparameters kunnen lokaal worden ingesteld in `scenarios/droneonderdelen.json`; herstart de server om ze te laden. Volledige eerder geëxporteerde snapshots behouden hun oorspronkelijke waarden. Zie [sensorregels en beperkingen](DRONEBOUWER.md).

## Coördinaten, tijd en informatie

Het middelpunt van het zoekvierkant is de oorsprong. De horizontale assen zijn **x naar oost** en **z naar lokaal noord**. **y** is hoogte boven het lokale referentieniveau. In heuvelachtig terrein geeft `world.terrain` het plaatselijke maaiveld in hetzelfde stelsel. Alle posities en afstanden zijn in meter. `heading` is de draaihoek in radialen vanaf +z naar +x, terwijl `wind_dir` in graden de richting **waarheen** de wind waait beschrijft. `speed` is de gerealiseerde 3D-snelheid in m/s. `battery` in een dronebericht is de resterende lading in procenten. De gelijknamige configuratiesleutel is het basisverbruik in procentpunten per minuut.

Eén stap is 0,25 simulatieseconde. `time` en de tijden in het logboek gebruiken deze simulatietijd. Voor strikt herhaalbare scriptproeven wissel je opdrachten en `POST /step` af. `POST /start` laat de eigen klok van de server lopen, ook wanneer geen browser is geopend. De server begrenst het inhalen na een slapende computer. Het instellen van 16× is een aangevraagd afspeeltempo.

Maak in een algoritme gebruik van `/world` voor publiek terrein en `/drones/{id}/observations` voor kennis van die drone. `/state`, `/results` en `/events` zijn voor de proefleider en kunnen telemetrie van offline drones bevatten. `/instructor/truth` is uitsluitend voor evaluatie van de scenario-waarheid. Dit onderscheid is een interfacecontract binnen één lokale vertrouwensomgeving. Het vormt geen beveiligingsgrens tussen processen op dezelfde computer.

## Locaties, algoritmes en replays in versie 2

Alle onderstaande routes hebben het voorvoegsel `/api`, behalve de expliciet genoemde GLB-download. Een opgeslagen ID is een reeks van 32 hexadecimale tekens.

| Route | Invoer of resultaat |
| --- | --- |
| GET `/schema` | Locatie-, scenario- en strategie-ID's met hun namen. De ingebouwde locatie-ID's zijn `wijk`, `centrum` en `bergen`. |
| POST `/reset` | Bijvoorbeeld `{"location":"bergen","scenario":"front","area":240,"strategy":"cooperative","seed":42}`. Voor een import gebruik je het opgeslagen ID en de daarbij horende gebiedsmaat. |
| POST `/import` | JSON met `name,credit,settings,zones,terrain,surface,glb`. De browser normaliseert eerst alle brondata. De laatste waarde is een base64-GLB met ingesloten textures. De twee hoogtekaarten hebben ieder 3600 eindige meterwaarden in rijvolgorde Z, vervolgens X. |
| GET `/locations/{id}` | Opgeslagen instellingen, naam, credit, obstakelzones en hoogtelagen. De bijbehorende momentopname is beschikbaar op `/models/{id}.glb` buiten de API. |
| POST `/abort` | Leeg object. Retourneert de gewijzigde toestand. Vanuit pauze begint de terugvlucht meteen. Na de laatste landing of uitval volgt de eindreden. |
| POST `/defaults` | Leeg object. Nieuwe missie met de standaardwaarden van het huidige scenario en de huidige locatie. Opgeslagen opnames en algoritmes blijven beschikbaar. |
| POST `/algorithms/test`, `/algorithms/add` | Zelfde JSON met `name,description,rule`. Test retourneert sector, waypoints en inhoudsversie. Toevoegen retourneert ook het nieuwe strategie-ID. |
| GET `/replays` | Object met opname-ID en titel per voltooide of afgebroken missie. |
| GET `/replays/{id}`, `/replays/{id}/world`, `/replays/{id}/results` | Index met tijdstippen en beginconfiguratie, bewaarde wereld of eindresultaten. |
| GET `/replays/{id}/{i}` | Toestand op nulgebaseerde frame-index `i`. Meer dan één gebeurtenis kan dezelfde simulatietijd hebben. |

`settings` bevat `scale,yaw,pitch,roll,ground,x,z,centerX,centerZ,baseX,baseZ,wreckX,wreckZ,size`. Draaihoeken zijn graden. Afstanden zijn meters. Een zone heeft `kind,x,z,w,d,h`, met soort `closed` of `obstacle`. Voorbeelden, coördinaten en grenswaarden staan in de [importhandleiding](IMPORT.md). Stuur nooit bron-URL's of toegangstokens naar deze API.

Een eigen algoritme kan bijvoorbeeld de volgende regels hebben.

```json
{"name":"Drie keerpunten","description":"Voorkeur voor nabijgelegen sectoren met lage dekking","rule":{"distance":1,"seen":8,"reverse":false,"score":"afstand + 8 * dekking","path":[[-0.3,-0.3],[0.3,0],[0,0.3]]}}
```

De laagste score wint tussen vrije sectoren. In de formule zijn `afstand`, `dx` en `dz` afstanden ten opzichte van het eerste waypoint in meters, `dekking` is het aantal gedeeld bekeken cellen in de sector en `drone` het drone-ID. Toegestaan zijn eindige, begrensde constanten, deze namen en optellen, aftrekken en vermenigvuldigen. De interpreter begrenst de formulierlengte en expressieboom. Een pad heeft 1–12 coördinaatparen met waarden van −0,48 tot 0,48 maal de sectorzijde ten opzichte van het sectormidden. Regels worden vóór gebruik gevalideerd. De inhoud bepaalt de versiecode. Een extern, vertrouwd Python-script gebruikt voor vrije programmeerlogica de waypoint-API. Een retourbesluit wegens batterij of wind heeft voorrang.

## Lezen

Onderstaande paden zijn relatief aan `/api`.

| GET | Betekenis en antwoord |
| --- | --- |
| `/schema` | `{parameters,scenarios,strategies,locations,dt}`. Per numerieke instelling staan hier naam, eenheid, minimum, maximum, schuifstap, standaardwaarde, uitleg en `restart`. |
| `/world` | Openbaar terrein met `size`, `grid`, basis, individuele startplaatsen, wegen, gebouwen, wrak, brokstukken, sectoren en doorzoekbare celindices. Rechthoeken hebben middelpunt `x,z` en volle maten `w,d`. |
| `/state` | Bedieningsmomentopname met `revision,time,status,reason,config,metrics,drones,events,coverage,found,modified,model_version,error`. `revision` verandert bij reset. `found` is de lijst gedeelde locaties. In `metrics.found` staat de unieke unie van alle lokale vondsten. |
| `/drones/1/observations` | `{time,drone,observed,coverage,shared,shared_coverage,shared_available}`. `observed` en `coverage` zijn lokaal opgebouwd. Bij radioverlies zijn de actuele groepslijsten leeg en is `shared_available` false. Een client kan eerder ontvangen informatie zelf bewaren. |
| `/instructor/truth` | `{"victims":[{"id":1,"x":…,"z":…},…]}` met alle fictieve personen. |
| `/events?offset=0` | `{events:[{time,text},…],next_offset,revision}`. Bewaar de offset om alleen nieuwe berichten op te halen. Begin bij nul na een nieuwe revision. De momentopname toont hoogstens de laatste 50 gebeurtenissen. |
| `/results`, `/export.json` | Resultaat met modelversie, seed, strategie, scenario, tijdstap, beginconfiguratie, huidige configuratie, wijzigingen, status, eindreden, metingen, gebeurtenislog, drone-eindstanden en gevonden ID's. De exportversie biedt een download. |
| `/export.csv` | UTF-8 met BOM, kommagescheiden, lange tabel met `section,id,time_s,field,value,unit`. Begin- en eindconfiguratie staan in afzonderlijke secties. Lijsten of samengestelde veranderingen zijn JSON in één veld. |
| `/compare` | `status` is idle, running, done of error. `progress` is een voortgangsschatting van 0–100. `runs` bevat de afgeronde strategieën. Tijdens/na een proef vind je ook `initial_config` en `source_modified`. |

Een drone-ID begint bij 1. Telemetrie omvat `id,x,y,z,heading,speed,distance,battery,connected,sector,task,mode,detections,sensor_radius,target,trail`. `target` is `[x,y,z]` of null. `trail` bevat recente posities in dezelfde volgorde. Een locatie-ID is uniek binnen één wereld. Een rasterindex is `rij * grid + kolom`, gerekend vanaf de kleinste z- en x-coördinaat. Het gebied bevat 24 × 24 cellen, waarvan cellen met een geblokkeerd middelpunt buiten de dekkingsnoemer vallen.

## Bedienen

Een geslaagde missieopdracht retourneert de nieuwe momentopname. De vergelijking heeft een eigen antwoord. De server verwerkt gelijktijdige besturingsverzoeken op volgorde van toegang tot de simulatie.

| POST | Voorbeeldbericht | Gedrag |
| --- | --- | --- |
| `/reset` | `{}` | Herstel de beginconfiguratie, startwaarden, wereld, tijd, waarnemingen en gebeurtenissen. De vorige proef verdwijnt uit het geheugen. |
| `/reset` | `{"scenario":"rookfront","strategy":"baseline","seed":7,"drones":4}` | Laad scenario en eventuele afwijkingen. Een ander scenario begint met de scenariopreset. Binnen hetzelfde scenario overschrijven opgegeven waarden de oorspronkelijke beginconfiguratie. |
| `/start` | `{}` | Start of hervat. |
| `/pause` | `{}` | Zet de missieklok stil. |
| `/step` | `{}` | Doorloop één interval vanuit ready of paused. De klok blijft daarna gepauzeerd, tenzij de eindconditie is bereikt. |
| `/params` | `{"visibility":90,"comm":85,"rate":4}` | Pas live velden samen toe. Voor de start wordt dit deel van de beginconfiguratie. Vanaf de start worden veranderingen met oude en nieuwe waarden gelogd. |
| `/drones/1/waypoint` | `{"x":18,"z":-22,"altitude":25}` | Geef een bereikbare drone een extern doel. De drone blijft daar op positie. Een volgende geldige opdracht vervangt dat doel. Houd horizontaal 1 m marge tot de gebiedsrand. De absolute hoogte ligt tussen 4 en 650 m. Een waypoint in of vlak boven een obstakel wordt geweigerd. |
| `/drones/1/release` | `{}` | Geef de bereikbare externe drone terug aan de strategie. De laatst ontvangen opdracht blijft geldig tijdens radioverlies. Terugkeer om veiligheidsredenen heeft altijd voorrang. |
| `/compare` | `{}` | Start afzonderlijke proeven met vaste banen en dynamische taakverdeling. Poll GET om het resultaat te lezen. Beide proeven krijgen dezelfde begininstellingen, wereld en toevalssleutel. Reset van de zichtbare missie verwijdert de lopende of vorige vergelijking. |

### Kleinste stapgestuurde proef

```python
import json
from urllib.request import Request, urlopen

def call(path, body=None):
    payload = None if body is None else json.dumps(body).encode()
    req = Request("http://127.0.0.1:8768/api/" + path, data=payload,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return json.load(response)

call("reset", {"seed": 42, "strategy": "cooperative", "drones": 8})
call("drones/1/waypoint", {"x": -17, "z": 12, "altitude": 22})
for _ in range(40):
    call("step", {})
print(call("drones/1/observations")["drone"])
call("drones/1/release", {})
```

### Onbeschikbare waarden en fouten

`first: null` betekent dat er nog geen eerste vondst is gemeten. `overlap: null` betekent dat de verhouding bij nul bekeken cellen niet van toepassing is. Een lege CSV-waarde bewaart deze betekenis per kolomnaam. De gemeten afstand en het aantal vondsten mogen wél gewoon nul zijn.

Een foutantwoord op de beschreven routes bevat `{"error":"uitleg"}`. HTTP 400 duidt op ongeldige gegevens, bereik, drone-ID of besturingsvoorwaarden. HTTP 403 blokkeert een vreemde origin of hostnaam. HTTP 404 is een onbekende route. HTTP 409 betreft een strijdige runtoestand, bijvoorbeeld doorstappen tijdens vrij lopen of een tweede gelijktijdige vergelijking. Bij een interne klokfout pauzeert de missie, verschijnt de fout in de interface en staat een traceback in het terminalvenster. Een reset kan daarna een nieuwe missie openen.
