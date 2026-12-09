```{=html}
<!-- Pagina 1 -->
```
Onderzoeksdocument Dronesimulatie

Datum 08/12/2026 Versie 1.7 Status Afgerond Auteurs Kilián Molnár, Fabio
Bernal Medina, Marijn Meeuwesen en Roel Morselt

                                                                       1

------------------------------------------------------------------------

```{=html}
<!-- Pagina 2 -->
```
Inhoudsopgave Inleiding
...................................................................................................................3

Onderzoeksvragen
.....................................................................................................3

1.  Aan welke eisen moet de simulatieomgeving voldoen volgens het DSCE,
    bijvoorbeeld wat betreft het aantal drones, het realisme, de
    prestaties en de aansturing via een Python-API?
    ................................................................................................4

2.  Welke (open source) platformen en world generators zijn beschikbaar,
    en wat zijn hun mogelijkheden en beperkingen voor het simuleren van
    samenwerkende drones? ....5

3.  Welk platform of welke combinatie (bijvoorbeeld Cesium met Gazebo,
    of Unity met AirSim) past het best bij de eisen, en waarom?
    ........................................................ 12

4.  Hoe kan het scenario Plane crash in de simulatie worden nagebouwd?
    ............... 15

5.  Op welke manier maak je het gedrag van de drones en de effecten van
    het algoritme zichtbaar en uitlegbaar voor niet-wetenschappers?
    ................................................. 17

6.  Welke extra scenario's, variabelen of slimme objecten maken de
    simulatie het meest waardevol om algoritmes te testen en te
    vergelijken? ..................................... 19

7.  Welke ethische en maatschappelijke aandachtspunten horen bij een
    simulatie voor militaire en/of ramp besluitvormingsondersteuning?
    ................................................ 22

8.  Welke van de twee simulatieomgevingen is het meest effectief in het
    demonstreren en testen van de drone-algoritmes van het DSCE: een
    AI-gegenereerd systeem of een zelf opgebouwd systeem?
    .....................................................................................
    32

```{=html}
<!-- -->
```
     1. Techstack en technische controle ................................................................... 32
     2. Ontwikkelsnelheid ......................................................................................... 33

     3. Simulatiesnelheid.......................................................................................... 34

     4. Realisme ...................................................................................................... 35

     5. Ontwikkelkosten ........................................................................................... 36
     6. Gewogen vergelijking ..................................................................................... 37

Conclusie deelvraag 8
..........................................................................................
38

Eindconclusie DroneSimulatie
..................................................................................
39

                                                                        2

------------------------------------------------------------------------

```{=html}
<!-- Pagina 3 -->
```
Inleiding

In dit document zal het onderzoek uitgevoerd worden rondom
dronesimulatie. Er wordt onderzoek gedaan naar de werking, simulatie
mogelijkheden en toolings voor zowel individuele drones als
dronezwermen.

Onderzoeksvragen

Hoofdvraag:

Hoe kan een simulatieomgeving worden gerealiseerd waarin de werking,
effecten en meerwaarde van de drone-algoritmes van het DSCE
gedemonstreerd en getest kunnen worden, op een manier die ook
begrijpelijk is voor belanghebbenden die geen wetenschapper/developer
zijn?

Deelvragen:

    1. Aan welke eisen moet de simulatieomgeving voldoen volgens het DSCE,
       bijvoorbeeld wat betreft het aantal drones, het realisme, de prestaties en de
      aansturing via een Python-API?
    2. Welke (open source) platformen en world generators zijn beschikbaar, en wat zijn
     hun mogelijkheden en beperkingen voor het simuleren van samenwerkende
      drones?
    3. Welk platform of welke combinatie (bijvoorbeeld Cesium met Gazebo, of Unity met
       AirSim) past het best bij de eisen, en waarom?
    4. Hoe kan het scenario Plane crash in de simulatie worden nagebouwd?
    5. Op welke manier maak je het gedrag van de drones en de effecten van het algoritme
       zichtbaar en uitlegbaar voor niet-wetenschappers?
    6. Welke extra scenario's, variabelen of slimme objecten maken de simulatie het
     meest waardevol om algoritmes te testen en te vergelijken?
    7. Welke ethische en maatschappelijke aandachtspunten horen bij een simulatie voor
       militaire en/of ramp besluitvormingsondersteuning?
    8. Welke van de twee simulatieomgevingen is het meest effectief in het demonstreren
     en testen van de drone-algoritmes van het DSCE: een AI-gegenereerd systeem of
     een zelf opgebouwd systeem?




                                                                        3

------------------------------------------------------------------------

```{=html}
<!-- Pagina 4 -->
```
1.  Aan welke eisen moet de simulatieomgeving voldoen volgens het DSCE,
    bijvoorbeeld wat betreft het aantal drones, het realisme, de
    prestaties en de aansturing via een Python-API?

De simulatieomgeving moet vooral laten zien hoe een groep zelfstandig
opererende en samenwerkende drones zich gedraagt en wat het aansturende
algoritme daaraan bijdraagt. Volgens de opdracht moet de omgeving
algoritmes kunnen demonstreren en testen, waarbij de werking ook
begrijpelijk is voor mensen zonder technische achtergrond. In het
kennismakingsgesprek is aangegeven dat het algoritme in eerste instantie
eenvoudig mag worden nagebootst. Daarmee kan het principe worden
uitgelegd, maar kunnen nog geen conclusies worden getrokken over de
prestaties van een daadwerkelijk DSCE- algoritme.

Het scenario Plane crash kan als basis dienen. Tijdens de kennismaking
werd gesproken over een vliegtuigcrash in een stedelijke omgeving, met
huizen, wrakstukken en ongeveer 300 tot 700 slachtoffers. Dit is een
globale beschrijving; de precieze inrichting moet nog worden bevestigd.
Het benodigde realisme hangt af van wat wordt onderzocht. Voor het
demonstreren van een zoekstrategie zijn gedetailleerde vliegfysica en
weersomstandigheden volgens het gesprek niet vanzelfsprekend nodig.
Eigenschappen die de zoekresultaten beïnvloeden, moeten wel passend
worden meegenomen.

Voor de aansturing noemt de opdracht een script en een API, met Python
als uitgangspunt; andere oplossingen zijn bespreekbaar. Een specifiek
platform is niet voorgeschreven: de keuze moet worden onderzocht en
onderbouwd. De opdracht vraagt om prototypes en het kennismakingsgesprek
bevestigt de richting van een werkend prototype en een demonstratie.
Concrete eisen aan snelheid, hardware en de api zijn niet gesteld maar
mogen door de projectgroep worden vastgesteld.

                                                                        4

------------------------------------------------------------------------

```{=html}
<!-- Pagina 5 -->
```
2.  Welke (open source) platformen en world generators zijn beschikbaar,
    en wat zijn hun mogelijkheden en beperkingen voor het simuleren van
    samenwerkende drones? Voor het simuleren van samenwerkende drones
    zijn verschillende platformen beschikbaar. Deze verschillen in hun
    ondersteuning voor dronebesturing, natuurkundige simulaties,
    geografische gegevens en visualisatie. Sommige platformen zijn
    gericht op robotica en technische experimenten, terwijl andere
    vooral geschikt zijn voor het bouwen van interactieve 3D-omgevingen.
    2.1 Unity

Type: 3D-engine en interactieve simulatieomgeving

Licentie: propriëtair; een gratis versie is onder voorwaarden
beschikbaar.

Unity is een ontwikkelomgeving voor interactieve 2D- en 3D-toepassingen.
De engine ondersteunt objecten, scripts, botsingsdetectie en
natuurkundige simulaties. Hierdoor kan een virtuele omgeving worden
gemaakt waarin drones, gebouwen, obstakels en slachtoffers worden
weergegeven.

Voor een dronesimulatie kunnen drones als afzonderlijke objecten worden
aangemaakt. Met scripts kunnen hun posities, vliegroutes en bewegingen
worden bijgehouden. Ook kan een gebruikersinterface worden ontwikkeld
die bijvoorbeeld laat zien welk deel van het rampgebied is onderzocht en
hoeveel slachtoffers zijn gevonden.

Unity bevat echter niet standaard een volledig systeem voor autonome
dronebesturing of samenwerking tussen drones. Daarvoor is een
aanvullende simulator of eigen software nodig.

Pluspunten

    •  Veel vrijheid bij het bouwen van een interactieve 3D-omgeving.

    •  Geschikt voor het visueel presenteren van algoritmes en meetresultaten.

    •  Ondersteunt scripts, objectinteractie en natuurkundige simulaties.

    •  Kan worden uitgebreid met geografische gegevens via Cesium.

    •  Unity Personal is gratis beschikbaar onder bepaalde voorwaarden.

Minpunten

    •  Unity is niet open source.

                                                                        5

------------------------------------------------------------------------

```{=html}
<!-- Pagina 6 -->
```
• Dronebesturing en samenwerking tussen drones zijn niet standaard
volledig beschikbaar.

    •  Realistische terreinen, gebouwen en schade moeten worden geïmporteerd of zelf
      worden gemaakt.

    •   Integratie met een externe dronesimulator kan extra ontwikkelwerk vereisen.

Unity is daarmee vooral geschikt voor de visuele presentatie en de
besturing van de simulatieomgeving. Voor realistische dronesimulatie is
aanvullende software nodig (Unity Technologies, z.d.).

2.2 Unreal Engine

Type: 3D-engine en simulatieomgeving

Licentie: propriëtair, met toegang tot broncode onder de voorwaarden van
Epic Games.

