(() => {
  "use strict";

  const data = JSON.parse(document.getElementById("invoice-data").textContent);
  const months = data.months; // الأحدث أولاً
  let idx = 0;

  const $ = (id) => document.getElementById(id);
  const fmt = (n) => Number(n).toLocaleString("en-US");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ألوان الرسم الدائري (من الباليت)
  const COLORS = ["#081c2d", "#1f7a63", "#5fb59a", "#9aa3a8", "#12324b", "#a8d5c6"];

  const ICON_DL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4-4m4 4 4-4M5 20h14"/></svg>';
  const ICON_SHARE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="m8.2 10.8 7.6-4.4M8.2 13.2l7.6 4.4"/></svg>';

  // نسبة التغيّر عن الشهر الأقدم (index + 1)
  function deltaOf(i) {
    const prev = months[i + 1];
    if (!prev || !prev.kwh) return null;
    return ((months[i].kwh - prev.kwh) / prev.kwh) * 100;
  }

  const pdfUrl = (m) => `/billing/pdf/?month=${encodeURIComponent(m.key)}&company=${encodeURIComponent(data.company || "")}`;

  /* ---------- الرسم الدائري + المفتاح ---------- */
  function renderDonut(m) {
    const svg = $("donut");
    const R = 80, C = 2 * Math.PI * R, GAP = 7;
    const total = m.breakdown.reduce((s, b) => s + b.kwh, 0) || 1;
    let off = 0, html = "";
    m.breakdown.forEach((b, i) => {
      const part = (b.kwh / total) * C;
      const len = Math.max(part - GAP, 2);
      html += `<circle cx="100" cy="100" r="${R}" stroke="${COLORS[i % COLORS.length]}"
        stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-off}"/>`;
      off += part;
    });
    svg.innerHTML = html;

    $("legend").innerHTML = m.breakdown.map((b, i) => `
      <li><i style="background:${COLORS[i % COLORS.length]}"></i>
        <span>${esc(b.name)}</span>
        <span class="v" dir="ltr">${fmt(b.kwh)} kWh</span>
        <span class="p" dir="ltr">${Math.round((b.kwh / total) * 100)}%</span></li>`).join("");
  }

  /* ---------- ساعات التشغيل ---------- */
  function renderEquip(m) {
    const items = m.hours.items;
    const max = Math.max(...items.map((h) => h.hours), 1);
    $("equip").innerHTML = items.map((h) => `
      <div class="eq">
        <div class="eq-name">${esc(h.name)}</div>
        <div class="eq-hours">${fmt(h.hours)}<small>ساعة</small></div>
        <div class="bar"><i style="width:${(h.hours / max) * 100}%"></i></div>
      </div>`).join("");
  }

  /* ---------- أزرار الأشهر ---------- */
  function renderMonths() {
    $("months").innerHTML = months.map((m, i) =>
      `<button class="month-pill" type="button" data-idx="${i}" aria-pressed="${i === idx}">${esc(m.short || m.label)}</button>`
    ).join("");
  }

  /* ---------- جدول الأرشيف ---------- */
  function renderArchive() {
    $("archiveList").innerHTML = months.map((m, i) => {
      const d = deltaOf(i);
      const dTxt = d === null ? "—"
        : `<span class="${d > 0 ? "up" : "down"}" dir="ltr">${d > 0 ? "▲" : "▼"} ${Math.abs(d).toFixed(1)}%</span>`;
      const draft = m.status === "draft";
      return `
        <tr class="row" data-idx="${i}" tabindex="0" aria-selected="${i === idx}">
          <td>${esc(m.label)}</td>
          <td dir="ltr" style="text-align:start">${fmt(m.kwh)} kWh</td>
          <td>${fmt(m.cost)} ر.س</td>
          <td>${dTxt}</td>
          <td><span class="chip ${draft ? "draft" : "done"}">${draft ? "قيد الإصدار" : "مُصدرة"}</span></td>
          <td><div class="row-actions">
            <a class="icon-btn" href="${pdfUrl(m)}" download aria-label="تحميل PDF ${esc(m.label)}">${ICON_DL}</a>
            <button class="icon-btn" type="button" data-share="${i}" aria-label="مشاركة ${esc(m.label)}">${ICON_SHARE}</button>
          </div></td>
        </tr>`;
    }).join("");
  }

  /* ---------- العرض الرئيسي ---------- */
  function render() {
    const m = months[idx];
    $("monthLabel").textContent = m.label;
    $("totalKwh").textContent = fmt(m.kwh);
    $("totalCost").textContent = fmt(m.cost);
    $("totalHours").textContent = fmt(m.hours.total);
    $("rateTxt").textContent = m.kwh ? `بسعر ${(m.cost / m.kwh).toFixed(2)} ر.س / kWh` : "";
    $("pdfBtn").href = pdfUrl(m);

    const d = deltaOf(idx);
    $("delta").textContent = d === null ? "—" : `${d > 0 ? "+" : ""}${d.toFixed(1)}%`;
    $("deltaTxt").textContent = d === null
      ? "لا يوجد شهر سابق للمقارنة"
      : `${d > 0 ? "زيادة" : "انخفاض"} مقارنة بـ ${months[idx + 1].short || months[idx + 1].label}`;

    renderMonths();
    renderDonut(m);
    renderEquip(m);
    renderArchive();
  }

  /* ---------- Toast + مشاركة ---------- */
  let toastTimer;
  function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
  }

  async function share(m) {
    const payload = {
      title: `فاتورة ${m.label}`,
      text: `استهلاك ${fmt(m.kwh)} kWh – التكلفة التقديرية ${fmt(m.cost)} ر.س`,
      url: location.href,
    };
    try {
      if (navigator.share) await navigator.share(payload);
      else { await navigator.clipboard.writeText(`${payload.text}\n${payload.url}`); toast("تم نسخ ملخص التقرير"); }
    } catch (_) { /* المستخدم ألغى المشاركة */ }
  }

  /* ---------- الأحداث ---------- */
  function select(i) {
    idx = i;
    render();
  }

  $("months").addEventListener("click", (e) => {
    const b = e.target.closest(".month-pill");
    if (b) select(Number(b.dataset.idx));
  });

  $("archiveList").addEventListener("click", (e) => {
    const s = e.target.closest("[data-share]");
    if (s) { share(months[Number(s.dataset.share)]); return; }
    if (e.target.closest("a")) return; // رابط التحميل
    const row = e.target.closest("tr.row");
    if (row) { select(Number(row.dataset.idx)); window.scrollTo({ top: 0, behavior: "smooth" }); }
  });

  $("archiveList").addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.target.tagName !== "TR") return;
    select(Number(e.target.dataset.idx));
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("shareBtn").addEventListener("click", () => share(months[idx]));

  render();
})();