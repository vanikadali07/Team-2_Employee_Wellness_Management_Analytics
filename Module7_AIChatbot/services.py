import os
import re
import json
import random
import requests
from database import db
from models.user import User
from Module2_EmployeeHealthData.models import EmployeeHealth
from Module7_AIChatbot.models import CheckupAppointment, ChatMessage

WELLNESS_NLP_DICTIONARY = {
    "greeting": [
        "Hello! I am your AI Wellness Coach. How can I assist you with your health goals, workouts, or appointments today?",
        "Hi there! Ready to focus on your health today? Ask me about your BMI, scheduling checkups, or healthy habits!"
    ],
    "motivation": [
        "Remember: 'The only bad workout is the one that didn't happen.' Stay active and keep going!",
        "Health is a journey, not a destination. Small daily changes add up to massive results over time!",
        "Hydrate, sleep well, and take a deep breath. You're doing great!"
    ],
    "bmi_info": "Body Mass Index (BMI) categories: Underweight (< 18.5), Normal (18.5 - 24.9), Overweight (25 - 29.9), and Obese (>= 30). Logging regular exercise and fiber-rich diets helps maintain normal BMI ratios.",
    "checkup": "I can help you schedule a virtual checkup appointment. Just type 'schedule checkup' or click the action chip above!",
    "water": "Drinking 2.5 - 3.0 Litres of water daily increases mental clarity, improves skin hydration, and balances cardiovascular pressures.",
    "default": "I'm here to help you schedule checkups, track goals, and review your vitals! Try asking 'Is my BMI healthy?' or 'Schedule a checkup'."
}

