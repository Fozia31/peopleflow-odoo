/** @odoo-module **/

import { Component, onWillUnmount, useState } from "@odoo/owl";
import { router, routerBus } from "@web/core/browser/router";
import { patch } from "@web/core/utils/patch";
import { useBus, useService } from "@web/core/utils/hooks";
import { WebClient } from "@web/webclient/webclient";

const SECTION_SPEC = [
    {
        key: "workspace",
        label: "Workspace",
        items: [
            {
                key: "dashboard",
                label: "Dashboard",
                icon: "layout-dashboard",
                xmlids: ["peopleflow_employee.menu_peopleflow_executive_dashboard"],
            },
        ],
    },
    {
        key: "people",
        label: "People",
        items: [
            {
                key: "employees",
                label: "Employees",
                icon: "users",
                xmlids: ["peopleflow_employee.menu_peopleflow_employees"],
            },
            {
                key: "departments",
                label: "Departments",
                icon: "building",
                xmlids: ["peopleflow_employee.menu_peopleflow_departments"],
            },
            {
                key: "jobs",
                label: "Job Positions",
                icon: "briefcase",
                xmlids: ["peopleflow_employee.menu_peopleflow_jobs"],
            },
        ],
    },
    {
        key: "attendance",
        label: "Time & Attendance",
        items: [
            {
                key: "att_overview",
                label: "Attendance Overview",
                icon: "clock",
                xmlids: ["peopleflow_attendance.menu_peopleflow_attendance_dashboard"],
            },
            {
                key: "att_records",
                label: "Attendance Records",
                icon: "list-checks",
                xmlids: ["peopleflow_attendance.menu_peopleflow_attendance_records"],
            },
            {
                key: "att_reports",
                label: "Attendance Reports",
                icon: "bar-chart",
                xmlids: [
                    "peopleflow_attendance.menu_pf_att_report_monthly",
                    "peopleflow_attendance.menu_pf_att_report_daily",
                    "peopleflow_attendance.menu_pf_att_report_weekly",
                    "peopleflow_attendance.menu_pf_att_report_emp",
                    "peopleflow_attendance.menu_pf_att_report_dept",
                    "peopleflow_attendance.menu_pf_att_report_late",
                    "peopleflow_attendance.menu_pf_att_report_early",
                ],
            },
        ],
    },
    {
        key: "leave",
        label: "Time Off",
        items: [
            {
                key: "leave_overview",
                label: "Leave Overview",
                icon: "calendar",
                xmlids: ["peopleflow_leave.menu_peopleflow_leave_dashboard"],
            },
            {
                key: "leave_my",
                label: "My Requests",
                icon: "send",
                xmlids: ["peopleflow_leave.menu_peopleflow_leave_my"],
            },
            {
                key: "leave_approvals",
                label: "Leave Approvals",
                icon: "check-circle",
                xmlids: ["peopleflow_leave.menu_peopleflow_leave_all"],
            },
            {
                key: "leave_calendar",
                label: "Leave Calendar",
                icon: "calendar-days",
                xmlids: ["peopleflow_leave.menu_peopleflow_leave_calendar"],
            },
            {
                key: "leave_types_allocations",
                label: "Leave Types & Allocations",
                icon: "sliders",
                xmlids: [
                    "peopleflow_leave.menu_peopleflow_leave_allocations",
                    "peopleflow_leave.menu_peopleflow_leave_types",
                ],
            },
        ],
    },
    {
        key: "recruitment",
        label: "Talent Acquisition",
        items: [
            {
                key: "rec_dashboard",
                label: "Recruitment Dashboard",
                icon: "trending-up",
                xmlids: ["peopleflow_recruitment.menu_peopleflow_recruitment_dashboard"],
            },
            {
                key: "rec_jobs",
                label: "Job Vacancies",
                icon: "megaphone",
                xmlids: ["peopleflow_recruitment.menu_peopleflow_recruitment_jobs"],
            },
            {
                key: "rec_candidates",
                label: "Candidates",
                icon: "user-check",
                xmlids: ["peopleflow_recruitment.menu_peopleflow_recruitment_applicants"],
            },
            {
                key: "rec_interviews",
                label: "Interviews",
                icon: "message-square",
                xmlids: ["peopleflow_recruitment.menu_peopleflow_recruitment_interviews"],
            },
            {
                key: "rec_evaluations",
                label: "Evaluations",
                icon: "star",
                xmlids: ["peopleflow_recruitment.menu_peopleflow_recruitment_evaluations"],
            },
        ],
    },
    {
        key: "administration",
        label: "Administration",
        items: [
            {
                key: "config",
                label: "Configuration",
                icon: "settings",
                xmlids: [
                    "peopleflow_attendance.menu_peopleflow_attendance_rules",
                    "peopleflow_leave.menu_peopleflow_leave_types",
                    "peopleflow_recruitment.menu_peopleflow_recruitment_stages",
                ],
            },
        ],
    },
];

