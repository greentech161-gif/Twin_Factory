
document.addEventListener("DOMContentLoaded", () => {
    const list = document.getElementById("alerts-list");

    if (!list) return;

    const csrfToken = document.querySelector(
        '[name="csrfmiddlewaretoken"]'
    )?.value;

    const filterButtons = document.querySelectorAll(".alert-tab");
    const severityFilter = document.getElementById("severity-filter");
    const markAllButton = document.getElementById("mark-all-read");
    const filteredEmpty = document.getElementById("filtered-empty");

    const totalCount = document.getElementById("total-count");
    const unreadCount = document.getElementById("unread-count");
    const readCount = document.getElementById("read-count");

    let currentFilter = "all";

    // Get all alert items
    function getAlertItems() {
        return [...list.querySelectorAll(".alert-item")];
    }

    // Update summary counters and dashboard bell
    function updateCounts() {
        const items = getAlertItems();

        const unread = items.filter(
            item => item.dataset.read === "false"
        ).length;

        const total = items.length;
        const read = total - unread;

        if (totalCount) totalCount.textContent = total;
        if (unreadCount) unreadCount.textContent = unread;
        if (readCount) readCount.textContent = read;

        updateBellCount(unread);
        updateMarkAllButton(unread);
    }

    // Update notification badge in the header
    function updateBellCount(count) {
        const bell = document.querySelector(".dash-bell");

        if (!bell) return;

        let badge = bell.querySelector(".dash-badge");

        if (count > 0) {
            if (!badge) {
                badge = document.createElement("span");
                badge.className = "dash-badge";
                bell.appendChild(badge);
            }

            badge.textContent = count > 99 ? "99+" : count;
        } else if (badge) {
            badge.remove();
        }
    }

    // Show or hide mark-all button
    function updateMarkAllButton(unread) {
        if (!markAllButton) return;

        markAllButton.hidden = unread === 0;
    }

    // Apply read status and severity filters
    function applyFilters() {
        const items = getAlertItems();
        let visibleCount = 0;

        items.forEach(item => {
            const isRead = item.dataset.read === "true";

            const matchesRead =
                currentFilter === "all" ||
                (currentFilter === "read" && isRead) ||
                (currentFilter === "unread" && !isRead);

            const selectedSeverity = severityFilter?.value || "all";

            const matchesSeverity =
                selectedSeverity === "all" ||
                item.dataset.severity === selectedSeverity;

            const shouldShow = matchesRead && matchesSeverity;

            item.hidden = !shouldShow;

            if (shouldShow) visibleCount++;
        });

        updateEmptyState(items.length, visibleCount);
    }

    // Handle empty list and empty filter results
    function updateEmptyState(total, visible) {
        if (!filteredEmpty) return;

        const heading = filteredEmpty.querySelector("h3");
        const description = filteredEmpty.querySelector("p");

        if (total === 0) {
            if (heading) heading.textContent = "لا توجد تنبيهات";
            if (description) {
                description.textContent = "ستظهر التنبيهات هنا عند توفرها";
            }

            filteredEmpty.hidden = false;
        } else if (visible === 0) {
            if (heading) heading.textContent = "لا توجد نتائج";
            if (description) {
                description.textContent =
                    "لا توجد تنبيهات تطابق خيارات التصفية";
            }

            filteredEmpty.hidden = false;
        } else {
            filteredEmpty.hidden = true;
        }
    }

    // Send POST request to Django
    async function postAction(url) {
        if (!csrfToken) {
            throw new Error("تعذر العثور على رمز الحماية CSRF.");
        }

        const response = await fetch(url, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "X-CSRFToken": csrfToken,
                "X-Requested-With": "XMLHttpRequest"
            }
        });

        if (!response.ok) {
            throw new Error("تعذر تنفيذ العملية، حاولي مرة أخرى.");
        }

        return response.json();
    }

    // Mark one alert as read
    function markItemAsRead(item) {
        item.dataset.read = "true";
        item.classList.remove("unread");

        item.querySelector(".alert-unread-dot")?.remove();
        item.querySelector(".mark-read")?.remove();
    }

    // Filter buttons
    filterButtons.forEach(button => {
        button.addEventListener("click", () => {
            filterButtons.forEach(btn => {
                btn.classList.remove("active");
            });

            button.classList.add("active");

            currentFilter = button.dataset.filter;

            applyFilters();
        });
    });

    // Severity filter
    severityFilter?.addEventListener("change", applyFilters);

    // Alert actions
    list.addEventListener("click", async event => {
        const readButton = event.target.closest(".mark-read");
        const deleteButton = event.target.closest(".delete-alert");

        const item = event.target.closest(".alert-item");

        if (!item) return;

        try {
            // Mark one alert as read
            if (readButton) {
                readButton.disabled = true;

                await postAction(
                    `/alerts/api/${item.dataset.id}/read/`
                );

                markItemAsRead(item);

                updateCounts();
                applyFilters();
            }

            // Delete alert
            if (deleteButton) {
                deleteButton.disabled = true;

                await postAction(
                    `/alerts/api/${item.dataset.id}/delete/`
                );

                item.remove();

                updateCounts();
                applyFilters();
            }

        } catch (error) {
            if (readButton) readButton.disabled = false;
            if (deleteButton) deleteButton.disabled = false;

            alert(error.message);
        }
    });

    // Mark all alerts as read
    markAllButton?.addEventListener("click", async () => {
        markAllButton.disabled = true;

        try {
            await postAction("/alerts/api/read-all/");

            getAlertItems().forEach(markItemAsRead);

            updateCounts();
            applyFilters();

        } catch (error) {
            alert(error.message);

        } finally {
            markAllButton.disabled = false;
        }
    });

    // Initial state
    updateCounts();
    applyFilters();
});
