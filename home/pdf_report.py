"""
تقرير PDF لمعدة واحدة (FactoryTwin Ksa).

هذا الملف لا يعتمد على Django إطلاقاً: يستقبل dict جاهز ويرجع bytes.
جلب البيانات من الـ models في report_data.py.
"""
from __future__ import annotations

import io
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether,
                                NextPageTemplate, PageTemplate, Paragraph, CondPageBreak,
                                Spacer, Table, TableStyle)

# ------------------------------------------------------------------ ألوان
NAVY = colors.HexColor("#12303f")
GREEN = colors.HexColor("#1d7a5a")
GREEN_SOFT = colors.HexColor("#e6f3ee")
INK = colors.HexColor("#1b2b34")
MUTED = colors.HexColor("#74858e")
LINE = colors.HexColor("#e3e9e7")
CARD = colors.HexColor("#f6f9f8")
STATUS = {  # status -> (نص, لون النص, لون الخلفية)
    "normal":   ("طبيعية", colors.HexColor("#1d7a5a"), colors.HexColor("#e6f3ee")),
    "warning":  ("تحذير",  colors.HexColor("#b97a10"), colors.HexColor("#fcf1dc")),
    "critical": ("حرجة",   colors.HexColor("#c0394b"), colors.HexColor("#fbe6e9")),
    "unknown":  ("غير متوفرة", colors.HexColor("#74858e"), colors.HexColor("#eef2f1")),
}

PAGE_W, PAGE_H = A4
MARGIN = 16 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

# ------------------------------------------------------------------ خطوط
_FONTS_READY = False


def register_fonts(font_dir: Path | str | None = None) -> None:
    global _FONTS_READY
    if _FONTS_READY:
        return
    font_dir = Path(font_dir) if font_dir else Path(__file__).resolve().parent.parent / "static" / "fonts"
    for name, file in (("Tj", "Tajawal-Regular.ttf"),
                       ("Tj-M", "Tajawal-Medium.ttf"),
                       ("Tj-B", "Tajawal-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    _FONTS_READY = True


# خط Tajawal لا يحتوي الأشكال المعزولة (isolated forms) فنطلب من المكتبة
# استخدام الحرف الأساسي بدلها، وإلا تظهر مربعات بدل بعض الحروف.
_RESHAPER = arabic_reshaper.ArabicReshaper(configuration={
    "use_unshaped_instead_of_isolated": True,
    "delete_harakat": True,
})


def ar(text) -> str:
    """تشكيل الحروف العربية + ترتيب الاتجاه (RTL) لـ reportlab."""
    return get_display(_RESHAPER.reshape(str(text)), base_dir="R")


def fmt(n, digits=0) -> str:
    return f"{float(n):,.{digits}f}"


# ------------------------------------------------------------------ ستايلات
def _style(name, font="Tj", size=10, color=INK, align=TA_RIGHT, leading=None):
    return ParagraphStyle(name, fontName=font, fontSize=size, textColor=color,
                          alignment=align, leading=leading or size * 1.45)


S_LABEL = _style("label", size=8.5, color=MUTED)
S_VALUE = _style("value", "Tj-B", 10.5)
S_NAME = _style("name", "Tj-B", 19, NAVY, leading=26)
S_CODE = _style("code", "Tj-M", 10.5, MUTED)
S_CELL = _style("cell", size=9.5)
S_CELL_B = _style("cellb", "Tj-B", 9.5)
S_HEAD = _style("head", "Tj-B", 9, colors.white, TA_CENTER)
S_CELL_C = _style("cellc", size=9.5, align=TA_CENTER)
S_NOTE = _style("note", size=8, color=MUTED)
S_EMPTY = _style("empty", size=9.5, color=MUTED, align=TA_CENTER)


def P(text, style):
    return Paragraph(ar(text), style)


# ------------------------------------------------------------------ عناصر
class SectionTitle(Flowable):
    """عنوان قسم: شريط أخضر + نص عربي يمين + خط رفيع يمتد لليسار."""

    def __init__(self, text, width=CONTENT_W):
        super().__init__()
        self.text, self.width, self.height = text, width, 9 * mm

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c, w = self.canv, self.width
        c.setFillColor(GREEN)
        c.roundRect(w - 2.2 * mm, 1.6 * mm, 2.2 * mm, 5.4 * mm, 1, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.setFont("Tj-B", 12.5)
        x = w - 5 * mm
        c.drawRightString(x, 2.4 * mm, ar(self.text))
        tw = stringWidth(ar(self.text), "Tj-B", 12.5)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.8)
        c.line(0, 4.2 * mm, x - tw - 4 * mm, 4.2 * mm)


def card(inner, pad=4 * mm, bg=colors.white, border=LINE):
    t = Table([[inner]], colWidths=[None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.8, border),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("LEFTPADDING", (0, 0), (-1, -1), pad), ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
    ]))
    return t


