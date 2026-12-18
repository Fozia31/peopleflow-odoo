/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowJobsDirectory extends Component {
    static template = "peopleflow_employee.JobsDirectory";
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
            status: "active",
            page: 1,
            limit: 12,
            data: {
                stats: { total: 0, active: 0, total_employees: 0, open_targets: 0 },
                permissions: { can_create: false, can_write: false },
                departments: [],
                total_filtered: 0,
                jobs: [],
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
                "hr.job",
                "get_jobs_directory_data",
                [],
                {
                    search: this.state.search,
                    department_id: this.state.departmentId ? Number(this.state.departmentId) : false,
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
        this.state.departmentId = "";
        this.state.status = "active";
        this.state.page = 1;
        this.loadData();
    }

    get hasActiveFilters() {
        return Boolean(
            this.state.search ||
            this.state.departmentId ||
            this.state.status !== "active"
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

    addJob() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "New Job Position",
            res_model: "hr.job",
            views: [[false, "form"]],
            target: "current",
        });
    }

    openJob(jobId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.job",
            res_id: jobId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openJobEmployees(job, ev) {
        ev.stopPropagation();
        this.action.doAction({
            type: "ir.actions.act_window",
            name: `${job.name} — Employees`,
            res_model: "hr.employee",
            views: [
                [false, "list"],
                [false, "kanban"],
                [false, "form"],
            ],
            domain: [["job_id", "=", job.id]],
        });
    }

    openNativeView() {
        this.action.doAction("hr.action_hr_job");
    }

    async toggleArchive(job, ev) {
        ev.stopPropagation();
        const nextActive = !job.active;
        await this.orm.write("hr.job", [job.id], { active: nextActive });
        this.notification.add(
            nextActive
                ? `${job.name} has been reactivated.`
                : `${job.name} has been archived.`,
            { type: "success" }
        );
        await this.loadData();
    }
}

registry.category("actions").add("peopleflow_employee.jobs_directory", PeopleFlowJobsDirectory);
