def _fallback_health_reply(clean_q, lang):
    if lang == "Telugu":
        return "మీరు చెప్పిన సమస్యను అర్థం చేసుకున్నాను. నీళ్లు ఎక్కువ తాగండి, విశ్రాంతి తీసుకోండి, లక్షణాలు తగ్గకపోతే డాక్టర్ ని కలవండి."
    if lang == "Hindi":
        return "आपकी समस्या समझ ली। पानी पिएं, आराम करें, लक्षण बने रहें तो डॉक्टर से मिलें।"
    return "I understand your concern. Stay hydrated, rest well, and consult a doctor if symptoms persist."


def _ask_gemini(prompt: str, system_instruction: str):
    api_key = ""
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            api_key = str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    if not api_key:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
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


def health_assistant(user_query, data, language="English"):
    clean_q = (user_query or "").strip()
    lang = (language or "English").strip()

    if lang == "Telugu":
        if not clean_q:
            return "దయచేసి మైక్ ద్వారా మీ ఆరోగ్య సమస్యను చెప్పండి. నీళ్లు ఎక్కువ తాగండి, విశ్రాంతి తీసుకోండి, లక్షణాలు తగ్గకపోతే డాక్టర్ ని కలవండి."
        system_instruction = (
            "You are VoxCare AI Personal Health Assistant powered by Wispr Flow Voice + Gemini AI. "
            "Respond ONLY in Telugu script with zero English sentences. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"వినియోగదారుడి ఆరోగ్య ప్రశ్న: {clean_q}\nతెలుగులో మాత్రమే సమాధానం ఇవ్వండి:"
    elif lang == "Hindi":
        if not clean_q:
            return "कृपया माइक के माध्यम से अपनी स्वास्थ्य समस्या बोलें। पानी पिएं, आराम करें, लक्षण बने रहें तो डॉक्टर से मिलें।"
        system_instruction = (
            "You are VoxCare AI Personal Health Assistant powered by Wispr Flow Voice + Gemini AI. "
            "Respond ONLY in Hindi (Devanagari script) with zero English words or sentences. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"उपयोगकर्ता का स्वास्थ्य प्रश्न: {clean_q}\nकेवल हिंदी में उत्तर दें:"
    else:
        if not clean_q:
            return "Please speak your health question. Stay hydrated, rest well, and consult a doctor if symptoms persist."
        system_instruction = (
            "You are VoxCare AI Personal Health Assistant powered by Wispr Flow Voice + Gemini AI. "
            "Respond ONLY in English. "
            "Keep the tone caring, clear, concise (2-4 short sentences), and practical. "
            "Do not diagnose diseases; advise seeing a doctor for persistent/severe symptoms and 108/112 for emergencies."
        )
        prompt = f"User health question: {clean_q}\nRespond in English only:"

    ai_reply = _ask_gemini(prompt, system_instruction)
    if ai_reply:
        return ai_reply.strip()

    tips = data.get("health_tips", []) if isinstance(data, dict) else []
    tips_text = ", ".join(str(t) for t in tips[:3]) if tips else ""
    fallback = _fallback_health_reply(clean_q, lang)
    if tips_text:
        return f"{fallback} ({tips_text})"
    return fallback


def medicine_reminder(user_query, medicine="", language="English"):
    med = (medicine or "").strip()
    if not med and user_query:
        med = str(user_query).strip()
    lang = (language or "English").strip()

    if lang == "Telugu":
        target = med or "మందు"
        return f"{target} కోసం రిమైండర్ సెట్ చేయబడింది - సమయానికి వేసుకోండి."
    if lang == "Hindi":
        target = med or "दवा"
        return f"{target} के लिए रिमाइंडर सेट हो गया है - समय पर लें।"
    target = med or "medicine"
    return f"Reminder set for {target} - Take on time"
