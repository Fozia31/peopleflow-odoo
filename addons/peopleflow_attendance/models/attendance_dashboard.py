from datetime import datetime, time, timedelta
import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AttendanceDashboard(models.TransientModel):
    _name = 'peopleflow.attendance.dashboard'
    _description = 'PeopleFlow Attendance Dashboard'

    name = fields.Char(default='Attendance Overview', readonly=True)
    total_employees = fields.Integer(compute='_compute_kpis')
    present_count = fields.Integer(compute='_compute_kpis')
    absent_count = fields.Integer(compute='_compute_kpis')
    checked_in_count = fields.Integer(compute='_compute_kpis')
    late_arrival_count = fields.Integer(compute='_compute_kpis')
    incomplete_count = fields.Integer(compute='_compute_kpis')
    today_attendance_ids = fields.Many2many(
        'hr.attendance',
        compute='_compute_kpis',
        string="Today's Attendances",
    )
    my_employee_id = fields.Many2one('hr.employee', compute='_compute_my_status')
    my_attendance_state = fields.Selection(
        [('checked_in', 'Checked In'), ('checked_out', 'Checked Out')],
        compute='_compute_my_status',
    )

    def _get_today_utc_bounds(self):
        tz_name = self.env.user.tz or self.env.company.tz or 'UTC'
        try:
            tz = pytz.timezone(tz_name)
        except pytz.UnknownTimeZoneError:
            tz = pytz.UTC
        today = fields.Date.context_today(self)
        start_utc = tz.localize(datetime.combine(today, time.min)).astimezone(pytz.UTC).replace(tzinfo=None)
        end_utc = tz.localize(datetime.combine(today, time.max)).astimezone(pytz.UTC).replace(tzinfo=None)
        return today, start_utc, end_utc

    @api.depends_context('uid')
    def _compute_my_status(self):
        emp = self.env['hr.employee'].sudo().search([
            ('user_id', '=', self.env.uid),
        ], limit=1)
        for rec in self:
            rec.my_employee_id = emp
            rec.my_attendance_state = emp.attendance_state if emp else False

    @api.depends_context('uid')
    def _compute_kpis(self):
        Employee = self.env['hr.employee'].sudo()
        Attendance = self.env['hr.attendance'].sudo()
        today, start_utc, end_utc = self._get_today_utc_bounds()

        is_officer = self.env.user.has_group(
            'peopleflow_attendance.group_peopleflow_attendance_officer'
        )
        base_emp_domain = [('active', '=', True)] if is_officer else [('user_id', '=', self.env.uid)]
        base_att_domain = [] if is_officer else [('employee_id.user_id', '=', self.env.uid)]

        employees = Employee.search(base_emp_domain)
        today_atts = Attendance.search(base_att_domain + [
            ('check_in', '>=', start_utc),
            ('check_in', '<=', end_utc),
        ], order='check_in desc')
        checked_in_emps = employees.filtered(lambda e: e.attendance_state == 'checked_in')
        incomplete_atts = Attendance.search(base_att_domain + [
            ('check_out', '=', False),
            ('check_in', '<', start_utc),
        ])
        present_emp_ids = set(today_atts.mapped('employee_id').ids) | set(checked_in_emps.ids)

        for rec in self:
            rec.total_employees = len(employees)
            rec.present_count = len(present_emp_ids)
            rec.absent_count = max(0, len(employees) - len(present_emp_ids))
            rec.checked_in_count = len(checked_in_emps)
            rec.late_arrival_count = len(today_atts.filtered('is_late'))
            rec.incomplete_count = len(incomplete_atts)
            rec.today_attendance_ids = today_atts

    def action_my_check_in(self):
        self.ensure_one()
        if not self.my_employee_id:
            raise UserError(_('No employee profile is linked to your user account.'))
        self.my_employee_id.action_peopleflow_check_in()
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_my_check_out(self):
        self.ensure_one()
        if not self.my_employee_id:
            raise UserError(_('No employee profile is linked to your user account.'))
        self.my_employee_id.action_peopleflow_check_out()
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def _open_attendances(self, title, domain):
        return {
            'type': 'ir.actions.act_window',
            'name': title,
            'res_model': 'hr.attendance',
            'view_mode': 'list,form,pivot,graph',
            'domain': domain,
        }

    def action_view_all_attendances(self):
        return self._open_attendances(_('Attendance Records'), [])

    def action_view_checked_in(self):
        return self._open_attendances(_('Currently Checked In'), [('check_out', '=', False)])

    def action_view_late_arrivals(self):
        _today, start_utc, end_utc = self._get_today_utc_bounds()
        return self._open_attendances(
            _("Today's Late Arrivals"),
            [('check_in', '>=', start_utc), ('check_in', '<=', end_utc), ('is_late', '=', True)],
        )

    def action_view_incomplete(self):
        _today, start_utc, _end_utc = self._get_today_utc_bounds()
        return self._open_attendances(
            _('Incomplete Attendances'),
            [('check_out', '=', False), ('check_in', '<', start_utc)],
        )

    @api.model
    def get_dashboard_data(self, date_range='today', department_id=False):
        """Return KPIs, department distribution, and recent attendances for the OWL dashboard."""
        Employee = self.env['hr.employee'].sudo()
        Attendance = self.env['hr.attendance'].sudo()
        Department = self.env['hr.department'].sudo()

        tz_name = self.env.user.tz or self.env.company.tz or 'UTC'
        try:
            tz = pytz.timezone(tz_name)
        except pytz.UnknownTimeZoneError:
            tz = pytz.UTC

        today = fields.Date.context_today(self)
        if date_range == 'week':
            start_date = today - timedelta(days=today.weekday())
        elif date_range == 'month':
            start_date = today.replace(day=1)
        else:
            start_date = today

        start_utc = tz.localize(datetime.combine(start_date, time.min)).astimezone(pytz.UTC).replace(tzinfo=None)
        today_start_utc = tz.localize(datetime.combine(today, time.min)).astimezone(pytz.UTC).replace(tzinfo=None)
        end_utc = tz.localize(datetime.combine(today, time.max)).astimezone(pytz.UTC).replace(tzinfo=None)

        is_officer = self.env.user.has_group(
            'peopleflow_attendance.group_peopleflow_attendance_officer'
        )
        emp_domain = [('active', '=', True)] if is_officer else [('user_id', '=', self.env.uid)]
        att_base = [] if is_officer else [('employee_id.user_id', '=', self.env.uid)]

        if department_id and is_officer:
            dept_id_int = int(department_id)
            emp_domain.append(('department_id', '=', dept_id_int))
            att_base.append(('department_id', '=', dept_id_int))

        employees = Employee.search(emp_domain)
        range_atts = Attendance.search(att_base + [
            ('check_in', '>=', start_utc),
            ('check_in', '<=', end_utc),
        ], order='check_in desc')

        checked_in_emps = employees.filtered(lambda e: e.attendance_state == 'checked_in')
        incomplete_atts = Attendance.search(att_base + [
            ('check_out', '=', False),
            ('check_in', '<', today_start_utc),
        ])
        present_emp_ids = set(range_atts.mapped('employee_id').ids) | set(checked_in_emps.ids)
        late_atts = range_atts.filtered('is_late')

        my_emp = Employee.search([('user_id', '=', self.env.uid)], limit=1)
        my_info = False
        if my_emp:
            last_in = False
            if my_emp.last_attendance_id and my_emp.last_attendance_id.check_in:
                local_in = pytz.UTC.localize(my_emp.last_attendance_id.check_in).astimezone(tz)
                last_in = local_in.strftime('%H:%M')
            my_info = {
                'id': my_emp.id,
                'name': my_emp.name,
                'employee_code': my_emp.employee_code or '',
                'attendance_state': my_emp.attendance_state,
                'last_check_in': last_in,
            }

        # Department distribution (top 6 departments by headcount, computed in memory from fetched employees)
        dept_dist = []
        if is_officer:
            depts = Department.search([], order='name asc')
            dept_map = {}
            for emp in employees:
                if emp.department_id:
                    dept_map.setdefault(emp.department_id.id, []).append(emp.id)
            for dept in depts:
                emp_ids = dept_map.get(dept.id)
                if not emp_ids:
                    continue
                dept_present = len([eid for eid in emp_ids if eid in present_emp_ids])
                dept_dist.append({
                    'id': dept.id,
                    'name': dept.name,
                    'total': len(emp_ids),
                    'present': dept_present,
                    'pct': int(round((dept_present / len(emp_ids)) * 100)),
                })
            dept_dist = sorted(dept_dist, key=lambda d: d['total'], reverse=True)[:6]
            dept_options = [{'id': d.id, 'name': d.name} for d in depts]
        else:
            dept_options = []

        recent = []
        for att in range_atts[:10]:
            local_in = pytz.UTC.localize(att.check_in).astimezone(tz).strftime('%Y-%m-%d %H:%M')
            local_out = (
                pytz.UTC.localize(att.check_out).astimezone(tz).strftime('%Y-%m-%d %H:%M')
                if att.check_out else ''
            )
            recent.append({
                'id': att.id,
                'employee_name': att.employee_id.name,
                'employee_code': att.employee_code or '',
                'department_name': att.department_id.name or '-',
                'check_in': local_in,
                'check_out': local_out,
                'worked_hours': round(att.worked_hours or 0.0, 2),
                'status': att.attendance_status,
                'is_late': att.is_late,
                'late_minutes': att.late_minutes,
                'is_early_departure': att.is_early_departure,
            })

        return {
            'is_officer': is_officer,
            'my_employee': my_info,
            'kpis': {
                'total_employees': len(employees),
                'checked_in': len(checked_in_emps),
                'present': len(present_emp_ids),
                'absent': max(0, len(employees) - len(present_emp_ids)),
                'late_arrivals': len(late_atts),
                'incomplete': len(incomplete_atts),
                'total_worked_hours': round(sum(range_atts.mapped('worked_hours')), 1),
            },
            'departments': dept_options,
            'department_distribution': dept_dist,
            'recent_attendances': recent,
            'domains': {
                'all': att_base + [('check_in', '>=', start_utc), ('check_in', '<=', end_utc)],
                'checked_in': att_base + [('check_out', '=', False)],
                'late': att_base + [('check_in', '>=', start_utc), ('check_in', '<=', end_utc), ('is_late', '=', True)],
                'incomplete': att_base + [('check_out', '=', False), ('check_in', '<', today_start_utc)],
            },
        }
