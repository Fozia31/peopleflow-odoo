from odoo import api, fields, models


class RecruitmentDashboard(models.TransientModel):
    _name = 'peopleflow.recruitment.dashboard'
    _description = 'PeopleFlow Recruitment Dashboard'

    name = fields.Char(default='Recruitment Overview', readonly=True)

    @api.model
    def get_dashboard_data(self, department_id=False, job_id=False):
        """Return real database recruitment KPIs, pipeline distribution, and trends."""
        Applicant = self.env['hr.applicant'].sudo()
        Job = self.env['hr.job'].sudo()
        Interview = self.env['peopleflow.recruitment.interview'].sudo()
        Department = self.env['hr.department'].sudo()

        domain = [('active', '=', True)]
        if department_id:
            domain.append(('department_id', '=', int(department_id)))
        if job_id:
            domain.append(('job_id', '=', int(job_id)))

        applicants = Applicant.search(domain, order='create_date desc')
        all_with_archived = Applicant.with_context(active_test=False).search(
            [d for d in domain if d[0] != 'active']
        )

        open_jobs = Job.search_count([('recruitment_status', '=', 'open')])
        screening = applicants.filtered(lambda a: 'screen' in (a.stage_id.name or '').lower())
        shortlisted = applicants.filtered(lambda a: 'shortlist' in (a.stage_id.name or '').lower())
        selected = applicants.filtered(lambda a: 'select' in (a.stage_id.name or '').lower())
        hired = applicants.filtered(lambda a: a.stage_id.hired_stage)
        rejected = all_with_archived.filtered(
            lambda a: a.refuse_reason_id or 'reject' in (a.stage_id.name or '').lower()
        )

        interviews_scheduled = Interview.search_count([('state', '=', 'scheduled')])
        total_apps = len(applicants)
        conversion = round((len(hired) / total_apps) * 100.0, 1) if total_apps else 0.0
        hire_times = [a.time_to_hire_days for a in hired if a.time_to_hire_days > 0]
        avg_tth = round(sum(hire_times) / len(hire_times), 1) if hire_times else 0.0

        # By stage
        stage_counts = {}
        for app in applicants:
            sname = app.stage_id.name or 'Unstaged'
            stage_counts[sname] = stage_counts.get(sname, 0) + 1
        by_stage = [
            {
                'name': k,
                'count': v,
                'pct': int(round((v / (total_apps or 1)) * 100)),
            }
            for k, v in stage_counts.items()
        ]

        # By job & by department
        job_counts = {}
        dept_counts = {}
        month_counts = {}
        for app in applicants:
            jname = app.job_id.name or 'Unspecified'
            job_counts[jname] = job_counts.get(jname, 0) + 1
            dname = app.department_id.name or 'Unspecified'
            dept_counts[dname] = dept_counts.get(dname, 0) + 1
            if app.create_date:
                mkey = app.create_date.strftime('%Y-%m')
                month_counts[mkey] = month_counts.get(mkey, 0) + 1

        by_job = [
            {'name': k, 'count': v}
            for k, v in sorted(job_counts.items(), key=lambda x: x[1], reverse=True)[:6]
        ]
        by_department = [
            {'name': k, 'count': v}
            for k, v in sorted(dept_counts.items(), key=lambda x: x[1], reverse=True)[:6]
        ]
        monthly_trends = [
            {'month': k, 'count': v}
            for k, v in sorted(month_counts.items())[-6:]
        ]

        recent = [
            {
                'id': app.id,
                'name': app.partner_name or app.display_name,
                'email': app.email_from or '',
                'job_name': app.job_id.name or '-',
                'department_name': app.department_id.name or '-',
                'stage_name': app.stage_id.name or 'New',
                'is_hired': bool(app.stage_id.hired_stage),
                'score': round(app.average_score, 1),
                'date': app.application_date.strftime('%Y-%m-%d') if app.application_date else '',
            }
            for app in applicants[:10]
        ]

        return {
            'kpis': {
                'total_applications': total_apps,
                'open_jobs': open_jobs,
                'screening': len(screening),
                'interviews_scheduled': interviews_scheduled,
                'shortlisted': len(shortlisted),
                'selected': len(selected),
                'hired': len(hired),
                'rejected': len(rejected),
                'conversion_rate': conversion,
                'avg_time_to_hire': avg_tth,
            },
            'departments': [{'id': d.id, 'name': d.name} for d in Department.search([], order='name asc')],
            'jobs': [{'id': j.id, 'name': j.name} for j in Job.search([], order='name asc')],
            'by_stage': by_stage,
            'by_job': by_job,
            'by_department': by_department,
            'monthly_trends': monthly_trends,
            'recent_applications': recent,
            'domains': {
                'all': domain,
                'hired': domain + [('stage_id.hired_stage', '=', True)],
            },
        }