Unreal Engine is, net als Unity, een engine voor interactieve
3D-omgevingen. De engine is geschikt voor gedetailleerde omgevingen met
realistische belichting, materialen en objecten. Daarnaast is Unreal
Engine de oorspronkelijke engine waarop AirSim is ontwikkeld.

Pluspunten

    •  Geschikt voor realistische 3D-weergaven van gebouwen, terrein en rampgebieden.

    •   Sluit rechtstreeks aan op de oorspronkelijke implementatie van AirSim.

    •  Ondersteunt eigen scripts en externe integraties.

    •  Geschikt voor demonstraties waarbij visuele kwaliteit belangrijk is.

Minpunten

    •  Unreal Engine is niet volledig open source.

    •  De ontwikkelomgeving kan relatief complex zijn.

    •  Gedetailleerde omgevingen kunnen veel rekenkracht vereisen.

    •  Zoekalgoritmes en samenwerking tussen drones moeten afzonderlijk worden
      ontwikkeld of geïntegreerd.



                                                                        6

------------------------------------------------------------------------

```{=html}
<!-- Pagina 7 -->
```
Unreal Engine is vooral geschikt wanneer realistische beelden en de
integratie met AirSim belangrijk zijn. Het biedt daarmee een alternatief
voor Unity, maar vereist eveneens aanvullende logica voor het testen van
de drone-algoritmes (Epic Games, z.d.; Microsoft, z.d.).

2.3 Cesium

Type: geografisch visualisatieplatform en 3D-geodata-integratie

Licentie: de Cesium for Unity-plugin is open source onder Apache 2.0.

Cesium is een platform voor het weergeven van geografische gegevens in
3D. Het kan worden geïntegreerd met Unity en Unreal Engine om bestaande
terreinen, gebouwen en geografische locaties in een simulatie te
gebruiken.

Pluspunten

    •  Ondersteunt geografisch correcte terreinen en locaties.

    •  Kan bestaande 3D-gebouwen en andere geografische gegevens weergeven.

    •  De plugin voor Unity is open source onder Apache 2.0.

    •  Geschikt om een rampgebied op een bestaande geografische locatie te simuleren.

Minpunten

    •  Cesium is geen zelfstandige dronesimulator.

    •  Het genereert niet automatisch een vliegtuigwrak, schade of slachtoffers.

    •  De kwaliteit en beschikbaarheid van geografische gegevens zijn afhankelijk van de
       gebruikte gegevensbron.

    •  Sommige datasets en cloudservices kunnen kosten of gebruiksvoorwaarden
      hebben.

Cesium is daarom vooral geschikt als aanvulling op een simulatie-engine.
Het levert de geografische omgeving, maar de drones, zoekstrategieën en
rampobjecten moeten door andere componenten worden verzorgd (Cesium,
z.d.-a, z.d.-b).

                                                                        7

------------------------------------------------------------------------

```{=html}
<!-- Pagina 8 -->
```
2.4 AirSim

Type: drone- en autonome-voertuigensimulator

Licentie: open source onder MIT.

AirSim is een open-source simulator voor autonome voertuigen, waaronder
drones. De software biedt programmeerbare besturing en toegang tot
gegevens zoals camerabeelden en de toestand van een voertuig.

Pluspunten

    •  Open source onder de MIT-licentie.

    •  Ondersteunt programmeerbare dronebesturing.

    •  Biedt toegang tot camerabeelden en andere sensorgegevens.

    •  Geschikt voor experimenten met autonome besturing en computer vision.

    •  Kan worden gebruikt in scenario's met meerdere drones, afhankelijk van de gekozen
      implementatie.

Minpunten

    •  De oorspronkelijke implementatie is gericht op Unreal Engine.

    •  De Unity-implementatie is experimenteel en kan beperkingen hebben.

    •  Samenwerking, taakverdeling en zoekstrategieën moeten zelf worden toegevoegd.

    •   Compatibiliteit en onderhoud van de gebruikte versie moeten vooraf worden
      gecontroleerd.

AirSim is vooral geschikt voor het technische gedeelte van een
dronesimulatie. De beschikbare sensorgegevens kunnen bijvoorbeeld worden
gebruikt om te onderzoeken hoe een algoritme een gebied doorzoekt of
mogelijke slachtoffers herkent (Microsoft, z.d.).

                                                                        8

------------------------------------------------------------------------

```{=html}
<!-- Pagina 9 -->
```
2.5 Gazebo

Type: open-source robotsimulator

Licentie: open source; controleer de licenties van gebruikte componenten
en modellen afzonderlijk.

Gazebo is een open-source robotsimulator die wordt gebruikt voor het
testen van robotica, sensoren en autonome systemen. Het ondersteunt
natuurkundige simulaties en kan worden gekoppeld aan ROS 2 en
vluchtcontrollers zoals PX4.

Pluspunten

    •  Open-sourcebasis voor technische simulaties.

    •  Ondersteunt sensoren zoals camera's en lidar.

    •  Geschikt voor meerdere robots en drones.

    •  Ondersteunt eigen werelden, objecten en obstakels via onder andere SDF.

    •  Biedt mogelijkheden om algoritmes onder gecontroleerde omstandigheden te
       testen.

Minpunten

    •  De standaardvisualisatie is minder gericht op publieksgerichte demonstraties dan
     een speciaal ingerichte Unity- of Unreal-omgeving.

    •  Het gebruik van ROS 2, PX4 en SDF kan extra technische kennis vereisen.

    •  Geografisch realistische omgevingen moeten worden geïmporteerd of uitgebreid.

    •  Een gebruiksvriendelijke interface voor belanghebbenden vraagt om aanvullende
       ontwikkeling.

Gazebo is vooral geschikt wanneer de nadruk ligt op technische
validatie, sensoren en reproduceerbare experimenten. Voor een visueel
overtuigende demonstratie kan een aanvullende visualisatielaag nodig
zijn (Gazebo, z.d.; PX4, z.d.).

                                                                        9

------------------------------------------------------------------------

```{=html}
<!-- Pagina 10 -->
```
2.6 Blender

Type: 3D-modelleringsprogramma

Licentie: open source.

Blender is een open-sourceprogramma voor het maken en bewerken van
3D-modellen. Het is geen dronesimulator, maar kan worden gebruikt om
onderdelen van een rampgebied te ontwerpen, zoals een vliegtuigwrak,
gebouwen, puin en andere obstakels.

Pluspunten

    •  Open source en gratis te gebruiken.

    •  Geschikt voor het maken van eigen 3D-modellen.

    •  Biedt mogelijkheden voor procedurele generatie van objecten.

    •  Modellen kunnen worden geëxporteerd naar Unity, Unreal Engine en andere 3D-
      omgevingen.

Minpunten

    •  Simuleert niet zelfstandig de besturing of samenwerking van drones.

    •  Het maken van gedetailleerde modellen kan tijd kosten.

    •  Het importeren van modellen in een simulatie kan aanpassingen aan schaal,
      materialen en botsingsmodellen vereisen.

Blender kan daarmee een aanvullende tool zijn voor het bouwen van de
virtuele wereld, niet een vervanging voor een drone- of robotsimulator
(Blender Foundation, z.d.).

                                                                      10

------------------------------------------------------------------------

```{=html}
<!-- Pagina 11 -->
```
2.7 Vergelijking van de platformen

Platform Drone- en World generation Visualisatie Open robotsimulatie
source

      Unity  Via aanvullende        Eigen werelden en   Sterk          Nee
            software en eigen      modellen
           code

    Unreal  Via AirSim en eigen     Eigen werelden en   Sterk          Nee
    Engine  code                 modellen

Cesium Geen zelfstandige Geografische Sterk in Plugin dronesimulatie
gegevens geografische voor context Unity: ja

    AirSim  Dronebesturing en      Afhankelijk van de   Afhankelijk van    Ja
            sensorgegevens       engine            de engine

Gazebo Robotica, sensoren en Eigen werelden en Vooral technisch Ja
meerdere voertuigen modellen gericht

Blender Geen dronesimulatie 3D-modellen en Sterk voor Ja procedurele
modellen en objecten renders

De vergelijking laat zien dat geen van deze programma's zelfstandig alle
benodigde onderdelen levert. Een complete simulatie vraagt om een
combinatie van een omgevingsengine, dronebesturing, geografische of
zelfgemaakte wereldgegevens en eigen logica voor de zoekalgoritmes.

                                                                      11

------------------------------------------------------------------------

```{=html}
<!-- Pagina 12 -->
```
3.  Welk platform of welke combinatie (bijvoorbeeld Cesium met Gazebo,
    of Unity met AirSim) past het best bij de eisen, en waarom? Om de
    meest geschikte combinatie te bepalen, moeten de platformen worden
    beoordeeld op de mogelijkheid om samenwerkende drones te simuleren,
    een rampgebied op te bouwen, algoritmes te testen en resultaten
    begrijpelijk te presenteren. Daarbij is het belangrijk dat de
    simulatie reproduceerbaar is, zodat verschillende algoritmes en
    aantallen drones onder dezelfde omstandigheden kunnen worden
    vergeleken. 3.1 Unity + AirSim + Cesium

Deze combinatie bestaat uit drie onderdelen met verschillende functies.
Unity verzorgt de interactieve omgeving en presentatie, Cesium levert
geografische gegevens en AirSim verzorgt de dronebesturing en
sensorgegevens.

Voordelen

    •  Unity biedt veel vrijheid om de simulatie en de presentatie aan te passen.

    •  Cesium maakt het mogelijk om bestaande terreinen en gebouwen te gebruiken.

    •  AirSim biedt programmeerbare dronebesturing en toegang tot sensorgegevens.

    •  De combinatie kan worden uitgebreid met eigen zoekalgoritmes,
       slachtofferregistratie en meetgegevens.

