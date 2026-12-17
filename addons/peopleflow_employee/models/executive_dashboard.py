from datetime import datetime, time, timedelta

from odoo import api, fields, models


class ExecutiveDashboard(models.TransientModel):
    _name = 'peopleflow.executive.dashboard'
    _description = 'PeopleFlow Executive Dashboard'

    name = fields.Char(default='PeopleFlow Executive Overview', readonly=True)

    @api.model
    def get_executive_data(self):
        """Aggregate real-time KPIs and recent activity across installed PeopleFlow modules."""
        Employee = self.env['hr.employee'].sudo()
        Department = self.env['hr.department'].sudo()

        is_hr_officer = self.env.user.has_group('peopleflow_employee.group_peopleflow_hr_officer')
        today = fields.Date.context_today(self)
        today_start = datetime.combine(today, time.min)
        today_end = datetime.combine(today, time.max)

        active_emps = Employee.search([('active', '=', True)])
        total_emps = Employee.with_context(active_test=False).search_count([])

        # Department workforce distribution
        dept_dist = []
        if is_hr_officer:
            total_active = len(active_emps) or 1
            for dept in Department.search([], order='name asc'):
                cnt = Employee.search_count([('active', '=', True), ('department_id', '=', dept.id)])
                if cnt:
                    dept_dist.append({
                        'id': dept.id,
                        'name': dept.name,
                        'count': cnt,
                        'pct': int(round((cnt / total_active) * 100)),
                    })
            dept_dist = sorted(dept_dist, key=lambda d: d['count'], reverse=True)[:6]

        # Attendance metrics (if peopleflow_attendance / hr_attendance installed)
        present_today = 0
        late_today = 0
        has_attendance = 'hr.attendance' in self.env
        if has_attendance:
            Attendance = self.env['hr.attendance'].sudo()
            att_domain = [('check_in', '>=', today_start), ('check_in', '<=', today_end)]
            if not is_hr_officer:
                att_domain.append(('employee_id.user_id', '=', self.env.uid))
            today_atts = Attendance.search(att_domain)
            present_today = len(set(today_atts.mapped('employee_id').ids))
            if 'is_late' in Attendance._fields:
                late_today = len(today_atts.filtered('is_late'))

        # Leave metrics (if peopleflow_leave / hr_holidays installed)
        on_leave_today = 0
        pending_leaves = 0
        recent_leaves = []
        has_leave = 'hr.leave' in self.env
        if has_leave:
            Leave = self.env['hr.leave'].sudo()
            lv_base = [] if is_hr_officer else [('employee_id.user_id', '=', self.env.uid)]
            on_leave_today = Leave.search_count(lv_base + [
                ('state', '=', 'validate'),
                ('date_from', '<=', today_end),
                ('date_to', '>=', today_start),
            ])
            pending_leaves = Leave.search_count(lv_base + [('state', 'in', ['confirm', 'validate1'])])
            for lv in Leave.search(lv_base, order='create_date desc', limit=5):
                recent_leaves.append({
                    'id': lv.id,
                    'employee': lv.employee_id.name,
                    'type': lv.holiday_status_id.name,
                    'days': round(lv.number_of_days or 0.0, 1),
                    'state': lv.state,
                })

        # Recruitment metrics (if peopleflow_recruitment / hr_recruitment installed)
        open_vacancies = 0
        active_applications = 0
        upcoming_interviews = []
        pipeline_dist = []
        has_recruitment = 'hr.applicant' in self.env
        if has_recruitment:
            Job = self.env['hr.job'].sudo()
            Applicant = self.env['hr.applicant'].sudo()
            if 'recruitment_status' in Job._fields:
                open_vacancies = Job.search_count([('recruitment_status', '=', 'open')])
            else:
                open_vacancies = Job.search_count([('no_of_recruitment', '>', 0)])
            apps = Applicant.search([('active', '=', True)])
            active_applications = len(apps)
            stage_map = {}
            for app in apps:
                sname = app.stage_id.name or 'Unstaged'
                stage_map[sname] = stage_map.get(sname, 0) + 1
            total_apps = len(apps) or 1
            pipeline_dist = [
                {'name': k, 'count': v, 'pct': int(round((v / total_apps) * 100))}
                for k, v in stage_map.items()
            ][:6]

            if 'peopleflow.recruitment.interview' in self.env:
                Interview = self.env['peopleflow.recruitment.interview'].sudo()
                for iv in Interview.search([
                    ('state', '=', 'scheduled'),
                    ('interview_date', '>=', today_start),
                    ('interview_date', '<=', today_start + timedelta(days=14)),
                ], order='interview_date asc', limit=5):
                    upcoming_interviews.append({
                        'id': iv.id,
                        'title': iv.name,
                        'candidate': iv.applicant_id.partner_name or iv.applicant_id.display_name,
                        'date': iv.interview_date.strftime('%Y-%m-%d %H:%M') if iv.interview_date else '',
                    })

        # Recent hires
        recent_hires = []
        if is_hr_officer:
            for emp in Employee.search([('active', '=', True)], order='create_date desc', limit=5):
                recent_hires.append({
                    'id': emp.id,
                    'name': emp.name,
                    'code': emp.employee_code or '',
                    'department': emp.department_id.name or '-',
                    'job': emp.job_id.name or '-',
                })

        return {
            'user_name': self.env.user.name,
            'company_name': self.env.company.name,
            'today_str': today.strftime('%A, %B %d, %Y'),
            'is_hr_officer': is_hr_officer,
            'modules': {
                'attendance': has_attendance,
                'leave': has_leave,
                'recruitment': has_recruitment,
            },
            'kpis': {
                'total_employees': total_emps,
                'active_employees': len(active_emps),
                'present_today': present_today,
                'late_today': late_today,
                'on_leave_today': on_leave_today,
                'pending_leaves': pending_leaves,
                'open_vacancies': open_vacancies,
                'active_applications': active_applications,
            },
            'dept_distribution': dept_dist,
            'pipeline_dist': pipeline_dist,
            'recent_hires': recent_hires,
            'recent_leaves': recent_leaves,
            'upcoming_interviews': upcoming_interviews,
        }
