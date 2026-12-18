/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowLeaveDashboard extends Component {
    static template = "peopleflow_leave.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            loading: true,
            departmentId: "",
            data: {
                is_officer: false,
                is_dept_mgr: false,
                kpis: {
                    total: 0,
                    pending: 0,
                    approved: 0,
                    refused: 0,
                    on_leave_today: 0,
                    upcoming: 0,
                },
                departments: [],
                by_type: [],
                department_stats: [],
                my_balances: [],
                recent_leaves: [],
                domains: {
                    all: [],
                    pending: [],
                    approved: [],
                    refused: [],
                    on_leave_today: [],
                    upcoming: [],
                },
            },
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;
        try {
            const deptId = this.state.departmentId ? parseInt(this.state.departmentId, 10) : false;
            this.state.data = await this.orm.call(
                "peopleflow.leave.dashboard",
                "get_dashboard_data",
                ["month", deptId]
            );
        } finally {
            this.state.loading = false;
        }
    }

    async onDepartmentChange(ev) {
        this.state.departmentId = ev.target.value;
        await this.loadData();
    }

    openNewLeave() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "New Leave Request",
            res_model: "hr.leave",
            views: [[false, "form"]],
            target: "current",
        });
    }

    openLeaveList(title, domain) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: "hr.leave",
            views: [[false, "list"], [false, "calendar"], [false, "form"], [false, "pivot"]],
            domain: domain || [],
        });
    }

    openLeaveRecord(leaveId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.leave",
            res_id: leaveId,
            views: [[false, "form"]],
        });
    }

    openCalendar() {
        this.action.doAction("peopleflow_leave.action_peopleflow_leave_upcoming_report");
    }
}

registry.category("actions").add("peopleflow_leave.dashboard", PeopleFlowLeaveDashboard);