Nadelen

    •  Unity is niet volledig open source.

    •  De Unity-implementatie van AirSim is experimenteel, waardoor compatibiliteit een
       risico vormt.

    •  Het koppelen van de drie onderdelen kan extra ontwikkelwerk vereisen.

    •  Het simuleren van slachtoffers, schade, taakverdeling en zoekstrategieën moet
      grotendeels zelf worden ontwikkeld.

Deze combinatie sluit goed aan op de behoefte aan een interactieve
demonstratie. De technische haalbaarheid hangt echter af van de werking
van de AirSim-integratie met Unity.

                                                                      12

------------------------------------------------------------------------

```{=html}
<!-- Pagina 13 -->
```
3.2 Unreal Engine + AirSim + Cesium

Deze combinatie heeft grotendeels dezelfde functies, maar Unreal Engine
sluit beter aan op de oorspronkelijke implementatie van AirSim.

Voordelen

    •  AirSim is oorspronkelijk voor Unreal Engine ontwikkeld.

    •  Cesium kan geografische gegevens toevoegen.

    •  De omgeving kan worden gebruikt voor zowel technische experimenten als visuele
      demonstraties.

    •   Er is minder afhankelijkheid van de experimentele Unity-integratie van AirSim.

Nadelen

    •  Unreal Engine is niet volledig open source.

    •  De ontwikkelomgeving kan relatief complex zijn.

    •  Eigen algoritmes, slachtofferregistratie en meetmethoden moeten nog steeds
      worden toegevoegd.

Deze combinatie is een logisch alternatief wanneer AirSim centraal staat
en de betrouwbaarheid van de integratie belangrijker is dan de voorkeur
voor Unity.

                                                                      13

------------------------------------------------------------------------

```{=html}
<!-- Pagina 14 -->
```
3.3 Vergelijking van de combinaties

De onderstaande beoordeling is een kwalitatieve inschatting op basis van
de officiële documentatie. Er zijn geen prestatietests uitgevoerd
waarmee de combinaties objectief op snelheid of nauwkeurigheid zijn
gerangschikt.

Eis Unity + AirSim + Cesium Unreal + AirSim + Cesium

            Interactieve  Sterk                       Sterk
            presentatie

       Dronebesturing  Integratie valideren           Sluit aan op oorspronkelijke
                                                   AirSim

         Geografische  Ja                           Ja
            omgeving

        Open source  Gedeeltelijk                 Gedeeltelijk

      Eigen algoritmes  Geschikt na integratie      Geschikt na integratie
                testen

     Belangrijkste risico  AirSim-Unity-              Complexiteit
                           compatibiliteit

3.4 Aanbeveling

Unity + AirSim + Cesium is een geschikte kandidaat wanneer een
interactieve en begrijpelijke demonstratie centraal staat. Unity biedt
de vrijheid om de werking van de drone-algoritmes visueel te
presenteren, Cesium levert geografische context en AirSim biedt
mogelijkheden voor dronebesturing en sensorgegevens.

De belangrijkste beperking is dat de Unity-integratie van AirSim
experimenteel is. Daarom kan op basis van de documentatie nog niet
worden geconcludeerd dat deze combinatie de beste technische oplossing
is. Wanneer betrouwbare integratie met AirSim belangrijker is dan de
keuze voor Unity, is Unreal Engine + AirSim + Cesium een logisch
alternatief.

De uiteindelijke keuze moet worden gecontroleerd met een klein prototype
waarin eerst één en vervolgens meerdere drones een gebied doorzoeken.
Door de gebiedsdekking, zoektijd, het aantal gevonden slachtoffers en de
overlap tussen drones te meten, kan worden vastgesteld welke combinatie
het beste aan de eisen voldoet.

                                                                      14

------------------------------------------------------------------------

```{=html}
<!-- Pagina 15 -->
```
4.  Hoe kan het scenario Plane crash in de simulatie worden nagebouwd?

5.  VeldZicht

Het Plane Crash-scenario zou binnen VeldZicht nagebouwd kunnen worden
door gebruik te maken van de bestaande mogelijkheden voor het instellen
van een simulatieomgeving en het genereren van slachtoffers. Als basis
kan een fictieve woonwijk worden gebruikt met gebouwen, wegen en een
centraal gelegen vliegtuigwrak. Rondom het wrak kunnen verschillende
brokstukken worden geplaatst om de gevolgen van de crash realistischer
weer te geven. Daarnaast kan de simulatie worden gevuld met een groot
aantal fictieve slachtoffers, waarbij een deel rondom het wrak wordt
geplaatst en de rest verspreid over het zoekgebied.

Vervolgens kunnen meerdere drones vanaf een gezamenlijke basis worden
ingezet om het gebied te doorzoeken. VeldZicht biedt hiervoor
verschillende zoekstrategieën, waarbij drones bijvoorbeeld vaste
zoekbanen kunnen volgen of onderling zoekgebieden kunnen verdelen. Met
behulp van de verschillende sensoren kunnen mogelijke slachtoffers
worden waargenomen en geregistreerd. Ook kunnen omstandigheden zoals
rook, wind, zichtafstand en accuverbruik worden aangepast. Hierdoor kan
onderzocht worden hoeveel slachtoffers de drones vinden, hoe lang de
zoektocht duurt en welke zoekstrategie het meest effectief is.

2.  Unreal Engine + Cesium + AirSim

Met Unreal Engine, Cesium en AirSim zou het Plane Crash-scenario
opgebouwd kunnen worden door Cesium te gebruiken voor het creëren van
een realistische geografische omgeving. Hiermee kan bijvoorbeeld een
bestaand gebied worden ingeladen met terrein, wegen en gebouwen. Binnen
Unreal Engine kunnen vervolgens aanvullende objecten worden geplaatst,
zoals een neergestort vliegtuig, brokstukken, brandhaarden en mogelijke
slachtoffers. Hierdoor ontstaat een realistische omgeving waarin de
gevolgen van een vliegtuigcrash nagebootst kunnen worden.

AirSim zou vervolgens gebruikt kunnen worden om de drones daadwerkelijk
te laten vliegen en hun gedrag te simuleren. Via de beschikbare API's
kunnen drones handmatig of automatisch worden bestuurd en kunnen
gegevens zoals hun positie, vlieghoogte en camerabeelden worden
uitgelezen. Op basis hiervan kan een zoekalgoritme worden toegepast dat
het gebied systematisch verkent en mogelijke slachtoffers probeert te 15

------------------------------------------------------------------------

```{=html}
<!-- Pagina 16 -->
```
identificeren. Door meerdere drones in te zetten en verschillende
vliegroutes en instellingen te testen, kan worden onderzocht hoe snel en
effectief het gebied in kaart gebracht kan worden.

                                                                      16

------------------------------------------------------------------------

```{=html}
<!-- Pagina 17 -->
```
5.  Op welke manier maak je het gedrag van de drones en de effecten van
    het algoritme zichtbaar en uitlegbaar voor niet- wetenschappers? Om
    het gedrag van de drones en de effecten van de algoritmes
    begrijpelijk te maken voor belanghebbenden die geen
    wetenschappelijke of technische achtergrond hebben, willen wij
    gebruikmaken van een verslag waarin de resultaten van verschillende
    simulaties met elkaar worden vergeleken. Hierbij worden de
    belangrijkste metingen en waarnemingen uit de simulaties
    overzichtelijk naast elkaar gezet. Op deze manier wordt inzichtelijk
    wat de drones tijdens een missie hebben gedaan en welke invloed het
    gebruikte algoritme heeft gehad op het eindresultaat.

In de vergelijking worden verschillende meetpunten meegenomen, zoals het
aantal gevonden slachtoffers, de tijd tot de eerste vondst, het
percentage van het terrein dat in kaart is gebracht, het energieverbruik
en de totale missietijd. Door deze gegevens naast elkaar te plaatsen,
kunnen de verschillen tussen bijvoorbeeld een algoritme met vaste
zoekbanen en een algoritme met dynamische taakverdeling duidelijk worden
gemaakt

Naast de meetresultaten worden ook de waarnemingen uit de simulatie
meegenomen. Hierbij kan bijvoorbeeld worden gekeken naar de manier
waarop drones hun zoekgebied verdelen, hoe ze op nieuwe informatie
reageren en of ze hun taken tijdens de missie aanpassen. Dit helpt om
niet alleen te laten zien wat de resultaten zijn, maar ook hoe het
algoritme tot deze resultaten komt. Een voorbeeld hiervan is de
vergelijking tussen de twee algoritmes in de bovenstaande tabel. De
dynamische taakverdeling heeft één extra vondst opgeleverd, terwijl de
afgelegde afstand ongeveer 1.911 meter lager ligt. Ook is de missietijd
met 18 seconden afgenomen.

                                                                      17

------------------------------------------------------------------------

```{=html}
<!-- Pagina 18 -->
```
Hiermee wordt voor belanghebbenden duidelijk dat de manier waarop drones
hun taken verdelen invloed kan hebben op de efficiëntie van een
zoekmissie. Door de resultaten op deze manier te presenteren, hoeft een
belanghebbende niet zelf de technische werking van het algoritme te
begrijpen om de meerwaarde ervan te kunnen beoordelen. De metingen en
waarnemingen maken de verschillen tussen de algoritmes concreet en
inzichtelijk. Het verslag vormt daarmee een middel om de werking,
effecten en mogelijke voordelen van de drone-algoritmes van het DSCE op
een begrijpelijke manier te demonstreren en met elkaar te vergelijken.
Het is hierbij wel belangrijk dat de resultaten afkomstig zijn uit
vergelijkbare simulaties, zodat de verschillen zo eerlijk mogelijk
beoordeeld kunnen worden. Daarnaast moeten de meetpunten in
begrijpelijke taal worden toegelicht, zodat duidelijk is wat iedere
meting betekent en waarom deze relevant is voor de opdrachtgever. Zoals
er uitgelegd staat in de afbeelding hieronder.

