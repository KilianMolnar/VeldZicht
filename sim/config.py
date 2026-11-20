"""Controle van invoer en één bron voor de bediening en het simulatiemodel."""
from math import isfinite
from .library import ID, LOCATIONS


def parameter(label, unit, low, high, step, default, help_text, restart=False):
    return dict(label=label, unit=unit, min=low, max=high, step=step,
                default=default, help=help_text, restart=restart)


PARAMETERS = {
    "area": parameter("Zoekgebied", "m", 120, 360, 10, 240, "Zijde van het vierkante zoekgebied. Een import gebruikt de maat uit de voorvertoning.", True),
    "drones": parameter("Drones", "drones", 1, 30, 1, 8, "Aantal toestellen op de startplaatsen.", True),
    "victims": parameter("Slachtoffers", "personen", 300, 700, 1, 500, "Aantal fictieve personen in het zoekgebied.", True),
    "wind": parameter("Windsnelheid", "m/s", 0, 24, 0.5, 3, "Tegenwind vertraagt de vlucht en wind verhoogt het verbruik."),
    "wind_dir": parameter("Windrichting", "°", 0, 360, 1, 60, "Richting waar de wind naartoe waait. 0° is noord, 90° is oost."),
    "gusts": parameter("Windstoten", "m/s", 0, 35, 0.5, 5, "Piekwind in vlagen. Stoten duwen drones uit koers, laten het beeld trillen en tellen mee voor de windgrens."),
    "temperature": parameter("Temperatuur", "°C", -20, 40, 1, 12, "Kou verlaagt de bruikbare accucapaciteit; warmte verlaagt het contrast van warmtebeeld."),
    "rain": parameter("Neerslag", "mm/u", 0, 20, 0.1, 0, "Regen dempt het sensorbereik."),
    "rain_limit": parameter("Regengrens", "mm/u", 0, 20, 0.5, 4, "Boven deze neerslag keren inzetbare drones terug (spatwaterdichtheid)."),
    "visibility": parameter("Zichtafstand", "m", 20, 600, 5, 360, "Kort zicht verkleint het effectieve sensorbereik."),
    "smoke": parameter("Rookintensiteit", "%", 0, 100, 1, 32, "Verkleint het bereik en de trefkans rond het wrak en benedenwinds."),
    "light": parameter("Lichtniveau", "%", 5, 100, 1, 85, "Bij zwak licht neemt de detectieafstand af."),
    "altitude": parameter("Vlieghoogte", "m", 8, 45, 1, 18, "Gewenste hoogte boven het maaiveld. Obstakels hebben voorrang."),
    "speed": parameter("Zoeksnelheid", "m/s", 2, 18, 0.5, 10, "Gewenste kruissnelheid, begrensd door wind, remweg en buren."),
    "sensor": parameter("Sensorbereik", "m", 15, 80, 1, 42, "Maximale schuine afstand tot een doel bij helder daglicht."),
    "battery": parameter("Verbruiksfactor", "index", 1, 40, 0.5, 7, "7 is het nominale frame- en sensorverbruik. 14 verdubbelt dit; gewicht, wind, vaart en stijgen verhogen het verbruik."),
    "comm": parameter("Communicatiebereik", "m", 15, 400, 1, 250, "Maximale rechte afstand tot de antenne van de basis."),
    "dropout": parameter("Verbindingsuitval", "%/s", 0, 100, 1, 0, "Kans per simulatieseconde op een radiostoring van vier seconden."),
    "wind_limit": parameter("Windgrens", "m/s", 3, 24, 0.5, 16, "Boven deze grens keren inzetbare drones terug."),
    "time_limit": parameter("Missieduur", "s", 30, 1800, 5, 420, "De missie stopt op deze simulatietijd."),
    "rate": parameter("Simulatiesnelheid", "×", 0.5, 16, 0.5, 1, "Hoeveel simulatietijd per echte seconde wordt gevraagd."),
}

