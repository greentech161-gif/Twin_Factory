"""
أمر لإضافة بيانات تجريبية (حسابات + مصانع + معدات + تنبيهات) لاختبار النظام والمساعد الذكي.

الاستخدام:
    python manage.py seed_demo

كلمة المرور تُقرأ من متغير البيئة DEMO_PASSWORD (لا تُكتب في الكود ولا ترفع على GitHub).
الأمر آمن للتشغيل أكثر من مرة: لا يكرر الحسابات ولا المعدات، ولا يضيف تنبيهات لمعدة عندها تنبيهات.
"""
import os
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import Profile
from home.models import Alert, Equipment, Factory, ProductionLine, Sensor

User = get_user_model()

FACTORIES = [
    {
        "username": "demo_manager1",
        "factory": "مصنع الرياض للبلاستيك",
        "location": "الرياض - المدينة الصناعية الثانية",
        "lines": {
            "خط التعبئة": [
                ("ماكينة تعبئة 1", "RYD-FIL-01", "ماكينة تعبئة", 15.0, True),
                ("ماكينة تغليف 1", "RYD-PKG-01", "ماكينة تغليف", 7.5, True),
            ],
            "خط البثق": [
                ("مكبس حقن 1", "RYD-INJ-01", "مكبس حقن", 45.0, True),
                ("مبرد مياه 1", "RYD-CHL-01", "مبرد", 22.0, False),
            ],
        },
    },
    {
        "username": "demo_manager2",
        "factory": "مصنع جدة للأغذية",
        "location": "جدة - المنطقة الصناعية",
        "lines": {
            "خط الإنتاج الرئيسي": [
                ("فرن صناعي 1", "JED-OVN-01", "فرن", 60.0, True),
                ("خلاط عجين 1", "JED-MIX-01", "خلاط", 11.0, True),
            ],
            "خط التبريد": [
                ("غرفة تبريد 1", "JED-COL-01", "غرفة تبريد", 30.0, True),
                ("ضاغط هواء 1", "JED-CMP-01", "ضاغط", 18.5, False),
            ],
        },
    },
    {
        "username": "demo_manager3",
        "factory": "مصنع الدمام للمعادن",
        "location": "الدمام - المدينة الصناعية الأولى",
        "lines": {
            "خط القص": [
                ("ماكينة قص ليزر 1", "DMM-LSR-01", "قص ليزر", 38.0, True),
                ("مكبس هيدروليك 1", "DMM-HYD-01", "مكبس هيدروليك", 55.0, True),
            ],
            "خط اللحام": [
                ("روبوت لحام 1", "DMM-WLD-01", "لحام", 25.0, False),
                ("مضخة تبريد 1", "DMM-PMP-01", "مضخة", 9.0, True),
            ],
        },
    },
]

# (نوع التنبيه، الخطورة، النص، مقروء، تم الحل)
ALERT_TEMPLATES = [
    ("temperature", "critical", "ارتفاع حرارة المحرك إلى 112°م (الحد الأقصى 90°م)", False, False),
    ("temperature", "high", "ارتفاع حرارة الغرفة إلى 78°م، أعلى من الحد الطبيعي", False, False),
    ("temperature", "medium", "حرارة المعدة 71°م وتقترب من الحد الأعلى", True, False),
    ("pressure", "critical", "هبوط حاد في ضغط الزيت إلى 0.8 بار", False, False),
    ("pressure", "high", "ارتفاع ضغط الخط إلى 9.4 بار، أعلى من الحد الطبيعي", False, False),
    ("pressure", "low", "تذبذب بسيط في الضغط ضمن الحدود المقبولة", True, True),
    ("humidity", "medium", "ارتفاع الرطوبة إلى 82% داخل منطقة التخزين", False, False),
    ("humidity", "low", "انخفاض الرطوبة إلى 28%", True, True),
    ("connection", "high", "انقطاع بيانات الحساس منذ 12 دقيقة", False, False),
    ("connection", "medium", "ضعف في إشارة الاتصال بالجهاز", True, False),
    ("system", "low", "تم إعادة تشغيل الجهاز بنجاح", True, True),
    ("system", "medium", "المعدة متوقفة عن العمل منذ أكثر من 30 دقيقة", False, False),
]

SENSORS = [
    ("حساس الحرارة", "analog", "temperature", "°C", 20.0, 90.0),
    ("حساس الضغط", "analog", "pressure", "bar", 1.0, 8.0),
    ("حساس الرطوبة", "analog", "humidity", "%", 30.0, 70.0),
]


class Command(BaseCommand):
    help = "إضافة حسابات ومصانع ومعدات وتنبيهات تجريبية لاختبار النظام"

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            raise CommandError("متغير البيئة DEMO_PASSWORD غير موجود. أضفه ثم أعد التشغيل.")

        rng = random.Random(7)  # ثابت عشان تكون الأوقات متشابهة كل مرة
        now = timezone.now()
        first_factory = None
        created_alerts = 0

        for spec in FACTORIES:
            user, new_user = User.objects.get_or_create(username=spec["username"])
            if new_user:
                user.set_password(password)
                user.save()

            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = Profile.Role.FACTORY_MANAGER

            factory, _ = Factory.objects.get_or_create(
                user=user, name=spec["factory"],
                defaults={"location": spec["location"]},
            )
            profile.factory = factory
            profile.save()
            first_factory = first_factory or factory

            for line_name, equipments in spec["lines"].items():
                line, _ = ProductionLine.objects.get_or_create(
                    factory=factory, name=line_name,
                    defaults={"location": spec["location"]},
                )
                for name, code, eq_type, power, online in equipments:
                    eq, _ = Equipment.objects.get_or_create(
                        factory=factory, code=code,
                        defaults={
                            "name": name,
                            "equipment_type": eq_type,
                            "power_kw": power,
                            "production_line": line,
                            "location": line_name,
                            "is_online": online,
                            "last_seen": now if online else now - timedelta(hours=2),
                        },
                    )
                    for s_name, signal, m_type, unit, lo, hi in SENSORS:
                        Sensor.objects.get_or_create(
                            equipment=eq, name=s_name,
                            defaults={
                                "signal_type": signal, "measurement_type": m_type,
                                "unit": unit, "min_normal": lo, "max_normal": hi,
                            },
                        )

                    if eq.alerts.exists():
                        continue
                    picks = rng.sample(ALERT_TEMPLATES, 6)
                    for a_type, severity, message, is_read, is_resolved in picks:
                        alert = Alert.objects.create(
                            alert_type=a_type, severity=severity, source=eq,
                            message=message, is_read=is_read, is_resolved=is_resolved,
                        )
                        Alert.objects.filter(pk=alert.pk).update(
                            created_at=now - timedelta(minutes=rng.randint(2, 2800))
                        )
                        created_alerts += 1

        # عامل مصنع تجريبي مربوط بالمصنع الأول
        worker, new_worker = User.objects.get_or_create(username="demo_worker1")
        if new_worker:
            worker.set_password(password)
            worker.save()
        w_profile, _ = Profile.objects.get_or_create(user=worker)
        w_profile.role = Profile.Role.WORKER
        w_profile.factory = first_factory
        w_profile.save()

        self.stdout.write(self.style.SUCCESS(
            f"تم. حسابات: demo_manager1..3 و demo_worker1 | تنبيهات جديدة: {created_alerts}"
        ))