Conclusie

Dus al met al het gedrag van de drones en de effecten van de algoritmes
kunnen voor niet- wetenschappelijke belanghebbenden inzichtelijk worden
gemaakt door de resultaten en waarnemingen van verschillende simulaties
overzichtelijk in een verslag met elkaar te vergelijken. Door
meetgegevens zoals het aantal vondsten, de missietijd, het
energieverbruik en de afgelegde afstand naast elkaar te zetten, worden
de verschillen en mogelijke voordelen van de algoritmes duidelijk. Door
deze cijfers te combineren met waarnemingen van het gedrag van de
drones, wordt niet alleen zichtbaar welk algoritme het beste presteert,
maar ook waarom dit het geval is. Op deze manier kunnen belanghebbenden
zonder technische achtergrond de werking, effecten en meerwaarde van de
drone-algoritmes van het DSCE op een begrijpelijke manier beoordelen.

                                                                      18

------------------------------------------------------------------------

```{=html}
<!-- Pagina 19 -->
```
6.  Welke extra scenario's, variabelen of slimme objecten maken de
    simulatie het meest waardevol om algoritmes te testen en te
    vergelijken? Om de drone-algoritmes van het DSCE zo goed mogelijk te
    kunnen testen en vergelijken, is het belangrijk dat de simulatie
    meerdere situaties kan nabootsen. Op dit moment wordt er gewerkt aan
    een scenario waarin een vliegtuig is neergestort en de drones het
    gebied moeten doorzoeken op zoek naar slachtoffers. Dit is een goed
    basisscenario om de zoekcapaciteiten van verschillende algoritmes te
    testen. Om de simulatie uiteindelijk breder inzetbaar en
    waardevoller te maken, willen we daarnaast meerdere scenario's en
    extra variabelen toevoegen.

Extra scenario's

Naast het bestaande vliegtuigcrashscenario zien wij twee scenario's die
een goede toevoeging kunnen zijn aan de simulatie.

1.  Oorlogsgebied

Een tweede scenario dat we willen onderzoeken is een oorlogsgebied
waarin drones worden ingezet om gewonde personen te vinden. Hierbij
kunnen we bijvoorbeeld een gebied simuleren waarin gebouwen beschadigd
zijn, wegen geblokkeerd zijn en verschillende personen verspreid over
het terrein liggen. De drones moeten het gebied systematisch doorzoeken
en de gevonden gewonden registreren.

Dit scenario voegt verschillende uitdagingen toe ten opzichte van het
vliegtuigcrashscenario. Zo kunnen gebouwen en puin het zicht van de
drones belemmeren en kunnen er gebieden ontstaan die moeilijk bereikbaar
zijn. Hierdoor kunnen we onderzoeken hoe goed verschillende algoritmes
omgaan met obstakels en een minder overzichtelijk zoekgebied.

2.  Scenario met bewegende objecten

Een derde scenario is een situatie waarin bewegende objecten door het
zoekgebied gaan. Hierbij willen we een soort kat-en-muisspel simuleren
tussen de drones en bewegende objecten. Het doel is om te onderzoeken
hoe goed de drones bewegende objecten kunnen waarnemen, herkennen en
blijven volgen binnen de simulatie.

Dit scenario kan worden gebruikt om te testen hoe algoritmes omgaan met
veranderingen in het zoekgebied. In plaats van alleen vaste locaties te
doorzoeken, moeten de drones rekening houden met objecten die zich
verplaatsen. Voor een veilige en neutrale test kunnen deze objecten
worden weergegeven als onbekende bewegende personen of

                                                                      19

------------------------------------------------------------------------

```{=html}
<!-- Pagina 20 -->
```
objecten, waarbij de nadruk ligt op waarneming, herkenning en het
registreren van waarnemingen.

Mogelijke nieuwe variabelen

Er zijn daarnaast een aantal variabelen die een goede aanvulling kunnen
zijn:

Nieuwe variabele Waarom is dit een goede toevoeging?
Detectienauwkeurigheid Meet hoe vaak een drone daadwerkelijk een persoon
of object correct herkent. Gemiste vondsten Houdt bij hoeveel aanwezige
personen of objecten niet zijn gevonden. Foutieve vondsten Meet hoe vaak
een drone iets als een persoon of object herkent terwijl dit niet het
geval is. Detectieafstand Meet vanaf welke afstand een drone een persoon
of object kan herkennen. Batterijreserve Meet hoeveel energie een drone
nog over heeft wanneer deze terugkeert.

Vooral detectienauwkeurigheid en gemiste vondsten zijn interessante
toevoegingen. Het aantal vondsten alleen vertelt namelijk niet het hele
verhaal. Een algoritme kan bijvoorbeeld veel vondsten opleveren, maar
tegelijkertijd ook veel personen missen. Door deze extra metingen toe te
voegen, ontstaat een beter beeld van de daadwerkelijke prestaties.

Slimme objecten en omgevingsfactoren

Naast de scenario's en meetvariabelen kunnen ook slimme objecten worden
toegevoegd aan de simulatie. Dit zijn objecten die bepaalde
eigenschappen of gedragingen hebben en daardoor invloed kunnen hebben op
de drones en hun algoritmes.

                                                                      20

------------------------------------------------------------------------

```{=html}
<!-- Pagina 21 -->
```
Een aantal interessante toevoegingen zijn:

Slim object Functie binnen de Meerwaarde voor het testen simulatie
Bewegende personen Personen die Testen hoe drones omgaan met zelfstandig
door het bewegende waarnemingen. gebied bewegen. Communicatiezones
Gebieden waarin de Testen hoe de samenwerking tussen verbinding tussen
drones wordt beïnvloed door drones en de communicatieproblemen. centrale
besturing minder goed werkt. Weersomstandigheden Bijvoorbeeld wind,
Testen hoeveel invloed externe regen en mist. omstandigheden hebben op
de vliegprestaties en waarnemingen.

Deze objecten maken het mogelijk om de simulatie realistischer te maken.
In plaats van een volledig open terrein waarin drones zonder problemen
kunnen vliegen, kunnen we situaties creëren waarin de drones
daadwerkelijk moeten omgaan met verschillende uitdagingen.

Conclusie

Om de simulatieomgeving zo waardevol mogelijk te maken voor het testen
en vergelijken van drone-algoritmes, is het belangrijk om naast het
bestaande vliegtuigcrashscenario ook andere scenario's toe te voegen,
zoals een oorlogsgebied en een scenario met bewegende objecten.
Daarnaast kunnen slimme objecten zoals bewegende personen en
weersomstandigheden de simulatie realistischer en uitdagender maken. De
bestaande meetvariabelen geven al inzicht in onder andere de missietijd,
afgelegde afstand en het energieverbruik. Door deze uit te breiden met
bijvoorbeeld detectienauwkeurigheid, gemiste vondsten en foutieve
vondsten, kunnen de prestaties van verschillende algoritmes beter worden
beoordeeld. De combinatie van meerdere scenario's, extra meetvariabelen
en slimme objecten zorgt ervoor dat de simulatie niet alleen de
efficiëntie van algoritmes kan vergelijken, maar ook inzicht geeft in
hoe goed deze functioneren onder verschillende omstandigheden.

                                                                      21

------------------------------------------------------------------------

```{=html}
<!-- Pagina 22 -->
```
7.  Welke ethische en maatschappelijke aandachtspunten horen bij een
    simulatie voor militaire en/of ramp besluitvormingsondersteuning?
    Een simulatie lijkt op het eerste gezicht neutraal: er vliegen geen
    echte drones en er raakt niemand gewond. Toch heeft deze simulatie
    een duidelijk doel. Volgens het DSCE is de simulator vooral bedoeld
    om te laten zien wat een algoritme doet en wat het oplevert, onder
    meer richting Defensie, omdat beelden mensen meer aanspreken dan
    getallen (Samenvatting kennismakingsgesprek DSCE, 2026). Wat de
    simulatie wel en niet laat zien, kan daardoor meebepalen of en hoe
    een algoritme later wordt ingezet. De ethische vraag ligt dus niet
    alleen bij het algoritme zelf, maar ook bij de manier waarop het
    wordt gepresenteerd.

Deze deelvraag is beantwoord met literatuuronderzoek naar wet- en
regelgeving, ethische richtlijnen en wetenschappelijke literatuur over
menselijke controle en automatisering, aangevuld met de informatie uit
het kennismakingsgesprek met het DSCE. Na de kaders (7.1) volgen zeven
aandachtspunten (7.2 tot en met 7.8). Per punt staat wat het inhoudt,
waarom het voor dit project relevant is en welke maatregelen het
projectteam kan nemen.

7.1 Kaders

De Europese AI-verordening is niet van toepassing op AI-systemen die
uitsluitend voor militaire, defensie- of nationale-veiligheidsdoeleinden
worden gebruikt (Verordening (EU) 2024/1689, art. 2 lid 3). Daarnaast
geldt de verordening niet voor onderzoek, testen en ontwikkeling van
AI-systemen zolang die nog niet in de handel zijn gebracht of in gebruik
zijn genomen (art. 2 lid 8). Het prototype van dit project valt daardoor
buiten de verordening.

