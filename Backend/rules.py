from typing import Optional
UNITS = {
    "bp": "mmHg",
    "glucose": "mg/dL",
    "hemoglobin": "g/dL",
    "platelets": "per µL",
    "weight": "kg",
    "height": "cm",
}
# A dictionary (lookup table): give it "bp", get back "mmHg".

def classify_bp(systolic: float, diastolic: float) -> str:
    if systolic >= 180 or diastolic >= 120:
        return "critical"      # hypertensive crisis range
    if systolic >= 140 or diastolic >= 90:
        return "high"
    if systolic < 90 or diastolic < 60:
        return "low"
    return "normal"
# Checked from most severe to least severe; the first match wins.

def classify(vital_type: str, value: float, value2: Optional[float], sex: str) -> str:
    if vital_type == "bp":
        return classify_bp(value, value2)

    if vital_type == "hemoglobin":
        lower_limit = 13.0 if sex == "male" else 12.0
        # Normal haemoglobin differs by sex.
        if value < 7:
            return "critical"
        if value < lower_limit:
            return "low"
        return "normal"

    if vital_type == "platelets":
        if value < 20000:
            return "critical"
        if value < 150000:
            return "low"
        if value > 450000:
            return "high"
        return "normal"

    if vital_type == "glucose":     # treated as fasting sugar here
        if value < 54 or value > 300:
            return "critical"
        if value < 70:
            return "low"
        if value >= 126:
            return "high"
        if value >= 100:
            return "high"           # pre-diabetic range; refine later with fasting/random types
        return "normal"

    return "recorded"
    # Weight and height are just stored. We'll calculate BMI later.

RED_FLAG_PHRASES = [
    "chest pain", "can't breathe", "cannot breathe", "difficulty breathing",
    "shortness of breath", "fainted", "unconscious", "seizure", "stroke",
    "slurred speech", "severe bleeding", "vomiting blood", "suicide",
    "want to die", "paralysis", "coughing blood",
]


def has_red_flag(text: str) -> bool:
    text = text.lower()
    return any(phrase in text for phrase in RED_FLAG_PHRASES)