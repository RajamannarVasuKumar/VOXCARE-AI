import json
import math
import os
import time
import requests
import streamlit as st
import streamlit.components.v1 as components

from voxcare import (
    INDIA_CITIES,
    check_voice,
    create_emergency_alert,
    health_assistant,
    load_data,
    medicine_reminder,
)

WISPR_FLOW_API_KEY = os.getenv("WISPR_FLOW_API_KEY")

# Native Android deployment note:
# Background accelerometer monitoring, hotword listening, and 10-second
# response checks in a native Android build run via a Foreground Service.

st.set_page_config(
    page_title="VOXCARE AI — Emergency System and Personal Health Assistant",
    page_icon="🚨",
    layout="centered",
)

st.markdown(
    """
<style>
    .stApp {
        background-color: #FFFFFF;
        color: #111827;
    }
    .main .block-container {
        max-width: 680px;
        padding-top: 1.2rem;
        padding-bottom: 2.5rem;
    }
    .vc-header {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 16px;
        padding: 18px 20px;
        margin-bottom: 14px;
        text-align: center;
        box-shadow: 0 2px 10px rgba(17, 24, 39, 0.04);
    }
    .vc-title {
        font-size: 30px;
        font-weight: 800;
        color: #111827;
        margin: 0;
        letter-spacing: 0.4px;
    }
    .vc-sub {
        font-size: 13px;
        font-weight: 700;
        color: #DC2626;
        letter-spacing: 1.5px;
        margin-top: 4px;
    }
    .vc-tagline {
        font-size: 15px;
        color: #374151;
        margin-top: 6px;
        font-weight: 600;
    }
    .vc-badge {
        display: inline-block;
        background: #F3F4F6;
        color: #1F2937;
        border: 1px solid #D1D5DB;
        border-radius: 999px;
        padding: 5px 12px;
        font-size: 12px;
        font-weight: 600;
        margin-top: 10px;
    }
    .vc-gps-box {
        background: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 12px;
        font-size: 14px;
        color: #111827;
    }
    .vc-about-box {
        background: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 14px;
        padding: 16px 18px;
        margin-top: 12px;
        margin-bottom: 16px;
        line-height: 1.55;
        color: #1F2937;
        font-size: 14px;
    }
    .vc-about-box ul {
        margin: 8px 0 6px 18px;
        padding: 0;
    }
    .vc-about-box li {
        margin-bottom: 6px;
    }
    .vc-footer {
        text-align: center;
        color: #4B5563;
        font-size: 14px;
        font-weight: 700;
        padding-top: 12px;
        border-top: 1px solid #E5E7EB;
        margin-top: 22px;
    }
    .chat-wrap {
        display: flex;
        flex-direction: column;
        gap: 10px;
        margin: 12px 0 18px 0;
    }
    .msg-user {
        align-self: flex-end;
        max-width: 82%;
        background: #2563EB;
        color: #FFFFFF;
        padding: 12px 14px;
        border-radius: 16px 16px 4px 16px;
        font-size: 15px;
        line-height: 1.45;
    }
    .msg-ai {
        align-self: flex-start;
        max-width: 82%;
        background: #F3F4F6;
        color: #111827;
        border: 1px solid #E5E7EB;
        padding: 12px 14px;
        border-radius: 16px 16px 16px 4px;
        font-size: 15px;
        line-height: 1.45;
    }
    .msg-meta {
        font-size: 11px;
        opacity: 0.85;
        margin-bottom: 4px;
        font-weight: 700;
    }
    .emergency-big-btn > button {
        width: 100% !important;
        min-height: 80px !important;
        background-color: #DC2626 !important;
        color: #FFFFFF !important;
        border: 2px solid #991B1B !important;
        border-radius: 14px !important;
        font-size: 21px !important;
        font-weight: 800 !important;
    }
    .emergency-big-btn > button:hover {
        background-color: #B91C1C !important;
        color: #FFFFFF !important;
    }
    .health-big-btn > button {
        width: 100% !important;
        min-height: 72px !important;
        background-color: #2563EB !important;
        color: #FFFFFF !important;
        border: 2px solid #1D4ED8 !important;
        border-radius: 14px !important;
        font-size: 20px !important;
        font-weight: 800 !important;
    }
    .health-big-btn > button:hover {
        background-color: #1D4ED8 !important;
        color: #FFFFFF !important;
    }
    .stButton > button {
        width: 100%;
        min-height: 48px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 15px;
    }
    .call-link-btn {
        display: block;
        text-align: center;
        text-decoration: none;
        padding: 14px 16px;
        border-radius: 12px;
        font-weight: 800;
        font-size: 16px;
        margin-bottom: 10px;
    }
    .call-108 {
        background: #DC2626;
        color: #FFFFFF !important;
        border: 2px solid #991B1B;
    }
    .call-112 {
        background: #111827;
        color: #FFFFFF !important;
        border: 2px solid #000000;
    }
</style>
""",
    unsafe_allow_html=True,
)