Voor de toekomst ligt dat anders. De uitzondering voor defensie is smal:
wordt een systeem dat voor defensie is ontwikkeld later, tijdelijk of
blijvend, voor civiele of humanitaire doelen ingezet, dan valt het
alsnog onder de verordening (overweging 24). Bepalend is daarbij
waarvoor het systeem wordt gebruikt, niet welk scenario wordt
gesimuleerd. Als hulpdiensten of veiligheidsregio's een zoekalgoritme
als dit later echt gaan gebruiken om de inzet van hulpverlening te
sturen of te prioriteren, kan het zelfs als AI-systeem met een hoog
risico worden aangemerkt (Bijlage III, punt 5, onder d). Dat is een
reden om de aandachtspunten in dit hoofdstuk nu al serieus te nemen.

                                                                      22

------------------------------------------------------------------------

```{=html}
<!-- Pagina 23 -->
```
Omdat de AI-verordening op dit moment niet van toepassing is, gebruikt
dit hoofdstuk de volgende kaders:

• De Ethics Guidelines for Trustworthy AI van de High-Level Expert Group
on AI van de Europese Commissie (2019), met zeven vereisten, waaronder
menselijk toezicht, technische robuustheid, transparantie en
verantwoordingsplicht. • Het begrip betekenisvolle menselijke controle
uit de adviezen van de AIV en de CAVV over autonome wapensystemen (AIV &
CAVV, 2015, 2021). Deze adviezen gaan over wapens, niet over
hulpverlening. Dit hoofdstuk leent alleen het begrip, omdat Defensie het
ook breder toepast op het gebruik van AI (Ministerie van Defensie,
2023a). • De Defensiestrategie Data Science en AI 2023-2027, waarin
betekenisvolle menselijke controle en verantwoord gebruik worden genoemd
(Ministerie van Defensie, 2023a). • De Call to Action over verantwoord
gebruik van AI in het militaire domein, aangenomen tijdens de REAIM-top
in Den Haag in februari 2023 (Ministerie van Defensie, 2023b).

7.2 Dual use

Dual use betekent dat een technologie zowel voor civiele als voor
militaire doelen bruikbaar is. De technieken waar deze simulatie om
draait, zoals gebiedsdekking, taakverdeling tussen drones en het
herkennen van objecten, zijn even bruikbaar voor het zoeken naar
slachtoffers als voor militaire verkenning of het selecteren van doelen.

Waarom relevant voor dit project

Het DSCE is een initiatief van het Ministerie van Defensie en ontwikkelt
algoritmes voor tactische besluitvormingsondersteuning. Een
simulatieomgeving maakt het sneller en goedkoper om zulke algoritmes te
ontwikkelen en te testen. Het projectteam levert dus een bijdrage aan
een ontwikkeling waarvan de uiteindelijke inzet buiten zijn invloed
ligt. Tijdens de kennismaking is nog niet besproken waar het DSCE zelf
de grens legt.

Maatregelen

• De scope van het project expliciet beperken tot zoek- en
reddingsscenario's en dat vastleggen in de documentatie. • Met het DSCE
bespreken waar voor hen de grens ligt en hoe zij daarmee omgaan, en de
uitkomst vastleggen.

                                                                      23

------------------------------------------------------------------------

```{=html}
<!-- Pagina 24 -->
```
• Geen functies bouwen die alleen zinvol zijn voor offensieve inzet,
zoals het volgen of aanvallen van doelen.

Dual use is niet volledig uit te sluiten. Het projectteam kan wel
transparant zijn over de bedoelde toepassing en de grenzen daarvan.

7.3 Overtuigen of eerlijk laten zien

Een overtuigende 3D-demo wekt snel de indruk dat een algoritme
realistisch is getest. In deze simulatie worden drones echter
vereenvoudigd weergegeven, het algoritme van het DSCE wordt in eerste
instantie nagebootst en factoren zoals wind en vliegdynamica worden
bewust weggelaten (Samenvatting kennismakingsgesprek DSCE, 2026).

Waarom relevant voor dit project

De simulatie is bedoeld om belanghebbenden te overtuigen. Daardoor
ontstaat de verleiding om vooral de runs te tonen die goed gaan. Een
mooie demo kan dan meer vertrouwen wekken dan het algoritme verdient.
Dit raakt aan de vereisten transparantie en verantwoordingsplicht uit de
Ethics Guidelines for Trustworthy AI (High-Level Expert Group on AI,
2019): wie een demo maakt, is er ook verantwoordelijk voor dat die geen
vertekend beeld geeft.

Maatregelen

• In beeld een vaste melding tonen dat het een vereenvoudigde simulatie
is. • Een overzicht van aannames en beperkingen meeleveren bij elke
demo. • Ook runs tonen waarin het algoritme slechter presteert,
bijvoorbeeld bij uitval van drones of verlies van verbinding. •
Resultaten altijd naast een eenvoudig basisalgoritme tonen en vaste
seeds gebruiken, zodat een vergelijking niet afhangt van één gunstige
run.

Hoe eerlijker de simulatie haar eigen beperkingen laat zien, hoe beter
belanghebbenden het algoritme kunnen beoordelen.

7.4 Automatiseringsbias en menselijke controle

Mensen hebben de neiging om beslissingsondersteunende systemen te veel
te vertrouwen. Daardoor missen ze fouten van het systeem of volgen ze
een verkeerd advies

                                                                      24

------------------------------------------------------------------------

```{=html}
<!-- Pagina 25 -->
```
op. Dit wordt automatiseringsbias genoemd en treedt zowel bij beginners
als bij ervaren gebruikers op (Parasuraman & Manzey, 2010).

Waarom relevant voor dit project

De algoritmes van het DSCE zijn bedoeld voor
besluitvormingsondersteuning. Als de simulatie het algoritme steeds
foutloos laat lijken, kan dat overmatig vertrouwen in de hand werken.
Zowel de AIV en de CAVV als de Defensiestrategie Data Science en AI
benadrukken het belang van betekenisvolle menselijke controle (AIV &
CAVV, 2021; Ministerie van Defensie, 2023a). Ook de Ethics Guidelines
for Trustworthy AI noemen menselijke autonomie en toezicht als eerste
vereiste (High-Level Expert Group on AI, 2019).

Maatregelen

• In de simulatie zichtbaar maken waar een mens beslist, bijvoorbeeld
doordat een operator een gevonden slachtoffer bevestigt. • Onzekerheid
tonen, zoals de kans dat een detectie klopt, in plaats van alleen zekere
uitkomsten. • In de uitleg bij de demo benoemen dat het algoritme
ondersteunt en niet zelf beslist.

Zo laat de simulatie niet alleen zien wat het algoritme doet, maar ook
welke rol de mens houdt.

7.5 Welke fouten tellen het zwaarst

Een zoekalgoritme kan twee soorten fouten maken: een slachtoffer missen
of een vals alarm geven. Bij zoeken en redden weegt een gemist
slachtoffer zwaarder dan een vals alarm. De keuze van meetwaarden is
daarmee ook een waardekeuze.

Waarom relevant voor dit project

In het platformonderzoek worden gebiedsdekking, zoektijd, gevonden
slachtoffers en overlap tussen drones als meetwaarden voorgesteld (zie
3.4). Een algoritme kan een hoge gebiedsdekking halen en toch
slachtoffers missen, bijvoorbeeld op plekken die slecht te zien zijn,
zoals onder puin of tussen gebouwen. Als slachtoffers op zulke plekken
stelselmatig worden gemist, krijgt niet iedereen dezelfde kans om
gevonden te worden. Dat raakt aan het vereiste van diversiteit,
non-discriminatie en rechtvaardigheid uit de Ethics Guidelines for
Trustworthy AI (High-Level Expert Group on AI, 2019).

                                                                      25

------------------------------------------------------------------------

```{=html}
<!-- Pagina 26 -->
```
Daarbij speelt nog iets. De slachtoffers in de simulatie zijn
synthetisch: het projectteam bepaalt zelf waar ze liggen. Liggen ze
vooral in open terrein, dan scoort vrijwel elk zoekalgoritme goed. De
plaatsing van de slachtoffers is daarmee net zo goed een keuze die de
uitkomst bepaalt als de keuze van meetwaarden.

Maatregelen

• Gemiste slachtoffers als aparte meetwaarde rapporteren, naast
gebiedsdekking en zoektijd. • Laten zien waar gemiste slachtoffers zich
bevinden, zodat patronen zichtbaar worden. • Met het DSCE afstemmen hoe
zwaar elke meetwaarde weegt. • De verdeling van de synthetische
slachtoffers vastleggen en realistisch maken, met een deel op moeilijk
zichtbare plekken, en die verdeling met het DSCE afstemmen.

Door meerdere meetwaarden naast elkaar te tonen, wordt voorkomen dat één
gunstig getal het beeld bepaalt.

7.6 Waardigheid van slachtoffers

Het scenario bevat 300 tot 700 slachtoffers (Samenvatting
kennismakingsgesprek DSCE, 2026). Een simulatie die in een game-engine
wordt gebouwd, loopt het risico dat een ramp als een spel aanvoelt,
bijvoorbeeld door scores of spelachtige effecten.

Waarom relevant voor dit project

De simulatie wordt getoond aan belanghebbenden en mogelijk aan publiek,
bijvoorbeeld op de Eindexpo. Daarnaast kan Cesium een bestaande locatie
laten zien. Een vliegtuigcrash in een herkenbare wijk kan voor bewoners
of nabestaanden van echte rampen confronterend zijn.

