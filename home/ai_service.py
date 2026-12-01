import os
import time
from django.db.models import Q
from dotenv import load_dotenv
from google import genai
from google.genai import errors
from .models import Factory, ProductionLine, Equipment, Sensor, Alert


load_dotenv(override=True)

def build_user_context(user):
    if not user or not user.is_authenticated:
        return "لا توجد بيانات مستخدم متاحة."

    factories = Factory.objects.filter(user=user)
    lines = ProductionLine.objects.filter(factory__in=factories).select_related("factory")
    equipments = Equipment.objects.filter(
        Q(factory__in=factories) | Q(production_line__factory__in=factories)
    ).select_related("factory", "production_line", "production_line__factory").distinct()
    sensors = Sensor.objects.filter(
        equipment__in=equipments
    ).select_related("equipment")
    alerts = Alert.objects.filter(
        Q(source__factory__in=factories) | Q(source__production_line__factory__in=factories),
        is_hidden=False,
    ).select_related("source").distinct().order_by("-created_at")

    factories_text = "، ".join(
        f"{f.name} ({f.location or 'موقع غير محدد'})" for f in factories
    ) or "لا توجد مصانع مسجلة"

    lines_text = "، ".join(
        f"{l.name} [مصنع: {l.factory.name if l.factory else 'غير محدد'}]" for l in lines
    ) or "لا توجد خطوط إنتاج مسجلة"

    equipments_list = []
    for eq in equipments:
        status = "متصل" if eq.is_online else "منقطع"
        power = f"{eq.power_kw} kW" if eq.power_kw is not None else "غير محدد"
        line_name = eq.production_line.name if eq.production_line else "غير مرتبط بخط"
        equipments_list.append(
            f"- {eq.name} (رمز: {eq.code or '-'} | خط: {line_name} | قدرة: {power} | الحالة: {status})"
        )
    equipments_text = "\n".join(equipments_list) or "- لا توجد معدات مسجلة"

    sensors_list = [
        f"- {s.name} (نوع القياس: {s.measurement_type or s.get_signal_type_display()} | الوحدة: {s.unit or '-'} | المعدة: {s.equipment.name})"
        for s in sensors
    ]
    sensors_text = "\n".join(sensors_list) or "- لا توجد حساسات مسجلة"

    alerts_list = [
        f"- [{a.get_severity_display()}] {a.get_alert_type_display()} على معدة ({a.source.name}): {a.message} ({'محلول' if a.is_resolved else 'نشط'})"
        for a in alerts
    ]
    alerts_text = "\n".join(alerts_list) or "- لا توجد تنبيهات مسجلة"

    return f"""
بيانات المستخدم الفعلية في قاعدة البيانات:
- المصانع ({factories.count()}): {factories_text}
- خطوط الإنتاج ({lines.count()}): {lines_text}
- المعدات ({equipments.count()}):
{equipments_text}
- الحساسات ({sensors.count()}):
{sensors_text}
- أحدث التنبيهات:
{alerts_text}
""".strip()


def generate_with_retry(client, model, contents, retries=3, delay=1.5):
    for attempt in range(retries):
        try:
            return client.models.generate_content(
                model=model,
                contents=contents,
            )
        except errors.APIError as e:
            if getattr(e, "code", None) == 503 and attempt < retries - 1:
                time.sleep(delay * (attempt + 1))
                continue
            raise


def ask_gemini_assistant(user_message, user=None):
    user_data_summary = build_user_context(user)

    prompt = f"""
    أنت مساعد تشغيلي ذكي في منصة FactoryTwin KSA (منظومة G-Tech للأتمتة الصناعية وإنترنت الأشياء).
    اعتمد في إجابتك وتوصياتك على البيانات الفعلية الخاصة بالمستخدم في قاعدة البيانات أدناه فقط.

    {user_data_summary}

   قواعد الإجابة والتوصيات:
   1. أجب على استفسار المستخدم بدقة، وضوح، واختصار عملي باللغة العربية بناءً على البيانات المذكورة أعلاه فقط.
   2. إذا ظهرت مشكلة أو قراءة غير طبيعية في البيانات (مثل ارتفاع الحرارة، الضغط، الرطوبة، أو تنبيه نشط/حرج)، قدّم توصية تشغيلية عملية ومباشرة مرتبطة بتلك الحالة أو المعدة المذكورة تحديداً.
   3. يُمنع منعاً باتاً اختراع أو ذكر معدات، حساسات، قراءات، أو بوابات/أنظمة غير موجودة في بيانات المستخدم؛ وإذا كانت معلومة غير متوفرة في البيانات فوضّح عدم توفرها بوضوح.
   """.strip()

    final_prompt = f"{prompt}\n\nاستفسار المستخدم: {user_message}"

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    client = genai.Client(api_key=api_key) if api_key else genai.Client()

    response = generate_with_retry(
        client=client,
        model="gemini-3.8-flash",
        contents=final_prompt,
    )
    return response.text