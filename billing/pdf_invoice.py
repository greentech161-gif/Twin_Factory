"""
billing/pdf_invoice.py
مولّد ملف PDF الرسمي للفاتورة (عربي RTL) بدون أي اعتماد على Django.

المتطلبات:
    pip install reportlab arabic-reshaper python-bidi pillow num2words

الاستخدام:
    from .pdf_invoice import build_invoice_pdf
    pdf_bytes = build_invoice_pdf(data)

للتجربة المباشرة:
    python billing/pdf_invoice.py      ← ينشئ sample-invoice.pdf
"""
import base64
import io
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# ═══════════════════════════════════════════════════════════
#  1) بيانات الشركة (مصدرها الموقع + الختم الرسمي) — عدّلها من هنا فقط
# ═══════════════════════════════════════════════════════════
COMPANY = {
    "name_ar_lines": ["شركة الأنوار الخضراء", "للمقاولات العامة"],
    "name_ar": "شركة الأنوار الخضراء للمقاولات العامة",
    "name_en": "Green Lights General Contracting Company",
    "brand": "G·Tech",
    "brand_sub": "Automation",
    "cr": "4031225395",          # السجل التجاري (من الختم الرسمي) — الموقع يعرض رقمًا تجريبيًا 1234567890
    "cr_city": "مكة المكرمة",
    "vat_no": "",                # ← ضع الرقم الضريبي (15 رقم) هنا؛ يفعّل QR الزكاة والفاتورة الضريبية
    "address": "جدة 30، المملكة العربية السعودية",
    "phone": "+966 54 171 9233",
    "email": "info@gtech-a.com",
    "email_billing": "sales@gtech-a.com",
    "website": "gtech-gray.vercel.app",
}
VAT_RATE = Decimal("0.15")        # ضريبة القيمة المضافة 15%
PAYMENT_TERMS = [
    "يستحق السداد خلال 15 يومًا من تاريخ إصدار الفاتورة.",
    "تُحتسب الفاتورة وفق قراءات العدادات المسجلة في منصة G-Tech Nexus.",
    "أي ملاحظات على الفاتورة تُرسل خلال 7 أيام من تاريخ الإصدار.",
]

# ═══════════════════════════════════════════════════════════
#  2) المسارات والخطوط
# ═══════════════════════════════════════════════════════════
ASSETS = Path(__file__).resolve().parent.parent / "static" / "billing"
STAMP_PATH = ASSETS / "stamp.png"
LOGO_PATH = ASSETS / "logo.png"      # اختياري: انسخ logo-g.png من الموقع وسمّه logo.png

FONT_CANDIDATES = [
    # (عادي, عريض) — يجرّب بالترتيب ويأخذ أول زوج موجود
    ("C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/tahomabd.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
]


def _register_fonts():
    for reg, bold in FONT_CANDIDATES:
        if Path(reg).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("AR", reg))
            pdfmetrics.registerFont(TTFont("AR-B", bold))
            return
    raise RuntimeError("لم أجد خطًا عربيًا. عدّل FONT_CANDIDATES في pdf_invoice.py")


_register_fonts()

NAVY = HexColor("#081c2d")
EMERALD = HexColor("#1f7a63")
MUTED = HexColor("#64707a")
LINE = HexColor("#d9e0e5")
ZEBRA = HexColor("#eef2f5")
SOFT = HexColor("#f5f7fa")

W, H = A4
M = 40  # الهامش


# ═══════════════════════════════════════════════════════════
#  3) أدوات مساعدة
# ═══════════════════════════════════════════════════════════
_reshaper = arabic_reshaper.ArabicReshaper()


def shape(s):
    return _reshaper.reshape(s)


def ar(s):
    """تشكيل الحروف العربية + ترتيب اتجاه النص للعرض الصحيح في PDF."""
    return get_display(shape(s), base_dir="R")


