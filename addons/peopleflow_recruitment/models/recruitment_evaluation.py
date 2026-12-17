from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class RecruitmentEvaluation(models.Model):
    _name = 'peopleflow.recruitment.evaluation'
    _description = 'PeopleFlow Candidate Evaluation'
    _order = 'create_date desc, id desc'

    applicant_id = fields.Many2one(
        'hr.applicant',
        string='Candidate',
        required=True,
        ondelete='cascade',
    )
    interview_id = fields.Many2one(
        'peopleflow.recruitment.interview',
        string='Interview',
        domain="[('applicant_id', '=', applicant_id)]",
    )
    evaluator_id = fields.Many2one(
        'res.users',
        string='Evaluator',
        default=lambda self: self.env.user,
        required=True,
        readonly=True,
    )
    technical_score = fields.Integer(string='Technical Skills (1-5)', default=3, required=True)
    communication_score = fields.Integer(string='Communication (1-5)', default=3, required=True)
    problem_solving_score = fields.Integer(string='Problem Solving (1-5)', default=3, required=True)
    experience_score = fields.Integer(string='Relevant Experience (1-5)', default=3, required=True)
    cultural_fit_score = fields.Integer(string='Cultural & Team Fit (1-5)', default=3, required=True)
    overall_score = fields.Float(
        string='Overall Score',
        compute='_compute_overall_score',
        store=True,
    )
    recommendation = fields.Selection(
        selection=[
            ('strong_yes', 'Strong Yes'),
            ('yes', 'Yes'),
            ('neutral', 'Neutral'),
            ('no', 'No'),
        ],
        string='Recommendation',
        default='yes',
        required=True,
    )
    comments = fields.Text(string='Evaluation Summary')
    confidential_notes = fields.Text(
        string='Confidential HR/Recruiter Notes',
        groups='peopleflow_recruitment.group_peopleflow_recruiter,peopleflow_recruitment.group_peopleflow_recruitment_hr_manager',
    )

    @api.depends(
        'technical_score',
        'communication_score',
        'problem_solving_score',
        'experience_score',
        'cultural_fit_score',
    )
    def _compute_overall_score(self):
        for rec in self:
            scores = [
                rec.technical_score,
                rec.communication_score,
                rec.problem_solving_score,
                rec.experience_score,
                rec.cultural_fit_score,
            ]
            rec.overall_score = sum(scores) / 5.0

    @api.constrains(
        'technical_score',
        'communication_score',
        'problem_solving_score',
        'experience_score',
        'cultural_fit_score',
    )
    def _check_score_bounds(self):
        for rec in self:
            for val in (
                rec.technical_score,
                rec.communication_score,
                rec.problem_solving_score,
                rec.experience_score,
                rec.cultural_fit_score,
            ):
                if not (1 <= val <= 5):
                    raise ValidationError(_('All evaluation criteria scores must be between 1 and 5.'))