Maatregelen

• Slachtoffers sober en abstract weergeven, bijvoorbeeld als
markeringen, zonder letsel in beeld. • Geen speltaal gebruiken zoals
punten of levels, maar neutrale termen zoals gevonden slachtoffers. •
Een fictieve locatie kiezen of duidelijk vermelden dat het scenario
fictief is.

De simulatie gaat over mensen in nood. De weergave moet daar recht aan
doen.

                                                                      26

------------------------------------------------------------------------

```{=html}
<!-- Pagina 27 -->
```
7.7 Vertrouwelijkheid, openbaarheid en data

Het project wordt uitgevoerd voor een organisatie van Defensie. Niet
alle informatie is daardoor vanzelfsprekend openbaar. Tijdens de
kennismaking gaf de begeleider aan eerst te moeten navragen of het
uitgebreide scenario gedeeld mag worden (Samenvatting
kennismakingsgesprek DSCE, 2026).

Waarom relevant voor dit project

Studenten willen het resultaat gebruiken in hun portfolio en tonen op de
Eindexpo. Code kan op een openbare plek zoals GitHub terechtkomen.
Daarnaast gelden voor kaartdata van Cesium gebruiksvoorwaarden.
Persoonsgegevens worden niet gebruikt: alle slachtoffers in de simulatie
zijn synthetisch.

Maatregelen

• Vóór publicatie met het DSCE vastleggen wat openbaar mag: code,
scenario, beelden en resultaten. • Alleen het nagebootste algoritme en
synthetische data openbaar maken. • De gebruiksvoorwaarden van gebruikte
kaartdata en 3D-modellen controleren.

Heldere afspraken vooraf voorkomen dat werk achteraf niet getoond mag
worden of dat vertrouwelijke informatie onbedoeld openbaar wordt.

7.8 Bouwen met AI-codeassistenten (vibe coding)

Software wordt steeds vaker gebouwd met AI-codeassistenten. Bij vibe
coding gaat dat een stap verder: de ontwikkelaar beschrijft wat de
software moet doen, laat de AI de code schrijven en stuurt bij op het
resultaat, zonder elke regel te lezen. Andrej Karpathy, die de term in
2025 bedacht, omschreef het als programmeren waarbij je vergeet dat de
code bestaat (Karpathy, 2025). Ook een simulatieomgeving als deze kan
grotendeels op die manier worden gebouwd.

Waarom relevant voor dit project

De simulatie is het meetinstrument waarmee het algoritme wordt
beoordeeld. Zit er een fout in de code, bijvoorbeeld in de berekening
van gebiedsdekking of in wat een drone kan zien, dan kloppen de
uitkomsten niet. De demo ziet er dan nog steeds goed uit, waardoor de
fout niet opvalt. Onderzoek laat zien dat dit risico reëel is.
Programmeurs met een AI- assistent schreven vaker onveilige code dan
programmeurs zonder, en waren tegelijk vaker overtuigd dat hun code
veilig was (Perry et al., 2023). Ervaren ontwikkelaars die AI-tools

                                                                      27

------------------------------------------------------------------------

```{=html}
<!-- Pagina 28 -->
```
gebruikten, waren in een gecontroleerde studie 19 procent langzamer,
terwijl ze zelf dachten sneller te zijn (Becker et al., 2025). Dat is
dezelfde automatiseringsbias als in 7.4, maar dan bij de bouwers van de
simulatie in plaats van bij de gebruikers.

Daarnaast spelen drie risico's die specifiek zijn voor dit project:

• Veiligheid. In een benchmark van Veracode bevatte 45 procent van de
door AI gegenereerde codevoorbeelden een beveiligingsfout (Veracode,
2025). Taalmodellen verzinnen ook namen van softwarepakketten die niet
bestaan. Kwaadwillenden kunnen pakketten onder die namen registreren,
zodat wie de AI- code ongezien overneemt kwaadaardige code installeert
(Spracklen et al., 2025). Voor software die bij een organisatie van
Defensie terechtkomt, weegt dat zwaar. • Vertrouwelijkheid. Wat in een
prompt wordt geplakt, gaat naar een externe dienst, vaak buiten Europa.
Het scenario en het algoritme van het DSCE zijn mogelijk niet openbaar
(zie 7.7). Ook de Rijksoverheid staat het gebruik van generatieve AI
alleen toe na een risicoanalyse en met betrouwbare modellen (Ministerie
van Binnenlandse Zaken en Koninkrijksrelaties, 2025). •
Overdraagbaarheid en verantwoording. Na het project moeten de data
scientists van het DSCE met de simulatie verder kunnen. Code die niemand
in het team echt begrijpt, is moeilijk uit te leggen, te controleren en
over te dragen. Het projectteam blijft verantwoordelijk voor de code,
ook als een AI die heeft geschreven (High-Level Expert Group on AI,
2019).

Maatregelen

• De kernlogica, zoals de meetwaarden, de gebiedsdekking, de detectie en
de plaatsing van slachtoffers, laten lezen en begrijpen door minstens
één teamlid. • Die kernlogica testen met situaties waarvan de uitkomst
vooraf bekend is, bijvoorbeeld één drone boven een leeg veld. • Geen
vertrouwelijke informatie van het DSCE, zoals het scenario, het
algoritme of interne documenten, in AI-tools plakken, en met het DSCE
afstemmen welke tools wel gebruikt mogen worden. • Elk nieuw
softwarepakket controleren voordat het wordt geïnstalleerd: bestaat het,
wordt het onderhouden en komt het uit een bekende bron. • In de
documentatie vermelden welke delen met AI zijn gemaakt en hoe die zijn
gecontroleerd.

AI-codeassistenten maken het bouwen sneller. De verantwoordelijkheid
voor wat de simulatie laat zien, blijft bij het projectteam.

                                                                      28

------------------------------------------------------------------------

```{=html}
<!-- Pagina 29 -->
```
7.9 Overzicht

     Aandachtspunt  Risico                   Belangrijkste    Kader
                                            maatregel

          Dual use  Bijdrage aan militaire     Scope beperken  Defensiestrategie
                         inzet buiten de bedoelde   tot zoeken en        ; REAIM
                      toepassing               redden; grens
                                       met DSCE
                                            bespreken

Overtuigen of eerlijk Meer vertrouwen dan het Aannames Transparantie;
laten zien algoritme verdient tonen; ook verantwoording zwakke runs
(HLEG) tonen

Automatiseringsbia Overmatig vertrouwen in Menselijke Menselijke s
beslissingsondersteunin beslismomente autonomie en g n en toezicht
(HLEG); onzekerheid betekenisvolle zichtbaar maken menselijke controle

Welke fouten tellen Gemiste slachtoffers Gemiste Diversiteit, non-
verdwijnen in slachtoffers discriminatie en gemiddelden; gunstige apart
rechtvaardigheid plaatsing van rapporteren; (HLEG) slachtoffers
realistische plaatsing vastleggen

        Waardigheid Ramp voelt als spel       Sobere          Maatschappelijk
                                             weergave;        welzijn (HLEG)
                                                        fictieve locatie

Vertrouwelijkheid Onbedoelde publicatie Afspraken Privacy en vooraf;
datagovernance synthetische (HLEG) data

                                                                      29

------------------------------------------------------------------------

```{=html}
<!-- Pagina 30 -->
```
Bouwen met AI Onopgemerkte fouten; Kernlogica Technische (vibe coding)
lekken van informatie; reviewen en robuustheid; onveilige pakketten
testen; geen verantwoording DSCE- (HLEG) informatie in AI- tools

7.10 Conclusie

Een simulatie voor militaire en rampbesluitvormingsondersteuning is niet
neutraal. Omdat ze bedoeld is om belanghebbenden te overtuigen, ligt het
grootste risico in wat ze laat zien en weglaat. De belangrijkste
aandachtspunten zijn dual use, eerlijke presentatie,
automatiseringsbias, de keuze van meetwaarden en testdata, de
waardigheid van slachtoffers, vertrouwelijkheid en het bouwen met
AI-codeassistenten. De Europese AI- verordening is op het prototype niet
van toepassing, maar kan dat bij latere civiele inzet wel worden. Tot
die tijd zijn de Ethics Guidelines for Trustworthy AI en het principe
van betekenisvolle menselijke controle bruikbare kaders.

Voor het prototype betekent dit concreet: een vaste melding dat het om
een vereenvoudigde simulatie gaat, zichtbare aannames, gemiste
slachtoffers als aparte meetwaarde, een vastgelegde en realistische
plaatsing van slachtoffers, zichtbare menselijke beslismomenten, een
sobere weergave van slachtoffers en geteste kernlogica die het team zelf
begrijpt. Drie punten moeten nog met het DSCE worden besproken: waar de
grens van de toepassing ligt, wat er openbaar mag worden gemaakt en
welke AI-tools het team mag gebruiken. Omdat de begeleiding vanaf week
10 overgaat naar een nieuwe contactpersoon, is het verstandig deze
punten vóór die overdracht te bespreken en de afspraken schriftelijk
vast te leggen.

Bronnen deelvraag 7

AIV & CAVV. (2015). Autonome wapensystemen: De noodzaak van
betekenisvolle menselijke controle (AIV-advies nr. 97, CAVV-advies nr.
26). Adviesraad Internationale Vraagstukken.

AIV & CAVV. (2021, 3 december). Autonome wapensystemen: Het belang van
reguleren en investeren (AIV-advies nr. 119, CAVV-advies nr. 38).
Adviesraad Internationale Vraagstukken.

                                                                      30

------------------------------------------------------------------------

