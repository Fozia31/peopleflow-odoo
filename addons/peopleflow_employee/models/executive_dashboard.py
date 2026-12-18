from datetime import datetime, time, timedelta
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class ExecutiveDashboard(models.TransientModel):
    _name = 'peopleflow.executive.dashboard'
    _description = 'PeopleFlow Executive Dashboard'

    name = fields.Char(default='PeopleFlow Executive Overview', readonly=True)

    @api.model
    def get_executive_data(self):
        """Aggregate real-time KPIs, 6-month trends, approvals, and activity across modules."""
        Employee = self.env['hr.employee'].sudo()
        Department = self.env['hr.department'].sudo()

        is_hr_officer = self.env.user.has_group('peopleflow_employee.group_peopleflow_hr_officer')
        today = fields.Date.context_today(self)
        today_start = datetime.combine(today, time.min)
        today_end = datetime.combine(today, time.max)

        active_emps = Employee.search([('active', '=', True)])
        total_emps = Employee.with_context(active_test=False).search_count([])
        active_count = len(active_emps)
        active_pct = int(round((active_count / (total_emps or 1)) * 100))

        # Department workforce distribution (up to 8 departments for 2-column grid via _read_group)
        dept_dist = []
        if is_hr_officer:
            total_active = active_count or 1
            grouped = Employee._read_group(
                [('active', '=', True), ('department_id', '!=', False)],
                ['department_id'],
                ['__count'],
            )
            for dept, cnt in grouped:
                if cnt:
                    dept_dist.append({
                        'id': dept.id,
                        'name': dept.name,
                        'count': cnt,
                        'pct': int(round((cnt / total_active) * 100)),
                    })
            dept_dist = sorted(dept_dist, key=lambda d: d['count'], reverse=True)[:8]

        # Attendance metrics & 6-month overview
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
        present_pct = int(round((present_today / (active_count or 1)) * 100))

        # Leave metrics & pending approvals
        on_leave_today = 0
        pending_leaves = 0
        recent_leaves = []
        pending_approvals = []
        has_leave = 'hr.leave' in self.env
        is_leave_officer = has_leave and self.env.user.has_group('peopleflow_leave.group_peopleflow_leave_officer')
        is_leave_dept_mgr = has_leave and self.env.user.has_group('peopleflow_leave.group_peopleflow_leave_department_manager')
        if has_leave:
            Leave = self.env['hr.leave'].sudo()
            if is_leave_officer:
                lv_base = []
            elif is_leave_dept_mgr:
                lv_base = [
                    '|', '|',
                    ('employee_id.user_id', '=', self.env.uid),
                    ('employee_id.parent_id.user_id', '=', self.env.uid),
                    ('employee_id.leave_manager_id', '=', self.env.uid),
                ]
            else:
                lv_base = [('employee_id.user_id', '=', self.env.uid)]
            on_leave_today = Leave.search_count(lv_base + [
                ('state', '=', 'validate'),
                ('date_from', '<=', today_end),
                ('date_to', '>=', today_start),
            ])
            pending_recs = Leave.search(lv_base + [('state', 'in', ['confirm', 'validate1'])], order='create_date desc', limit=5)
            pending_leaves = Leave.search_count(lv_base + [('state', 'in', ['confirm', 'validate1'])])
            for lv in pending_recs:
                pending_approvals.append({
                    'id': lv.id,
                    'employee': lv.employee_id.name,
                    'type': lv.holiday_status_id.name,
                    'date': lv.request_date_from.strftime('%b %d, %Y') if lv.request_date_from else '',
                    'days': round(lv.number_of_days or 0.0, 1),
                })
            for lv in Leave.search(lv_base, order='create_date desc', limit=5):
                recent_leaves.append({
                    'id': lv.id,
                    'employee': lv.employee_id.name,
                    'type': lv.holiday_status_id.name,
                    'days': round(lv.number_of_days or 0.0, 1),
                    'state': lv.state,
                })
        leave_pct = min(100, int(round((on_leave_today / (active_count or 1)) * 100)))

        # 6-month Attendance vs Leave trend
        monthly_chart = []
        max_val = 1
        raw_months = []
        for offset in range(5, -1, -1):
            m_date = (today.replace(day=1) - relativedelta(months=offset))
            m_start = datetime.combine(m_date, time.min)
            m_end = datetime.combine((m_date + relativedelta(months=1)) - timedelta(days=1), time.max)
            att_cnt = 0
            lv_cnt = 0
            if has_attendance:
                att_dom = [('check_in', '>=', m_start), ('check_in', '<=', m_end)]
                if not is_hr_officer:
                    att_dom.append(('employee_id.user_id', '=', self.env.uid))
                att_cnt = self.env['hr.attendance'].sudo().search_count(att_dom)
            if has_leave:
                lv_dom = lv_base + [('state', '=', 'validate'), ('date_from', '>=', m_start), ('date_from', '<=', m_end)]
                lv_cnt = self.env['hr.leave'].sudo().search_count(lv_dom)
            max_val = max(max_val, att_cnt, lv_cnt)
            raw_months.append({'label': m_date.strftime('%b'), 'att': att_cnt, 'lv': lv_cnt})
        for m in raw_months:
            monthly_chart.append({
                'label': m['label'],
                'att': m['att'],
                'lv': m['lv'],
                'att_h': int(round((m['att'] / max_val) * 100)) if m['att'] else 6,
                'lv_h': int(round((m['lv'] / max_val) * 100)) if m['lv'] else 6,
            })

        # Recruitment metrics (gated by recruitment role permissions)
        open_vacancies = 0
        active_applications = 0
        upcoming_interviews = []
        has_recruitment = 'hr.applicant' in self.env
        is_recruiter = has_recruitment and (
            self.env.user.has_group('peopleflow_recruitment.group_peopleflow_recruiter')
            or self.env.user.has_group('peopleflow_recruitment.group_peopleflow_recruitment_hr_manager')
        )
        is_interviewer = has_recruitment and self.env.user.has_group(
            'peopleflow_recruitment.group_peopleflow_recruitment_interviewer'
        )
        if has_recruitment and (is_recruiter or is_interviewer):
            Job = self.env['hr.job'].sudo()
            Applicant = self.env['hr.applicant'].sudo()
            if 'recruitment_status' in Job._fields:
                open_vacancies = Job.search_count([('recruitment_status', '=', 'open')])
            else:
                open_vacancies = Job.search_count([('no_of_recruitment', '>', 0)])
            if is_recruiter:
                active_applications = Applicant.search_count([('active', '=', True)])

            if 'peopleflow.recruitment.interview' in self.env:
                Interview = self.env['peopleflow.recruitment.interview'].sudo()
                iv_dom = [
                    ('state', '=', 'scheduled'),
                    ('interview_date', '>=', today_start),
                    ('interview_date', '<=', today_start + timedelta(days=14)),
                ]
                if not is_recruiter:
                    iv_dom.append(('interviewer_ids', 'in', [self.env.uid]))
                for iv in Interview.search(iv_dom, order='interview_date asc', limit=4):
                    local_dt = (
                        fields.Datetime.context_timestamp(self, iv.interview_date)
                        if iv.interview_date else False
                    )
                    upcoming_interviews.append({
                        'id': iv.id,
                        'title': iv.name,
                        'candidate': iv.applicant_id.partner_name or iv.applicant_id.display_name,
                        'date': local_dt.strftime('%b %d, %H:%M') if local_dt else '',
                    })
        pipeline_pct = min(100, active_applications * 10) if active_applications else 0

        # Recent hires
        recent_hires = []
        if is_hr_officer:
            for emp in Employee.search([('active', '=', True)], order='create_date desc', limit=4):
                recent_hires.append({
                    'id': emp.id,
                    'name': emp.name,
                    'code': emp.employee_code or '',
                    'department': emp.department_id.name or '-',
                    'job': emp.job_id.name or 'Team Member',
                })

        return {
            'user_name': self.env.user.name,
            'company_name': self.env.company.name,
            'current_year': today.year,
            'today_str': today.strftime('%A, %B %d, %Y'),
            'is_hr_officer': is_hr_officer,
            'modules': {
                'attendance': has_attendance,
                'leave': has_leave,
                'recruitment': has_recruitment,
            },
            'kpis': {
                'total_employees': total_emps,
                'active_employees': active_count,
                'active_pct': active_pct,
                'present_today': present_today,
                'present_pct': present_pct,
                'late_today': late_today,
                'on_leave_today': on_leave_today,
                'pending_leaves': pending_leaves,
                'leave_pct': leave_pct,
                'open_vacancies': open_vacancies,
                'active_applications': active_applications,
                'pipeline_pct': pipeline_pct,
            },
            'dept_distribution': dept_dist,
            'monthly_chart': monthly_chart,
            'pending_approvals': pending_approvals,
            'recent_hires': recent_hires,
            'recent_leaves': recent_leaves,
            'upcoming_interviews': upcoming_interviews,
        }
