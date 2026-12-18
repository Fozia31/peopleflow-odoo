from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    location = fields.Char(string='Location')
    cover_letter = fields.Text(string='Cover Letter')
    education = fields.Text(string='Education')
    work_experience = fields.Text(string='Work Experience')
    skills = fields.Text(string='Skills')
    application_date = fields.Date(
        string='Application Date',
        default=fields.Date.context_today,
        tracking=True,
    )
    time_to_hire_days = fields.Float(
        string='Time to Hire (Days)',
        compute='_compute_time_to_hire_days',
        store=True,
    )
    interview_ids = fields.One2many(
        'peopleflow.recruitment.interview',
        'applicant_id',
        string='Interviews',
    )
    evaluation_ids = fields.One2many(
        'peopleflow.recruitment.evaluation',
        'applicant_id',
        string='Evaluations',
    )
    interview_count = fields.Integer(compute='_compute_recruitment_counts')
    evaluation_count = fields.Integer(compute='_compute_recruitment_counts')
    average_score = fields.Float(
        string='Average Evaluation Score',
        compute='_compute_average_score',
        store=True,
    )

    @api.depends('create_date', 'date_closed')
    def _compute_time_to_hire_days(self):
        for app in self:
            if app.create_date and app.date_closed:
                delta = app.date_closed - app.create_date
                app.time_to_hire_days = max(0.0, delta.total_seconds() / 86400.0)
            else:
                app.time_to_hire_days = 0.0

    @api.depends('interview_ids', 'evaluation_ids')
    def _compute_recruitment_counts(self):
        for app in self:
            app.interview_count = len(app.interview_ids)
            app.evaluation_count = len(app.evaluation_ids)

    @api.depends('evaluation_ids', 'evaluation_ids.overall_score')
    def _compute_average_score(self):
        for app in self:
            if app.evaluation_ids:
                scores = app.evaluation_ids.mapped('overall_score')
                app.average_score = sum(scores) / len(scores)
            else:
                app.average_score = 0.0

    @api.constrains('email_from', 'job_id')
    def _check_duplicate_application(self):
        for app in self:
            if not app.email_from or not app.job_id:
                continue
            email_clean = app.email_from.strip().lower()
            duplicate_exists = self.sudo().search_count([
                ('id', '!=', app.id),
                ('job_id', '=', app.job_id.id),
                ('active', '=', True),
                ('refuse_reason_id', '=', False),
                ('email_from', '=ilike', email_clean),
            ])
            if duplicate_exists:
                raise ValidationError(_(
                    'An active application with email "%(email)s" already exists for "%(job)s".',
                    email=app.email_from,
                    job=app.job_id.name,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        applicants = super().create(vals_list)
        for app in applicants:
            app.message_post(
                body=_(
                    'New application received for %(job)s.',
                    job=app.job_id.name or _('Open Role'),
                )
            )
        return applicants

    def write(self, vals):
        old_stages = {app.id: app.stage_id.name for app in self} if 'stage_id' in vals else {}
        res = super().write(vals)
        if 'stage_id' in vals:
            for app in self:
                old_name = old_stages.get(app.id) or _('None')
                new_name = app.stage_id.name or _('None')
                if old_name != new_name:
                    app.message_post(
                        body=_('Pipeline stage changed from %(old)s to %(new)s.', old=old_name, new=new_name)
                    )
        return res

    def action_peopleflow_hire_employee(self):
        """Create an hr.employee record only after hiring confirmation and prevent duplicates."""
        self.ensure_one()
        if not self.env.su and not self.env.is_admin() and not self.env.user.has_group('peopleflow_employee.group_peopleflow_hr_officer'):
            raise AccessError(_('Only HR Officers or HR Managers can create employee records from recruitment.'))
        if not self.stage_id or not self.stage_id.hired_stage:
            raise UserError(_(
                'Candidate must be in a Hired stage before creating an employee record.'
            ))
        if self.employee_id:
            raise UserError(_(
                'An employee record (%(emp)s) is already linked to this application.',
                emp=self.employee_id.name,
            ))
        existing_linked = self.env['hr.employee'].sudo().search([
            ('applicant_id', '=', self.id),
        ], limit=1)
        if existing_linked:
            self.employee_id = existing_linked.id
            raise UserError(_(
                'An employee record (%(emp)s) is already linked to this application.',
                emp=existing_linked.name,
            ))

        emp = self.env['hr.employee'].sudo().create({
            'name': self.partner_name or self.display_name,
            'work_email': self.email_from or False,
            'work_phone': self.partner_phone or False,
            'department_id': self.department_id.id or self.job_id.department_id.id or False,
            'job_id': self.job_id.id or False,
            'joining_date': fields.Date.context_today(self),
            'applicant_id': self.id,
        })
        self.employee_id = emp.id
        self.message_post(
            body=_('Employee record %(emp)s (%(code)s) created from recruitment.',
                   emp=emp.name, code=emp.employee_code or '-')
        )
        return {
            'type': 'ir.actions.act_window',
            'name': _('Hired Employee'),
            'res_model': 'hr.employee',
            'res_id': emp.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _open_mail_template(self, template_xmlid):
        self.ensure_one()
        template = self.env.ref(template_xmlid)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Email'),
            'res_model': 'mail.compose.message',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_model': 'hr.applicant',
                'default_res_ids': self.ids,
                'default_template_id': template.id,
                'default_composition_mode': 'comment',
            },
        }

    def action_send_acknowledgement(self):
        return self._open_mail_template('peopleflow_recruitment.mail_template_pf_acknowledgement')

    def action_send_interview_invite(self):
        return self._open_mail_template('peopleflow_recruitment.mail_template_pf_interview_invite')

    def action_request_documents(self):
        return self._open_mail_template('peopleflow_recruitment.mail_template_pf_request_docs')

    def action_send_selection_notice(self):
        return self._open_mail_template('peopleflow_recruitment.mail_template_pf_selection')

    def action_send_rejection_notice(self):
        return self._open_mail_template('peopleflow_recruitment.mail_template_pf_rejection')
