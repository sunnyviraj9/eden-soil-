import math
import re

from flask import Flask, request, jsonify, render_template
from pyarrow import ArrowException

from climate import get_farm_climate
from ecocrop import get_crop_recommendations

app = Flask(__name__)


def extract_soil_data(ocr_text):
    fields = {
        "pH Level": r"(?:soil[ \t]+)?p[ \t]*H(?:[ \t]+(?:level|acidity))?",
        "Nitrogen (ppm)": r"nitrogen",
        "Phosphorus (ppm)": r"phosphor(?:u)?s",
        "Potassium (ppm)": r"potassium",
        "Calcium (ppm)": r"calcium",
        "Magnesium (ppm)": r"magnesium",
        "Salinity (ppm)": r"salinity",
        "Zinc (ppm)": r"zinc",
        "Iron (ppm)": r"iron",
        "Manganese (ppm)": r"manganese",
        "Copper (ppm)": r"copper",
        "Sodium (ppm)": r"sodium",
        "Sulphur (ppm)": r"sul(?:ph|f)ur",
        "Organic Carbon (%)": r"organic[ \t]+carbon",
    }
    number = r"(?:\d+(?:\.\d+)?|\.\d+)"
    extracted = dict.fromkeys(fields, "Not found")

    # The Texas report has a shared header followed by a numeric row.
    table_fields = list(fields)[:-1]
    header = r"[ \t|!\[\]]+".join(fields[key] for key in table_fields[1:])
    lines = ocr_text.splitlines()
    for index, line in enumerate(lines):
        if re.search(header, line, re.IGNORECASE):
            for row in lines[index + 1:]:
                if not row.strip(" \t|-+_:."):
                    continue
                cells = re.split(r"[\s|!\[\]]+", row.strip(" \t|![]"))
                values = [cell.rstrip(".") for cell in cells]
                if len(values) == len(table_fields) and all(
                    re.fullmatch(number, value) for value in values
                ):
                    if float(values[0]) <= 14:
                        extracted.update(zip(table_fields, values))
                break
            break

    # Support labeled rows, including report tables with row numbers and units.
    unit = r"ppm|mg[ \t]*/[ \t]*kg|kg[ \t]*/[ \t]*ha|lbs?[ \t]*/[ \t]*acre|%"
    symbols = {"Nitrogen (ppm)": "N", "Phosphorus (ppm)": "P", "Potassium (ppm)": "K"}
    for key, label in fields.items():
        qualifiers = ""
        if key in symbols:
            label = rf"(?:available[ \t]+)?{label}"
            qualifiers = rf"(?:\([ \t]*{symbols[key]}[ \t]*\)[ \t]*)?"
        row = re.compile(
            rf"^[ \t|\[]*(?:\d{{1,2}}[.)]?[ \t|]+)?{label}\b[ \t]*{qualifiers}"
            rf"(?:\(?[ \t]*(?P<before>{unit})[ \t]*\)?)?[ \t]*[:=|]?[ \t]*"
            rf"(?P<value>{number})(?![\d]|[.,]\d|[ \t]*[-–][ \t]*\d)"
            rf"[ \t|]*(?P<after>{unit})?",
            re.IGNORECASE,
        )
        if key.endswith("(ppm)"):
            allowed_units = {"ppm", "mg/kg"}
        elif key.endswith("(%)"):
            allowed_units = {"%"}
        else:
            allowed_units = set()
        limit = {"pH Level": 14, "Organic Carbon (%)": 100}.get(key)
        for line in lines:
            match = row.match(line)
            if not match:
                continue
            units = {
                re.sub(r"\s+", "", value).lower()
                for value in (match["before"], match["after"]) if value
            }
            if units <= allowed_units and (limit is None or float(match["value"]) <= limit):
                extracted[key] = match["value"]
                break
    return extracted


###########################################################
# FLASK ROUTES
###########################################################
@app.route("/")
def home():
    return render_template("soilreportinput.html")


@app.route("/home.html")
def landing_page():
    return render_template("home.html")


@app.route("/croprecomondation.html")
def crop_page():
    return render_template("croprecomondation.html")


@app.route("/api/process-report", methods=["POST"])
def process_report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("ocr_text"), str):
        return jsonify(error="Send the scanned report text as a JSON string."), 400
    ocr_text = data["ocr_text"]
    extracted = extract_soil_data(ocr_text)
    return jsonify(extracted)


@app.route("/api/farm-climate", methods=["POST"])
def farm_climate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send latitude and longitude as JSON numbers."), 400
    latitude = data.get("latitude")
    longitude = data.get("longitude")
    if type(latitude) not in (int, float) or not -90 <= latitude <= 90:
        return jsonify(error="Enter a latitude between −90 and 90."), 400
    if type(longitude) not in (int, float) or not -180 <= longitude <= 180:
        return jsonify(error="Enter a longitude between −180 and 180."), 400

    try:
        return jsonify(get_farm_climate(latitude, longitude))
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        app.logger.exception("Could not load NASA POWER climate data")
        return jsonify(error="Climate data is unavailable for this lookup. Try again or enter the values manually."), 503


@app.route("/api/get-recommendations", methods=["POST"])
def api_recommend():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send soil and environment values as JSON."), 400
    soil = data.get("soil", {})
    env = data.get("environment", {})
    if not isinstance(soil, dict) or not isinstance(env, dict):
        return jsonify(error="Soil and environment must be JSON objects."), 400

    values = {
        "nitrogen": soil.get("nitrogen"),
        "phosphorus": soil.get("phosphorus"),
        "potassium": soil.get("potassium"),
        "organicCarbon": soil.get("organicCarbon"),
        "ph": soil.get("ph"),
        "rainfall": env.get("rainfall"),
        "temperature": env.get("temperature"),
    }
    for key, value in values.items():
        if value is None:
            continue
        if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
            return jsonify(error=f"Enter a valid number for {key}."), 400
    if values["ph"] is not None and not 0 <= values["ph"] <= 14:
        return jsonify(error="Soil pH must be between 0 and 14."), 400
    for key in ("nitrogen", "phosphorus", "potassium"):
        if values[key] is not None and values[key] < 0:
            return jsonify(error=f"{key.capitalize()} cannot be negative."), 400
    if values["organicCarbon"] is not None and not 0 <= values["organicCarbon"] <= 100:
        return jsonify(error="Organic carbon must be between 0% and 100%."), 400
    if values["rainfall"] is not None and values["rainfall"] < 0:
        return jsonify(error="Annual rainfall cannot be negative."), 400

    try:
        return jsonify(get_crop_recommendations(values))
    except (OSError, ArrowException, ValueError):
        app.logger.exception("Could not load the published EcoCrop dataset")
        return jsonify(error="The EcoCrop dataset is temporarily unavailable. Try again shortly."), 503



if __name__ == "__main__":
    app.run(debug=True)
