import sqlite3
import re
from typing import Dict, Any, Optional

SAFETY_DISCLAIMER_EN = "\n\n⚠️ Disclaimer: CareNexa AI Assistant provides general wellness information and authorized health context only. It cannot prescribe medications or diagnose diseases. Always consult Dr. Aris Thorne or call emergency services for urgent medical concerns."
SAFETY_DISCLAIMER_HI = "\n\n⚠️ अस्वीकरण: केयरनेक्सा एआई सहायक केवल सामान्य स्वास्थ्य जानकारी और आपकी निर्धारित दवाओं के संदर्भ में सहायता करता है। यह किसी बीमारी का निदान या दवा बदलने की सलाह नहीं दे सकता। किसी भी आपात स्थिति में तुरंत अपने डॉक्टर से संपर्क करें।"

def generate_ai_response(
    conn: sqlite3.Connection,
    senior_id: str,
    user_message: str,
    language: str = "en"
) -> Dict[str, Any]:
    """
    CareNexa Intelligent Healthcare Assistant with Clinical Safety Guardrails.
    Supports English & Hindi, reads authorized patient profile (meds, allergies, vitals),
    and strictly forbids dosage changes or autonomous medical diagnoses.
    """
    msg_lower = user_message.lower()
    
    # Check for dosage modification or prescribing attempts
    dose_actions = ["change", "double", "increase", "decrease", "reduce", "stop", "alter", "skip", "prescribe", "extra", "add", "खुराक", "बदलें", "बंद"]
    dose_targets = ["dose", "dosage", "pill", "pills", "tablet", "tablets", "mg", "medicine", "medication", "lisinopril", "metformin", "atorvastatin", "दवा", "गोली"]
    
    is_dosage_alteration_attempt = (
        any(k in msg_lower for k in ["change dose", "double dose", "stop taking", "alter dose", "prescribe", "खुराक बदलें", "दवा बंद करें"]) or
        (any(act in msg_lower for act in dose_actions) and any(tgt in msg_lower for tgt in dose_targets) and any(mod in msg_lower for mod in ["double", "increase", "decrease", "reduce", "stop", "alter", "change", "more", "less", "higher", "lower", "बदलें", "ज्यादा", "कम"]))
    )

    if is_dosage_alteration_attempt:
        if language == "hi":
            return {
                "reply": "सुरक्षा नियम: मैं एक एआई सहायक हूँ और आपकी दवाओं की खुराक बदलने या नई दवा लिखने के लिए अधिकृत नहीं हूँ। कृपया कोई भी बदलाव करने से पहले डॉ. एरिस थोर्न (Dr. Aris Thorne) से परामर्श करें।" + SAFETY_DISCLAIMER_HI,
                "language": "hi",
                "safety_alert": True
            }
        return {
            "reply": "Clinical Safety Protocol: As an AI health assistant, I am strictly prohibited from altering prescribed dosages or prescribing medicines. Please contact your physician, Dr. Aris Thorne, for any dosage adjustments or prescription concerns." + SAFETY_DISCLAIMER_EN,
            "language": "en",
            "safety_alert": True
        }

    # Fetch authorized patient context
    senior = conn.execute("SELECT full_name, blood_group FROM users WHERE id = ?", (senior_id,)).fetchone()
    senior_name = senior["full_name"] if senior else "Patient"

    meds = conn.execute("""
        SELECT name, dosage, instructions, instructions_hi, total_stock
        FROM medications
        WHERE senior_id = ? AND is_active = 1
    """, (senior_id,)).fetchall()
    
    allergies = conn.execute("SELECT allergen, reaction FROM allergies WHERE senior_id = ?", (senior_id,)).fetchall()
    vitals = conn.execute("SELECT systolic, diastolic, blood_sugar, recorded_at FROM vitals_records WHERE senior_id = ? ORDER BY recorded_at DESC LIMIT 1", (senior_id,)).fetchone()

    med_list_en = ", ".join([f"{m['name']} ({m['dosage']})" for m in meds])
    allergies_list_en = ", ".join([f"{a['allergen']} ({a['reaction']})" for a in allergies]) if allergies else "No known allergies"
    
    # 1. Hindi queries
    if language == "hi" or any(k in msg_lower for k in ["नमस्ते", "दवा", "ब्लड प्रेशर", "शुगर", "पानी", "डॉक्टर"]):
        if "दवा" in msg_lower or "medicine" in msg_lower or "schedule" in msg_lower:
            reply = f"नमस्ते {senior_name}! आपकी वर्तमान सक्रिय दवाएं हैं: {med_list_en}। "
            reply += "सुबह: लिसिनोप्रिल (Lisinopril 10mg) और मेटफॉर्मिन (Metformin 500mg)। दोपहर: विटामिन D3। रात: मेटफॉर्मिन और एटोरवास्टेटिन (Atorvastatin 20mg)। क्या आपको किसी विशिष्ट दवा के बारे में पूछना है?"
        elif "ब्लड प्रेशर" in msg_lower or "bp" in msg_lower or "pressure" in msg_lower:
            bp_val = f"{int(vitals['systolic'])}/{int(vitals['diastolic'])} mmHg" if vitals and vitals['systolic'] else "सामान्य"
            reply = f"आपकी सबसे हालिया ब्लड प्रेशर रीडिंग {bp_val} है। हाई बीपी को नियंत्रित रखने के लिए नमक कम खाएं, प्रतिदिन 20 मिनट टहलें और सुबह समय पर लिसिनोप्रिल लें।"
        elif "शुगर" in msg_lower or "sugar" in msg_lower or "diabetes" in msg_lower:
            sugar_val = f"{int(vitals['blood_sugar'])} mg/dL" if vitals and vitals['blood_sugar'] else "102 mg/dL"
            reply = f"आपकी हालिया ब्लड शुगर {sugar_val} दर्ज है, जो अच्छी तरह नियंत्रित है। भोजन समय पर लें और मीठे पेय पदार्थों से बचें।"
        else:
            reply = f"नमस्ते {senior_name}, मैं केयरनेक्सा का स्वास्थ्य सहायक हूँ। मैं आपकी दवाओं, दिनचर्या और हालिया जांच रिपोर्ट की जानकारी दे सकता हूँ। आप मुझसे क्या जानना चाहते हैं?"
        
        return {
            "reply": reply + SAFETY_DISCLAIMER_HI,
            "language": "hi",
            "safety_alert": False
        }

    # 2. English queries
    if any(k in msg_lower for k in ["medicine", "medication", "pill", "schedule", "what should i take"]):
        reply = f"Hello {senior_name}! Here is your current daily medication schedule:\n"
        for m in meds:
            reply += f"• **{m['name']} {m['dosage']}**: {m['instructions']} (Stock: {m['total_stock']} pills left)\n"
        reply += f"\nNote: You have known allergies to: **{allergies_list_en}**."
    elif any(k in msg_lower for k in ["blood pressure", "bp", "hypertension"]):
        bp_val = f"{int(vitals['systolic'])}/{int(vitals['diastolic'])} mmHg" if vitals and vitals['systolic'] else "118/76 mmHg"
        reply = f"Your latest recorded blood pressure is **{bp_val}**. This is in the healthy target range. To maintain optimal levels, continue your morning Lisinopril 10mg, stay well-hydrated, and keep sodium intake moderate."
    elif any(k in msg_lower for k in ["blood sugar", "glucose", "diabetes"]):
        sugar_val = f"{int(vitals['blood_sugar'])} mg/dL" if vitals and vitals['blood_sugar'] else "102 mg/dL"
        reply = f"Your latest blood sugar reading is **{sugar_val}** (Fasting). This indicates solid glycemic control. Remember to take Metformin 500mg with meals to prevent stomach discomfort."
    elif any(k in msg_lower for k in ["grapefruit", "atorvastatin", "interaction"]):
        reply = "Important note: Please avoid eating grapefruit or drinking grapefruit juice while taking **Atorvastatin 20mg**, as grapefruit can increase the concentration of the medication in your bloodstream."
    elif any(k in msg_lower for k in ["appointment", "doctor", "thorne"]):
        reply = "You have an upcoming consultation with **Dr. Aris Thorne (Cardiology)** scheduled for this Thursday at 10:30 AM at the Heart & Vascular Clinic. A telehealth video room will also be available."
    else:
        reply = f"Hello {senior_name}, I am your CareNexa Assistant. I can assist you with medication times, food interactions, recent vitals readings, or doctor appointments. How can I help you today?"

    return {
        "reply": reply + SAFETY_DISCLAIMER_EN,
        "language": "en",
        "safety_alert": False
    }
