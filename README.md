# Veldzicht 3.1

Via **Missie → Terreinbeeld → Beeldlagen → Zichtlijndemo openen** kun je in twaalf seconden laten zien hoe een voetganger achter een gebouw uit het camerabeeld verdwijnt en weer verschijnt. [Bediening van de illustratie](docs/DEMONSTRATIE.md)

In **Instellingen → Persoonsmodel** kies je een statische of dynamische wereld. Bij **Vergelijken → Toon proefresultaten** vind je de gepaarde proef met vijf seeds. [Handleiding en metingen](docs/PERSOONSMODEL.md)

Lokale 3D-zoek- en reddingssimulatie voor de dronesimulatieopdracht van het Data Science Centre of Excellence. In de fictieve wijk Veldmeer zoekt een team drones na een vliegtuigcrash. Je kunt het zoekwerk volgen, zelf een drone besturen en twee zoekstrategieën onder gelijke omstandigheden vergelijken.

## Starten

1. Pak bij een ZIP-bestand eerst **de hele map** uit. Laat de mappen `web` en `sim` naast `server.py` staan.
2. Dubbelklik in Windows op **Start Veldzicht.cmd**. De starter zoekt eerst een aanwezige Python-installatie en daarna de lokale Codex-runtime. Houd het terminalvenster open tijdens de demonstratie.
3. De standaardbrowser opent [de meldkamer](http://127.0.0.1:8768/). Klik op **Start missie**. Kies een drone in het terreinbeeld of in het droneteam en klik op **Volgen**. **Dronebouwer** opent de nieuwe uitrustingspagina.
4. Stop de toepassing met **Ctrl+C** in het terminalvenster. Exporteer een run vóór resetten of afsluiten.

**Benodigd** zijn Python 3.10 of nieuwer en een desktopbrowser met WebGL 2. De geteste combinatie staat in [de testresultaten](docs/VERIFICATIE.md). De Python-code gebruikt alleen de standaardbibliotheek. De ingebouwde locaties en opgeslagen importmodellen werken offline. Voor het ophalen van een externe Cesium-bron is tijdens de import een verbinding met die bron nodig.

Start vanuit een terminal in deze map op Windows met het onderstaande commando. Gebruik op macOS of Linux `python3` in plaats van `py -3`. Op een Windows-computer met alleen het commando `python` werkt dat ook.

```shell
py -3 server.py --open --scenario scenarios/veldmeer.json
```

Als poort 8768 bezet is, kies bijvoorbeeld `--port 8769`. Het terminalvenster toont het gebruikte adres. Een eventueel nog draaiende versie 2 op 8766 blijft apart beschikbaar. Open bij een leeg terreinbeeld de site via het nieuwe adres, controleer hardwareversnelling/WebGL 2 in de browser en probeer de beeldkwaliteit **Laag**. Bij een ontbrekende Python-installatie kun je de Windows-installer verkrijgen bij [Python](https://www.python.org/downloads/).

Krijg je `ERR_CONNECTION_REFUSED` op een eerder opgeslagen lokaal adres? Start Veldzicht opnieuw. Wil je dezelfde poort hergebruiken, voer dan bijvoorbeeld `".\Start Veldzicht.cmd" --port 8769` uit in de Windows-opdrachtprompt.

## Werken met een missie

- **Missie** toont de simulatie, start/pauze/hervatten, reset en één tijdstap. De camera's **Vrij**, **Overzicht**, **Volgen** en **Meekijken** gebruiken hetzelfde terrein. Beeldlagen omvatten de instructeursweergave met verborgen slachtofferlocaties.
- **Dronebouwer** biedt drie frames, vier sensoren, drie voorbeelden, een draaibaar 3D-model en een vergelijking van uitrustingen. Sla configuraties op en wijs ze bij **Instellingen → Drone-uitrusting** aan afzonderlijke of meerdere drones toe. Klik daarna op **Nieuwe missie laden**. [Handleiding en sensorregels](docs/DRONEBOUWER.md)
- **Instellingen** scheidt live bedienbare condities van waarden die een nieuwe missie nodig hebben. Kies een scenario, een strategie en een seed. De wereldseed maakt de fictieve verdeling herhaalbaar.
- **Eigen omgeving importeren** staat onder Instellingen. Probeer `examples/Oefenwerf.glb` of `examples/Oefenwerf-Tiles.zip`, of laad een Blender-export of een kleine 3D Tiles-bron, plaats basis en incident en controleer het 3D-voorbeeld. De handleiding beschrijft ook welke formaten en licenties nodig zijn. [Eigen oefenterrein](docs/IMPORT.md)
- Onder **Missie** wissel je tussen de volledige kaart en de verkenningskaart. **Missie afbreken en terugkeren** stuurt de vloot terug. **Replays** opent eerder opgeslagen vluchten met tijdlijn, camera en de kennis op het gekozen moment.
- **Vergelijken** rekent de twee demonstratiestrategieën apart door met de beginconfiguratie van de huidige missie. Tijdens een vlucht gewijzigde parameters en externe commando's worden bijgehouden in het missieresultaat.
- **Logboek** toont beslissingen en meetwaarden. Bewaar JSON voor reconstructie of CSV voor analyse. Laad de begincondities uit een export met `py -3 server.py --scenario mijn-resultaten.json --open`.
- Start het voorbeeld hieronder in een tweede terminal terwijl de meldkamer open staat. Het voorbeeld begint een nieuwe missie, geeft drone 1 twee waypoints en draagt de besturing terug. Bij een andere poort gebruik je `--url http://127.0.0.1:8769`.

```shell
py -3 examples/externe_piloot.py
```

## Actueel weer en realistischer vliegmodel

Deze kopie voegt toe:

- **Actueel weer ophalen** (Instellingen → Weer en zicht). De server haalt het huidige weer op bij [Open-Meteo](https://open-meteo.com) (gratis, geen sleutel, CC BY 4.0) voor de ingevulde coördinaten (standaard Eindhoven, of **Mijn locatie**) en zet wind, windstoten, windrichting, temperatuur, neerslag, zicht en licht direct op de lopende missie. Open-Meteo geeft de richting waar de wind *vandaan* komt; Veldzicht rekent met de richting waar hij *heen* waait. Code: `weerbron.py`, route `GET /api/weather?lat=..&lon=..`.
- **Winddriehoek**: drones sturen schuin tegen zijwind in. Zijwind en tegenwind verlagen de haalbare grondsnelheid via de maximale luchtsnelheid van het frame; meewind maakt een drone niet sneller dan de gevraagde kruissnelheid.
- **Windstoten**: reproduceerbare vlagen per seed (`sim/weather.py`), die drones kort uit koers duwen, het camerabeeld laten trillen (iets lagere trefkans) en meetellen voor de windgrens.
- **Vermogenscurve** op basis van luchtsnelheid: zweven kost meer dan rustig vooruit vliegen (translatielift), hoge snelheid kost veel meer (luchtweerstand), plus extra regelwerk in harde of vlagerige wind.
- **Temperatuur**: kou verlaagt de bruikbare accucapaciteit (~1,2 % per graad onder 20 °C, minimaal 45 %), en dat zie je terug in verbruik, terugkeerreserve en resterende minuten. Warmte verlaagt het contrast van de warmtebeeldcamera.
- **Neerslag** dempt het sensorbereik; boven de **Regengrens** keren drones terug.

### Echte omgeving: Tilburg Station (3D BAG + BGT + luchtfoto)

**Direct te kiezen:** kies onder **Instellingen → Locatie** voor **Tilburg Station 360 m (luchtfoto)** en laad een nieuwe missie. Importeren is niet nodig: deze omgeving staat kant-en-klaar in `omgevingen/` (gebied 360 × 360 m, basis X 10 / Z 125, incident X 0 / Z −20). Werkt met statische en dynamische personen. Voor actueel weer: breedtegraad 51.5604, lengtegraad 5.0838.

`examples/Tilburg-Station.glb` is een vierkant van 300 × 300 m rond station Tilburg met:

- **114 echte panden** met dakvormen uit de [3D BAG](https://3dbag.nl) (TU Delft / 3DBAG, CC BY 4.0);
- **straten, fietspaden, stoepen, parkeervakken, groen, spoorstaven, perrons (0,84 m), perronoverkappingen en bomen** uit de [BGT](https://www.pdok.nl/introductie/-/article/basisregistratie-grootschalige-topografie-bgt-) via de PDOK OGC API (CC BY 4.0).

- een **luchtfoto** (PDOK Beeldmateriaal Nederland, 8 cm, CC BY 4.0) van bovenaf geprojecteerd op grond, daken, perrons en overkappingen. De platte BGT-kleurvlakken vervallen dan; alles met hoogte blijft voor de vliegsimulatie. De importer verkleint texturen tot 2048 px, dus ca. 15 cm per pixel over 300 m. Gevels hebben geen foto (een luchtfoto bevat geen gevels). `--zonder-luchtfoto` geeft de BGT-kleurvlakken terug.

De volg- en vrije camera blijven boven de hoogtekaart: zit er bebouwing tussen drone en camera, dan stijgt de camera erboven uit in plaats van in een gevel te belanden.

`examples/Tilburg-Station-360.glb` is dezelfde omgeving op de maximale gebiedsmaat van 360 × 360 m (183 panden); importeer met gebiedszijde 360 en dezelfde basis- en incidentposities.

Importeer via **Instellingen → Eigen omgeving importeren** met schaal 1, gebiedszijde 300, basis X 10 / Z 125 (open plein ten noorden van het station) en incident X 0 / Z −20 (net ten zuiden van het station). Noord is +z, gelijk aan de minikaart en de windrichting, dus actueel weer klopt met de echte kaart.

Een andere Nederlandse plek: `py -3 examples/maak_3dbag.py --lat <breedtegraad> --lon <lengtegraad> --size 300 --naam <naam>` (`--zonder-bgt` voor alleen gebouwen). Alleen standaardbibliotheek, geen Blender nodig. Enkele keuzes:

- Terreinlagen liggen 12–38 cm boven 0, omdat Veldzicht zelf een grondvlak op 0 tekent; vlakken op exact dezelfde hoogte flikkeren.
- Alles wordt precies op de rand van het vierkant afgeknipt. De importer centreert op het midden van de modelomvang, dus één uitstekend gebouw zou de hele kaart verschuiven.
- `examples/driehoeken.py` knipt BGT-vlakken met gaten in driehoeken. Gecontroleerd op 534 vlakken rond Tilburg: oppervlak klopt tot op 0,5 m².

### Zoeken tot iedereen gevonden is (nazoek)

In dichte bebouwing bleef eerder tot 12% van de slachtoffers onontdekt. Twee oorzaken: een cel van 12,5 m telde alleen als zoekbaar als het middelpunt vrije grond was, en een korte blik tussen gebouwen gaf vaak maar één detectiepoging. Nu:

- telt een cel als zoekbaar zodra er ergens vrije grond in ligt;
- schat elke drone per cel de **detectiekans (POD)** uit zijn eigen waarnemingen, met dezelfde regels als voor personen (afstand, licht, rook, regen, stoten, kijktijd), zonder de verborgen posities te gebruiken;
- volgt na de zoekbanen een **nazoek**: langzaam (4 m/s) en van boven over cellen met POD < 99%, maximaal twee keer per cel en alleen als terugkeer en landing binnen de missietijd passen.

Resultaat in Tilburg: 99,2–100% gevonden (300 m) en 98,8–100% (360 m), tegen 88–92% eerder. Veldmeer blijft 100%. 100% is niet gegarandeerd; dat is bij echte zoekacties ook zo.

## Documentatie en broncode

| Onderdeel | Vindplaats |
| --- | --- |
| Frames, sensoren, toewijzing, statusinschatting en replay | [Dronebouwer](docs/DRONEBOUWER.md) |
| Eigen Blender- en Cesium-omgevingen, plaatsing, opslag en grenzen | [Importhandleiding](docs/IMPORT.md) |
| Demonstratie van vijf minuten | [Draaiboek](docs/DEMONSTRATIE.md) |
| Onderzoek, broninterpretatie, technische keuze, assets en licenties | [Ontwerp](docs/ONTWERP.md) |
| Model, zoekstrategieën, sensorregels, metingen en aannames | [Modelbeschrijving](docs/MODEL.md) |
| Adressen, berichten, coördinaten, fouten en Python-aansturing | [API-handleiding](docs/API.md) |
| Herkomst, implementatie en toetsing per eis | [Eisenmatrix](docs/EISEN.md) |
| Uitgevoerde controles, apparatuur, snelheid en beperkingen | [Verificatie](docs/VERIFICATIE.md) |
| Simulatiestatus, scenario, besluitvorming en fysische regels | `sim/` |
| Lokale server, missieklok, vergelijkingen en export | `server.py` |
| Bedieningsscherm, 3D-omgeving en meegeleverde bibliotheek | `web/` |
| Reproduceerbare API- en modeltests | `tests/` |

Voer de tests vanuit de projectmap uit met onderstaande opdracht. De tests starten voor HTTP-proeven een eigen lokale server op een vrije poort.

```shell
py -3 -m unittest discover -s tests -v
```

Voor een tweede uitvoerbaar API-voorbeeld, met sensorbediening en een onveranderlijke uitrustingsmomentopname: `py -3 examples/dronebouwer.py`. Het voorbeeld begint een nieuwe proefmissie. `tests/browser_dronebouwer.cjs` controleert de volledige nieuwe browserflow; alleen ontwikkeltests hebben Node.js en Playwright nodig.

## Reikwijdte

Dit is een onderwijsprototype met eigen demonstratiealgoritmen. Alle locaties en personen zijn fictief. Een resultaat zegt hoe het beschreven model op ingevoerde condities reageert. Voor onderzoek aan echte detectiekansen, inzetbesluiten of vliegveiligheid zijn aanvullende gegevens en validatie nodig. De aantallen en het FPS-doel zijn ontwerpkeuzes van dit prototype.
