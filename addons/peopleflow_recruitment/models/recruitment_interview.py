from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class RecruitmentInterview(models.Model):
    _name = 'peopleflow.recruitment.interview'
    _description = 'PeopleFlow Recruitment Interview'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'interview_date desc, id desc'

    name = fields.Char(string='Interview Title', required=True, tracking=True)
    applicant_id = fields.Many2one(
        'hr.applicant',
        string='Candidate',
        required=True,
        ondelete='cascade',
        tracking=True,
    )
    job_id = fields.Many2one(
        'hr.job',
        string='Job Position',
        related='applicant_id.job_id',
        store=True,
        readonly=True,
    )
    interview_date = fields.Datetime(string='Interview Date & Time', required=True, tracking=True)
    duration_hours = fields.Float(string='Duration (Hours)', default=1.0)
    interview_type = fields.Selection(
        selection=[
            ('technical', 'Technical'),
            ('hr', 'HR'),
            ('managerial', 'Managerial'),
            ('final', 'Final'),
        ],
        string='Interview Type',
        default='technical',
        required=True,
        tracking=True,
    )
    location_or_link = fields.Char(string='Location / Meeting Link')
    interviewer_ids = fields.Many2many(
        'res.users',
        'pf_interview_res_users_rel',
        'interview_id',
        'user_id',
        string='Interviewers',
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('scheduled', 'Scheduled'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='scheduled',
        tracking=True,
    )
    result = fields.Selection(
        selection=[
            ('pending', 'Pending'),
            ('pass', 'Pass'),
            ('hold', 'On Hold'),
            ('fail', 'Fail'),
        ],
        string='Result',
        default='pending',
        tracking=True,
    )
    feedback = fields.Text(string='Interview Feedback')
    calendar_event_id = fields.Many2one('calendar.event', string='Calendar Event', readonly=True, copy=False)

    @api.constrains('duration_hours')
    def _check_duration_hours(self):
        for rec in self:
            if rec.duration_hours <= 0:
                raise ValidationError(_('Interview duration must be greater than zero.'))

    @api.model_create_multi
    def create(self, vals_list):
        interviews = super().create(vals_list)
        CalendarEvent = self.env['calendar.event'].sudo()
        for rec in interviews:
            stop_dt = rec.interview_date + timedelta(hours=rec.duration_hours or 1.0)
            partner_ids = rec.interviewer_ids.mapped('partner_id').ids
            event = CalendarEvent.create({
                'name': f"{rec.name} — {rec.applicant_id.partner_name or rec.applicant_id.display_name}",
                'start': rec.interview_date,
                'stop': stop_dt,
                'location': rec.location_or_link or False,
                'partner_ids': [(6, 0, partner_ids)],
            })
            rec.calendar_event_id = event.id
            # Link interviewers onto applicant for Odoo record-rule visibility
            if rec.interviewer_ids:
                rec.applicant_id.sudo().write({
                    'interviewer_ids': [(4, uid) for uid in rec.interviewer_ids.ids],
                })
                for user in rec.interviewer_ids:
                    rec.activity_schedule(
                        'mail.mail_activity_data_meeting',
                        date_deadline=rec.interview_date.date(),
                        summary=_('Conduct %(type)s interview for %(cand)s',
                                  type=rec.interview_type,
                                  cand=rec.applicant_id.partner_name or rec.applicant_id.display_name),
                        user_id=user.id,
                    )
        return interviews

    def action_mark_completed(self):
        self.write({'state': 'completed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})
