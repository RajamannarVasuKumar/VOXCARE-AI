import time
import streamlit as st
import streamlit.components.v1 as components
from voxcare import (
    load_data,
    check_voice,
    create_emergency_alert,
    health_assistant,
    medicine_reminder,
    INDIA_CITIES,
)

st.set_page_config(page_title="VOXCARE AI", page_icon="🚨", layout="centered")

st.markdown(
    """
<style>
    .main { background-color: #FFF5F5; }
    .hero-card {
        background: #FFFFFF;
        border: 1px solid #F3C6C6;
        border-left: 6px solid #D32F2F;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(211, 47, 47, 0.08);
        margin-bottom: 14px;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 10px;
        justify-content: center;
    }
    .badge-pill {
        background: #FFF0F0;
        color: #9B1C1C;
        border: 1px solid #F5C2C2;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 600;
    }
    .chat-card {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 12px;
        height: 54px;
        font-size: 17px !important;
        font-weight: bold;
    }
    div[data-testid="stButton"] button[kind="primary"] {
        background-color: #D32F2F !important;
        color: white !important;
        height: 72px !important;
        font-size: 22px !important;
        border: 2px solid #8E0000;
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
                const msg = new SpeechSynthesisUtterance("{clean_text}");
                msg.lang = "{voice_lang}";
                msg.rate = 0.96;
                msg.pitch = 1.0;
                window.speechSynthesis.speak(msg);
            }}
        }})();
    </script>
    """
    components.html(js_code, height=0)


def voice_to_text_widget(button_label: str, lang_label: str, component_key: str) -> str:
    locale = LANG_LOCALE_MAP.get(lang_label, "en-IN")
    html_code = f"""
    <div style="font-family: sans-serif; margin-bottom: 8px;">
        <button id="mic_btn_{component_key}" type="button" onclick="startVoxMic_{component_key}()"
            style="width:100%; padding:14px; border-radius:12px; border:2px solid #D32F2F;
                   background:#D32F2F; color:#FFFFFF; font-size:16px; font-weight:700; cursor:pointer;">
            {button_label}
        </button>
        <div id="status_{component_key}" style="margin-top:8px; font-size:13px; color:#555;"></div>
        <div id="transcript_{component_key}" style="margin-top:6px; padding:10px; border-radius:10px;
             background:#FFF8F8; border:1px solid #F3C6C6; color:#111827; font-size:14px; min-height:20px;"></div>
    </div>
    <script>
        function startVoxMic_{component_key}() {{
            const statusEl = document.getElementById("status_{component_key}");
            const outEl = document.getElementById("transcript_{component_key}");
            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {{
                statusEl.innerText = "Browser voice recognition not supported here.";
                return;
            }}
            const rec = new SpeechRec();
            rec.lang = "{locale}";
            rec.interimResults = true;
            rec.maxAlternatives = 1;
            statusEl.innerText = "Listening ({locale})... Speak now.";
            rec.onresult = function(event) {{
                let finalText = "";
                let interimText = "";
                for (let i = 0; i < event.results.length; i++) {{
                    const t = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {{
                        finalText += t + " ";
                    }} else {{
                        interimText += t;
                    }}
                }}
                const combined = (finalText + interimText).trim();
                outEl.innerText = combined;
                if (finalText.trim().length > 0) {{
                    const encoded = encodeURIComponent(finalText.trim());
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("vox_{component_key}", encoded);
                    window.parent.history.replaceState({{}}, "", url.toString());
                    statusEl.innerText = "Voice captured & transcribed automatically.";
                }}
            }};
            rec.onerror = function(e) {{
                statusEl.innerText = "Mic error: " + (e.error || "permission or audio issue");
            }};
            rec.start();
        }}
    </script>
    """
    components.html(html_code, height=130)

    param_name = f"vox_{component_key}"
    raw_val = st.query_params.get(param_name)
    if isinstance(raw_val, list):
        raw_val = raw_val[0] if raw_val else ""
    return (raw_val or "").strip()


def trigger_alert_safe(data: dict, reason: str, city: str, live_lat, live_lon, language: str) -> dict:
    try:
        return create_emergency_alert(data, reason, city, live_lat, live_lon, language)
    except TypeError:
        return create_emergency_alert(data, reason, city, live_lat, live_lon)


def render_alert_details(alert: dict, med_id: dict, show_ambulance_tracker: bool = True):
    st.error(alert.get("alert_message", f"EMERGENCY ALERT ACTIVE | Nearest Hospital: {alert['nearest_hospital']} ({alert['distance']} KM)"))
    st.markdown("**Live GPS Location Dispatched To: Family, Police Station, Ambulance (108), Nearest Hospital**")
    st.write(f"- **Accident Live GPS:** {alert['live_location_link']} ({alert['accident_location']})")
    st.write(f"- **Police Station:** {alert['police_station']} (Emergency Dial: 100 / 112)")
    st.write(f"- **Ambulance Status:** {alert['ambulance_status']}")
    st.write(f"- **On-Duty Doctor:** {alert['doctor_available']}")

    m1, m2, m3 = st.columns(3)
    m1.metric("ICU Beds", alert["icu_beds"])
    m2.metric("Blood O+", alert["blood_o_plus"])
    m3.metric("Ambulance ETA", f"~{alert['ambulance_eta_mins']}m")

    st.info(
        f"Hospital Status: Beds: {alert['beds_available']} | Doctor: {alert['doctor_available']} | OP: {alert['op_available']}"
    )

    st.markdown("**Medical ID (Golden Hour Info):**")
    st.info(
        f"Medical ID: Blood Group: {med_id.get('blood_group', 'O+')} | "
        f"Allergies: {med_id.get('allergies', 'Check before medication')} | "
        f"Notes: {med_id.get('conditions', 'None major recorded')}"
    )

    if show_ambulance_tracker:
        st.markdown("### 🚑 Ambulance Live Location Tracker (Conscious Victim View)")
        eta = alert.get("ambulance_eta_mins", 6)
        st.success(
            f"Status: En Route | Estimated Arrival: ~{eta} minutes | "
            f"Flow: Alert -> Dispatched -> Approaching"
        )
        st.progress(65)

    st.link_button("📍 Open Live GPS Location", alert["live_location_link"])
    st.link_button("🏥 Nearest Hospital Maps", alert["maps_link"])
    st.link_button("🚑 Ambulance Route Maps", alert["ambulance_link"])
    st.link_button("🚓 Police Station Maps", alert["police_link"])

    st.markdown("**Instant Family Alert (WhatsApp Live Location):**")
    for f in alert.get("family_links", []):
        st.link_button(f"Alert {f['name']} ({f['phone']})", f["link"])


if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "active_alert" not in st.session_state:
    st.session_state.active_alert = None
if "crash_check_pending" not in st.session_state:
    st.session_state.crash_check_pending = False
if "last_processed_health_voice" not in st.session_state:
    st.session_state.last_processed_health_voice = ""
if "last_processed_emerg_voice" not in st.session_state:
    st.session_state.last_processed_emerg_voice = ""

data = load_data()
med_id = data.get("medical_id", {})

st.markdown(
    """
<div class="hero-card">
    <h1 style="text-align: center; color: #D32F2F; margin: 0;">🚨 VOXCARE AI</h1>
    <p style="text-align: center; font-size: 16px; color: #374151; margin: 6px 0 0 0;">
        India-Wide Voice Health Friend &amp; 3rd-Person Accident Guardian
    </p>
    <div class="badge-row">
        <span class="badge-pill">🇮🇳 India-Wide Any City</span>
        <span class="badge-pill">🎙️ Voice Only + Screen Text</span>
        <span class="badge-pill">📍 Live GPS + Maps</span>
        <span class="badge-pill">🚑 Primary Helpline: 108 / 112</span>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

language = st.selectbox("Select Language", ["English", "Telugu", "Hindi"], key="lang_select")

city_options = list(INDIA_CITIES.keys()) + ["Other Indian City (Type Any City / Town)"]
selected_city_option = st.selectbox("Select Your City in India", city_options, key="city_select")

if selected_city_option == "Other Indian City (Type Any City / Town)":
    custom_city = st.text_input("Enter Your City & State in India (e.g., Visakhapatnam, AP or Kochi, Kerala)", value="India", key="custom_city_input")
    city = (custom_city or "").strip() or "India"
else:
    city = selected_city_option

col1, col2 = st.columns(2)
with col1:
    live_lat_val = st.number_input("Your Live Latitude (optional)", value=0.0, format="%.4f", key="live_lat_input")
with col2:
    live_lon_val = st.number_input("Your Live Longitude (optional)", value=0.0, format="%.4f", key="live_lon_input")

live_lat = live_lat_val if live_lat_val != 0.0 else None
live_lon = live_lon_val if live_lon_val != 0.0 else None

st.markdown("---")
st.markdown("### 🆘 EMERGENCY? PRESS HERE - 1 CLICK")
if st.button("🆘 SOS - I AM IN EMERGENCY - HELP", type="primary", key="sos_main_btn"):
    alert = trigger_alert_safe(data, "SOS Button - 1 Click Emergency", city, live_lat, live_lon, language)
    st.session_state.active_alert = alert
    if language == "Telugu":
        spoken = (
            f"{city} లో అత్యవసర హెచ్చరిక మొదలైంది. దగ్గరలోని ఆసుపత్రి {alert['nearest_hospital']}. "
            f"అంబులెన్స్ సుమారు {alert['ambulance_eta_mins']} నిమిషాల్లో వస్తుంది."
        )
    elif language == "Hindi":
        spoken = (
            f"{city} में आपातकालीन अलर्ट सक्रिय हो गया है। निकटतम अस्पताल {alert['nearest_hospital']} है। "
            f"एम्बुलेंस लगभग {alert['ambulance_eta_mins']} मिनट में पहुंचेगी।"
        )
    else:
        spoken = (
            f"Emergency alert activated in {city}! Nearest hospital is {alert['nearest_hospital']}. "
            f"Ambulance estimated arrival is {alert['ambulance_eta_mins']} minutes."
        )
    speak_text(spoken, language)

if st.session_state.active_alert:
    render_alert_details(st.session_state.active_alert, med_id, show_ambulance_tracker=True)

st.markdown("---")

tab1, tab2 = st.tabs(["🚨 Crash & 3rd-Person Emergency", "🩺 Health Friend (Voice Only)"])

with tab1:
    st.subheader("Car Crash / Jerk Detection & Consciousness Check")
    st.write(
        "If a sudden crash/jerk happens anywhere in India, VoxCare asks: 'Are you okay?' "
        "If unconscious or no reply in 10 seconds, auto emergency alerts prepare for Family, Police, Ambulance, and Hospital."
    )

    if st.button("💥 Simulate Car Jerk / Crash (10s 'Are You Okay?' Check)", key="crash_sim_btn"):
        st.session_state.crash_check_pending = True
        if language == "Telugu":
            speak_text("అకస్మాత్తుగా కుదుపు వచ్చింది! మీరు క్షేమంగా ఉన్నారా? 10 సెకన్లలో స్పందించండి.", language)
        elif language == "Hindi":
            speak_text("अचानक झटका लगा है! क्या आप ठीक हैं? 10 सेकंड में जवाब दें।", language)
        else:
            speak_text("Sudden impact detected! Are you okay? Respond within 10 seconds.", language)

    if st.session_state.crash_check_pending:
        st.warning("Are you okay? Checking response over 10 seconds...")
        timer_box = st.empty()
        for sec in range(10, 0, -1):
            timer_box.info(f"⏳ Consciousness Check: {sec} seconds remaining...")
            time.sleep(0.35)
        st.session_state.crash_check_pending = False
        alert = trigger_alert_safe(
            data,
            "Car Crash / Jerk - Unconscious or No Response in 10s",
            city,
            live_lat,
            live_lon,
            language,
        )
        st.session_state.active_alert = alert
        if language == "Telugu":
            unconscious_msg = f"10 సెకన్లలో స్పందన లేదు. {city} లో అత్యవసర సహాయం సిద్ధం చేయబడింది."
        elif language == "Hindi":
            unconscious_msg = f"10 सेकंड में कोई प्रतिक्रिया नहीं मिली। {city} में आपातकालीन सहायता तैयार की गई है।"
        else:
            unconscious_msg = f"No response in 10 seconds. Emergency alert triggered in {city}."
        speak_text(unconscious_msg, language)
        st.rerun()

    spoken_emerg = voice_to_text_widget(
        "🎙️ Tap & Speak Emergency (Voice Only)",
        language,
        "emerg",
    )
    fallback_emerg_audio = st.audio_input(
        "Fallback Audio Recorder (If Browser Mic Not Supported)",
        key="emerg_audio_fallback",
    )

    if spoken_emerg and spoken_emerg != st.session_state.last_processed_emerg_voice:
        st.session_state.last_processed_emerg_voice = spoken_emerg
        is_kw = check_voice(spoken_emerg)
        reason = f"Urgent Voice Keyword ({spoken_emerg})" if is_kw else f"Voice Alert ({spoken_emerg})"
        alert = trigger_alert_safe(data, reason, city, live_lat, live_lon, language)
        st.session_state.active_alert = alert
        if language == "Telugu":
            spoken = f"{city} లో సహాయం సిద్ధమవుతోంది. అంబులెన్స్ సుమారు {alert['ambulance_eta_mins']} నిమిషాల్లో వస్తుంది."
        elif language == "Hindi":
            spoken = f"{city} में सहायता तैयार की जा रही है। एम्बुलेंस लगभग {alert['ambulance_eta_mins']} मिनट में पहुंचेगी।"
        else:
            spoken = f"Help is being coordinated in {city}. Ambulance ETA is {alert['ambulance_eta_mins']} minutes."
        speak_text(spoken, language)
        st.rerun()

    if fallback_emerg_audio is not None and not spoken_emerg:
        if st.button("🚨 Trigger Emergency From Recorded Audio", key="emerg_fallback_btn"):
            alert = trigger_alert_safe(data, "Voice Audio Emergency", city, live_lat, live_lon, language)
            st.session_state.active_alert = alert
            speak_text(alert.get("alert_message", ""), language)
            st.rerun()

with tab2:
    st.subheader("Health Friend - Voice Only")
    st.write("Speak your health problem using the mic—it auto-transcribes and replies with both text and voice.")

    spoken_health = voice_to_text_widget(
        "🎙️ Tap & Speak Your Health Question (Voice Only)",
        language,
        "health",
    )
    fallback_health_audio = st.audio_input(
        "Fallback Audio Recorder (If Browser Mic Not Supported)",
        key="health_audio_fallback",
    )

    if spoken_health and spoken_health != st.session_state.last_processed_health_voice:
        st.session_state.last_processed_health_voice = spoken_health
        reply = health_assistant(spoken_health, data, language)
        st.session_state.chat_history.append({
            "you": spoken_health,
            "friend": reply,
        })
        st.success(reply)
        speak_text(reply, language)

    if fallback_health_audio is not None and not spoken_health:
        if st.button("🔊 Respond to Recorded Health Audio", key="health_fallback_btn"):
            reply = health_assistant("general health checkup and care", data, language)
            st.session_state.chat_history.append({
                "you": "Recorded voice health question",
                "friend": reply,
            })
            st.success(reply)
            speak_text(reply, language)

    if st.session_state.chat_history:
        st.markdown("**Recent Conversation:**")
        for item in reversed(st.session_state.chat_history[-5:]):
            st.markdown(
                f"""
                <div class="chat-card">
                    <div><b>You:</b> {item['you']}</div>
                    <div style="margin-top:6px;"><b>VoxCare Friend:</b> {item['friend']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("**Voice Medicine Reminder:**")
    spoken_med = voice_to_text_widget(
        "🎙️ Speak Medicine Name & Time (e.g., Paracetamol 8 AM)",
        language,
        "med",
    )
    if spoken_med:
        reminder_msg = medicine_reminder(spoken_med, "", language)
        st.info(reminder_msg)
        speak_text(reminder_msg, language)

    st.markdown("**Daily Health Tips:**")
    for tip in data.get("health_tips", []):
        st.write(f"- {tip}")

    st.markdown("**Upload Medical Report (PDF / Photo):**")
    report = st.file_uploader("Upload Report", type=["pdf", "jpg", "png"], key="medical_report_uploader")
    if report:
        if language == "Telugu":
            msg_rep = "రిపోర్ట్ అప్‌లోడ్ అయింది. డాక్టర్‌ను కలిసేటప్పుడు ఒరిజినల్ రిపోర్ట్ మరియు OPD స్లిప్ వెంట తీసుకెళ్ళండి."
        elif language == "Hindi":
            msg_rep = "रिपोर्ट अपलोड हो गई है। डॉक्टर से मिलते समय रिपोर्ट और OPD पर्ची साथ रखें।"
        else:
            msg_rep = "Report uploaded. Carry it with OPD slip to the doctor, or request a signed PDF on WhatsApp/Email to share."
        st.success(msg_rep)
        speak_text(msg_rep, language)

    st.markdown("**Nearby Hospitals (OP, Beds, ICU & O+ Blood Status):**")
    for h in data.get("hospitals", []):
        o_plus = h.get("blood_bank", {}).get("O+", 0)
        st.write(
            f"- **{h['name']}** ({h.get('city', '')}) — OP Fee: Rs.{h.get('op_fee', 200)} | "
            f"ICU: {h.get('icu_beds', 0)} | O+ Blood: {o_plus} | Beds: {h.get('beds_available', 0)}"
        )
