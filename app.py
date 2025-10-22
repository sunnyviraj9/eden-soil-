import pandas as pd
import re
from flask import Flask, request, jsonify, render_template
import os

# --- File Path Handling ---
# Get the absolute path to the directory where this script is located
basedir = os.path.abspath(os.path.dirname(__file__))
# Construct the full path to the crops.csv file
csv_path = os.path.join(basedir, 'crops.csv')

# Load the crop dataset globally using the constructed path
try:
    CROP_DF = pd.read_csv(csv_path)
except FileNotFoundError:
    print(f"Error: '{csv_path}' not found. Please ensure the file is in the correct directory.")
    CROP_DF = None

app = Flask(__name__)

# --- Universal Helper Functions for Data Extraction ---

def extract_soil_data(ocr_text):
    """
    Extracts specific soil data from text using a multi-strategy approach.
    This function is designed to handle various report formats (tabular, descriptive).
    """
    data = {
        "Nitrogen (kg/ha)": "Not Found",
        "Phosphorus (kg/ha)": "Not Found",
        "Potassium (kg/ha)": "Not Found",
        "Organic Carbon (%)": "Not Found",
        "pH Level": "Not Found"
    }
    
    # Strategy 1: Find key-value pairs using flexible patterns
    patterns = {
        "pH Level": [
            r"pH\s*level[:\s]*(\d+\.?\d*)",
            r"pH\s*(\d+\.?\d*)",
            r"ACIDITY\s*(\d+\.?\d*)",
        ],
        "Nitrogen (kg/ha)": [
            r"Nitrogen\s*\(N\)?[:\s]*(\d+\.?\d*)",
            r"N[:\s]*(\d+\.?\d*)"
        ],
        "Phosphorus (kg/ha)": [
            r"Phosphorus\s*\(P\)?[:\s]*(\d+\.?\d*)",
            r"P[:\s]*(\d+\.?\d*)"
        ],
        "Potassium (kg/ha)": [
            r"Potassium\s*\(K\)?[:\s]*(\d+\.?\d*)",
            r"K[:\s]*(\d+\.?\d*)"
        ],
        "Organic Carbon (%)": [
            r"Organic\s*Carbon[:\s]*(\d+\.?\d*)",
            r"Organic\s*C[:\s]*(\d+\.?\d*)"
        ]
    }

    for key, regex_list in patterns.items():
        for pattern in regex_list:
            match = re.search(pattern, ocr_text, re.IGNORECASE)
            if match:
                data[key] = match.group(1).strip()
                break # Move to the next key once a match is found
    
    # Strategy 2: If key-value fails, try to parse a tabular format
    # This is tailored to the specific report image you provided
    if data["Nitrogen (kg/ha)"] == "Not Found":
        lines = ocr_text.split('\n')
        for i, line in enumerate(lines):
            if 'ACIDITY' in line.upper() and 'NITROGEN' in line.upper():
                if i + 1 < len(lines):
                    values_line = lines[i+1]
                    # This pattern is for the line with values like "6.6 1 3. H 3. 140..."
                    numbers = re.findall(r"(\d+\.?\d*)", values_line)
                    if len(numbers) >= 4:
                        data["pH Level"] = numbers[0]
                        data["Nitrogen (kg/ha)"] = numbers[1]
                        data["Phosphorus (kg/ha)"] = numbers[2]
                        data["Potassium (kg/ha)"] = numbers[3]
                        break
    
    return data

def parse_range(value):
    """Parses a range like '20-40' or a single value; returns a tuple (min, max)."""
    if pd.isna(value): return None, None
    value = str(value).replace('%', '')
    if '-' in value:
        parts = re.split(r'[\s–-]+', value)
        try: return float(parts[0]), float(parts[1])
        except (ValueError, IndexError): return None, None
    try:
        val = float(value)
        return val, val
    except (ValueError, IndexError): return None, None

def get_crop_recommendations(soil, env):
    """Generates a list of crop recommendations based on soil and environmental data."""
    if CROP_DF is None: return []
    matches = []
    for _, row in CROP_DF.iterrows():
        score = 0
        details = []
        
        for param, user_val in [
            ('N', soil.get('nitrogen')), ('P', soil.get('phosphorus')),
            ('K', soil.get('potassium')), ('OC%', soil.get('carbon'))
        ]:
            crop_range = parse_range(row[param])
            if user_val and crop_range[0] is not None and crop_range[0] <= user_val <= crop_range[1]:
                score += 15
                details.append(f"{param} suitable")

        user_ph = soil.get('ph')
        ph_range = parse_range(row['pH'])
        if user_ph and ph_range[0] is not None and ph_range[0] <= user_ph <= ph_range[1]:
            score += 15
            details.append("pH suitable")

        user_rainfall = env.get('rainfall')
        rainfall_range = parse_range(row['Rainfall (mm)'])
        if user_rainfall and rainfall_range[0] is not None and rainfall_range[0] <= user_rainfall <= rainfall_range[1]:
            score += 10
            details.append("Rainfall suitable")
            
        user_temp = env.get('temperature')
        temp_range = parse_range(row['Temp (°C)'])
        if user_temp and temp_range[0] is not None and temp_range[0] <= user_temp <= temp_range[1]:
            score += 10
            details.append("Temperature suitable")
            
        user_irrigation = env.get('irrigation')
        crop_irrigation = row['Irrigation']
        if user_irrigation and isinstance(crop_irrigation, str) and user_irrigation.lower() in crop_irrigation.lower():
            score += 10
            details.append("Irrigation suitable")
            
        user_region = env.get('region')
        crop_region = row['Region']
        if user_region and isinstance(crop_region, str) and user_region.lower() in crop_region.lower():
            score += 10
            details.append("Region suitable")

        if score > 0:
            matches.append({"name": row["Crop"], "suitability": min(score, 100), "reason": ", ".join(details)})
            
    return sorted(matches, key=lambda x: x['suitability'], reverse=True)[:12]

# --- Flask Routes ---

@app.route('/')
def home():
    return render_template('soilreportinput.html')

@app.route('/croprecomondation.html')
def recommendation_page():
    return render_template('croprecomondation.html')

@app.route('/api/process-report', methods=['POST'])
def process_report():
    data = request.json
    ocr_text = data.get('ocr_text', '')
    if not ocr_text: 
        return jsonify({'error': 'No OCR text provided.'}), 400
        
    extracted_data = extract_soil_data(ocr_text)
    
    if all(v == "Not Found" for v in extracted_data.values()): 
        return jsonify({'error': 'Could not extract key nutrient data. Please try again with a clearer image.'}), 400
        
    return jsonify(extracted_data)

@app.route('/api/get-recommendations', methods=['POST'])
def api_recommendations():
    data = request.json
    soil_data = data.get('soil', {})
    env_data = data.get('environment', {})
    recommendations = get_crop_recommendations(soil_data, env_data)
    return jsonify(recommendations)

if __name__ == '__main__':
    app.run(debug=True)