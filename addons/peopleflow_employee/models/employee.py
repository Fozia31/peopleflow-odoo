from odoo import _, api, fields, models
from odoo.exceptions import UserError


class Employee(models.Model):
    _inherit = 'hr.employee'

    employee_code = fields.Char(
        string='Employee Code',
        copy=False,
        index=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Assign an automatic employee code when one is not explicitly provided."""
        sequence = self.env['ir.sequence']
        for vals in vals_list:
            if not vals.get('employee_code'):
                code = sequence.next_by_code('peopleflow.employee')
                if not code:
                    raise UserError(_(
                        "Employee sequence 'peopleflow.employee' is missing or inactive. "
                        "Please check Settings > Technical > Sequences."
                    ))
                vals['employee_code'] = code
        return super().create(vals_list)
