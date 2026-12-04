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

Source data from the FAO EcoCrop database, Food and Agriculture Organization of the United Nations. The app fetches the [CGIAR Climate Action Data Hub distribution](https://cgiar-climate-data-hub.github.io/catalog/ecocrop/), licensed CC BY 4.0, and caches it in memory until the next hourly refresh. Access is free and requires no API key. Soil images are scanned in the browser. Flask receives the extracted text and the form values and does not save the uploaded image.

The score checks the report's pH, annual rainfall in millimeters, and mean air temperature in degrees Celsius against published optimal ranges for the demo crop list. Matching pH contributes 15 points. Matching rainfall and temperature contribute 10 points each. The app divides the sum by 35 and reports up to three crops with at least one match. Ties are sorted alphabetically. Missing values earn no points. The other soil measurements remain visible for review.

## Demo walkthrough

1. Choose **Scan sample report** or upload a JPG or PNG. After OCR finishes, click **Review soil values**. The sample should prefill 28 ppm nitrogen, 18 ppm phosphorus, 42 ppm potassium, 0.85% organic carbon, and pH 6.6.
2. Change pH to **6.8** and clear phosphorus. A blank nutrient is allowed. To try validation, enter **15** for pH and then restore it to **6.8**.
3. Enter **900 mm** average annual rainfall and **25 °C** average annual air temperature. Click **Get Crop Recommendations**. Expect up to three ranked crops with rule-based match scores and the ranges that matched.
4. To see the empty state, use pH **0**, rainfall **0 mm**, and temperature **−50 °C** as test values and submit again.

Under **Farm climate**, enter your long-term averages manually or open **Look up farm climate** and enter coordinates in decimal degrees. Try latitude `17.39` and longitude `78.49` for the demo. The free, keyless [NASA POWER Climatology API](https://power.larc.nasa.gov/docs/services/api/temporal/climatology/) provides the annual mean temperature and mean daily precipitation for its published reference period. Eden Soil converts the precipitation rate to an approximate annual total and displays the period beside the filled fields. If the lookup is unavailable, enter climate values manually.

To select coordinates visually, open **Pick farm location on a map** and tap the location. With a keyboard, focus the map, pan it with the arrow keys, then choose **Use map center**. The pin fills latitude and longitude. Choose **Fill climate values** to use those coordinates, or **View pin in Google Maps** to open the same point in a new tab. The in-app map uses Leaflet and OpenStreetMap tiles. Both the map and climate lookup work without API keys or billing setup and require an internet connection.

The project landing page is available at http://127.0.0.1:5000/home.html. **Get Started** opens the report scanner.
