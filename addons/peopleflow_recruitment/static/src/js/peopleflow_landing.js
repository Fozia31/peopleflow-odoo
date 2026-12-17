/** @odoo-module **/

import { whenReady } from "@odoo/owl";

function initPeopleFlowLanding() {
    const site = document.querySelector(".pf-site");
    if (!site) {
        return;
    }

    const nav = document.getElementById("pf-nav");
    if (nav) {
        window.addEventListener("scroll", () => {
            nav.classList.toggle("is-scrolled", window.scrollY > 12);
        }, { passive: true });
    }

    const burger = document.getElementById("pf-burger");
    const drawer = document.getElementById("pf-drawer");
    if (burger && drawer) {
        burger.addEventListener("click", () => {
            const open = drawer.classList.toggle("is-open");
            burger.setAttribute("aria-expanded", open ? "true" : "false");
        });
        drawer.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                drawer.classList.remove("is-open");
                burger.setAttribute("aria-expanded", "false");
            });
        });
    }

    const setActiveTab = (tabName) => {
        document.querySelectorAll(".pf-tab-btn").forEach((btn) => {
            const match = btn.dataset.tab === tabName;
            btn.classList.toggle("is-active", match);
            btn.setAttribute("aria-selected", match ? "true" : "false");
        });
        document.querySelectorAll(".pf-pane").forEach((pane) => {
            pane.classList.toggle("is-active", pane.dataset.pane === tabName);
        });
    };

    document.querySelectorAll(".pf-tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => setActiveTab(btn.dataset.tab));
    });

    document.querySelectorAll("[data-pf-tab]").forEach((link) => {
        link.addEventListener("click", () => setActiveTab(link.dataset.pfTab));
    });
}

whenReady(initPeopleFlowLanding);