def info_pill(text, width=40 * mm):
    p = Paragraph(f'<font name="Tj-B" size="9.5" color="#1d7a5a">{ar(text)}</font>',
                  _style("pill", align=TA_CENTER))
    t = Table([[p]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GREEN_SOFT), ("ROUNDEDCORNERS", [10, 10, 10, 10]),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    return t


def empty_state(text):
    return card(P(text, S_EMPTY), pad=6 * mm, bg=CARD)


def info_grid(pairs):
    """pairs: [(label, value), ...] بعدد زوجي؛ يرسم بطاقة بعمودين (RTL)."""
    if len(pairs) % 2:
        pairs = pairs + [("", "")]
    rows = []
    for i in range(0, len(pairs), 2):
        (l1, v1), (l2, v2) = pairs[i], pairs[i + 1]
        # RTL: أول زوج في أقصى اليمين → الأعمدة من اليسار لليمين بالعكس
        rows.append([P(v2, S_VALUE), P(l2, S_LABEL), P(v1, S_VALUE), P(l1, S_LABEL)])
    t = Table(rows, colWidths=[(CONTENT_W - 16 * mm) * x for x in (.32, .18, .32, .18)])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.6, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 2.6 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 1.5 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 1.5 * mm),
    ]))
    return card(t, pad=4 * mm)