```{=html}
<!-- Pagina 31 -->
```
Becker, J., Rush, N., Barnes, E., & Rein, D. (2025). Measuring the
impact of early-2025 AI on experienced open-source developer
productivity \[Preprint\]. arXiv. https://arxiv.org/abs/2507.09089

High-Level Expert Group on Artificial Intelligence. (2019). Ethics
guidelines for trustworthy AI. Europese Commissie.

Karpathy, A. [@karpathy]. (2025, 2 februari). There's a new kind of
coding I call "vibe coding" \[Post\]. X. https://x.com/karpathy

                                                                      31

------------------------------------------------------------------------

```{=html}
<!-- Pagina 32 -->
```
8.  Welke van de twee simulatieomgevingen is het meest effectief in het
    demonstreren en testen van de drone-algoritmes van het DSCE: een
    AI-gegenereerd systeem of een zelf opgebouwd systeem?
9.  Techstack en technische controle

Bij het zelfgebouwde systeem met Unreal Engine, Cesium en AirSim is de
gebruikte techstack bewust door het projectteam samengesteld. De
verschillende tools zijn afzonderlijk onderzocht en gekozen op basis van
hun mogelijkheden. Unreal Engine wordt gebruikt voor het opbouwen van de
simulatieomgeving, Cesium voor het toevoegen van geografische data en
AirSim voor het simuleren en besturen van drones. Hierdoor is
duidelijker welke onderdelen verantwoordelijk zijn voor bepaalde
functionaliteiten en waar eventuele technische problemen vandaan kunnen
komen. Het team heeft daarnaast zelf invloed op de inrichting en
technische keuzes van het systeem.

Bij VeldZicht is de gebruikte techstack ook terug te vinden in de
GitHub-repository en bijbehorende documentatie. Het verschil is dat deze
technologie grotendeels door AI is gekozen en toegepast. Hoewel de code
en documentatie inzicht geven in de gebruikte onderdelen, zijn deze niet
allemaal afzonderlijk door het projectteam onderzocht en getest.
Daardoor is er minder zekerheid over de werking, beperkingen en
geschiktheid van de onderliggende technologie. Dit betekent niet
automatisch dat VeldZicht technisch slechter is, maar wel dat het team
minder controle en eigen kennis heeft over de gemaakte technische
keuzes.

Voor een project waarbij de simulatie uiteindelijk gebruikt moet worden
om nieuwe DSCE- algoritmes te testen, is het belangrijk om te begrijpen
hoe de verschillende onderdelen samenwerken. De opdracht benoemt ook
expliciet dat onderzoek naar geschikte platformen en een verantwoording
van de gemaakte keuzes onderdeel zijn van het project. Op dit onderdeel
heeft het zelfgebouwde systeem daarom een voordeel.

Score techstack en technische controle:

Prototype Score VeldZicht 3/5 Unreal Engine 5/5

                                                                      32

------------------------------------------------------------------------

```{=html}
<!-- Pagina 33 -->
```
2.  Ontwikkelsnelheid

Een groot voordeel van VeldZicht is de snelheid waarmee nieuwe
functionaliteiten kunnen worden ontwikkeld. Doordat AI een groot deel
van het programmeerwerk kan uitvoeren, kunnen meerdere iteraties en
wijzigingen per week worden doorgevoerd. Nieuwe wensen kunnen relatief
eenvoudig worden omschreven en vervolgens in de simulatie worden
verwerkt. Dit maakt het mogelijk om snel te experimenteren met
verschillende scenario's, variabelen en functionaliteiten. Ook wanneer
de opdrachtgever tijdens het project met nieuwe ideeën komt, kan hier
relatief snel op worden ingespeeld.

Bij Unreal Engine is het ontwikkelproces aanzienlijk trager. Het
opbouwen van de omgeving en het toevoegen van werkende functionaliteiten
vraagt meer technische kennis en handmatig werk. Daarnaast kost het soms
meerdere dagen om een specifieke functionaliteit goed werkend te
krijgen. Dit maakt het lastiger om snel verschillende ideeën uit te
proberen. Aanpassingen kunnen bovendien invloed hebben op andere
onderdelen van de simulatie, waardoor extra tijd nodig is om alles
opnieuw te controleren.

Omdat het project verschillende scenario's en mogelijkheden moet kunnen
demonstreren, is de mogelijkheid om snel aanpassingen te maken erg
belangrijk. De opdracht vraagt bijvoorbeeld om de simulatie uit te
breiden met meerdere scenario's, variabelen en eventueel intelligente
objecten. VeldZicht sluit door de snelle ontwikkelmogelijkheden beter
aan op deze behoefte.

Score ontwikkelsnelheid:

Prototype Score VeldZicht 5/5 Unreal Engine 1/5

                                                                      33

------------------------------------------------------------------------

```{=html}
<!-- Pagina 34 -->
```
3.  Simulatiesnelheid

Naast de snelheid waarmee de simulatie gebouwd kan worden, is ook de
snelheid waarmee simulaties uitgevoerd kunnen worden van belang. Bij
VeldZicht is het mogelijk om meerdere simulaties per seconde uit te
voeren. Hierdoor kunnen verschillende scenario's en instellingen
relatief snel achter elkaar worden getest. Dit is vooral interessant
wanneer meerdere algoritmes of zoekstrategieën met elkaar vergeleken
moeten worden. Het maakt het bijvoorbeeld mogelijk om dezelfde situatie
meerdere keren te simuleren met verschillende instellingen.

Bij Unreal Engine is de simulatiesnelheid op dit moment nog niet getest.
Het is daarom niet mogelijk om een betrouwbare uitspraak te doen over
hoeveel simulaties per seconde uitgevoerd kunnen worden. De simulatie is
vooral gericht op het visueel weergeven van een realistische omgeving.
Of deze omgeving ook snel genoeg simulaties kan uitvoeren voor
uitgebreide algoritmetests, moet nog blijken uit praktijktests.

VeldZicht heeft op basis van de huidige resultaten dus een duidelijk
voordeel. Hierbij moet wel worden opgemerkt dat de snelheid van
VeldZicht niet automatisch betekent dat de resultaten ook nauwkeuriger
of realistischer zijn. Daarvoor moeten de simulaties en gebruikte
algoritmes afzonderlijk worden gevalideerd.

Score simulatiesnelheid:

Prototype Score VeldZicht 5/5 Unreal Engine 2/5\*

De score van Unreal Engine is voorlopig. Er zijn nog geen metingen
uitgevoerd. De score geeft daarom vooral aan dat de prestaties nog niet
zijn aangetoond en niet dat Unreal daadwerkelijk langzaam is.

                                                                      34

------------------------------------------------------------------------

```{=html}
<!-- Pagina 35 -->
```
4.  Realisme

Een belangrijk voordeel van Unreal Engine is de mogelijkheid om een
realistische simulatieomgeving op te bouwen. Door de combinatie van
Unreal Engine, Cesium en AirSim kunnen geografische omgevingen,
gebouwen, terrein en vliegende drones worden weergegeven en gesimuleerd.
Hierdoor kan een scenario, zoals een vliegtuigcrash, visueel dichter bij
een echte situatie worden gebracht. Dit is vooral waardevol wanneer de
simulatie gebruikt wordt om aan belanghebbenden te laten zien hoe drones
zich in een bepaalde omgeving gedragen.

Bij VeldZicht ligt de nadruk meer op het snel uitvoeren en aanpassen van
simulaties dan op het creëren van een volledig realistische omgeving. De
omgeving en het gedrag van objecten worden grotendeels bepaald door de
regels en modellen die in de simulatie zijn verwerkt. Hierdoor is het
lastiger om dezelfde visuele en fysieke mate van realisme te bereiken
als met Unreal Engine. Ook zijn de mogelijkheden voor het toevoegen van
realistische objecten en interacties meer afhankelijk van de manier
waarop de simulatie is opgebouwd en welke beperkingen daarin zijn
verwerkt.

Voor het demonstreren van algoritmes aan belanghebbenden is realisme een
belangrijk voordeel. De opdracht benoemt namelijk dat de werking,
effecten en meerwaarde van de algoritmes begrijpelijker gemaakt moeten
worden voor een bredere groep belanghebbenden. Op dit onderdeel heeft
Unreal Engine daarom een voordeel. Dit betekent overigens niet dat een
realistische omgeving automatisch betere testresultaten oplevert:
daarvoor moeten ook de onderliggende fysica, sensoren en gegevens
voldoende overeenkomen met de werkelijkheid.

Score realisme:

Prototype Score VeldZicht 3/5 Unreal Engine 5/5

                                                                      35

------------------------------------------------------------------------

```{=html}
<!-- Pagina 36 -->
```
5.  Ontwikkelkosten

Bij Unreal Engine zijn de gebruikte tools in principe gratis te
gebruiken. Ook de overige onderdelen van de gekozen techstack zijn
open-source of gratis beschikbaar. Hierdoor zijn er weinig directe
softwarekosten verbonden aan het ontwikkelen van het prototype. Het
grootste nadeel zit echter in de benodigde ontwikkeltijd. Omdat het
bouwen en uitbreiden van de simulatie veel handmatig werk vraagt, zijn
er meer ontwikkeluren nodig. Wanneer deze uren worden omgerekend naar
personeelskosten, kan het zelfgebouwde systeem uiteindelijk behoorlijk
duur worden.

