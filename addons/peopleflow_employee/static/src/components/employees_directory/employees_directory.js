/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowEmployeesDirectory extends Component {
    static template = "peopleflow_employee.EmployeesDirectory";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this._searchTimer = null;

        this.state = useState({
            loading: true,
            search: "",
            departmentId: "",
            jobId: "",
            status: "active",
            joiningRange: "all",
            page: 1,
            limit: 12,
            data: {
                stats: { total: 0, active: 0, inactive: 0, recently_joined: 0 },
                permissions: { can_create: false, can_write: false },
                departments: [],
                jobs: [],
                total_filtered: 0,
                employees: [],
            },
        });

        onWillStart(async () => {
            await this.loadData();
        });

        onWillUnmount(() => {
            if (this._searchTimer) {
                clearTimeout(this._searchTimer);
            }
        });
    }

    async loadData() {
        this.state.loading = true;
        try {
            const offset = (this.state.page - 1) * this.state.limit;
            this.state.data = await this.orm.call(
                "hr.employee",
                "get_employees_directory_data",
                [],
                {
                    search: this.state.search,
                    department_id: this.state.departmentId ? Number(this.state.departmentId) : false,
                    job_id: this.state.jobId ? Number(this.state.jobId) : false,
                    status: this.state.status,
                    joining_range: this.state.joiningRange,
                    limit: this.state.limit,
                    offset,
                }
            );
        } finally {
            this.state.loading = false;
        }
    }

    onSearchKeyup(ev) {
        if (this._searchTimer) {
            clearTimeout(this._searchTimer);
        }
        if (ev.key === "Enter") {
            this.state.page = 1;
            this.loadData();
            return;
        }
        this._searchTimer = setTimeout(() => {
            this.state.page = 1;
            this.loadData();
        }, 250);
    }

    onFilterChange() {
        this.state.page = 1;
        this.loadData();
    }

    clearFilters() {
        this.state.search = "";
        this.state.departmentId = "";
        this.state.jobId = "";
        this.state.status = "active";
        this.state.joiningRange = "all";
        this.state.page = 1;
        this.loadData();
    }

    get hasActiveFilters() {
        return Boolean(
            this.state.search ||
            this.state.departmentId ||
            this.state.jobId ||
            this.state.status !== "active" ||
            this.state.joiningRange !== "all"
        );
    }

    get totalPages() {
        return Math.max(1, Math.ceil((this.state.data.total_filtered || 0) / this.state.limit));
    }

    get pageStart() {
        if (!this.state.data.total_filtered) {
            return 0;
        }
        return (this.state.page - 1) * this.state.limit + 1;
    }

    get pageEnd() {
        return Math.min(this.state.page * this.state.limit, this.state.data.total_filtered || 0);
    }

    prevPage() {
        if (this.state.page > 1) {
            this.state.page -= 1;
            this.loadData();
        }
    }

    nextPage() {
        if (this.state.page < this.totalPages) {
            this.state.page += 1;
            this.loadData();
        }
    }

    addEmployee() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "New Employee",
            res_model: "hr.employee",
            views: [[false, "form"]],
            target: "current",
        });
    }

    openEmployee(empId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.employee",
            res_id: empId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    importEmployees() {
        this.action.doAction({
            type: "ir.actions.client",
            tag: "import",
            params: {
                model: "hr.employee",
                context: {},
            },
        });
    }

    openNativeList() {
        this.action.doAction("hr.open_view_employee_list_my");
    }

    async toggleArchive(emp, ev) {
        ev.stopPropagation();
        const nextActive = !emp.active;
        await this.orm.write("hr.employee", [emp.id], { active: nextActive });
        this.notification.add(
            nextActive
                ? `${emp.name} has been reactivated.`
                : `${emp.name} has been archived.`,
            { type: "success" }
        );
        await this.loadData();
    }
}

registry.category("actions").add("peopleflow_employee.employees_directory", PeopleFlowEmployeesDirectory);
