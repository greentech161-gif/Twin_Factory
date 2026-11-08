from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

def ask_gemini_assistant(user_message):
    prompt = """
    أنت مساعد تشغيلي ذكي في منصة G-Tech Nexus.
    البيانات الحالية لخط الإنتاج (للمحاكاة):
    - درجة الحرارة: 95°C (الحد الأقصى المسموح 80°C - يوجد ارتفاع خطير)
    - الضغط: طبيعي
    - حالة الخط: توقف رئيسي (Major Stop)
    بناءً على هذه المعطيات، أجب على استفسار مهندس العمليات التالي باختصار، احترافية، وقدم توصية سريعة للحل:
    """
    final_prompt = f"{prompt}\n\nاستفسار المستخدم : {user_message}"
    
    client = genai.Client() 
    response = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=final_prompt,
    )
    return response.text