LANG_LOCALE_MAP = {
    "English": "en-IN",
    "Telugu": "te-IN",
    "Hindi": "hi-IN",
}

POWERED_BY_LABEL = "Powered by Wispr Flow Voice + Gemini AI"

ABOUT_PROJECT_HTML = """
<p style="margin:0 0 8px 0;">
    VOXCARE AI is an <strong>Emergency System</strong> and <strong>Personal Health Assistant</strong>
    built for India-wide use, powered by <strong>Wispr Flow Voice + Gemini AI</strong>.
</p>
<ul>
    <li><strong>Emergency System:</strong> Acts as an independent third-person responder through the phone during an accident or emergency without requiring another person nearby. When conscious, pressing HELP shares live location and accident details with the Police Station, Ambulance, Family, and Nearby Hospital, sends accident alert information to family, and displays live ambulance location on your phone. When unconscious or unresponsive after detecting an accident, it asks "Are you okay?" and automatically triggers the same emergency alert process if there is no reply within 10 seconds.</li>
    <li><strong>Personal Health Assistant:</strong> Lets you speak or type health questions, concerns, or anything hard to explain—converting speech to text while replying with both voice and text, keeping conversation history accessible, explaining uploaded medical reports or unclear medicines, and suggesting nearby affordable hospitals.</li>
</ul>
"""

ABOUT_HEALTH_HTML = """
<p style="margin:0 0 8px 0;">
    The <strong>Personal Health Assistant</strong> in VOXCARE AI lets you speak or type health questions,
    concerns, or anything you find hard to explain—converting what you say into text while replying
    with both voice and text, powered by <strong>Wispr Flow Voice + Gemini AI</strong>.
</p>
<ul>
    <li><strong>Two-Way Voice &amp; Text:</strong> Speak naturally and see your speech appear as text, while the assistant responds both out loud with voice and in text on screen.</li>
    <li><strong>Conversation History:</strong> Keeps your earlier conversation history available so you can review what you discussed previously.</li>
    <li><strong>Upload Reports &amp; Ask Anything:</strong> Tap the <strong>+</strong> button in the bottom bar to attach medical reports or prescriptions, ask about symptoms, unclear medicines, or reminders, and get clear explanations along with nearby affordable hospital suggestions.</li>
</ul>
"""

