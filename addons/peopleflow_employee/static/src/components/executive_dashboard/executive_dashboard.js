/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowExecutiveDashboard extends Component {
    static template = "peopleflow_employee.ExecutiveDashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            loading: true,
            searchQuery: "",
            data: {
                user_name: "",
                company_name: "",
                current_year: new Date().getFullYear(),
                today_str: "",
                is_hr_officer: false,
                modules: { attendance: false, leave: false, recruitment: false },
                kpis: {
                    total_employees: 0,
                    active_employees: 0,
                    active_pct: 0,
                    present_today: 0,
                    present_pct: 0,
                    late_today: 0,
                    on_leave_today: 0,
                    pending_leaves: 0,
                    leave_pct: 0,
                    open_vacancies: 0,
                    active_applications: 0,
                    pipeline_pct: 0,
                },
                dept_distribution: [],
                monthly_chart: [],
                pending_approvals: [],
                recent_hires: [],
                recent_leaves: [],
                upcoming_interviews: [],
            },
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;
        try {
            this.state.data = await this.orm.call(
                "peopleflow.executive.dashboard",
                "get_executive_data",
                []
            );
        } finally {
            this.state.loading = false;
        }
    }

    openNewRecord(model) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            views: [[false, "form"]],
            target: "current",
        });
    }

    onSearchKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.triggerSearch();
        }
    }

    triggerSearch() {
        const q = (this.state.searchQuery || "").trim();
        if (!q) {
            this.openAction("hr.open_view_employee_list_my");
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: `Search: ${q}`,
            res_model: "hr.employee",
            views: [
                [false, "list"],
                [false, "kanban"],
                [false, "form"],
            ],
            domain: ["|", ["name", "ilike", q], ["employee_code", "ilike", q]],
        });
    }

    openAction(xmlId) {
        this.action.doAction(xmlId);
    }

    openRecord(model, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: resId,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("peopleflow_employee.executive_dashboard", PeopleFlowExecutiveDashboard);
