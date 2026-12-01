(() => {
  "use strict";

  const items = document.querySelectorAll(".reveal");
  if (!items.length) return;

  // متصفح قديم أو بدون IntersectionObserver: اعرض كل شيء مباشرة
  if (!("IntersectionObserver" in window)) {
    items.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      io.unobserve(entry.target);          // مرة واحدة فقط
    });
  }, { threshold: 0.15, rootMargin: "0px 0px -40px 0px" });

  items.forEach((el) => io.observe(el));
})();
