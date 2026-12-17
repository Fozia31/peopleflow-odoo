/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class PeopleFlowRecruitmentDashboard extends Component {
    static template = "peopleflow_recruitment.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            loading: true,
            departmentId: "",
            jobId: "",
            data: {
                kpis: {
                    total_applications: 0,
                    open_jobs: 0,
                    screening: 0,
                    interviews_scheduled: 0,
                    shortlisted: 0,
                    selected: 0,
                    hired: 0,
                    rejected: 0,
                    conversion_rate: 0,
                    avg_time_to_hire: 0,
                },
                departments: [],
                jobs: [],
                by_stage: [],
                by_job: [],
                by_department: [],
                monthly_trends: [],
                recent_applications: [],
                domains: { all: [], hired: [] },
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
            const jobId = this.state.jobId ? parseInt(this.state.jobId, 10) : false;
            this.state.data = await this.orm.call(
                "peopleflow.recruitment.dashboard",
                "get_dashboard_data",
                [deptId, jobId]
            );
        } finally {
            this.state.loading = false;
        }
    }

    async onDepartmentChange(ev) {
        this.state.departmentId = ev.target.value;
        await this.loadData();
    }

    async onJobChange(ev) {
        this.state.jobId = ev.target.value;
        await this.loadData();
    }

    openPipeline(title, domain) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title || "Applications Pipeline",
            res_model: "hr.applicant",
            views: [[false, "kanban"], [false, "list"], [false, "form"], [false, "pivot"]],
            domain: domain || [],
        });
    }

    openJobs() {
        this.action.doAction("peopleflow_recruitment.action_pf_recruitment_jobs");
    }

    openInterviews() {
        this.action.doAction("peopleflow_recruitment.action_peopleflow_interviews");
    }

    openApplicant(appId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.applicant",
            res_id: appId,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("peopleflow_recruitment.dashboard", PeopleFlowRecruitmentDashboard);