PERSON_PARAMETERS = {
    'walk_speed': ('Loopsnelheid','m/s',.1,1.8,.1,.9,'Gewenste snelheid op vrije grond.'),
    'crawl_speed': ('Kruipsnelheid','m/s',.03,.45,.01,.14,'Gewenste snelheid van een gewonde persoon.'),
    'decision_interval': ('Doelkeuze elke','s',3,45,1,12,'Minimumtijd tussen twee doelkeuzes.'),
    'rest_chance': ('Rustkans','%',0,100,1,25,'Kans per doelkeuze voor een gewonde. Bij lopers geldt 12% van deze kans.'),
    'social_radius': ('Lokale waarnemingsafstand','m',1,8,.5,3,'Afstand waarbinnen nabije personen meewegen bij de keuze van een verzamelplek.'),
    'shelter_preference': ('Voorkeur voor schuilplaats','%',0,100,5,75,'Gewicht van de afstand tot de vaste schuilplaats.'),
    'motion_noise': ('Bewegingsonzekerheid','%',0,100,5,15,'Schaalt variatie in doelkeuze en zijwaartse versnelling.'),
}
for key,label,weight in [('deceased','Overleden',1),('injured','Gewond',1),('healthy','Lopend',.75),('shelter','Schuilplaatszoekend',.25)]:
    PERSON_PARAMETERS['weight_'+key] = ('Verdeling · '+label,'gewicht',0,5,.25,weight,'Relatief aandeel. De gewichten worden samen genormaliseerd.')
for key,(label,unit,low,high,step,default,help_text) in PERSON_PARAMETERS.items():
    PARAMETERS[key]=parameter(label,unit,low,high,step,default,help_text+' Simulatieaanname.',True)

SCENARIOS = {
    "veldmeer": dict(label="Veldmeer", description="Een passagiersvliegtuig is neergekomen in het wijkpark van Veldmeer.", defaults={}),
    "helikopter": dict(label="Helikoptercrash", description="Doorzoek de noodlandingszone rond het beschadigde toestel en lokaliseer de inzittenden.",defaults=dict(visibility=210)),
    "oorlog": dict(label="Oorlogssituatie", description="Breng personen en hun toestand in kaart rond een beschadigde hulppost.", defaults=dict(comm=135)),
    "front": dict(label="Frontgebied", description="Verken beide zijden van de versperring en registreer aanwezige personen.", defaults=dict(comm=110,smoke=62)),
    "aanslag": dict(label="Aanslag in de stad", description="Doorzoek de afgezette incidentlocatie en lokaliseer getroffen omstanders.", defaults=dict(visibility=170)),
    "rookfront": dict(label="Veldmeer bij rook", description="Dezelfde wijk met laag licht, dichte rook en korter radiobereik.",
                      defaults=dict(visibility=105, light=48, smoke=82, wind=8, wind_dir=110, comm=95, dropout=3)),
}


def validate(changes, live=False):
    if not isinstance(changes, dict):
        raise ValueError("Instellingen moeten een JSON-object zijn.")
    for key, value in changes.items():
        if key in PARAMETERS:
            p = PARAMETERS[key]
            if live and p["restart"]:
                raise ValueError(f"{p['label']} vereist een reset.")
            if type(value) not in (int, float) or not p["min"] <= value <= p["max"] or not isfinite(value):
                raise ValueError(f"{p['label']} vereist een getal van {p['min']} tot {p['max']}.")
            if key in ("drones", "victims") and type(value) is not int:
                raise ValueError(f"{p['label']} moet een geheel getal zijn.")
        elif key == 'person_dynamics':
            if live or value not in ('static','dynamic'):
                raise ValueError('Kies static of dynamic bij een nieuwe missie.')
        elif key == 'fleet':
            if live: raise ValueError('Droneconfiguraties vereisen een nieuwe missie.')
            if not isinstance(value,list) or len(value)>30: raise ValueError('Gebruik maximaal 30 droneconfiguraties.')
        elif key in ("scenario", "strategy", "seed", "location"):
            if live:
                raise ValueError(f"{key} vereist een reset.")
            if key == "scenario" and (not isinstance(value, str) or value not in SCENARIOS):
                raise ValueError("Onbekend scenario.")
            if key == "location" and (not isinstance(value,str) or value not in LOCATIONS and not ID.fullmatch(value)):
                raise ValueError("Onbekende locatie.")
            if key == "strategy" and (not isinstance(value,str) or value not in ("cooperative","baseline") and not ID.fullmatch(value)):
                raise ValueError("Onbekende zoekstrategie.")
            if key == "seed" and (type(value) is not int or not 0 <= value <= 2147483647):
                raise ValueError("Seed moet een geheel getal van 0 tot 2147483647 zijn.")
        else:
            raise ValueError(f"Onbekende instelling: {key}.")


def configuration(options):
    changes = {} if options is None else options
    validate(changes)
    scenario = changes.get("scenario", "veldmeer")
    config = {key: p["default"] for key, p in PARAMETERS.items()}
    config.update(person_dynamics="static",location="wijk",scenario=scenario, strategy="cooperative", seed=42)
    config.update(SCENARIOS[scenario]["defaults"])
    config.update(changes)
    return config
