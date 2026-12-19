from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skills = fields.Text(string='Required Skills & Qualifications')
    experience_years = fields.Integer(string='Experience Required (Years)', default=0)
    employment_type = fields.Selection(
        selection=[
            ('full_time', 'Full-Time'),
            ('part_time', 'Part-Time'),
            ('contract', 'Contract'),
            ('internship', 'Internship'),
        ],
        string='Employment Type',
        default='full_time',
    )
    recruitment_deadline = fields.Date(string='Recruitment Deadline')
    recruitment_status = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('open', 'Open'),
            ('closed', 'Closed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Vacancy Status',
        default='open',
        tracking=True,
    )

    @api.constrains('experience_years')
    def _check_experience_years(self):
        for job in self:
            if job.experience_years < 0:
                raise ValidationError(_('Experience Required (Years) cannot be negative.'))

    def action_set_draft(self):
        self.write({'recruitment_status': 'draft'})

    def action_set_open(self):
        self.write({'recruitment_status': 'open'})

    def action_set_closed(self):
        self.write({'recruitment_status': 'closed'})

    def action_set_cancelled(self):
        self.write({'recruitment_status': 'cancelled'})

    def action_save_vacancy(self):
        """Explicit Save button action; Odoo saves dirty fields before invoking this method."""
        self.ensure_one()
        return True
