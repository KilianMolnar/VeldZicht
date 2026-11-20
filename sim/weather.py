"""Weerinvloeden: windstoten, temperatuur en neerslag. Zuiver en reproduceerbaar per seed."""
from math import cos, exp, radians, sin

GUST_PERIOD = 3  # seconden tussen twee stootknopen; daartussen lineair geïnterpoleerd


def _knot(seed, index, subject):
    from .physics import sample
    return sample(seed, index, 0, subject)


def gust_signal(seed, t):
    """0..1, meestal laag met af en toe een piek (kwadraat van uniforme trekking)."""
    i, f = divmod(max(0.0, t)/GUST_PERIOD, 1)
    i = int(i)
    a, b = _knot(seed, i, 0x5A17)**2, _knot(seed, i+1, 0x5A17)**2
    return a+(b-a)*f


def wind_at(config, t):
    """Momentane wind (vx, vz) en snelheid op simulatietijd t, inclusief stoten en richtingsschommeling."""
    excess = max(0.0, config.get("gusts", 0)-config["wind"])
    speed = config["wind"]+excess*gust_signal(config["seed"], t)
    i = int(max(0.0, t)/GUST_PERIOD)
    wobble = (2*_knot(config["seed"], i, 0x5A18)-1)*14*min(1, excess/(config["wind"]+1))
    a = radians(config["wind_dir"]+wobble)
    return sin(a)*speed, cos(a)*speed, speed


def mean_wind(config):
    a = radians(config["wind_dir"])
    return sin(a)*config["wind"], cos(a)*config["wind"]


def peak_wind(config):
    return max(config["wind"], config.get("gusts", 0))


def capacity_factor(config):
    """Bruikbare LiPo-capaciteit: onder 20 °C ~1,2 % per graad minder, minimaal 45 %."""
    t = config.get("temperature", 20)
    return 1.0 if t >= 20 else max(.45, 1-.012*(20-t))


def rain_factor(config):
    """Regen dempt optisch en thermisch bereik: 2 mm/u ≈ -11 %, 10 mm/u ≈ -38 %."""
    return 1/(1+.06*config.get("rain", 0))


def thermal_contrast(config):
    """Warmtebeeld verliest contrast als de omgeving richting lichaamstemperatuur gaat."""
    t = config.get("temperature", 20)
    return max(.3, min(1.0, (37-t)/15))


def drag_factor(airspeed):
    """Relatief vermogen van een multirotor t.o.v. zweven: translatielift en parasitaire weerstand."""
    v = max(0.0, airspeed)
    return 1-.25*(1-exp(-v/5))+.00012*v**3


def turbulence(config):
    """Extra regelwerk in harde en vlagerige wind."""
    excess = max(0.0, config.get("gusts", 0)-config["wind"])
    return .015*config["wind"]+.02*excess
