from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AttendanceRule(models.Model):
    _name = 'peopleflow.attendance.rule'
    _description = 'PeopleFlow Attendance Rule'
    _order = 'company_id, id'

    name = fields.Char(string='Rule Name', required=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        help='Leave empty to apply as a global fallback policy across companies.',
    )
    grace_period_minutes = fields.Integer(
        string='Grace Period (Minutes)',
        default=15,
        required=True,
        help='Minutes allowed after the scheduled arrival time before marking an arrival as late.',
    )
    early_departure_tolerance_minutes = fields.Integer(
        string='Early Departure Tolerance (Minutes)',
        default=15,
        required=True,
        help='Minutes allowed before the scheduled departure time before marking an early departure.',
    )
    active = fields.Boolean(default=True)

    @api.constrains('grace_period_minutes', 'early_departure_tolerance_minutes')
    def _check_non_negative_tolerances(self):
        for rule in self:
            if rule.grace_period_minutes < 0 or rule.early_departure_tolerance_minutes < 0:
                raise ValidationError(_('Grace period and early departure tolerance cannot be negative.'))

    @api.model
    def _get_rule_for_company(self, company):
        """Return the active rule for the given company or the global fallback."""
        rule = self.search([
            ('active', '=', True),
            ('company_id', '=', company.id),
        ], limit=1)
        if not rule:
            rule = self.search([
                ('active', '=', True),
                ('company_id', '=', False),
            ], limit=1)
        return rule
