# Eden Soil

Eden Soil turns a soil-test image and farm climate information into a shortlist of crops. Scan a JPG or PNG, review and correct the extracted values, then compare your conditions with published FAO EcoCrop ranges.

## Quick start

Use Python 3.12 and an internet connection. The app requires no API keys.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app.py run
```

On macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app.py run
```

Open the [upload page](http://127.0.0.1:5000/) or the [project landing page](http://127.0.0.1:5000/home.html). To try the app on a phone on the same trusted network, add `--host 0.0.0.0` to the Flask command and open `http://<computer-LAN-IP>:5000/` on the phone.

## Try the demo

1. Click **Scan sample report** or upload a clear JPG or PNG.
2. Click **Review soil values**. The sample should show nitrogen **28 ppm**, phosphorus **18 ppm**, potassium **42 ppm**, organic carbon **0.85%**, and pH **6.6**. Correct any scan errors. Leave fields blank when your report omits a value.
3. Enter **900 mm** average annual rainfall and **25 ?C** average annual air temperature. To try autofill instead, open **Look up farm climate** and enter latitude `17.39` and longitude `78.49`, or choose a pin on the map. Click **Fill climate values**.
4. Click **Get Crop Recommendations** to see up to three ranked crops, their scores, and the ranges they matched.

If a scan reads only part of a report, fill the remaining fields on the review page. You can also open **Enter soil values manually** from the upload page. Images are scanned in the browser with Tesseract.js. Flask receives the OCR text and form inputs and does not save the uploaded image.

## How the score works

Each crop is checked against the published optimal ranges for the inputs below.

| Input | Points for a match |
| --- | ---: |
| Soil pH | 15 |
| Average annual rainfall | 10 |
| Average annual air temperature | 10 |

The **Rule-based match score** is the sum of matched points divided by 35, rounded to a percentage. A crop needs at least one matched rule to appear. The top three are shown, with ties sorted alphabetically. Nitrogen, phosphorus, potassium, and organic carbon are available for review. The current rules score pH and climate.

## Data and maps

- **Crop requirements.** Source data from the FAO EcoCrop database, Food and Agriculture Organization of the United Nations. The app fetches the [CGIAR Climate Action Data Hub distribution](https://cgiar-climate-data-hub.github.io/catalog/ecocrop/) under CC BY 4.0 and caches crop ranges in memory.
- **Climate.** The [NASA POWER Climatology API](https://power.larc.nasa.gov/docs/services/api/temporal/climatology/) provides long-term temperature and precipitation averages. The app displays the reference period and converts the mean daily precipitation rate to an approximate annual total. The filled values remain editable.
- **Map.** The farm picker uses [Leaflet](https://leafletjs.com/) and [OpenStreetMap](https://www.openstreetmap.org/copyright). The selected pin can also be opened in Google Maps.

## Project structure

```text
app.py            Flask routes and soil report extraction
climate.py        NASA POWER client and climate unit conversion
ecocrop.py        Crop data loading and ranking
templates/        Landing page, report scanner, and recommendation form
static/           Demo report, images, and Leaflet assets
requirements.txt  Python dependencies
```

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Upload a report or start the sample |
| `GET /home.html` | Project landing page |
| `GET /croprecomondation.html` | Review values, enter farm climate, and see results |
| `POST /api/process-report` | Extract soil values from OCR text |
| `POST /api/farm-climate` | Look up long-term climate by coordinates |
| `POST /api/get-recommendations` | Validate inputs and return ranked crops |
