/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowAttendanceDashboard extends Component {
    static template = "peopleflow_attendance.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            busyCheckInOut: false,
            dateRange: "today",
            departmentId: "",
            data: {
                is_officer: false,
                my_employee: false,
                kpis: {
                    total_employees: 0,
                    checked_in: 0,
                    present: 0,
                    absent: 0,
                    late_arrivals: 0,
                    incomplete: 0,
                    total_worked_hours: 0,
                },
                departments: [],
                department_distribution: [],
                recent_attendances: [],
                domains: { all: [], checked_in: [], late: [], incomplete: [] },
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
                "peopleflow.attendance.dashboard",
                "get_dashboard_data",
                [this.state.dateRange, deptId]
            );
        } finally {
            this.state.loading = false;
        }
    }

    async onDateRangeChange(range) {
        this.state.dateRange = range;
        await this.loadData();
    }

    async onDepartmentChange(ev) {
        this.state.departmentId = ev.target.value;
        await this.loadData();
    }

    async onCheckIn() {
        const emp = this.state.data.my_employee;
        if (!emp || this.state.busyCheckInOut) {
            return;
        }
        this.state.busyCheckInOut = true;
        try {
            await this.orm.call("hr.employee", "action_peopleflow_check_in", [[emp.id]]);
            this.notification.add(_t("Checked in successfully."), { type: "success" });
            await this.loadData();
        } finally {
            this.state.busyCheckInOut = false;
        }
    }

    async onCheckOut() {
        const emp = this.state.data.my_employee;
        if (!emp || this.state.busyCheckInOut) {
            return;
        }
        this.state.busyCheckInOut = true;
        try {
            await this.orm.call("hr.employee", "action_peopleflow_check_out", [[emp.id]]);
            this.notification.add(_t("Checked out successfully."), { type: "info" });
            await this.loadData();
        } finally {
            this.state.busyCheckInOut = false;
        }
    }

    openAttendanceList(title, domain) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: "hr.attendance",
            views: [[false, "list"], [false, "form"], [false, "pivot"], [false, "graph"]],
            domain: domain || [],
        });
    }

    openEmployees() {
        this.action.doAction("hr.open_view_employee_list_my");
    }

    openAttendanceRecord(attId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.attendance",
            res_id: attId,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("peopleflow_attendance.dashboard", PeopleFlowAttendanceDashboard);
