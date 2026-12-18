/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowDepartmentsDirectory extends Component {
    static template = "peopleflow_employee.DepartmentsDirectory";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this._searchTimer = null;

        this.state = useState({
            loading: true,
            search: "",
            status: "active",
            page: 1,
            limit: 12,
            data: {
                stats: { total: 0, active: 0, inactive: 0, assigned_employees: 0 },
                permissions: { can_create: false, can_write: false },
                total_filtered: 0,
                departments: [],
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
                "hr.department",
                "get_departments_directory_data",
                [],
                {
                    search: this.state.search,
                    status: this.state.status,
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
        this.state.status = "active";
        this.state.page = 1;
        this.loadData();
    }

    get hasActiveFilters() {
        return Boolean(this.state.search || this.state.status !== "active");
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

    addDepartment() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "New Department",
            res_model: "hr.department",
            views: [[false, "form"]],
            target: "current",
        });
    }

    openDepartment(deptId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.department",
            res_id: deptId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openDepartmentEmployees(dept, ev) {
        ev.stopPropagation();
        this.action.doAction({
            type: "ir.actions.act_window",
            name: `${dept.name} — Employees`,
            res_model: "hr.employee",
            views: [
                [false, "list"],
                [false, "kanban"],
                [false, "form"],
            ],
            domain: [["department_id", "=", dept.id]],
        });
    }

    openNativeView() {
        this.action.doAction("hr.hr_department_tree_action");
    }

    async toggleArchive(dept, ev) {
        ev.stopPropagation();
        const nextActive = !dept.active;
        await this.orm.write("hr.department", [dept.id], { active: nextActive });
        this.notification.add(
            nextActive
                ? `${dept.name} has been reactivated.`
                : `${dept.name} has been archived.`,
            { type: "success" }
        );
        await this.loadData();
    }
}

registry.category("actions").add("peopleflow_employee.departments_directory", PeopleFlowDepartmentsDirectory);
