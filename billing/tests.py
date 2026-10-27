from datetime import date
from decimal import Decimal as D

from django.test import TestCase, override_settings
from django.urls import reverse

from consumption.models import ConsumptionReading
from . import services, tariffs


def reading(day, comp, kwh, company="مصنع جي - تك", equipment="درفلة صلب رقم 1"):
    return ConsumptionReading.objects.create(
        company_name=company, equipment_name=equipment, component_name=comp,
        component_id=comp[:3], period="day", date=day, consumption_kwh=kwh)


class TariffTests(TestCase):
    def test_tiers_example_from_sec(self):
        # 6000×0.18 + 2000×0.30 = 1680
        self.assertEqual(tariffs.energy_cost(8000, tariffs.TARIFFS[0]["tiers"]), D("1680.00"))

    def test_below_first_tier(self):
        self.assertEqual(tariffs.energy_cost(3240, tariffs.TARIFFS[0]["tiers"]), D("583.20"))

    def test_2027_tariff_switches_on_january(self):
        self.assertEqual(tariffs.tariff_for(date(2026, 12, 1))["code"], "residential_2026")
        self.assertEqual(tariffs.tariff_for(date(2027, 1, 1))["code"], "residential_2027")

    @override_settings(BILLING_SERVICE_FEE="30")
    def test_service_fee_added(self):
        b = tariffs.bill(3240, date(2026, 9, 1))
        self.assertEqual(b["subtotal"], 613.2)


class ServiceTests(TestCase):
    def setUp(self):
        reading(date(2026, 9, 3), "موتور رئيسي", 1000)
        reading(date(2026, 9, 4), "موتور رئيسي", 680)
        reading(date(2026, 9, 4), "سخان تسخين", 1120)
        reading(date(2026, 8, 5), "موتور رئيسي", 1500)
        # قراءة أسبوعية يجب ألا تُحسب (منع التكرار)
        ConsumptionReading.objects.create(
            company_name="مصنع جي - تك", equipment_name="x", component_name="موتور رئيسي",
            component_id="m", period="week", date=date(2026, 9, 7), consumption_kwh=99999)
        reading(date(2026, 9, 4), "شركة أخرى", 500, company="شركة ثانية")

    def test_months_newest_first_and_totals(self):
        months = services.build_months("مصنع جي - تك")
        self.assertEqual([m["key"] for m in months], ["2026-09", "2026-08"])
        self.assertEqual(months[0]["kwh"], 2800.0)
        self.assertEqual(months[0]["breakdown"][0], {"name": "موتور رئيسي", "kwh": 1680.0})

    def test_invoice_lines_sum_to_energy_cost(self):
        m = services.build_months("مصنع جي - تك")[0]
        total = round(sum(l["amount"] for l in services.invoice_lines(m)), 2)
        self.assertEqual(total, m["bill"]["energy_cost"])

    def test_empty_company_returns_safe_month(self):
        months = services.build_months("لا يوجد")
        self.assertEqual(len(months), 1)
        self.assertEqual(months[0]["kwh"], 0)

    def test_issue_date_for_past_month_is_stable(self):
        self.assertEqual(services.issue_date_for("2026-08", today=date(2026, 10, 26)), date(2026, 9, 1))


class ViewTests(TestCase):
    def setUp(self):
        reading(date(2026, 9, 3), "موتور رئيسي", 1680)
        reading(date(2026, 8, 3), "موتور رئيسي", 1500)

    def test_page_ok_and_contains_company(self):
        r = self.client.get(reverse("billing:invoice"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "مصنع جي - تك")
        self.assertContains(r, "2026-09")

    def test_pdf_ok(self):
        r = self.client.get(reverse("billing:invoice_pdf"), {"month": "2026-09"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))

    def test_pdf_oldest_month_has_no_previous(self):
        r = self.client.get(reverse("billing:invoice_pdf"), {"month": "2026-08"})
        self.assertEqual(r.status_code, 200)

    def test_pdf_bad_month_404(self):
        self.assertEqual(self.client.get(reverse("billing:invoice_pdf"), {"month": "1999-01"}).status_code, 404)

    def test_company_query_param(self):
        reading(date(2026, 9, 3), "x", 10, company="شركة ثانية")
        r = self.client.get(reverse("billing:invoice"), {"company": "شركة ثانية"})
        self.assertContains(r, "شركة ثانية")