def process_chatbot_query(message, user):
    msg_lower = message.lower()
    
    # Save user message
    user_msg = ChatMessage(user_id=user.id, sender="user", message_text=message)
    db.session.add(user_msg)
    db.session.commit()
    
    # 0. Check Steps or Water Goal-Logging Intents
    steps_match = re.search(r"\b(\d{1,3}(?:,\d{3})*|\d+)\s*steps\b", msg_lower)
    water_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:liters|litres|l)\b", msg_lower)
    
    is_logging = False
    reply = ""
    
    if steps_match and ("walk" in msg_lower or "log" in msg_lower or "today" in msg_lower or "add" in msg_lower or "run" in msg_lower):
        steps_val = int(steps_match.group(1).replace(",", ""))
        record = EmployeeHealth.query.filter_by(user_id=user.id).first()
        if record:
            record.daily_step_count = steps_val
            db.session.commit()
            reply = f"🏃 I have successfully logged **{steps_val:,} steps** directly into your active wellness record! Keep moving and staying active!"
            is_logging = True
        else:
            reply = "You don't have a health profile logged yet. Please log your health metrics first under 'Health Data' in the sidebar!"
            is_logging = True
            
    elif water_match and ("drink" in msg_lower or "drank" in msg_lower or "log" in msg_lower or "water" in msg_lower or "add" in msg_lower):
        water_val = float(water_match.group(1))
        record = EmployeeHealth.query.filter_by(user_id=user.id).first()
        if record:
            record.daily_water_litres = water_val
            db.session.commit()
            reply = f"💧 I have successfully updated your daily water intake to **{water_val:.1f} Litres** directly in your active wellness record. Staying hydrated improves recovery!"
            is_logging = True
        else:
            reply = "You don't have a health profile logged yet. Please log your health metrics first under 'Health Data' in the sidebar!"
            is_logging = True

    if is_logging:
        bot_msg = ChatMessage(user_id=user.id, sender="bot", message_text=reply)
        db.session.add(bot_msg)
        db.session.commit()
        return reply

    # Refined booking intent: Must explicitly ask for checkup, consult, doctor, or appointment
    booking_keywords = [
        "book doctor", "book appointment", "book checkup", "schedule doctor", 
        "schedule appointment", "schedule checkup", "doctor visit", 
        "medical consult", "schedule a virtual checkup"
    ]
    is_booking = any(kw in msg_lower for kw in booking_keywords) or (
        ("book" in msg_lower or "schedule" in msg_lower) and 
        ("appointment" in msg_lower or "checkup" in msg_lower or "doctor" in msg_lower)
    )
    
    # 1. Appointment Booking Intent
    if is_booking:
        doctors = ["Dr. Gupta (General Vitals)", "Dr. Sharma (Cardio Specialist)", "Dr. Patel (Mental Coach)"]
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        times = ["9:30 AM", "11:00 AM", "2:30 PM", "4:00 PM"]
        
        doctor = random.choice(doctors)
        date_str = f"Next {random.choice(days)} at {random.choice(times)}"
        
        appointment = CheckupAppointment(
            user_id=user.id,
            doctor_name=doctor,
            appointment_date=date_str
        )
        db.session.add(appointment)
        db.session.commit()
        
        reply = f"📅 I have scheduled a virtual health checkup appointment for you!\n\n**Doctor**: {doctor}\n**Time**: {date_str}\n\nIt has been logged in your appointments schedule panel."
        
    # 2. Vitals Intent
    elif ("bmi" in msg_lower or "my health" in msg_lower or "my vitals" in msg_lower or "risk" in msg_lower) and "schedule" not in msg_lower:
        record = EmployeeHealth.query.filter_by(user_id=user.id).first()
        if record:
            reply = f"🩺 **Here is your active health profile overview**:\n\n" \
                    f"*   **BMI**: {record.bmi} ({record.bmi_category})\n" \
                    f"*   **Heart Rate**: {record.heart_rate} bpm\n" \
                    f"*   **Stress Level**: {record.stress_level}\n" \
                    f"*   **Calculated Health Risk**: {record.health_risk_score}%\n" \
                    f"*   **Calculated Wellness Score**: {record.wellness_score}/100\n\n" \
                    f"Let me know if you would like custom recommendations or want to schedule a checkup!"
        else:
            reply = "You don't have a health profile logged yet. Please log your health metrics first under 'Health Data' in the sidebar!"
            
    # 3. LLM/NLP processing
    else:
        record = EmployeeHealth.query.filter_by(user_id=user.id).first()
        health_context = ""
        if record:
            health_context = f"User Health Context: BMI={record.bmi} ({record.bmi_category}), Stress={record.stress_level}, HR={record.heart_rate} bpm."
            
        system_prompt = f"You are an expert AI Wellness & Health Coach for corporate employees. " \
                        f"Provide direct, highly encouraging, and accurate wellness advice. {health_context} " \
                        f"Keep your response concise and focused strictly on employee health."
                        
        try:
            url = "http://127.0.0.1:11434/api/chat"
            headers = {"Content-Type": "application/json"}
            payload = {
                "model": "qwen2.5:0.5b",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.5,
                    "top_p": 0.9
                }
            }
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            if response.status_code == 200:
                reply = response.json().get("message", {}).get("content", "").strip()
            else:
                reply = ""
        except Exception:
            reply = ""
            
        if not reply:
            if any(w in msg_lower for w in ["diet", "food", "meal", "eat", "nutrition"]):
                workout_diet = "Incorporate low-carbohydrate, high-protein meals with plenty of green vegetables." if record and record.bmi >= 25 else "Maintain balanced protein, whole grains, and healthy fats."
                reply = f"🥗 **Tailored Wellness Diet Plan**:\n" \
                        f"*   **Breakfast**: Oatmeal with sliced almonds, chia seeds & berries.\n" \
                        f"*   **Lunch**: Grilled chicken/tofu salad with quinoa & olive oil dressing.\n" \
                        f"*   **Snack**: Handful of walnuts, Greek yogurt & 1 apple.\n" \
                        f"*   **Dinner**: Baked salmon/lentil soup with steamed broccoli & brown rice.\n" \
                        f"*   **Guideline**: {workout_diet}"
            elif any(w in msg_lower for w in ["workout", "exercise", "gym", "cardio", "fitness"]):
                reply = f"🏃 **Recommended Active Workout Plan**:\n" \
                        f"*   **Cardio**: 30 minutes of brisk walking, cycling, or light jogging 3-4 days/week.\n" \
                        f"*   **Strength Work**: 3 sets of bodyweight squats, lunges, and 45-second core planks 2 days/week.\n" \
                        f"*   **Flexibility**: 10 minutes of post-workout hamstring and shoulder stretches."
            elif any(w in msg_lower for w in ["stress", "anxiety", "relax", "calm", "mindfulness"]):
                reply = f"🧘 **Workplace Stress Relief Protocol**:\n" \
                        f"*   Practice **4-7-8 Box Breathing** for 3 minutes during screen breaks.\n" \
                        f"*   Take a 5-minute walking break and do gentle neck/shoulder rolls.\n" \
                        f"*   Sip warm herbal tea and practice 10-minute mindfulness sessions."
            elif any(w in msg_lower for w in ["sleep", "insomnia", "rest", "tired"]):
                reply = f"🌙 **Optimal Sleep Hygiene Strategy**:\n" \
                        f"*   Aim for 7.5 - 8 hours of sleep per night to maximize physical recovery.\n" \
                        f"*   Avoid blue light screens at least 45 minutes before bedtime.\n" \
                        f"*   Keep your bedroom cool (around 20°C) and completely dark."
            elif "hello" in msg_lower or "hi" in msg_lower or "hey" in msg_lower:
                reply = random.choice(WELLNESS_NLP_DICTIONARY["greeting"])
            elif "motivation" in msg_lower or "motivate" in msg_lower or "quote" in msg_lower:
                reply = random.choice(WELLNESS_NLP_DICTIONARY["motivation"])
            elif "water" in msg_lower or "hydration" in msg_lower:
                reply = WELLNESS_NLP_DICTIONARY["water"]
            elif "bmi" in msg_lower or "weight" in msg_lower:
                reply = WELLNESS_NLP_DICTIONARY["bmi_info"]
            else:
                reply = WELLNESS_NLP_DICTIONARY["default"]
                
    bot_msg = ChatMessage(user_id=user.id, sender="bot", message_text=reply)
    db.session.add(bot_msg)
    db.session.commit()
    
    return reply
