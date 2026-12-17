
(function () {
    "use strict";

    /* ---------- 1. Dark mode (persisted) ---------- */
    const THEME_KEY = "ubumenyi-theme";
    const root = document.documentElement;
    const themeBtn = document.getElementById("theme-toggle");

    function applyTheme(theme) {
        root.setAttribute("data-theme", theme);
        if (themeBtn) themeBtn.textContent = theme === "dark" ? "☀️" : "🌙";
    }

    const saved = localStorage.getItem(THEME_KEY);
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(saved || (prefersDark ? "dark" : "light"));

    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
            applyTheme(next);
            localStorage.setItem(THEME_KEY, next);
        });
    }

    /* ---------- 2. Active nav link ---------- */
    const path = window.location.pathname;
    document.querySelectorAll(".nav a").forEach((link) => {
        const href = link.getAttribute("href");
        if (href === path || (href !== "/" && path.startsWith(href))) {
            link.classList.add("active");
        }
    });

    /* ---------- 3. Live search on lists ---------- */
    const searchInput = document.getElementById("live-search");
    if (searchInput) {
        const items = document.querySelectorAll("[data-searchable]");
        const emptyState = document.getElementById("search-empty");

        searchInput.addEventListener("input", () => {
            const q = searchInput.value.trim().toLowerCase();
            let visible = 0;

            items.forEach((item) => {
                const text = item.textContent.toLowerCase();
                const match = !q || text.includes(q);
                item.style.display = match ? "" : "none";
                if (match) visible++;
            });

            if (emptyState) {
                emptyState.style.display = visible === 0 ? "block" : "none";
            }
        });
    }

    /* ---------- 4. Delete confirmation (in-page modal) ---------- */
    const modal = document.getElementById("confirm-modal");
    if (modal) {
        const modalText = modal.querySelector(".modal-text");
        const confirmBtn = modal.querySelector(".modal-confirm");
        let pendingForm = null;

        document.querySelectorAll("[data-confirm-delete]").forEach((trigger) => {
            trigger.addEventListener("click", (e) => {
                e.preventDefault();
                pendingForm = trigger.closest("form");
                modalText.textContent =
                    trigger.dataset.confirmDelete || "Are you sure? This cannot be undone.";
                modal.classList.add("open");
                confirmBtn.focus();
            });
        });

        modal.querySelector(".modal-cancel").addEventListener("click", () => {
            modal.classList.remove("open");
            pendingForm = null;
        });

        confirmBtn.addEventListener("click", () => {
            if (pendingForm) pendingForm.submit();
        });

        modal.addEventListener("click", (e) => {
            if (e.target === modal) modal.classList.remove("open");
        });

        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape") modal.classList.remove("open");
        });
    }

    /* ---------- 5. Character counter for textareas ---------- */
    document.querySelectorAll("textarea[maxlength]").forEach((ta) => {
        const max = parseInt(ta.getAttribute("maxlength"), 10);
        const counter = document.createElement("div");
        counter.className = "char-counter";
        ta.parentNode.insertBefore(counter, ta.nextSibling);

        function update() {
            const len = ta.value.length;
            counter.textContent = `${len} / ${max}`;
            counter.classList.toggle("warn", len > max * 0.9);
        }
        ta.addEventListener("input", update);
        update();
    });

    /* ---------- 6. Auto-dismiss flash messages ---------- */
    document.querySelectorAll(".message").forEach((msg) => {
        setTimeout(() => {
            msg.style.transition = "opacity .4s, transform .4s";
            msg.style.opacity = "0";
            msg.style.transform = "translateY(-8px)";
            setTimeout(() => msg.remove(), 400);
        }, 4000);
    });

    /* ---------- 7. Smooth scroll for anchor links ---------- */
    document.querySelectorAll('a[href^="#"]').forEach((a) => {
        a.addEventListener("click", (e) => {
            const target = document.querySelector(a.getAttribute("href"));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        });
    });

    /* ---------- 8. Disable submit button while posting ---------- */
    document.querySelectorAll("form").forEach((form) => {
        form.addEventListener("submit", () => {
            const btn = form.querySelector('button[type="submit"]');
            if (btn) {
                btn.disabled = true;
                btn.dataset.label = btn.textContent;
                btn.textContent = "Saving…";
            }
        });
    });
})();
    /* ---------- 9. Image + video preview before upload ---------- */
    function setupPreview(inputId, previewId, tag) {
        const input = document.getElementById(inputId);
        const preview = document.getElementById(previewId);
        if (!input || !preview) return;

        const el = preview.querySelector(tag);

        input.addEventListener("change", () => {
            const file = input.files && input.files[0];
            if (!file) {
                preview.hidden = true;
                el.removeAttribute("src");
                return;
            }

            // Basic client-side type + size check
            const maxMB = tag === "video" ? 100 : 10;
            if (file.size > maxMB * 1024 * 1024) {
                alert(`${tag} is too large. Max ${maxMB} MB.`);
                input.value = "";
                preview.hidden = true;
                return;
            }

            const url = URL.createObjectURL(file);
            el.src = url;
            preview.hidden = false;

            // Revoke the object URL when the media loads to free memory
            el.onload = el.onloadeddata = () => URL.revokeObjectURL(url);
        });
    }

    // The form fields are rendered by Django with ids like id_image, id_video
    setupPreview("id_image", "image-preview", "img");
    setupPreview("id_video", "video-preview", "video");

    /* ---------- 10. Video size hint on the file input ---------- */
    document.querySelectorAll('input[type="file"]').forEach((input) => {
        input.addEventListener("change", () => {
            const file = input.files && input.files[0];
            if (!file) return;
            const mb = (file.size / (1024 * 1024)).toFixed(1);
            const hint = input.parentNode.querySelector(".file-size-hint");
            if (hint) hint.textContent = `Selected: ${file.name} (${mb} MB)`;
        });
    });