def txt(c, s, x, top, font="AR", size=9, color=NAVY, align="r", ltr=False):
    """يكتب نص. top = المسافة من أعلى الصفحة. ltr=True للأرقام/الإيميل/الهاتف."""
    s = s if ltr else ar(s)
    c.setFont(font, size)
    c.setFillColor(color)
    y = H - top
    if align == "r":
        c.drawRightString(x, y, s)
    elif align == "l":
        c.drawString(x, y, s)
    else:
        c.drawCentredString(x, y, s)


def wrap(s, font, size, max_w):
    lines, cur = [], ""
    for word in s.split():
        t = f"{cur} {word}".strip()
        if pdfmetrics.stringWidth(shape(t), font, size) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def q2(v):
    return Decimal(v).quantize(Decimal("0.01"), ROUND_HALF_UP)


def money(v):
    return f"{q2(v):,.2f}"


def num(v):
    """رقم صحيح إن كان بلا كسور، وإلا خانة عشرية واحدة."""
    v = Decimal(v)
    return f"{v:,.0f}" if v == v.to_integral_value() else f"{v:,.1f}"


def rate_fmt(v):
    """سعر الوحدة: خانتان على الأقل وحتى 4 خانات بدون أصفار زائدة."""
    whole, frac = f"{Decimal(v):.4f}".rstrip("0").split(".")
    return f"{whole}.{frac.ljust(2, '0')}"


def amount_in_words(total):
    """المبلغ كتابةً: خمسة آلاف وخمسمائة وتسعة وثمانون ريالًا سعوديًا فقط لا غير."""
    try:
        from num2words import num2words
    except ImportError:
        return ""
    riyal = int(total)
    halala = int((total - riyal) * 100)
    out = f"{num2words(riyal, lang='ar')} ريال سعودي"
    if halala:
        out += f" و{num2words(halala, lang='ar')} هللة"
    out = re.sub(r"(^| )و ", r"\1و", out)
    return out + " فقط لا غير"


def zatca_qr_payload(seller, vat_no, timestamp, total, vat):
    """TLV + Base64 حسب متطلبات هيئة الزكاة (المرحلة الأولى)."""
    def tlv(tag, value):
        b = value.encode("utf-8")
        return bytes([tag, len(b)]) + b
    raw = b"".join([
        tlv(1, seller), tlv(2, vat_no), tlv(3, timestamp),
        tlv(4, f"{total:.2f}"), tlv(5, f"{vat:.2f}"),
    ])
    return base64.b64encode(raw).decode()