Bij VeldZicht zijn er wel kosten verbonden aan het gebruik van een
AI-abonnement. Daar staat tegenover dat de ontwikkeling aanzienlijk
sneller verloopt. Functionaliteiten kunnen relatief eenvoudig worden
toegevoegd of aangepast, waardoor minder ontwikkeluren nodig zijn. Dit
kan ervoor zorgen dat de totale ontwikkelkosten lager uitvallen dan bij
Unreal Engine, ondanks de terugkerende kosten voor het AI-abonnement.

De uiteindelijke kosten zijn afhankelijk van de hoeveelheid
functionaliteiten die ontwikkeld moeten worden, de benodigde
ontwikkeluren en de kosten van het AI-abonnement. Zonder een exacte
urenregistratie en kostenberekening kan daarom niet met zekerheid worden
vastgesteld welk systeem financieel het goedkoopst is. Op basis van de
huidige ontwikkelervaring lijkt VeldZicht wel het meest kostenefficiënt.

Score ontwikkelkosten:

Prototype Score VeldZicht 4/5 Unreal Engine 2/5

                                                                      36

------------------------------------------------------------------------

```{=html}
<!-- Pagina 37 -->
```
6.  Gewogen vergelijking

Niet ieder onderwerp is even belangrijk voor het project. Daarom is een
weging toegepast op basis van het belang van de verschillende onderdelen
voor het uiteindelijke projectdoel. De techstack weegt 30%, de
ontwikkelsnelheid 25%, de simulatiesnelheid 25%, het realisme 10% en de
ontwikkelkosten 10%.

          Onderwerp           Weging  VeldZicht  Unreal Engine

Techstack en technische controle 30% 3/5 5/5 Ontwikkelsnelheid 25% 5/5
1/5 Simulatiesnelheid 25% 5/5 2/5\* Realisme 10% 3/5 5/5 Ontwikkelkosten
10% 4/5 2/5 Gewogen eindscore 100% 4,1/5 3,0/5

De gewogen score wordt berekend door iedere score te vermenigvuldigen
met de bijbehorende weging en de uitkomsten bij elkaar op te tellen.

VeldZicht: (3 × 0,30) + (5 × 0,25) + (5 × 0,25) + (3 × 0,10) + (4 ×
0,10) = 4,1/5

Unreal Engine: (5 × 0,30) + (1 × 0,25) + (2 × 0,25) + (5 × 0,10) + (2 ×
0,10) = 3,0/5

De score voor de simulatiesnelheid van Unreal Engine is voorlopig en
gebaseerd op het ontbreken van testresultaten. Deze score kan veranderen
zodra er metingen zijn uitgevoerd.

Uit de gewogen vergelijking komt VeldZicht met een score van 4,1
tegenover 3,0 voor Unreal Engine als beste naar voren. Dit verschil komt
voornamelijk door de snelheid waarmee VeldZicht ontwikkeld en aangepast
kan worden en de hoge simulatiesnelheid. Unreal Engine scoort juist
beter op de technische controle en het realisme van de
simulatieomgeving.

                                                                      37

------------------------------------------------------------------------

```{=html}
<!-- Pagina 38 -->
```
Conclusie deelvraag 8

Op basis van de huidige ervaringen is VeldZicht de meest effectieve
simulatieomgeving voor het snel ontwikkelen, aanpassen en uitvoeren van
simulaties. Het is mogelijk om meerdere keren per week nieuwe
functionaliteiten toe te voegen en verschillende scenario's uit te
proberen. Ook kunnen meerdere simulaties per seconde worden uitgevoerd.
Dit maakt VeldZicht geschikt voor het vergelijken van verschillende
instellingen en zoekstrategieën. Daarnaast kan het snelle
ontwikkelproces ervoor zorgen dat nieuwe wensen van het DSCE relatief
eenvoudig verwerkt kunnen worden.

Unreal Engine heeft daarentegen voordelen op het gebied van technische
controle en realisme. Doordat de gebruikte technologieën bewust zijn
gekozen en onderzocht, heeft het projectteam meer inzicht in de werking
van het systeem. Ook biedt de combinatie van Unreal Engine, Cesium en
AirSim meer mogelijkheden om realistische geografische omgevingen en
dronebewegingen te demonstreren. Dit maakt het prototype vooral
interessant wanneer de visuele presentatie en realistische weergave van
een scenario belangrijk zijn.

Er is wel een belangrijk verschil tussen het demonstreren en het
daadwerkelijk testen van drone-algoritmes. Een realistische omgeving is
niet automatisch een betere testomgeving. Om vast te stellen of een
simulatie geschikt is voor het testen van DSCE-algoritmes, moet ook
worden onderzocht of de algoritmes via de beschikbare koppelingen kunnen
worden aangesloten en of de resultaten betrouwbaar genoeg zijn. In de
opdracht wordt hiervoor onder andere een Python-script via een API
genoemd. Ook moet nog worden aangetoond hoe goed beide prototypes omgaan
met de daadwerkelijke algoritmes van het DSCE.

De voorlopige conclusie is daarom dat VeldZicht op dit moment het meest
effectief is voor snelle ontwikkeling, iteratie en het uitvoeren van
simulaties. Unreal Engine is sterker voor realistische demonstraties en
biedt meer technische controle. De gewogen score van VeldZicht is hoger,
maar dit bewijst nog niet dat het ook de beste omgeving is voor het
inhoudelijk testen van de DSCE-algoritmes. Daarvoor zijn aanvullende
integratie- en praktijktests nodig.

                                                                      38

------------------------------------------------------------------------

```{=html}
<!-- Pagina 39 -->
```
Eindconclusie DroneSimulatie

Op basis van het uitgevoerde onderzoek kan worden geconcludeerd dat
VeldZicht het beste aansluit bij de doelstelling van het project. Uit de
eerste deelvragen blijkt dat de simulatie vooral moet kunnen omgaan met
meerdere samenwerkende drones, verschillende scenario's en meetbare
resultaten. Daarnaast moet het gedrag van de drones op een begrijpelijke
manier kunnen worden weergegeven aan belanghebbenden zonder technische
achtergrond. VeldZicht biedt hiervoor verschillende mogelijkheden. Het
Plane Crash-scenario kan worden gebruikt als basisscenario, terwijl
aanvullende scenario's zoals een oorlogsgebied en bewegende objecten de
simulatie verder kunnen uitbreiden. Door meetgegevens zoals het aantal
gevonden slachtoffers, de detectienauwkeurigheid, de missietijd en het
aantal gemiste vondsten te vergelijken, kan inzichtelijk worden gemaakt
hoe goed verschillende algoritmes functioneren.

Uit de vergelijking tussen VeldZicht en het zelfgebouwde systeem met
Unreal Engine, Cesium en AirSim komt VeldZicht als beste naar voren.
VeldZicht behaalt een gewogen eindscore van 4,1/5, tegenover 3,0/5 voor
Unreal Engine. Dit verschil komt voornamelijk door de ontwikkelsnelheid
en de snelheid waarmee simulaties uitgevoerd kunnen worden. Hierdoor
kunnen sneller nieuwe functionaliteiten worden toegevoegd en
verschillende scenario's en instellingen worden getest. Unreal Engine
heeft daarentegen voordelen op het gebied van technische controle en
realisme. De gebruikte technologieën zijn bewust gekozen en bieden meer
mogelijkheden om een realistische geografische omgeving en
dronebewegingen weer te geven. Deze voordelen wegen binnen de
doelstelling van het project echter minder zwaar dan de snelle
ontwikkeling en de mogelijkheid om veel simulaties uit te voeren. Daarom
is ons advies om op basis van de vergelijking te kiezen voor VeldZicht.

Bij de verdere ontwikkeling moet ook rekening worden gehouden met de
ethische en maatschappelijke gevolgen van de simulatie. Uit deelvraag 7
blijkt dat vooral dual use, een eerlijke presentatie van resultaten,
automatiseringsbias, privacy en menselijke controle belangrijke
aandachtspunten zijn. De technologie kan namelijk niet alleen worden
gebruikt voor het zoeken naar slachtoffers, maar ook voor militaire
verkenning. Daarnaast kan een overtuigende simulatie ervoor zorgen dat
belanghebbenden meer vertrouwen krijgen in een algoritme dan de
resultaten daadwerkelijk rechtvaardigen. Hoewel deze aandachtspunten in
het onderzoek zijn meegenomen, worden nog niet alle aanbevolen
maatregelen volledig toegepast binnen het prototype. Zo moeten aannames
en beperkingen duidelijk zichtbaar worden gemaakt, moeten gemiste
slachtoffers apart worden bijgehouden en moeten menselijke
beslismomenten herkenbaar blijven. Ook moeten er met het DSCE nog
duidelijke afspraken worden gemaakt over het gebruik van AI-tools,
vertrouwelijke

                                                                      39

------------------------------------------------------------------------

```{=html}
<!-- Pagina 40 -->
```
informatie en de grenzen van de toepassing. Het is daarom belangrijk dat
deze punten bij de verdere ontwikkeling worden meegenomen.

Met de keuze voor VeldZicht is er een geschikte basis om de
simulatieomgeving verder te ontwikkelen en de werking van
drone-algoritmes op een begrijpelijke manier te demonstreren. Om de
simulatie ook daadwerkelijk geschikt te maken voor het testen van de
algoritmes van het DSCE, moeten deze nog via een koppeling, bijvoorbeeld
met een Python-API, worden aangesloten. Vervolgens moeten praktijktests
aantonen of de simulatie en de resultaten betrouwbaar genoeg zijn. Ook
moeten de genoemde ethische aandachtspunten verder worden uitgewerkt en
waar mogelijk in het prototype worden verwerkt. Hiermee vormt VeldZicht
de aanbevolen richting voor het vervolg van het project.

                                                                      40