function indexMenuTree(node, map = new Map()) {
    if (!node) {
        return map;
    }
    if (node.xmlid) {
        map.set(node.xmlid, node);
    }
    for (const child of node.childrenTree || []) {
        indexMenuTree(child, map);
    }
    return map;
}

export class PeopleFlowSidebar extends Component {
    static template = "peopleflow_employee.Sidebar";
    static props = {};

    setup() {
        this.menuService = useService("menu");
        const savedCollapsed = window.localStorage?.getItem("pf_sidebar_collapsed") === "1";

        this.state = useState({
            collapsed: savedCollapsed,
            mobileOpen: false,
            activeActionId: router.current.action || false,
            sections: this._computeSections(),
        });

        const refresh = () => {
            this.state.activeActionId = router.current.action || false;
            this.state.sections = this._computeSections();
        };

        useBus(routerBus, "ROUTE_CHANGE", refresh);
        const onMenuChange = () => refresh();
        this.env.bus.addEventListener("MENUS:APP-CHANGED", onMenuChange);
        onWillUnmount(() => {
            this.env.bus.removeEventListener("MENUS:APP-CHANGED", onMenuChange);
        });
    }

    _computeSections() {
        const pfApp = this.menuService
            .getApps()
            .find((app) => app.xmlid === "peopleflow_employee.menu_peopleflow_root");
        if (!pfApp) {
            return [];
        }
        const tree = this.menuService.getMenuAsTree(pfApp.id);
        const menuMap = indexMenuTree(tree);

        const sections = [];
        for (const sec of SECTION_SPEC) {
            const items = [];
            for (const itemSpec of sec.items) {
                const matchedNodes = itemSpec.xmlids
                    .map((xmlid) => menuMap.get(xmlid))
                    .filter((node) => node && node.actionID);
                if (!matchedNodes.length) {
                    continue;
                }
                const primaryNode = matchedNodes[0];
                const relatedActionIDs = matchedNodes.map((n) => String(n.actionID));
                items.push({
                    id: primaryNode.id,
                    key: itemSpec.key,
                    name: itemSpec.label,
                    actionID: primaryNode.actionID,
                    relatedActionIDs,
                    icon: itemSpec.icon,
                    raw: primaryNode,
                });
            }
            if (items.length) {
                sections.push({
                    key: sec.key,
                    name: sec.label,
                    items,
                });
            }
        }
        return sections;
    }

    isActive(item) {
        if (!this.state.activeActionId) {
            return false;
        }
        const current = String(this.state.activeActionId);
        return item.relatedActionIDs.includes(current);
    }

    toggleCollapse() {
        this.state.collapsed = !this.state.collapsed;
        try {
            window.localStorage?.setItem("pf_sidebar_collapsed", this.state.collapsed ? "1" : "0");
        } catch {
            // Ignore storage errors in restricted contexts
        }
    }

    toggleMobile() {
        this.state.mobileOpen = !this.state.mobileOpen;
    }

    closeMobile() {
        this.state.mobileOpen = false;
    }

    async onSelectMenu(item) {
        this.state.mobileOpen = false;
        await this.menuService.selectMenu(item.raw);
        this.state.activeActionId = item.actionID;
    }
}

patch(WebClient, {
    components: {
        ...WebClient.components,
        PeopleFlowSidebar,
    },
});

patch(WebClient.prototype, {
    get isPeopleFlowApp() {
        const app = this.menuService?.getCurrentApp();
        if (app?.xmlid === "peopleflow_employee.menu_peopleflow_root") {
            return true;
        }
        const pfApp = this.menuService
            ?.getApps()
            ?.find((a) => a.xmlid === "peopleflow_employee.menu_peopleflow_root");
        if (!pfApp) {
            return false;
        }
        const currentAction = router.current.action;
        if (!currentAction) {
            return false;
        }
        const tree = this.menuService.getMenuAsTree(pfApp.id);
        const menuMap = indexMenuTree(tree);
        for (const node of menuMap.values()) {
            if (node.actionID && String(node.actionID) === String(currentAction)) {
                return true;
            }
        }
        return false;
    },
});
