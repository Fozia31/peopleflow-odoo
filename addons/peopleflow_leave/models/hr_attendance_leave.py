from datetime import datetime, time

from odoo import api, fields, models


class HrAttendanceLeaveBridge(models.Model):
    _inherit = 'hr.attendance'

    is_on_approved_leave = fields.Boolean(
        string='Approved Leave Day',
        compute='_compute_is_on_approved_leave',
        help='Indicates whether the employee had an approved leave covering this attendance date (read-only).',
    )

    @api.depends('employee_id', 'attendance_date')
    def _compute_is_on_approved_leave(self):
        Leave = self.env['hr.leave'].sudo()
        for att in self:
            if not att.employee_id or not att.attendance_date:
                att.is_on_approved_leave = False
                continue
            day_start = datetime.combine(att.attendance_date, time.min)
            day_end = datetime.combine(att.attendance_date, time.max)
            att.is_on_approved_leave = bool(Leave.search_count([
                ('employee_id', '=', att.employee_id.id),
                ('state', '=', 'validate'),
                ('date_from', '<=', day_end),
                ('date_to', '>=', day_start),
            ]))
