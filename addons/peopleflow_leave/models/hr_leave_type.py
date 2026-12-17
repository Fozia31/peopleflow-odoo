from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HrLeaveType(models.Model):
    _inherit = 'hr.leave.type'

    peopleflow_code = fields.Char(
        string='Leave Type Code',
        copy=False,
        help='Short PeopleFlow identifier (e.g. PF-ANNUAL, PF-SICK).',
    )
    allow_carry_over = fields.Boolean(
        string='Allow Carry-Over',
        default=False,
        help='Enable unused leave balance carry-over into the next accrual period.',
    )
    max_carry_over_days = fields.Float(
        string='Max Carry-Over Days',
        default=0.0,
        help='Maximum unused days eligible for carry-over when enabled.',
    )

    @api.constrains('max_carry_over_days')
    def _check_max_carry_over_days(self):
        for leave_type in self:
            if leave_type.max_carry_over_days < 0:
                raise ValidationError(_('Max Carry-Over Days cannot be negative.'))
