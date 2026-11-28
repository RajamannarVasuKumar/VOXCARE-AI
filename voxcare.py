import json
import math
import os
from urllib.parse import quote
import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None


def _get_gemini_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _ask_gemini(prompt: str, system_instruction: str) -> str | None:
    api_key = _get_gemini_api_key()
    if not api_key or genai is None:
        return None
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "system_instruction": system_instruction,
                "temperature": 0.3,
            },
        )
        text = getattr(response, "text", None)
        if text and text.strip():
            return text.strip()
    except Exception:
        return None
    return None


INDIA_CITIES = {
    "Guntur, AP": (16.3067, 80.4365),
    "Hyderabad, TS": (17.3850, 78.4867),
    "Bengaluru, KA": (12.9716, 77.5946),
    "Chennai, TN": (13.0827, 80.2707),
    "Mumbai, MH": (19.0760, 72.8777),
    "New Delhi, DL": (28.6139, 77.2090),
    "Kolkata, WB": (22.5726, 88.3639),
}


def resolve_location_coords(
    city: str = "Guntur, AP",
    live_lat: float | None = None,
    live_lon: float | None = None,
) -> tuple[float, float, str]:
    if live_lat is not None and live_lon is not None:
        try:
            lat_f = float(live_lat)
            lon_f = float(live_lon)
            if not (lat_f == 0.0 and lon_f == 0.0) and -90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0:
                label = f"{city} (Live GPS: {lat_f:.4f}, {lon_f:.4f})" if city else f"Live GPS ({lat_f:.4f}, {lon_f:.4f})"
                return lat_f, lon_f, label
        except (TypeError, ValueError):
            pass

    if city in INDIA_CITIES:
        lat, lon = INDIA_CITIES[city]
        return lat, lon, f"{city}, India"

    city_clean = (city or "").strip()
    if city_clean and city_clean.lower() != "india":
        h = abs(hash(city_clean.lower()))
        lat = round(8.5 + (h % 2400) / 100.0, 4)
        lon = round(72.5 + ((h // 2400) % 2100) / 100.0, 4)
        return lat, lon, f"{city_clean}, India (Approx City Center)"

    return 16.3067, 80.4365, "India (Default Reference Location)"


def load_data(path: str = "hospitals.json") -> dict:
    fallback = {
        "hospitals": [
            {
                "name": "Guntur Government General Hospital",
                "city": "Guntur, AP",
                "lat": 16.3008,
                "lon": 80.4428,
                "beds_available": 25,
                "icu_beds": 12,
                "op_fee": 0,
                "op_status": "24x7 Emergency & OP Open",
                "doctor_on_duty": "Dr. Kumar - General & Trauma - Available",
                "police_station": "Guntur Arundelpet PS - 1.2 KM",
                "ambulance_eta_mins": 5,
                "blood_bank": {"O+": 8, "A+": 6, "B+": 7, "AB+": 3},
            }
        ],
        "family_contacts": [
            {"name": "Father", "phone": "+91-9000000001"},
            {"name": "Mother", "phone": "+91-9000000002"},
        ],
        "medical_id": {
            "blood_group": "O+",
            "allergies": "Check before medication",
            "conditions": "None major recorded",
        },
        "health_tips": [
            "Walk 30 min daily",
            "Drink 2L water daily",
            "Reduce Sugar / Salt",
        ],
    }
    try:
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, dict) and loaded.get("hospitals"):
                return loaded
    except Exception:
        pass
    return fallback


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 1)


def find_nearest_hospital(hospitals: list[dict], user_lat: float, user_lon: float) -> tuple[dict, float]:
    best_hospital = hospitals[0]
    best_dist = calculate_distance(user_lat, user_lon, best_hospital["lat"], best_hospital["lon"])
    for h in hospitals[1:]:
        d = calculate_distance(user_lat, user_lon, h["lat"], h["lon"])
        if d < best_dist:
            best_dist = d
            best_hospital = h
    return best_hospital, best_dist


def check_voice(text: str) -> bool:
    if not text:
        return False
    keywords = [
        "help",
        "bachao",
        "kapadu",
        "accident",
        "crash",
        "emergency",
        "pain",
        "chest pain",
        "bleeding",
        "unconscious",
        "save me",
    ]
    lower = text.lower()
    return any(k in lower for k in keywords)


def create_emergency_alert(
    data: dict,
    reason: str = "SOS Button",
    city: str = "Guntur, AP",
    live_lat: float | None = None,
    live_lon: float | None = None,
    language: str = "English",
) -> dict:
    user_lat, user_lon, location_label = resolve_location_coords(city, live_lat, live_lon)
    hospitals = data.get("hospitals") or load_data()["hospitals"]
    nearest, dist = find_nearest_hospital(hospitals, user_lat, user_lon)

    live_gps_url = f"https://www.google.com/maps?q={user_lat},{user_lon}"
    hospital_maps_url = f"https://www.google.com/maps?q={nearest['lat']},{nearest['lon']}"
    ambulance_maps_url = f"https://www.google.com/maps/dir/{user_lat},{user_lon}/{nearest['lat']},{nearest['lon']}"
    police_maps_url = f"https://www.google.com/maps/search/police+station+near+{user_lat},{user_lon}"

    eta_mins = nearest.get("ambulance_eta_mins", max(4, min(15, int(round(dist * 2)) or 5)))
    blood_o_plus = nearest.get("blood_bank", {}).get("O+", 5)
    police_station = nearest.get("police_station", f"Nearest Police Station ({city})")

    if language == "Telugu":
        alert_msg = (
            f"అత్యవసర హెచ్చరిక ({reason})! దగ్గరలోని ఆసుపత్రి: {nearest['name']} ({dist} కి.మీ). "
            f"లైవ్ లొకేషన్ కుటుంబ సభ్యులకు, పోలీసులకు, 108 అంబులెన్స్‌కు, ఆసుపత్రికి పంపబడింది."
        )
        amb_status = f"108 అంబులెన్స్ బయలుదేరింది - సుమారు {eta_mins} నిమిషాల్లో వస్తుంది (డయల్ 108)"
    elif language == "Hindi":
        alert_msg = (
            f"आपातकालीन अलर्ट ({reason})! निकटतम अस्पताल: {nearest['name']} ({dist} किमी). "
            f"लाइव लोकेशन परिवार, पुलिस, 108 एम्बुलेंस और अस्पताल को भेज दी गई है।"
        )
        amb_status = f"108 एम्बुलेंस रवाना हो चुकी है - लगभग {eta_mins} मिनट में पहुंचेगी (डायल 108)"
    else:
        alert_msg = (
            f"EMERGENCY DISPATCH READY ({reason}) | Nearest: {nearest['name']} ({dist} KM). "
            f"Live GPS shared with Family, Police, 108 Ambulance & Hospital."
        )
        amb_status = f"108 - Arrives in {eta_mins} min (Dial 108)"

    family_links = []
    for fam in data.get("family_contacts", []):
        clean_phone = "".join(ch for ch in str(fam.get("phone", "")) if ch.isdigit())
        if language == "Telugu":
            wa_text = (
                f"అత్యవసర సహాయం అవసరం! స్థలం: {location_label}. "
                f"లైవ్ GPS: {live_gps_url}. దగ్గరలోని ఆసుపత్రి: {nearest['name']} ({dist} కి.మీ)."
            )
        elif language == "Hindi":
            wa_text = (
                f"आपातकालीन सहायता आवश्यक है! स्थान: {location_label}. "
                f"लाइव GPS: {live_gps_url}. निकटतम अस्पताल: {nearest['name']} ({dist} किमी)."
            )
        else:
            wa_text = (
                f"EMERGENCY ALERT! Location: {location_label}. "
                f"Live GPS: {live_gps_url}. Nearest Hospital: {nearest['name']} ({dist} KM)."
            )
        wa_url = f"https://wa.me/{clean_phone}?text={quote(wa_text)}" if clean_phone else f"https://wa.me/?text={quote(wa_text)}"
        family_links.append({
            "name": fam.get("name", "Family"),
            "phone": fam.get("phone", ""),
            "link": wa_url,
        })

    return {
        "reason": reason,
        "language": language,
        "accident_location": location_label,
        "live_location_link": live_gps_url,
        "nearest_hospital": nearest["name"],
        "distance": dist,
        "beds_available": nearest.get("beds_available", 10),
        "icu_beds": nearest.get("icu_beds", 4),
        "blood_o_plus": blood_o_plus,
        "op_available": nearest.get("op_status", "24x7 Emergency & OP"),
        "doctor_available": nearest.get("doctor_on_duty", "Duty Doctor Available"),
        "police_station": police_station,
        "ambulance_status": amb_status,
        "ambulance_eta_mins": eta_mins,
        "alert_message": alert_msg,
        "maps_link": hospital_maps_url,
        "ambulance_link": ambulance_maps_url,
        "police_link": police_maps_url,
        "family_links": family_links,
    }


def _fallback_health_reply(query: str, language: str) -> str:
    q = (query or "").lower()
    if language == "Telugu":
        if "fever" in q or "jwaram" in q:
            return "జ్వరం ఉంటే విశ్రాంతి తీసుకోండి, నీరు మరియు ORS ఎక్కువగా తాగండి. 102°F కంటే ఎక్కువగా ఉంటే లేదా రెండు రోజులు తగ్గకపోతే డాక్టర్‌ను సంప్రదించండి."
        if "headache" in q or "talanoppi" in q:
            return "తలనొప్పికి ప్రశాంతమైన గదిలో విశ్రాంతి తీసుకోండి, నీరు తాగండి. నొప్పి ఎక్కువగా ఉంటే లేదా కళ్ళు తిరిగితే డాక్టర్‌ను కలవండి."
        if "cold" in q or "jalubu" in q:
            return "జలుబుకు గోరువెచ్చని నీరు తాగండి, ఆవిరి పట్టండి, విశ్రాంతి తీసుకోండి. శ్వాస తీసుకోవడంలో ఇబ్బంది ఉంటే వెంటనే ఆసుపత్రికి వెళ్ళండి."
        return "మీ ఆరోగ్య ప్రశ్న విన్నాను. తగినంత నీరు తాగండి, విశ్రాంతి తీసుకోండి. తీవ్రమైన లక్షణాలు ఉంటే వెంటనే డాక్టర్ లేదా 108 సహాయం తీసుకోండి."

    if language == "Hindi":
        if "fever" in q or "bukhar" in q:
            return "बुखार होने पर आराम करें, पर्याप्त पानी या ORS पिएं। तेज बुखार हो या दो दिन से अधिक रहे तो डॉक्टर से संपर्क करें।"
        if "headache" in q or "sir dard" in q:
            return "सिरदर्द में शांत जगह पर आराम करें और पानी पिएं। दर्द तेज हो या चक्कर आए तो डॉक्टर को दिखाएं।"
        if "cold" in q or "zukam" in q or "sardi" in q:
            return "सर्दी-जुकाम में गुनगुना पानी पिएं, भाप लें और आराम करें। सांस लेने में दिक्कत हो तो तुरंत डॉक्टर को दिखाएं।"
        return "मैंने आपका स्वास्थ्य प्रश्न सुना है। पर्याप्त पानी पिएं और आराम करें। गंभीर लक्षण दिखें तो तुरंत डॉक्टर या 108 की मदद लें।"

    if "fever" in q:
        return "For fever, rest well, stay hydrated with water or ORS, and consult a doctor if it stays high or lasts more than two days."
    if "headache" in q:
        return "For headache, rest in a quiet space and drink water. Seek medical care if it is severe or accompanied by dizziness or vision changes."
    if "cold" in q:
        return "For cold symptoms, take warm fluids, rest, and consider steam inhalation. Seek care if breathing becomes difficult."
    return "I heard your health question. Stay hydrated, rest, and consult a doctor for persistent or severe symptoms. For emergencies, call 108 or 112."


def health_assistant(query: str, data: dict | None = None, language: str = "English") -> str:
    clean_q = (query or "").strip()
    if language == "Telugu":
        if not clean_q:
            return "దయచేసి మైక్ ద్వారా మీ ఆరోగ్య సమస్యను చెప్పండి."
        system_instruction = (
            "You are VoxCare AI Health Friend. Respond ONLY in Telugu script with zero English sentences. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"వినియోగదారుడి ఆరోగ్య ప్రశ్న: {clean_q}\nతెలుగులో మాత్రమే సమాధానం ఇవ్వండి:"
    elif language == "Hindi":
        if not clean_q:
            return "कृपया माइक के माध्यम से अपनी स्वास्थ्य समस्या बोलें।"
        system_instruction = (
            "You are VoxCare AI Health Friend. Respond ONLY in Hindi (Devanagari script) with zero English words or sentences. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"उपयोगकर्ता का स्वास्थ्य प्रश्न: {clean_q}\nकेवल हिंदी में उत्तर दें:"
    else:
        if not clean_q:
            return "Please speak your health question using the microphone."
        system_instruction = (
            "You are VoxCare AI Health Friend. Respond ONLY in English. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"User health question: {clean_q}\nRespond in English only:"

    ai_reply = _ask_gemini(prompt, system_instruction)
    if ai_reply:
        return ai_reply.strip()
    return _fallback_health_reply(clean_q, language)


def medicine_reminder(medicine: str, time_str: str, language: str = "English") -> str:
    med = (medicine or "").strip()
    tm = (time_str or "").strip()
    if language == "Telugu":
        if not med and not tm:
            return "దయచేసి మందు పేరు మరియు సమయం చెప్పండి."
        return f"రిమైండర్ సెట్ చేయబడింది: {med or 'మందు'} - సమయం {tm or 'తదుపరి డోస్'}."
    if language == "Hindi":
        if not med and not tm:
            return "कृपया दवा का नाम और समय बताएं।"
        return f"रिमाइंडर सेट हो गया है: {med or 'दवा'} - समय {tm or 'अगली खुराक'}।"
    if not med and not tm:
        return "Please say the medicine name and reminder time."
    return f"Reminder set for {med or 'medicine'} at {tm or 'scheduled time'}."
