from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    applicant_id = fields.Many2one(
        'hr.applicant',
        string='Source Application',
        readonly=True,
        copy=False,
        help='Original recruitment application from which this employee was hired.',
    )
