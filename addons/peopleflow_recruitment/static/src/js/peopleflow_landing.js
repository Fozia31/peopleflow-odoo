/** @odoo-module **/

document.addEventListener("DOMContentLoaded", () => {
    const mobileToggle = document.getElementById("pf-mobile-toggle");
    const mobileMenu = document.getElementById("pf-mobile-menu");
    if (mobileToggle && mobileMenu) {
        mobileToggle.addEventListener("click", () => {
            const isOpen = mobileMenu.classList.toggle("is-open");
            mobileToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
        });
        mobileMenu.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                mobileMenu.classList.remove("is-open");
                mobileToggle.setAttribute("aria-expanded", "false");
            });
        });
    }

    const activateTab = (tabName) => {
        document.querySelectorAll(".pf-tab").forEach((btn) => {
            const match = btn.dataset.tab === tabName;
            btn.classList.toggle("is-active", match);
            btn.setAttribute("aria-selected", match ? "true" : "false");
        });
        document.querySelectorAll(".pf-tab-pane").forEach((pane) => {
            pane.classList.toggle("is-active", pane.dataset.pane === tabName);
        });
    };

    document.querySelectorAll(".pf-tab").forEach((btn) => {
        btn.addEventListener("click", () => activateTab(btn.dataset.tab));
    });

    document.querySelectorAll("[data-pf-tab]").forEach((link) => {
        link.addEventListener("click", () => activateTab(link.dataset.pfTab));
    });
});