# ------------------------------------------------------------------ الصفحات
class NumberedCanvas(rl_canvas.Canvas):
    """يرسم 'صفحة x من y' بعد معرفة عدد الصفحات الكلي."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            self._footer(total)
            super().showPage()
        super().save()

    def _footer(self, total):
        self.setStrokeColor(LINE)
        self.setLineWidth(0.8)
        self.line(MARGIN, 15 * mm, PAGE_W - MARGIN, 15 * mm)
        self.setFont("Tj", 8)
        self.setFillColor(MUTED)
        self.drawRightString(PAGE_W - MARGIN, 10 * mm, ar("تقرير مُنشأ تلقائياً من منصة G-Tech Nexus"))
        self.drawString(MARGIN, 10 * mm, ar(f"صفحة {self._pageNumber} من {total}"))


def _first_page(c, doc):
    h = 40 * mm
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, PAGE_H - h, PAGE_W, h, stroke=0, fill=1)
    c.setFillColor(GREEN)
    c.rect(0, PAGE_H - h - 1.6 * mm, PAGE_W, 1.6 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Tj-B", 13)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 14 * mm, "G-Tech Nexus")
    c.setFont("Tj-B", 24)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 28 * mm, ar("تقرير المعدة"))
    c.setFont("Tj", 9)
    c.setFillColor(colors.HexColor("#b9cdd6"))
    meta = doc.meta
    c.drawString(MARGIN, PAGE_H - 14 * mm, ar(f"رقم التقرير: {meta['report_no']}"))
    c.drawString(MARGIN, PAGE_H - 20.5 * mm, ar(f"تاريخ الإصدار: {meta['issued']}"))
    c.restoreState()


def _later_page(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, PAGE_H - 13 * mm, PAGE_W, 13 * mm, stroke=0, fill=1)
    c.setFillColor(GREEN)
    c.rect(0, PAGE_H - 14 * mm, PAGE_W, 1 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Tj-B", 10)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 8.5 * mm, "G-Tech Nexus")
    c.setFont("Tj", 9)
    c.drawString(MARGIN, PAGE_H - 8.5 * mm, ar(f"{doc.meta['equipment_name']} — {doc.meta['code']}"))
    c.restoreState()


# ------------------------------------------------------------------ البناء
def build_equipment_report(data: dict, font_dir=None) -> bytes:
    """
    data = {
      "report_no", "issued",
      "equipment": {name, code, type, line, location, power, installed, added},
      "sensors": [{"name", "kind", "signal", "unit", "model"}...],
      "device": {"id", "method", "address"} | None,
    }
    """
    register_fonts(font_dir)
    eq, sensors, device = data["equipment"], data["sensors"], data.get("device")
    buf = io.BytesIO()
    doc = BaseDocTemplate(buf, pagesize=A4, title=f"تقرير المعدة {eq['code']}",
                          author="G-Tech Nexus", leftMargin=MARGIN, rightMargin=MARGIN)
    doc.meta = {"report_no": data["report_no"], "issued": data["issued"],
                "equipment_name": eq["name"], "code": eq["code"]}
    bottom = 20 * mm
    doc.addPageTemplates([
        PageTemplate("first", [Frame(MARGIN, bottom, CONTENT_W, PAGE_H - bottom - 50 * mm, 0, 0, 0, 0)],
                     onPage=_first_page),
        PageTemplate("later", [Frame(MARGIN, bottom, CONTENT_W, PAGE_H - bottom - 24 * mm, 0, 0, 0, 0)],
                     onPage=_later_page),
    ])
    story = [NextPageTemplate("later")]

    # --- عنوان المعدة
    head = Table([[info_pill(f"عدد الحساسات: {len(sensors)}"),
                   [P(eq["name"], S_NAME), P(f"الرمز: {eq['code']}", S_CODE)]]],
                 colWidths=[44 * mm, CONTENT_W - 44 * mm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (0, 0), "MIDDLE"), ("VALIGN", (1, 0), (1, 0), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [head, Spacer(1, 6 * mm)]

    # --- بيانات المعدة
    story += [SectionTitle("بيانات المعدة"), Spacer(1, 2 * mm),
              info_grid([("اسم المعدة", eq["name"]), ("الرمز", eq["code"]),
                         ("نوع المعدة", eq["type"]), ("خط الإنتاج", eq["line"]),
                         ("الموقع", eq["location"]), ("القدرة", eq["power"]),
                         ("تاريخ التركيب", eq["installed"]), ("تاريخ الإضافة", eq["added"])]),
              Spacer(1, 7 * mm)]

    # --- الحساسات
    block = [SectionTitle(f"الحساسات ({len(sensors)})"), Spacer(1, 2 * mm)]
    if sensors:
        trs = [[P("موديل الحساس", S_HEAD), P("الوحدة", S_HEAD), P("الإشارة", S_HEAD),
                P("نوع القياس", S_HEAD), P("اسم الحساس", S_HEAD)]]
        for x in sensors:
            trs.append([P(x["model"], S_CELL_C), P(x["unit"], S_CELL_C), P(x["signal"], S_CELL_C),
                        P(x["kind"], S_CELL), P(x["name"], S_CELL_B)])
        t = Table(trs, colWidths=[34 * mm, 24 * mm, 24 * mm, 36 * mm, CONTENT_W - 118 * mm], repeatRows=1)
        t.setStyle(_table_style(len(trs)))
        block.append(t)
    else:
        block.append(empty_state("لا توجد حساسات مضافة لهذه المعدة."))
    story += [KeepTogether(block) if len(sensors) < 12 else block[0], Spacer(1, 7 * mm)]
    if len(sensors) >= 12:
        story += block[1:] + [Spacer(1, 7 * mm)]

    # --- ربط الجهاز
    story.append(CondPageBreak(45 * mm))
    story += [SectionTitle("ربط الجهاز"), Spacer(1, 2 * mm)]
    if device:
        pairs = [("رقم الجهاز", device["id"]), ("طريقة الربط", device["method"])]
        if device.get("address"):
            pairs += [("العنوان / الموضوع", device["address"])]
        story.append(info_grid(pairs))
    else:
        story.append(empty_state("لم يتم ربط جهاز بهذه المعدة بعد."))

    doc.build(story, canvasmaker=NumberedCanvas)
    return buf.getvalue()


def _table_style(n_rows):
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY),
          ("ROUNDEDCORNERS", [8, 8, 0, 0]),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.4 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4 * mm),
          ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
          ("LINEBELOW", (0, 1), (-1, -1), 0.6, LINE)]
    for r in range(2, n_rows, 2):
        st.append(("BACKGROUND", (0, r), (-1, r), CARD))
    return TableStyle(st)
