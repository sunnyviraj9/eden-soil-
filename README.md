# Eden Soil

Eden Soil scans a soil-report image in the browser and uses Flask to extract the report values and rank crops.

## Run locally

Use Python 3.12. From this project directory in PowerShell, create a fresh environment and start Flask.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app.py run
```

Open http://127.0.0.1:5000/. The browser needs internet access for Tesseract.js, and Flask needs internet access to download the public crop ranges. For a phone on the same trusted network, add `--host 0.0.0.0` to the Flask command and open the computer's LAN address on port 5000.

## Crop recommendations

Source data from the FAO EcoCrop database, Food and Agriculture Organization of the United Nations. The app fetches the [CGIAR Climate Action Data Hub distribution](https://cgiar-climate-data-hub.github.io/catalog/ecocrop/), licensed CC BY 4.0, and caches it in memory until the next hourly refresh. Access is free and requires no API key.

The score checks the report's pH, annual rainfall in millimeters, and mean air temperature in degrees Celsius against published optimal ranges for the demo crop list. Matching pH contributes 15 points. Matching rainfall and temperature contribute 10 points each. The app divides the sum by 35 and reports up to three crops with at least one match. Missing values earn no points. The other soil measurements remain visible for review. A score describes which rules matched.

To try the flow, choose **Scan sample report** or upload a JPG or PNG. After OCR finishes, click **Review soil values**. The sample should prefill 28 ppm nitrogen, 18 ppm phosphorus, 42 ppm potassium, 0.85% organic carbon, and pH 6.6. Try changing the pH to 6.8 and clearing a nutrient field, then enter farm conditions and submit.