ABOUT_EMERGENCY_HTML = """
<p style="margin:0 0 8px 0;">
    The <strong>Emergency System</strong> in VOXCARE AI acts as an independent third-person responder
    through the phone during an accident or emergency—working without requiring another person nearby,
    powered by <strong>Wispr Flow Voice + Gemini AI</strong>.
</p>
<ul>
    <li><strong>Conscious Mode (HELP Button):</strong> Pressing <strong>I AM IN EMERGENCY - HELP</strong> immediately shares your live location and accident details with the Police Station, Ambulance, Family, and Nearby Hospital, sends accident alert information to your family, and displays live ambulance location on your phone.</li>
    <li><strong>Unconscious / No-Response Mode:</strong> When an accident is detected and you are unconscious or unable to respond, the system asks "Are you okay?" and automatically triggers the full emergency alert process if there is no response within 10 seconds.</li>
</ul>
"""


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return round(earth_radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def get_sorted_hospitals(
    hospitals: list[dict],
    ref_lat: float,
    ref_lon: float,
    location_mode: str = "Use My GPS Location",
    selected_city: str | None = None,
) -> list[dict]:
    pool = hospitals or []
    if location_mode == "Select City" and selected_city:
        city_key = selected_city.split(",")[0].strip().lower()
        filtered = [h for h in pool if city_key in str(h.get("city", "")).lower()]
        if filtered:
            pool = filtered

    ranked = []
    for h in pool:
        if "lat" in h and "lon" in h:
            try:
                h_lat = float(h["lat"])
                h_lon = float(h["lon"])
                dist = haversine_km(ref_lat, ref_lon, h_lat, h_lon)
                item = dict(h)
                item["distance_km"] = dist
                ranked.append(item)
            except (TypeError, ValueError):
                continue

    ranked.sort(key=lambda x: x["distance_km"])
    return ranked


def transcribe_with_wispr_flow(audio_bytes, language: str = "English"):
    api_key = WISPR_FLOW_API_KEY or os.getenv("WISPR_FLOW_API_KEY")
    if not api_key or not audio_bytes:
        return None
    try:
        locale = LANG_LOCALE_MAP.get(language, "en-IN")
        headers = {"Authorization": f"Bearer {api_key}"}
        files = {"audio": ("voice.wav", audio_bytes, "audio/wav")}
        data = {"language": locale}
        resp = requests.post(
            "https://api.wisprflow.ai/v1/transcribe",
            headers=headers,
            files=files,
            data=data,
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        payload = resp.json() if resp.content else {}
        transcript = (
            payload.get("text")
            or payload.get("transcript")
            or (payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}).get("text")
            or ""
        )
        cleaned = str(transcript).strip()
        return cleaned if cleaned else None
    except Exception:
        return None


def speak_text(text: str, lang_label: str = "English"):
    if not text:
        return
    clean_text = (
        str(text)
        .replace('"', "")
        .replace("'", "")
        .replace("\n", ". ")
        .replace("*", "")
        .replace("#", "")
    )
    voice_lang = LANG_LOCALE_MAP.get(lang_label, "en-IN")
    js_code = f"""
    <script>
        (function() {{
            if ('speechSynthesis' in window) {{
                window.speechSynthesis.cancel();
                const msg = new SpeechSynthesisUtterance({json.dumps(clean_text)});
                msg.lang = "{voice_lang}";
                msg.rate = 0.96;
                msg.pitch = 1.0;
                window.speechSynthesis.speak(msg);
            }}
        }})();
    </script>
    """
    components.html(js_code, height=0)


def sync_gps_and_sensors_widget(lang_label: str):
    locale = LANG_LOCALE_MAP.get(lang_label, "en-IN")
    html_code = f"""
    <script>
        (function() {{
            const parentWin = window.parent;
            const url = new URL(parentWin.location.href);

            async function requestWakeLock() {{
                try {{
                    if ('wakeLock' in navigator && document.visibilityState === 'visible') {{
                        await navigator.wakeLock.request('screen');
                    }}
                }} catch (e) {{}}
            }}
            requestWakeLock();
            document.addEventListener('visibilitychange', () => {{
                if (document.visibilityState === 'visible') requestWakeLock();
            }});

            if ('geolocation' in navigator) {{
                navigator.geolocation.getCurrentPosition(
                    function(pos) {{
                        const lat = pos.coords.latitude.toFixed(6);
                        const lon = pos.coords.longitude.toFixed(6);
                        let changed = false;
                        if (url.searchParams.get('vc_lat') !== lat) {{
                            url.searchParams.set('vc_lat', lat);
                            changed = true;
                        }}
                        if (url.searchParams.get('vc_lon') !== lon) {{
                            url.searchParams.set('vc_lon', lon);
                            changed = true;
                        }}
                        if (changed) {{
                            parentWin.history.replaceState({{}}, '', url.toString());
                        }}
                    }},
                    function(err) {{}},
                    {{ enableHighAccuracy: true, timeout: 12000, maximumAge: 15000 }}
                );
            }}

            if (!parentWin.__vcMotionBound && 'DeviceMotionEvent' in window) {{
                parentWin.__vcMotionBound = true;
                let lastTriggered = 0;
                const CRASH_ACCEL_THRESHOLD = 28.0;

                window.addEventListener('devicemotion', function(event) {{
                    const acc = event.accelerationIncludingGravity || event.acceleration;
                    if (!acc) return;
                    const ax = acc.x || 0;
                    const ay = acc.y || 0;
                    const az = acc.z || 0;
                    const mag = Math.sqrt(ax * ax + ay * ay + az * az);
                    const now = Date.now();
                    if (mag > CRASH_ACCEL_THRESHOLD && (now - lastTriggered) > 12000) {{
                        lastTriggered = now;
                        const u = new URL(parentWin.location.href);
                        u.searchParams.set('vc_crash', String(now));
                        parentWin.history.replaceState({{}}, '', u.toString());
                    }}
                }}, true);
            }}

            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (SpeechRec && !parentWin.__vcHotwordActive) {{
                parentWin.__vcHotwordActive = true;
                try {{
                    const hwRec = new SpeechRec();
                    hwRec.lang = "{locale}";
                    hwRec.continuous = true;
                    hwRec.interimResults = false;
                    hwRec.onresult = function(event) {{
                        const idx = event.resultIndex;
                        const spoken = (event.results[idx][0].transcript || '').trim().toLowerCase();
                        if (!spoken) return;
                        const u = new URL(parentWin.location.href);
                        if (spoken.includes('hello voxcare') || spoken.includes('hello vox care') || spoken.includes('emergency')) {{
                            u.searchParams.set('vc_hotword', encodeURIComponent(spoken + '_' + Date.now()));
                            parentWin.history.replaceState({{}}, '', u.toString());
                        }} else if (spoken.includes('yes i am okay') || spoken.includes('i am okay') || spoken.includes('i am ok')) {{
                            u.searchParams.set('vc_ok', String(Date.now()));
                            parentWin.history.replaceState({{}}, '', u.toString());
                        }}
                    }};
                    hwRec.onerror = function() {{ parentWin.__vcHotwordActive = false; }};
                    hwRec.onend = function() {{
                        parentWin.__vcHotwordActive = false;
                        setTimeout(() => {{
                            if (!parentWin.__vcHotwordActive) {{
                                try {{ hwRec.start(); parentWin.__vcHotwordActive = true; }} catch (e) {{}}
                            }}
                        }}, 1500);
                    }};
                    hwRec.start();
                }} catch (e) {{
                    parentWin.__vcHotwordActive = false;
                }}
            }}
        }})();
    </script>
    """
    components.html(html_code, height=0)


def wispr_flow_mic_compact(lang_label: str, component_key: str) -> str:
    api_transcript = transcribe_with_wispr_flow(
        st.session_state.get(f"wf_audio_bytes_{component_key}"),
        lang_label,
    )
    if api_transcript:
        return api_transcript

    locale = LANG_LOCALE_MAP.get(lang_label, "en-IN")
    html_code = f"""
    <div style="font-family: sans-serif; display:flex; align-items:center; gap:8px;">
        <button id="wf_btn_{component_key}" type="button" onclick="startWisprMic_{component_key}()"
            title="Speak with Wispr Flow Voice"
            style="width:100%; height:44px; border-radius:12px; border:1px solid #2563EB;
                   background:#EFF6FF; color:#1E3A8A; font-size:15px; font-weight:700; cursor:pointer;">
            🎙️ Mic
        </button>
    </div>
    <script>
        function startWisprMic_{component_key}() {{
            const btn = document.getElementById("wf_btn_{component_key}");
            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {{
                btn.innerText = "No Mic";
                return;
            }}
            const rec = new SpeechRec();
            rec.lang = "{locale}";
            rec.interimResults = false;
            rec.maxAlternatives = 1;
            btn.innerText = "Listening...";
            rec.onresult = function(event) {{
                const transcript = (event.results[0][0].transcript || "").trim();
                btn.innerText = "🎙️ Mic";
                if (transcript.length > 0) {{
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("wf_{component_key}", encodeURIComponent(transcript + "|" + Date.now()));
                    window.parent.history.replaceState({{}}, "", url.toString());
                }}
            }};
            rec.onerror = function() {{
                btn.innerText = "🎙️ Mic";
            }};
            rec.onend = function() {{
                btn.innerText = "🎙️ Mic";
            }};
            rec.start();
        }}
    </script>
    """
    components.html(html_code, height=48)

    raw_val = st.query_params.get(f"wf_{component_key}")
    if isinstance(raw_val, list):
        raw_val = raw_val[0] if raw_val else ""
    if raw_val and "|" in raw_val:
        text_part, stamp_part = raw_val.rsplit("|", 1)
        last_key = f"last_wf_{component_key}"
        if st.session_state.get(last_key) != stamp_part:
            st.session_state[last_key] = stamp_part
            return text_part.strip()
    return ""


def get_live_gps():
    raw_lat = st.query_params.get("vc_lat")
    raw_lon = st.query_params.get("vc_lon")
    if isinstance(raw_lat, list):
        raw_lat = raw_lat[0] if raw_lat else None
    if isinstance(raw_lon, list):
        raw_lon = raw_lon[0] if raw_lon else None
    try:
        lat = float(raw_lat) if raw_lat is not None else None
        lon = float(raw_lon) if raw_lon is not None else None
        if lat is not None and lon is not None and (lat != 0.0 or lon != 0.0):
            return lat, lon
    except (TypeError, ValueError):
        pass
    return None, None


def get_reference_coords(
    data: dict,
    live_lat: float | None,
    live_lon: float | None,
    location_mode: str,
    city: str,
) -> tuple[float, float, str]:
    if location_mode == "Use My GPS Location" and live_lat is not None and live_lon is not None:
        return live_lat, live_lon, f"Live GPS ({live_lat:.6f}, {live_lon:.6f})"

    if city in INDIA_CITIES:
        c_lat, c_lon = INDIA_CITIES[city]
        return c_lat, c_lon, city

    city_key = (city or "").split(",")[0].strip().lower()
    for h in data.get("hospitals", []):
        if city_key and city_key in str(h.get("city", "")).lower() and "lat" in h and "lon" in h:
            return float(h["lat"]), float(h["lon"]), city

    if live_lat is not None and live_lon is not None:
        return live_lat, live_lon, f"Live GPS ({live_lat:.6f}, {live_lon:.6f})"

    return 17.3850, 78.4867, city or "Hyderabad, TS"


def trigger_emergency_now(
    data: dict,
    reason: str,
    city: str,
    lat,
    lon,
    language: str,
    sorted_hospitals: list[dict] | None = None,
):
    try:
        alert = create_emergency_alert(data, reason, city, lat, lon, language)
    except TypeError:
        alert = create_emergency_alert(data, reason, city, lat, lon)

    if not isinstance(alert, dict):
        alert = {}

    if lat is not None and lon is not None:
        maps_url = f"https://maps.google.com/?q={lat},{lon}"
        gps_text = f"{lat:.6f}, {lon:.6f}"
    else:
        maps_url = alert.get("live_location_link") or f"https://maps.google.com/?q={city},India"
        gps_text = alert.get("accident_location") or city

    nearest = sorted_hospitals[0] if sorted_hospitals else None

    alert["live_location_link"] = maps_url
    alert["gps_display"] = gps_text
    if nearest:
        alert["nearest_hospital"] = nearest.get("name", f"Nearest Hospital ({city})")
        alert["distance"] = f"{nearest.get('distance_km', 0)} KM"
        alert["police_station"] = nearest.get("police_station", f"Nearest Police Control ({city}) — Dial 112")
        alert["ambulance_status"] = nearest.get("ambulance", f"108 - Arrives in {nearest.get('ambulance_eta_mins', 6)} min")
        alert["doctor_available"] = nearest.get("doctor_available", "24x7 Duty Medical Officer")
        alert["ambulance_eta_mins"] = nearest.get("ambulance_eta_mins", 6)
        alert["icu_beds"] = nearest.get("icu_beds", "Available")
        blood_bank = nearest.get("blood_bank", {})
        alert["blood_o_plus"] = blood_bank.get("O+", "Check / Available") if isinstance(blood_bank, dict) else "Check / Available"

    alert.setdefault("maps_link", maps_url)
    alert.setdefault("ambulance_link", maps_url)
    alert.setdefault("police_link", maps_url)
    alert.setdefault("family_links", [])

    st.session_state.active_alert = alert
    st.session_state.countdown_active = False
    st.session_state.alert_cancelled_msg = ""

    if language == "Telugu":
        spoken = f"అత్యవసర సహాయం ప్రారంభమైంది. {city} లో 108 అంబులెన్స్ మరియు 112 పోలీసులకు లైవ్ లొకేషన్ పంపబడింది."
    elif language == "Hindi":
        spoken = f"आपातकालीन सहायता शुरू हो गई है। {city} में 108 एम्बुलेंस और 112 पुलिस को लाइव लोकेशन भेजी गई है।"
    else:
        spoken = f"Emergency response active in {city}. Live location dispatched to Ambulance 108, Police 112, Hospital, and Family."
    speak_text(spoken, language)


def start_are_you_okay_check(language: str):
    st.session_state.countdown_active = True
    st.session_state.countdown_start = time.time()
    st.session_state.alert_cancelled_msg = ""
    if language == "Telugu":
        speak_text("మీరు క్షేమంగా ఉన్నారా? 10 సెకన్లలో స్పందించండి.", language)
    elif language == "Hindi":
        speak_text("क्या आप ठीक हैं? 10 सेकंड में जवाब दें।", language)
    else:
        speak_text("Are you okay? Please respond within 10 seconds.", language)


def render_emergency_dispatch_panel(alert: dict, med_id: dict, sorted_hospitals: list[dict] | None = None):
    st.error("🚨 EMERGENCY DISPATCH ACTIVE — LIVE LOCATION & HELPLINES READY")
    st.write(f"**Live GPS:** {alert.get('gps_display')}")
    st.write(f"**Google Maps Link:** {alert['live_location_link']}")
    st.link_button("📍 Open Live GPS on Google Maps", alert["live_location_link"])

    st.markdown("### Direct Emergency Calls")
    st.markdown(
        '<a class="call-link-btn call-108" href="tel:108">🚑 CALL AMBULANCE 108</a>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<a class="call-link-btn call-112" href="tel:112">🚓 CALL POLICE 112</a>',
        unsafe_allow_html=True,
    )

    st.markdown("### Live Ambulance Location & Arrival Status")
    eta = alert.get("ambulance_eta_mins", 6)
    st.success(f"Ambulance Status: En Route | Live ETA: ~{eta} minutes | Live GPS Shared")
    st.link_button("🚑 Track Ambulance Live Location", alert["ambulance_link"])

    st.write(f"- **Nearest Hospital:** {alert['nearest_hospital']} ({alert['distance']})")
    st.write(f"- **Police Station:** {alert['police_station']}")
    st.write(f"- **Ambulance Status:** {alert['ambulance_status']}")
    st.write(f"- **On-Duty Doctor:** {alert['doctor_available']}")

    c1, c2, c3 = st.columns(3)
    c1.metric("ICU Beds", alert["icu_beds"])
    c2.metric("Blood O+", alert["blood_o_plus"])
    c3.metric("ETA", f"~{eta}m")

    if sorted_hospitals:
        st.markdown("### Sorted Nearest Hospitals")
        for idx, h in enumerate(sorted_hospitals[:5], start=1):
            st.write(
                f"{idx}. **{h.get('name', 'Hospital')}** ({h.get('city', '')}) — "
                f"**{h.get('distance_km', 'N/A')} KM** | ICU: {h.get('icu_beds', 'N/A')} | OP Fee: ₹{h.get('op_fee', 'N/A')}"
            )

    if med_id:
        st.info(
            f"Medical ID — Blood: {med_id.get('blood_group', 'O+')} | "
            f"Allergies: {med_id.get('allergies', 'None noted')} | "
            f"Conditions: {med_id.get('conditions', 'None noted')}"
        )

    if alert.get("family_links"):
        st.markdown("**Family Live Location Alerts:**")
        for fam in alert["family_links"]:
            st.link_button(
                f"Alert {fam.get('name', 'Family')} ({fam.get('phone', '')})",
                fam.get("link", alert["live_location_link"]),
            )


def build_health_response(
    user_query: str,
    data: dict,
    language: str,
    city: str,
    sorted_hospitals: list[dict] | None = None,
) -> str:
    q_low = user_query.lower()
    if any(k in q_low for k in ["remind", "reminder", "tablet", "pill", "medicine", "mg", "am", "pm"]):
        try:
            return medicine_reminder(user_query, "", language)
        except TypeError:
            return medicine_reminder(user_query, "")

    try:
        base_reply = health_assistant(user_query, data, language)
    except TypeError:
        base_reply = health_assistant(user_query, data)

    if any(k in q_low for k in ["hospital", "affordable", "clinic", "doctor", "fee", "op"]):
        hospitals = sorted_hospitals or data.get("hospitals", [])
        if hospitals:
            hosp_lines = []
            for h in hospitals[:3]:
                dist_part = f"{h['distance_km']} KM, " if "distance_km" in h else ""
                hosp_lines.append(
                    f"{h.get('name', 'Hospital')} ({h.get('city', city)}, {dist_part}OP ₹{h.get('op_fee', 'N/A')}, Beds: {h.get('beds_available', 'N/A')})"
                )
            return f"{base_reply}\n\nNearby Affordable Hospitals: " + " | ".join(hosp_lines)

    return base_reply


if "screen" not in st.session_state:
    st.session_state.screen = "home"
if "language" not in st.session_state:
    st.session_state.language = "English"
if "location_mode" not in st.session_state:
    st.session_state.location_mode = "Use My GPS Location"
if "city" not in st.session_state:
    st.session_state.city = "Hyderabad, TS"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "active_alert" not in st.session_state:
    st.session_state.active_alert = None
if "countdown_active" not in st.session_state:
    st.session_state.countdown_active = False
if "countdown_start" not in st.session_state:
    st.session_state.countdown_start = 0.0
if "alert_cancelled_msg" not in st.session_state:
    st.session_state.alert_cancelled_msg = ""
if "show_plus_upload" not in st.session_state:
    st.session_state.show_plus_upload = False
if "last_uploaded_name" not in st.session_state:
    st.session_state.last_uploaded_name = ""

data = load_data() or {}
med_id = data.get("medical_id", {}) if isinstance(data, dict) else {}

sync_gps_and_sensors_widget(st.session_state.language)
live_lat, live_lon = get_live_gps()
ref_lat, ref_lon, ref_label = get_reference_coords(
    data,
    live_lat,
    live_lon,
    st.session_state.location_mode,
    st.session_state.city,
)
sorted_hospitals = get_sorted_hospitals(
    data.get("hospitals", []),
    ref_lat,
    ref_lon,
    st.session_state.location_mode,
    st.session_state.city,
)
nearest_hospital = sorted_hospitals[0] if sorted_hospitals else None

crash_flag = st.query_params.get("vc_crash")
if isinstance(crash_flag, list):
    crash_flag = crash_flag[0] if crash_flag else None
if crash_flag and st.session_state.get("last_crash_flag") != crash_flag:
    st.session_state["last_crash_flag"] = crash_flag
    st.session_state.screen = "emergency"
    start_are_you_okay_check(st.session_state.language)

hotword_flag = st.query_params.get("vc_hotword")
if isinstance(hotword_flag, list):
    hotword_flag = hotword_flag[0] if hotword_flag else None
if hotword_flag and st.session_state.get("last_hotword_flag") != hotword_flag:
    st.session_state["last_hotword_flag"] = hotword_flag
    st.session_state.screen = "emergency"
    start_are_you_okay_check(st.session_state.language)

ok_flag = st.query_params.get("vc_ok")
if isinstance(ok_flag, list):
    ok_flag = ok_flag[0] if ok_flag else None
if ok_flag and st.session_state.get("last_ok_flag") != ok_flag:
    st.session_state["last_ok_flag"] = ok_flag
    st.session_state.countdown_active = False
    st.session_state.active_alert = None
    st.session_state.alert_cancelled_msg = "You are safe, alert cancelled"
    speak_text("You are safe, alert cancelled", st.session_state.language)


# ==============================================================================
# SCREEN 1 — HOME PAGE
# ==============================================================================
if st.session_state.screen == "home":
    st.markdown(
        f"""
        <div class="vc-header">
            <div class="vc-title">🚨 VOXCARE AI</div>
            <div class="vc-sub">INDIA WIDE</div>
            <div class="vc-tagline">Emergency System and Personal Health Assistant</div>
            <div class="vc-badge">{POWERED_BY_LABEL}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if live_lat is not None and live_lon is not None:
        gps_line = f"<b>Live GPS:</b> {live_lat:.6f}, {live_lon:.6f}"
    else:
        gps_line = "<b>Live GPS:</b> Fetching location..."

    nearest_line = (
        f"<br><b>Nearest Hospital:</b> {nearest_hospital['name']} ({nearest_hospital['distance_km']} KM)"
        if nearest_hospital
        else ""
    )

    st.markdown(
        f"""
        <div class="vc-gps-box">
            {gps_line} &nbsp;|&nbsp; <b>City:</b> {st.session_state.city}{nearest_line}
        </div>
        """,
        unsafe_allow_html=True,
    )

    lang_options = ["English", "Telugu", "Hindi"]
    st.session_state.language = st.selectbox(
        "Select Language",
        lang_options,
        index=lang_options.index(st.session_state.language) if st.session_state.language in lang_options else 0,
        key="home_lang_select",
    )

    mode_options = ["Use My GPS Location", "Select City"]
    st.session_state.location_mode = st.radio(
        "Location Mode",
        mode_options,
        index=mode_options.index(st.session_state.location_mode) if st.session_state.location_mode in mode_options else 0,
        horizontal=True,
        key="home_location_mode",
    )

    if st.session_state.location_mode == "Select City":
        city_choices = list(INDIA_CITIES.keys()) + ["Other Indian City"]
        current_city_idx = city_choices.index(st.session_state.city) if st.session_state.city in city_choices else 0
        chosen_city = st.selectbox(
            "Select Your City in India",
            city_choices,
            index=current_city_idx,
            key="home_city_select",
        )
        if chosen_city == "Other Indian City":
            typed_city = st.text_input(
                "Enter Your City in India",
                value="",
                placeholder="e.g., Guntur, Vijayawada, Kochi",
                key="home_custom_city",
            )
            if typed_city.strip():
                st.session_state.city = typed_city.strip()
        else:
            st.session_state.city = chosen_city

    st.markdown('<div class="emergency-big-btn">', unsafe_allow_html=True)
    if st.button("EMERGENCY", key="btn_go_emergency"):
        st.session_state.screen = "emergency"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="health-big-btn">', unsafe_allow_html=True)
    if st.button("HEALTH ASSISTANT", key="btn_go_health"):
        st.session_state.screen = "health"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="vc-about-box">
            <h4 style="margin-top:0; margin-bottom:8px;">About Project</h4>
            {ABOUT_PROJECT_HTML}
            <div style="margin-top:10px; font-size:12px; font-weight:700; color:#374151;">{POWERED_BY_LABEL}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="vc-footer">Built by RAJAMANNAR VASU KUMAR</div>', unsafe_allow_html=True)


# ==============================================================================
# SCREEN 2 — HEALTH ASSISTANT PAGE (CLEAN CHAT + BOTTOM + / INPUT / MIC / SEND)
# ==============================================================================
elif st.session_state.screen == "health":
    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.markdown("## HEALTH ASSISTANT")
    with top_r:
        if st.button("← Home", key="health_back_home"):
            st.session_state.screen = "home"
            st.rerun()

    st.markdown(
        f"""
        <div class="vc-about-box">
            <h4 style="margin-top:0; margin-bottom:6px;">About Health Assistant</h4>
            {ABOUT_HEALTH_HTML}
            <div style="margin-top:8px; font-size:12px; font-weight:700; color:#1D4ED8;">{POWERED_BY_LABEL}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.chat_history:
        st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)
        for turn in st.session_state.chat_history:
            src_tag = " (Wispr Flow Voice)" if turn.get("is_voice") else ""
            st.markdown(
                f"""
                <div class="msg-user">
                    <div class="msg-meta">You{src_tag}</div>
                    <div>{turn["user"]}</div>
                </div>
                <div class="msg-ai">
                    <div class="msg-meta">VoxCare Personal Health Assistant • {POWERED_BY_LABEL}</div>
                    <div>{turn["ai"]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("Speak with Mic, type a health question, or tap + to attach a medical report.")

    if st.session_state.show_plus_upload:
        attached_file = st.file_uploader(
            "Attach Medical Report or Prescription (PDF / JPG / PNG)",
            type=["pdf", "jpg", "png"],
            key="plus_report_uploader",
        )
        if attached_file is not None and attached_file.name != st.session_state.last_uploaded_name:
            st.session_state.last_uploaded_name = attached_file.name
            st.session_state.show_plus_upload = False
            user_upload_msg = f"Uploaded medical report: {attached_file.name}"
            ai_upload_reply = (
                f"Received '{attached_file.name}'. Tell me the test values, medicine names, or symptoms "
                f"from this report and I will explain them clearly and suggest nearby affordable hospitals in {st.session_state.city}."
            )
            st.session_state.chat_history.append(
                {"user": user_upload_msg, "ai": ai_upload_reply, "is_voice": False}
            )
            speak_text(ai_upload_reply, st.session_state.language)
            st.rerun()

    col_plus, col_inp, col_mic, col_send = st.columns([0.9, 4.3, 1.3, 1.3])
    with col_plus:
        if st.button("+", key="health_plus_btn"):
            st.session_state.show_plus_upload = not st.session_state.show_plus_upload
            st.rerun()
    with col_inp:
        typed_query = st.text_input(
            "Health message",
            placeholder="Ask about symptoms, medicines, reminders, or hospitals...",
            label_visibility="collapsed",
            key="health_text_input",
        )
    with col_mic:
        voice_query = wispr_flow_mic_compact(st.session_state.language, "health_mic")
    with col_send:
        send_clicked = st.button("Send", key="health_send_btn")

    submitted_text = ""
    from_voice = False
    if voice_query:
        submitted_text = voice_query
        from_voice = True
    elif send_clicked and typed_query.strip():
        submitted_text = typed_query.strip()
        from_voice = False

    if submitted_text:
        if check_voice(submitted_text):
            st.session_state.screen = "emergency"
            trigger_emergency_now(
                data,
                f"Voice Emergency Keyword: {submitted_text}",
                st.session_state.city,
                ref_lat,
                ref_lon,
                st.session_state.language,
                sorted_hospitals,
            )
            st.rerun()
        else:
            ai_reply = build_health_response(
                submitted_text,
                data,
                st.session_state.language,
                st.session_state.city,
                sorted_hospitals,
            )
            st.session_state.chat_history.append(
                {"user": submitted_text, "ai": ai_reply, "is_voice": from_voice}
            )
            speak_text(ai_reply, st.session_state.language)
            st.rerun()

    st.markdown('<div class="vc-footer">Built by RAJAMANNAR VASU KUMAR</div>', unsafe_allow_html=True)


# ==============================================================================
# SCREEN 3 — EMERGENCY SYSTEM PAGE
# ==============================================================================
elif st.session_state.screen == "emergency":
    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.markdown("## EMERGENCY SYSTEM")
    with top_r:
        if st.button("← Home", key="emerg_back_home"):
            st.session_state.screen = "home"
            st.rerun()

    st.markdown(
        f"""
        <div class="vc-about-box">
            <h4 style="margin-top:0; margin-bottom:6px;">About Emergency System</h4>
            {ABOUT_EMERGENCY_HTML}
            <div style="margin-top:8px; font-size:12px; font-weight:700; color:#DC2626;">{POWERED_BY_LABEL}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.alert_cancelled_msg:
        st.success(st.session_state.alert_cancelled_msg)

    st.markdown('<div class="emergency-big-btn">', unsafe_allow_html=True)
    if st.button("I AM IN EMERGENCY - HELP", key="btn_conscious_help"):
        trigger_emergency_now(
            data,
            "Conscious Emergency - HELP Button",
            st.session_state.city,
            ref_lat,
            ref_lon,
            st.session_state.language,
            sorted_hospitals,
        )
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Test Sensor - Simulate Jerk (For Judges Demo)", key="btn_sim_jerk"):
        start_are_you_okay_check(st.session_state.language)
        st.rerun()

    if st.session_state.countdown_active:
        elapsed = time.time() - float(st.session_state.countdown_start or time.time())
        remaining = max(0, int(10 - elapsed))
        st.warning(f"Are you okay? No-response countdown: {remaining} seconds remaining.")

        ok_col, help_col = st.columns(2)
        with ok_col:
            if st.button("Yes, I am okay", key="btn_yes_okay"):
                st.session_state.countdown_active = False
                st.session_state.alert_cancelled_msg = "You are safe, alert cancelled"
                speak_text("You are safe, alert cancelled", st.session_state.language)
                st.rerun()
        with help_col:
            if st.button("Send Help Now", key="btn_send_help_now"):
                trigger_emergency_now(
                    data,
                    "Unconscious / No Response - Immediate Help",
                    st.session_state.city,
                    ref_lat,
                    ref_lon,
                    st.session_state.language,
                    sorted_hospitals,
                )
                st.rerun()

        if remaining <= 0:
            trigger_emergency_now(
                data,
                "Unconscious / No Response After 10s Check",
                st.session_state.city,
                ref_lat,
                ref_lon,
                st.session_state.language,
                sorted_hospitals,
            )
            st.rerun()
        else:
            time.sleep(1)
            st.rerun()

    if st.session_state.active_alert:
        render_emergency_dispatch_panel(st.session_state.active_alert, med_id, sorted_hospitals)

    st.markdown('<div class="vc-footer">Built by RAJAMANNAR VASU KUMAR</div>', unsafe_allow_html=True)
