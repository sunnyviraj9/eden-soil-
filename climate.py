"""Get annual climate averages from the public NASA POWER point API."""

import json
import math
import re
from datetime import date
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import urlopen


CLIMATOLOGY_URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"


def get_farm_climate(latitude, longitude):
    query = urlencode({
        "parameters": "T2M,PRECTOTCORR",
        "community": "AG",
        "latitude": latitude,
        "longitude": longitude,
        "format": "JSON",
    })
    try:
        with urlopen(f"{CLIMATOLOGY_URL}?{query}", timeout=12) as response:
            data = json.load(response)
    except HTTPException as error:
        raise ValueError("NASA POWER returned an incomplete response") from error

    period = re.search(r"January (\d{4})\s*[-–]\s*December (\d{4})", data["header"]["range"])
    if not period:
        raise ValueError("NASA POWER did not supply a complete climatology period")
    start_year, end_year = map(int, period.groups())
    if not 1 <= start_year <= end_year < 9999:
        raise ValueError("NASA POWER returned an invalid climatology period")

    units = data["parameters"]
    if units["PRECTOTCORR"]["units"] != "mm/day" or units["T2M"]["units"] != "C":
        raise ValueError("NASA POWER returned unexpected climate units")

    parameters = data["properties"]["parameter"]
    daily_rainfall = parameters["PRECTOTCORR"]["ANN"]
    temperature = parameters["T2M"]["ANN"]
    fill = data["header"]["fill_value"]
    if (
        not math.isfinite(daily_rainfall) or daily_rainfall < 0 or daily_rainfall == fill
        or not math.isfinite(temperature) or temperature == fill
    ):
        raise ValueError("NASA POWER returned missing climate values")

    days = (date(end_year + 1, 1, 1) - date(start_year, 1, 1)).days
    return {
        "rainfall": round(daily_rainfall * days / (end_year - start_year + 1), 1),
        "temperature": round(temperature, 1),
        "period": f"{start_year}–{end_year}",
        "source": "NASA POWER",
    }
