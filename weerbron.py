"""Actueel weer via Open-Meteo (gratis, geen sleutel) omgezet naar Veldzicht-parameters.

Staat bewust buiten sim/: het model zelf doet geen netwerkverkeer.
"""
import json
from math import sqrt
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from sim import PARAMETERS

URL = "https://api.open-meteo.com/v1/forecast"
FIELDS = ("temperature_2m,precipitation,wind_speed_10m,wind_direction_10m,"
          "wind_gusts_10m,visibility,is_day,shortwave_radiation,cloud_cover")
DEFAULT_LOCATION = (51.4416, 5.4697)  # Eindhoven; Veldmeer zelf is fictief


def coordinates(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        raise ValueError("Breedte- en lengtegraad moeten getallen zijn.") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Breedtegraad -90..90 en lengtegraad -180..180.")
    return lat, lon


def clamp(key, value):
    p = PARAMETERS[key]
    value = max(p["min"], min(p["max"], value))
    return round(round(value/p["step"])*p["step"], 2)


def light_level(current):
    """Daglicht uit zonnestraling (wortel, want camera's passen belichting aan); nacht ≈ 8 %."""
    if not current.get("is_day"):
        return 8
    radiation = max(0.0, current.get("shortwave_radiation") or 0)
    return 30+70*sqrt(min(1.0, radiation/500))


def to_parameters(current):
    """Open-Meteo 'current' → live bedienbare parameters, binnen de schuifgrenzen."""
    wind = current["wind_speed_10m"]
    gusts = max(wind, current.get("wind_gusts_10m") or wind)
    visibility = current.get("visibility")
    params = dict(
        wind=clamp("wind", wind),
        gusts=clamp("gusts", gusts),
        # Open-Meteo geeft de richting waar de wind vandaan komt; Veldzicht de richting waar hij heen waait.
        wind_dir=clamp("wind_dir", (current["wind_direction_10m"]+180) % 360),
        temperature=clamp("temperature", current["temperature_2m"]),
        rain=clamp("rain", current.get("precipitation") or 0),
        light=clamp("light", light_level(current)),
    )
    if visibility is not None:
        params["visibility"] = clamp("visibility", visibility)
    return params


def fetch(lat, lon, timeout=8):
    lat, lon = coordinates(lat, lon)
    query = urlencode(dict(latitude=lat, longitude=lon, current=FIELDS,
                           wind_speed_unit="ms", timezone="auto"))
    request = Request(f"{URL}?{query}", headers={"User-Agent": "Veldzicht-simulatie"})
    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except OSError as exc:
        raise ConnectionError(f"Open-Meteo is niet bereikbaar: {exc}") from exc
    current = data.get("current")
    if not isinstance(current, dict) or "wind_speed_10m" not in current:
        raise ConnectionError("Open-Meteo gaf geen actuele weergegevens terug.")
    return dict(location=dict(lat=lat, lon=lon, timezone=data.get("timezone")),
                time=current.get("time"), source="Open-Meteo (open-meteo.com, CC BY 4.0)",
                measured=current, parameters=to_parameters(current))
