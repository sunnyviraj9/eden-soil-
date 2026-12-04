"""Read published FAO EcoCrop ranges from the CGIAR Climate Action Data Hub."""

import math
from functools import lru_cache
from io import BytesIO
from time import monotonic
from urllib.request import urlopen

from pyarrow.parquet import read_table


DATA_URL = "https://digital-atlas.s3.amazonaws.com/cdh/data/ecocrop/ecocrop.parquet"
# Candidate species for the demo. All thresholds come from EcoCrop.
CROPS = {
    "Arachis hypogaea": "Groundnut",
    "Cajanus cajan": "Pigeon pea",
    "Cicer arietinum": "Chickpea",
    "Eleusine coracana": "Finger millet",
    "Glycine max": "Soybean",
    "Gossypium hirsutum": "Cotton",
    "Hordeum vulgare": "Barley",
    "Lens culinaris": "Lentil",
    "Oryza sativa": "Rice",
    "Saccharum officinarum": "Sugarcane",
    "Solanum tuberosum": "Potato",
    "Sorghum bicolor": "Sorghum",
    "Triticum aestivum": "Wheat",
    "Vigna radiata": "Mung bean",
    "Zea mays": "Maize",
}

CRITERIA = (
    ("ph", "pH", "phopmn", "phopmx", "", 15),
    ("rainfall", "Annual rainfall", "ropmn", "ropmx", " mm", 10),
    ("temperature", "Mean temperature", "topmn", "topmx", " °C", 10),
)


@lru_cache(maxsize=1)
def load_crop_ranges(cache_hour):
    columns = ["scientificname"]
    for _, _, lower, upper, _, _ in CRITERIA:
        columns.extend((lower, upper))
    with urlopen(DATA_URL, timeout=8) as response:
        table = read_table(BytesIO(response.read()), columns=columns)

    rows = [row for row in table.to_pylist() if row["scientificname"] in CROPS]
    if not rows:
        raise ValueError("EcoCrop did not return any of the supported species")
    return rows


def get_crop_recommendations(values):
    matches = []
    for row in load_crop_ranges(int(monotonic() // 3600)):
        score = 0
        reasons = []
        for key, label, lower, upper, units, weight in CRITERIA:
            low, high = row[lower], row[upper]
            value = values.get(key)
            if low is None or high is None or not math.isfinite(low) or not math.isfinite(high):
                continue
            if value is not None and low <= value <= high:
                score += weight
                reasons.append(f"{label} is within the EcoCrop optimal range ({low:g} to {high:g}{units})")
        if reasons:
            matches.append({
                "name": CROPS[row["scientificname"]],
                "suitability": round(100 * score / sum(rule[-1] for rule in CRITERIA)),
                "reason": ". ".join(reasons) + ".",
            })
    return sorted(matches, key=lambda crop: (-crop["suitability"], crop["name"]))[:3]
