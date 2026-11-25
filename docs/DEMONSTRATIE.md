# Vijf minuten in Veldmeer

### Een zichtlijn laten zien (12 seconden)

Open **Missie → Terreinbeeld → Beeldlagen → Zichtlijndemo openen**. Vanuit een vaste camera zie je een voetganger een straat doorlopen. Schuif naar 2 seconden voor het zichtbare beeld, naar 6 seconden wanneer het gebouw de persoon volledig aan het zicht onttrekt en naar 10 seconden voor het terugkeren in beeld. Met **Pauzeren** kun je een moment bespreken. **Sluiten** of **Esc** zet de illustratie uit.

De vaste wandelroute is een afzonderlijke illustratie. De voetganger reageert niet op een drone. De missie houdt haar eigen klok, metingen en replay. Bij de systeeminstelling voor verminderde beweging begint de illustratie gepauzeerd.

### Variant voor een demonstratie met een eigen terrein (vijf minuten)

| Tijd | Bediening |
| --- | --- |
| 0:00–1:00 | Open de import onder Instellingen. Selecteer het GLB of de glTF met bijlagen, of geef de tileset-URL op. Toon bronvermelding, meterschaal en het groene en oranje plaatsingsblok. |
| 1:00–2:00 | Sla de locatie op, kies het gewenste incident en laad de missie. Klik op een drone, kies Volgen en start op 4×. |
| 2:00–3:00 | Zet de kaart op Verkenningskaart en klap de legenda open. Wijs de actuele scan en de eerder gescande grond aan. Bekijk gedeelde vondsten en de taakverdeling. |
| 3:00–4:00 | Pauzeer en kies Missie afbreken en terugkeren. Laat de klok doorlopen tot alle toestellen geland of uitgevallen zijn. Bekijk eindreden en resultaat. |
| 4:00–5:00 | Open Replays, kies de opname en verkenningskaart. Selecteer een drone en Drone-POV. Spring van het laatste moment terug naar de start en vergelijk de gedeelde kennis. |

### Variant voor de ingebouwde vliegtuigcrash

**Voorbereiding.** Start Veldzicht, laad het standaardscenario met seed 42, 8 drones en 500 personen. Zet het browservenster groot. Houd desgewenst een tweede terminal in de projectmap klaar voor het externe voorbeeld. De genoemde minuten hieronder zijn spreektijd. De klok in het scherm toont simulatietijd.

| Tijd | Handeling | Wat je aan het publiek laat zien |
| --- | --- | --- |
| 0:00–0:40 | Wijs het wrak, de basis met startplaatsen en de wijk aan. Open **Beeldlagen**, zet **Zoeksectoren** aan en sluit de lijst. | Elke sector is een concrete zoektaak. De drone weet waar het terrein en de obstakels liggen. De aanwezige personen moet hij tijdens de vlucht ontdekken. |
| 0:40–1:25 | Klik **Start missie**. Kies een drone, klik **Volgen** en kijk na enkele seconden naar de opdracht, hoogte en batterij. Zet kort **Meekijken** aan. | De posities komen van de Python-simulatie. De camera beweegt mee. Het logboek legt uit wie welke sector kreeg. De eigen detecties en het groepstotaal tellen verschillende dingen. |
| 1:25–2:00 | Ga naar **Overzicht**, pauzeer en zet bij **Beeldlagen** de instructeursweergave aan en weer uit. Vergelijk de kaart met de vondsten. | De instructeur ziet ook nog niet gedetecteerde personen. De normale kaart toont kennis bij de basis. Door pauze blijven missietijd en lading staan. |
| 2:00–2:55 | Klik **Reset**. Zet vóór de volgende start bij **Instellingen** het batterijverbruik op **40 %/min** en de simulatiesnelheid op **8×**. Start de missie en open **Logboek**. | Door het gekozen verbruik nadert een drone zijn terugkeerreserve. Bij deze startinstellingen en seed is een taakovername rond 75 simulatieseconden zichtbaar. Het logboek noemt de oorspronkelijke drone, de sector en de nieuwe eigenaar. |
| 2:55–3:40 | Kies bij **Instellingen** scenario **Veldmeer bij rook** en laad een nieuwe missie. Zet de snelheid op 4× en start. Let op radioverbinding en vondsten bij de basis. | Rook en zwakker licht verkleinen het detectiegebied. Na tijdelijk radioverlies kan een drone lokale vondsten alsnog delen. Het moment hangt af van de simulatietijd en seed. |
| 3:40–4:25 | Kies opnieuw **Veldmeer**, laad een nieuwe missie en open **Vergelijken**. Start de vergelijking. Bespreek afstand, overlap en tijd met beide resultaten in beeld. | Beide strategieën beginnen opnieuw met hetzelfde terrein en dezelfde personen. Een kortere afstand betekent niet automatisch minder overlappende detectiegebieden. De proef met één seed is een voorbeeld. |
| 4:25–5:00 | Start in de tweede terminal `py -3 examples/externe_piloot.py`. Ga naar **Missie**, kies drone 1 en **Volgen**. Open daarna **Logboek** en download JSON of CSV. | Het externe script neemt één toestel over, stuurt twee echte waypointopdrachten en geeft het toestel terug. De export benoemt dat deze run handmatig is aangepast. |

**Bij beperkte spreektijd.** Laat alleen de standaardmissie, de volgcamera en de vergelijking zien. Het logboek en de export blijven na het pauzeren beschikbaar.