# ═══════════════════════════════════════════════════════════
#  4) بناء الفاتورة
# ═══════════════════════════════════════════════════════════
def build_invoice_pdf(data):
    """
    data = {
      "invoice_no":  "GT-2026-09-001",
      "issue_date":  "01/10/2026",
      "due_date":    "16/10/2026",
      "period":      "سبتمبر 2026",
      "customer": {"name": "...", "scope": "...", "vat_no": "...", "address": "..."},  # ما عدا name اختياري
      "rate":        1.50,                 # اختياري: سعر الكيلوواط ساعة إذا لم تحمل البنود amount
      "lines":       [{"name": "موتور رئيسي", "kwh": 1680, "amount": 2520.0},
                      {"name": "رسم الخدمة", "kwh": None, "amount": 30.0}],
      "total_hours": 612,                  # اختياري
      "delta_pct":   11.3,                 # اختياري: التغير عن الشهر السابق
      "iso_timestamp": "2026-10-01T09:00:00Z",   # لـ QR الزكاة
    }
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Invoice {data['invoice_no']}")
    c.setAuthor(COMPANY["name_en"])

    # ---- الحسابات ----
    # كل بند: {"name", "kwh"} (+ "amount" اختياري). بدون amount يُحسب kwh × data["rate"].
    # بند بدون kwh (مثل رسم الخدمة) يجب أن يحمل amount.
    rows, subtotal = [], Decimal("0")
    for ln in data["lines"]:
        kwh = Decimal(str(ln["kwh"])) if ln.get("kwh") is not None else None
        if ln.get("amount") is not None:
            amt = q2(Decimal(str(ln["amount"])))
        else:
            amt = q2(kwh * Decimal(str(data["rate"])))
        rt = (amt / kwh) if kwh else None
        subtotal += amt
        rows.append((ln["name"], kwh, rt, amt))
    vat = q2(subtotal * VAT_RATE)
    total = subtotal + vat
    is_tax_invoice = bool(COMPANY["vat_no"])

    # ---- الرأس: الشعار يسارًا + كلمة "فاتورة" يمينًا ----
    if LOGO_PATH.exists():
        lw = 175
        lh = lw * 312 / 1005
        c.drawImage(ImageReader(str(LOGO_PATH)), M - 4, H - 24 - lh, lw, lh,
                    preserveAspectRatio=True, mask="auto")
    else:
        txt(c, COMPANY["brand"], M, 50, "AR-B", 22, NAVY, "l", ltr=True)
        txt(c, COMPANY["brand_sub"], M, 64, "AR", 9, EMERALD, "l", ltr=True)

    title = "فاتورة ضريبية" if is_tax_invoice else "فاتورة"
    txt(c, title, W - M, 56, "AR-B", 30, NAVY, "r")
    tw = pdfmetrics.stringWidth(ar(title), "AR-B", 30)
    c.setStrokeColor(EMERALD)
    c.setLineWidth(2.5)
    c.line(W - M - min(tw, 70), H - 68, W - M, H - 68)

    # ---- ثلاثة أعمدة: الجهة المصدرة | العميل | بيانات الفاتورة ----
    top = 112
    # (أ) الجهة المصدرة — أقصى اليمين
    rx = W - M
    txt(c, "صادرة من", rx, top, "AR", 7.5, MUTED)
    y = top + 17
    for line in COMPANY["name_ar_lines"]:
        txt(c, line, rx, y, "AR-B", 10.5)
        y += 14
    txt(c, COMPANY["name_en"], rx, y, "AR", 6.8, MUTED, ltr=True)
    y += 16
    txt(c, f"السجل التجاري: {COMPANY['cr']}", rx, y, "AR", 8)
    y += 12
    txt(c, f"{COMPANY['cr_city']}", rx, y, "AR", 8, MUTED)
    if is_tax_invoice:
        y += 12
        txt(c, f"الرقم الضريبي: {COMPANY['vat_no']}", rx, y, "AR", 8)

    # (ب) العميل — الوسط
    cx = W - M - 205
    txt(c, "فاتورة إلى", cx, top, "AR", 7.5, MUTED)
    cust = data["customer"]
    y = top + 17
    txt(c, cust["name"], cx, y, "AR-B", 11.5)
    y += 17
    if cust.get("scope"):
        for l in wrap(cust["scope"], "AR", 8, 150):
            txt(c, l, cx, y, "AR", 8, MUTED)
            y += 12
    if cust.get("vat_no"):
        txt(c, f"الرقم الضريبي: {cust['vat_no']}", cx, y, "AR", 8)
        y += 12
    if cust.get("address"):
        for l in wrap(cust["address"], "AR", 8, 150):
            txt(c, l, cx, y, "AR", 8, MUTED)
            y += 12

    # (ج) بيانات الفاتورة — اليسار (التسمية يمين / القيمة يسار)
    lx_label, lx_val = M + 168, M
    meta = [
        ("رقم الفاتورة", data["invoice_no"]),
        ("تاريخ الإصدار", data["issue_date"]),
        ("فترة الفوترة", data["period"]),
        ("تاريخ الاستحقاق", data["due_date"]),
    ]
    y = top + 2
    for label, val in meta:
        txt(c, label, lx_label, y, "AR", 8, MUTED)
        is_text = any("\u0600" <= ch <= "\u06ff" for ch in val)
        txt(c, val, lx_val, y, "AR-B", 8.5, NAVY, "l", ltr=not is_text)
        y += 17

    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(M, H - 218, W - M, H - 218)

    # ---- الجدول ----
    tx0, tx1 = M, W - M
    col_w = [34, 196, 92, 92, 101]  # من اليمين لليسار: # | البيان | الاستهلاك | السعر | المبلغ
    edges, x = [], tx1
    for w in col_w:
        edges.append((x - w, x))
        x -= w

    t_top = 236
    hh = 28
    c.setFillColor(NAVY)
    c.rect(tx0, H - t_top - hh, tx1 - tx0, hh, stroke=0, fill=1)
    heads = ["#", "البيان", "الاستهلاك (kWh)", "سعر الوحدة (ر.س)", "المبلغ (ر.س)"]
    for i, h in enumerate(heads):
        l, r = edges[i]
        if i == 1:
            txt(c, h, r - 10, t_top + 18, "AR-B", 8.5, white)
        else:
            txt(c, h, (l + r) / 2, t_top + 18, "AR-B", 8.5, white, "c")

    rh = 28
    y0 = t_top + hh
    for n, (name, kwh, rt, amt) in enumerate(rows):
        top_r = y0 + n * rh
        if n % 2 == 0:
            c.setFillColor(ZEBRA)
            c.rect(tx0, H - top_r - rh, tx1 - tx0, rh, stroke=0, fill=1)
        base = top_r + 18
        txt(c, f"{n + 1:02d}", (edges[0][0] + edges[0][1]) / 2, base, "AR", 8.5, MUTED, "c", ltr=True)
        txt(c, name, edges[1][1] - 10, base, "AR", 9, NAVY)
        txt(c, num(kwh) if kwh is not None else "—", (edges[2][0] + edges[2][1]) / 2, base, "AR", 9, NAVY, "c", ltr=True)
        txt(c, rate_fmt(rt) if rt is not None else "—", (edges[3][0] + edges[3][1]) / 2, base, "AR", 9, NAVY, "c", ltr=True)
        txt(c, money(amt), (edges[4][0] + edges[4][1]) / 2, base, "AR-B", 9, NAVY, "c", ltr=True)
    end_top = y0 + len(rows) * rh
    c.setStrokeColor(LINE)
    c.line(tx0, H - end_top, tx1, H - end_top)

    # ---- الإجماليات (يسار) + المبلغ كتابةً وملخص الفترة (يمين) ----
    bx0, bx1 = M, M + 232
    y = end_top + 22
    for label, val in [("المجموع قبل الضريبة", subtotal),
                       (f"ضريبة القيمة المضافة ({int(VAT_RATE * 100)}%)", vat)]:
        txt(c, label, bx1 - 10, y, "AR", 9, MUTED)
        txt(c, money(val), bx0 + 10, y, "AR", 9, NAVY, "l", ltr=True)
        y += 22
        c.setStrokeColor(LINE)
        c.line(bx0, H - (y - 15), bx1, H - (y - 15))
    c.setFillColor(NAVY)
    c.rect(bx0, H - (y - 12) - 32, bx1 - bx0, 32, stroke=0, fill=1)
    txt(c, "الإجمالي المستحق", bx1 - 10, y + 8, "AR-B", 10, white)
    txt(c, f"{money(total)}  SAR", bx0 + 10, y + 8, "AR-B", 11, white, "l", ltr=True)
    totals_bottom = y + 22

    ry = end_top + 22
    words = amount_in_words(total)
    if words:
        txt(c, "المبلغ كتابةً", rx, ry, "AR", 7.5, MUTED)
        ry += 14
        for l in wrap(words, "AR-B", 9, 250):
            txt(c, l, rx, ry, "AR-B", 9)
            ry += 13
        ry += 6
    if data.get("total_hours"):
        txt(c, f"إجمالي ساعات التشغيل: {data['total_hours']} ساعة", rx, ry, "AR", 8.5, NAVY)
        ry += 14
    if data.get("delta_pct") is not None:
        d = float(data["delta_pct"])
        word = "زيادة" if d >= 0 else "انخفاض"
        txt(c, f"التغير عن الشهر السابق: {word} {abs(d):.1f}%", rx, ry, "AR", 8.5, NAVY)
        ry += 14

    # ---- الشروط (يمين) + QR (وسط) + الختم والتوقيع (يسار) ----
    sec_top = max(totals_bottom, ry) + 28
    txt(c, "الشروط والأحكام", rx, sec_top, "AR-B", 10, NAVY)
    c.setStrokeColor(EMERALD)
    c.setLineWidth(1.5)
    c.line(rx - 82, H - (sec_top + 6), rx, H - (sec_top + 6))
    y = sec_top + 22
    for i, term in enumerate(PAYMENT_TERMS, 1):
        for j, l in enumerate(wrap(term, "AR", 8, 195)):
            txt(c, l, rx, y, "AR", 8, MUTED)
            y += 12
        y += 3

    # الختم + خط التوقيع
    sig_top = sec_top - 6
    if STAMP_PATH.exists():
        sw, sh = 150, 98
        c.saveState()
        c.translate(M + 78, H - (sig_top + 70))
        c.rotate(-6)
        c.drawImage(ImageReader(str(STAMP_PATH)), -sw / 2, -sh / 2, sw, sh, mask="auto")
        c.restoreState()
    c.setStrokeColor(MUTED)
    c.setLineWidth(0.7)
    c.line(M + 4, H - (sig_top + 128), M + 158, H - (sig_top + 128))
    txt(c, "الختم والتوقيع المعتمد", M + 81, sig_top + 141, "AR", 8, MUTED, "c")

    # QR الزكاة
    if is_tax_invoice and data.get("iso_timestamp"):
        payload = zatca_qr_payload(COMPANY["name_ar"], COMPANY["vat_no"],
                                   data["iso_timestamp"], total, vat)
        size = 72
        w = QrCodeWidget(payload)
        b = w.getBounds()
        d = Drawing(size, size, transform=[size / (b[2] - b[0]), 0, 0, size / (b[3] - b[1]), 0, 0])
        d.add(w)
        renderPDF.draw(d, c, W / 2 - 62, H - (sig_top + 100))

    # ---- التذييل ----
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(M, 96, W - M, 96)
    cols = [
        (W - M, "الهاتف", COMPANY["phone"], True),
        (W / 2 + 70, "العنوان", COMPANY["address"], False),
        (M + 150, "البريد الإلكتروني", COMPANY["email"], True),
    ]
    for x, label, val, is_ltr in cols:
        c.setFillColor(EMERALD)
        c.setFont("AR-B", 8)
        c.drawRightString(x, 80, ar(label))
        c.setFillColor(NAVY)
        c.setFont("AR", 8)
        c.drawRightString(x, 66, val if is_ltr else ar(val))
    c.setFillColor(MUTED)
    c.setFont("AR", 7)
    c.drawRightString(W - M, 50, COMPANY["website"])
    c.drawRightString(M + 150, 50, COMPANY["email_billing"])
    c.setFont("AR", 7)
    c.drawCentredString(W / 2, 30, ar("فاتورة صادرة إلكترونيًا من منصة G-Tech Nexus — "
                                       f"{COMPANY['name_ar']}"))

    c.setFillColor(NAVY)
    c.rect(0, 0, W, 12, stroke=0, fill=1)
    c.setFillColor(EMERALD)
    c.rect(0, 12, W, 2.5, stroke=0, fill=1)

    c.showPage()
    c.save()
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════
#  5) تجربة سريعة:  python billing/pdf_invoice.py
# ═══════════════════════════════════════════════════════════
SAMPLE = {
    "invoice_no": "GT-2026-09-001",
    "issue_date": "01/10/2026",
    "due_date": "16/10/2026",
    "period": "سبتمبر 2026",
    "customer": {"name": "مصنع الدلتا للصلب", "scope": "كل خطوط الإنتاج والمعدات"},
    "rate": 1.50,
    "lines": [
        {"name": "موتور رئيسي", "kwh": 1680},
        {"name": "سخان تسخين", "kwh": 1120},
        {"name": "بلية رقم 37", "kwh": 210},
        {"name": "باقي المكونات", "kwh": 230},
    ],
    "total_hours": 612,
    "delta_pct": 11.3,
    "iso_timestamp": "2026-10-01T09:00:00Z",
}

if __name__ == "__main__":
    out = Path("sample-invoice.pdf")
    out.write_bytes(build_invoice_pdf(SAMPLE))
    print("OK ->", out.resolve())