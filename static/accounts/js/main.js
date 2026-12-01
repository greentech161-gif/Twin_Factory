
document.addEventListener("DOMContentLoaded", () => {
    const toggleButtons = document.querySelectorAll(
        "[data-toggle-password]"
    );

    toggleButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const targetId = button.dataset.target;
            const input = document.getElementById(targetId);

            if (!input) return;

            const shouldShow = input.type === "password";

            input.type = shouldShow ? "text" : "password";
            button.textContent = shouldShow ? "إخفاء" : "إظهار";

            button.setAttribute(
                "aria-pressed",
                String(shouldShow)
            );

            button.setAttribute(
                "aria-label",
                shouldShow ? "إخفاء كلمة المرور" : "إظهار كلمة المرور"
            );
        });
    });
});