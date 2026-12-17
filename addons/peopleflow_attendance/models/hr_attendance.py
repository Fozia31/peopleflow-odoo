from datetime import datetime, time, timedelta
import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    employee_code = fields.Char(
        string='Employee Code',
        related='employee_id.employee_code',
        store=True,
        readonly=True,
        index=True,
    )
    job_id = fields.Many2one(
        'hr.job',
        string='Job Position',
        related='employee_id.job_id',
        store=True,
        readonly=True,
    )
    manager_id = fields.Many2one(
        'hr.employee',
        string='Manager',
        related='employee_id.parent_id',
        store=True,
        readonly=True,
    )
    attendance_date = fields.Date(
        string='Attendance Date',
        compute='_compute_schedule_compliance',
        store=True,
        index=True,
    )
    attendance_status = fields.Selection(
        selection=[
            ('checked_in', 'Checked In'),
            ('checked_out', 'Checked Out'),
            ('incomplete', 'Incomplete'),
        ],
        string='Attendance Status',
        compute='_compute_attendance_status',
        store=True,
        index=True,
    )
    expected_check_in = fields.Datetime(
        string='Expected Arrival',
        compute='_compute_schedule_compliance',
        store=True,
    )
    expected_check_out = fields.Datetime(
        string='Expected Departure',
        compute='_compute_schedule_compliance',
        store=True,
    )
    expected_hours = fields.Float(
        string='Scheduled Hours',
        compute='_compute_schedule_compliance',
        store=True,
    )
    is_late = fields.Boolean(
        string='Late Arrival',
        compute='_compute_schedule_compliance',
        store=True,
        index=True,
    )
    late_minutes = fields.Integer(
        string='Late (Minutes)',
        compute='_compute_schedule_compliance',
        store=True,
    )
    is_early_departure = fields.Boolean(
        string='Early Departure',
        compute='_compute_schedule_compliance',
        store=True,
        index=True,
    )
    early_departure_minutes = fields.Integer(
        string='Early Departure (Minutes)',
        compute='_compute_schedule_compliance',
        store=True,
    )

    @api.depends('check_in', 'check_out')
    def _compute_attendance_status(self):
        today = fields.Date.context_today(self)
        for att in self:
            if att.check_out:
                att.attendance_status = 'checked_out'
            elif att.check_in and att.check_in.date() < today:
                att.attendance_status = 'incomplete'
            else:
                att.attendance_status = 'checked_in'

    @staticmethod
    def _float_to_time(hour_float):
        hours = int(hour_float)
        minutes = int(round((hour_float - hours) * 60))
        if minutes >= 60:
            hours += 1
            minutes -= 60
        if hours >= 24:
            hours = 23
            minutes = 59
        return time(hours, minutes)

    def _get_employee_tz(self, employee):
        tz_name = employee.tz or employee.company_id.tz or self.env.user.tz or 'UTC'
        try:
            return pytz.timezone(tz_name)
        except pytz.UnknownTimeZoneError:
            return pytz.UTC

    @api.depends('check_in', 'check_out', 'employee_id', 'employee_id.resource_calendar_id')
    def _compute_schedule_compliance(self):
        Rule = self.env['peopleflow.attendance.rule'].sudo()
        for att in self:
            if not att.check_in or not att.employee_id:
                att.attendance_date = False
                att.expected_check_in = False
                att.expected_check_out = False
                att.expected_hours = 0.0
                att.is_late = False
                att.late_minutes = 0
                att.is_early_departure = False
                att.early_departure_minutes = 0
                continue

            tz = att._get_employee_tz(att.employee_id)
            local_in = pytz.UTC.localize(att.check_in).astimezone(tz)
            att.attendance_date = local_in.date()

            calendar = (
                att.employee_id.resource_calendar_id
                or att.employee_id.company_id.resource_calendar_id
            )
            day_lines = (
                calendar.attendance_ids.filtered(lambda l: l.dayofweek == str(local_in.weekday()))
                if calendar
                else self.env['resource.calendar.attendance']
            )
            if not day_lines:
                att.expected_check_in = False
                att.expected_check_out = False
                att.expected_hours = 0.0
                att.is_late = False
                att.late_minutes = 0
                att.is_early_departure = False
                att.early_departure_minutes = 0
                continue

            start_float = min(day_lines.mapped('hour_from'))
            end_float = max(day_lines.mapped('hour_to'))
            att.expected_hours = sum(
                max(0.0, line.hour_to - line.hour_from) for line in day_lines
            )

            expected_in_local = tz.localize(
                datetime.combine(local_in.date(), att._float_to_time(start_float))
            )
            expected_out_local = tz.localize(
                datetime.combine(local_in.date(), att._float_to_time(end_float))
            )
            expected_in_utc = expected_in_local.astimezone(pytz.UTC).replace(tzinfo=None)
            expected_out_utc = expected_out_local.astimezone(pytz.UTC).replace(tzinfo=None)

            att.expected_check_in = expected_in_utc
            att.expected_check_out = expected_out_utc

            rule = Rule._get_rule_for_company(att.employee_id.company_id)
            grace = rule.grace_period_minutes if rule else 0
            tolerance = rule.early_departure_tolerance_minutes if rule else 0

            late_threshold = expected_in_utc + timedelta(minutes=grace)
            if att.check_in > late_threshold:
                att.is_late = True
                att.late_minutes = int((att.check_in - expected_in_utc).total_seconds() // 60)
            else:
                att.is_late = False
                att.late_minutes = 0

            if att.check_out:
                early_threshold = expected_out_utc - timedelta(minutes=tolerance)
                if att.check_out < early_threshold:
                    att.is_early_departure = True
                    att.early_departure_minutes = int(
                        (expected_out_utc - att.check_out).total_seconds() // 60
                    )
                else:
                    att.is_early_departure = False
                    att.early_departure_minutes = 0
            else:
                att.is_early_departure = False
                att.early_departure_minutes = 0

    def unlink(self):
        """Restrict hard deletion of attendance records to Attendance Managers."""
        if not self.env.is_superuser() and not self.env.user.has_group(
            'peopleflow_attendance.group_peopleflow_attendance_manager'
        ):
            raise AccessError(_('Only PeopleFlow Attendance Managers can delete attendance records.'))
        return super().unlink()
