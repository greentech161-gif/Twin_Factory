(() => {
  "use strict";

  const data = JSON.parse(document.getElementById("invoice-data").textContent);
  const months = data.months; // الأحدث أولاً
  let idx = 0;
  const openSections = new Set(["energy"]);

  const $ = (id) => document.getElementById(id);
  const fmt = (n) => Number(n).toLocaleString("en-US");
  const ICONS = {
    bolt: '<svg viewBox="0 0 24 24"><path d="M13 3 5 14h6l-1 7 8-11h-6z"/></svg>',
    clock: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    alert: '<svg viewBox="0 0 24 24"><path d="M12 4 2.5 20h19z"/><path d="M12 10v4M12 17.5v.01"/></svg>',
    archive: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="5" rx="1.5"/><path d="M5 9v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9M10 13h4"/></svg>',
    chev: '<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>',
    left: '<svg viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></svg>',
  };

  const LEVEL = { critical: "حرجة", warning: "تحذير", info: "معلومة" };

  function section(id, icon, color, title, meta, bodyHtml) {
    const open = openSections.has(id);
    return `
      <article class="acc ${open ? "open" : ""}" data-id="${id}">
        <button class="acc-head" type="button" aria-expanded="${open}" aria-controls="body-${id}">
          <span class="acc-icon ${color}">${ICONS[icon]}</span>
          <span><span class="acc-title">${title}</span><span class="acc-meta">${meta}</span></span>
          <span class="acc-chev">${ICONS.chev}</span>
        </button>
        <div class="acc-body" id="body-${id}"><div class="acc-inner">${bodyHtml}</div></div>
      </article>`;
  }

  function renderSections(m) {
    const max = Math.max(...m.breakdown.map((b) => b.kwh));
    const energy = `<ul>${m.breakdown.map((b) => `
      <li class="row"><div class="row-main">${b.name}
        <div class="bar"><i style="width:${(b.kwh / max) * 100}%"></i></div></div>
        <span class="row-val" dir="ltr">${fmt(b.kwh)} kWh</span></li>`).join("")}</ul>`;

    const hours = `<ul>${m.hours.items.map((h) => `
      <li class="row"><span>${h.name}</span><span class="row-val">${fmt(h.hours)} ساعة</span></li>`).join("")}</ul>`;

    const alerts = m.alerts.items.length
      ? `<ul>${m.alerts.items.map((a) => `
          <li class="row"><div class="row-main">${a.title}<div class="row-val">${a.when}</div></div>
          <span class="pill ${a.level}">${LEVEL[a.level]}</span></li>`).join("")}</ul>`
      : `<ul><li class="empty">لا توجد تنبيهات مسجلة لهذا الشهر.</li></ul>`;

    const storage = `<ul>
      <li class="row"><span>حجم البيانات</span><span class="row-val" dir="ltr">${m.storage.size_gb} GB</span></li>
      <li class="row"><span>عدد القراءات</span><span class="row-val">${m.storage.readings}</span></li>
      <li class="row"><span>مدة الاحتفاظ</span><span class="row-val">${m.storage.retention}</span></li>
    </ul>`;

    $("sections").innerHTML =
      section("energy", "bolt", "green", "استهلاك الطاقة", `${fmt(m.kwh)} kWh`, energy) +
      section("hours", "clock", "blue", "ساعات التشغيل", `${fmt(m.hours.total)} ساعة`, hours) +
      section("alerts", "alert", "amber", "التنبيهات والصيانة", `${m.alerts.count} تنبيهات`, alerts) +
      section("storage", "archive", "purple", "الأرشفة والتخزين", `${m.storage.size_gb} GB`, storage);
  }

  function renderArchive() {
    $("archiveList").innerHTML = months.map((m, i) => `
      <li><button class="archive-item" type="button" data-idx="${i}" ${i === idx ? 'aria-current="true"' : ""}>
        <span><span class="m">${m.label}</span><span class="a">${m.alerts.count} تنبيهات</span></span>
        <span class="k" dir="ltr">${fmt(m.kwh)} kWh</span>${ICONS.left}
      </button></li>`).join("");
  }

  function render() {
    const m = months[idx];
    $("monthLabel").textContent = m.label;
    $("totalKwh").textContent = fmt(m.kwh);
    $("totalCost").textContent = fmt(m.cost);
    // الأحدث = index 0، فالسابق = idx + 1
    $("prevMonth").disabled = idx >= months.length - 1;
    $("nextMonth").disabled = idx <= 0;
    // TODO(backend): غيّر المسار عند بناء endpoint الـ PDF
    $("pdfBtn").href = `/billing/pdf/?month=${m.key}`;
    renderSections(m);
    renderArchive();
  }

  let toastTimer;
  function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
  }

  $("prevMonth").addEventListener("click", () => { if (idx < months.length - 1) { idx++; render(); } });
  $("nextMonth").addEventListener("click", () => { if (idx > 0) { idx--; render(); } });

  $("sections").addEventListener("click", (e) => {
    const head = e.target.closest(".acc-head");
    if (!head) return;
    const acc = head.parentElement;
    const open = acc.classList.toggle("open");
    head.setAttribute("aria-expanded", open);
    open ? openSections.add(acc.dataset.id) : openSections.delete(acc.dataset.id);
  });

  $("archiveList").addEventListener("click", (e) => {
    const b = e.target.closest(".archive-item");
    if (!b) return;
    idx = Number(b.dataset.idx);
    render();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("shareBtn").addEventListener("click", async () => {
    const m = months[idx];
    const payload = {
      title: `فاتورة ${m.label}`,
      text: `استهلاك ${fmt(m.kwh)} kWh – التكلفة التقديرية ${fmt(m.cost)} ر.س`,
      url: location.href,
    };
    try {
      if (navigator.share) await navigator.share(payload);
      else { await navigator.clipboard.writeText(`${payload.text}\n${payload.url}`); toast("تم نسخ ملخص التقرير"); }
    } catch (_) { /* المستخدم ألغى المشاركة */ }
  });

  render();
})();
