from datetime import datetime, timedelta

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPeopleFlowRecruitment(TransactionCase):
    """Automated tests for PeopleFlow Recruitment Management."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dept = cls.env['hr.department'].create({'name': 'Recruitment Engineering'})

        cls.user_rec_mgr = new_test_user(
            cls.env,
            login='pf_rec_mgr',
            groups='peopleflow_recruitment.group_peopleflow_recruitment_manager',
        )
        cls.user_recruiter = new_test_user(
            cls.env,
            login='pf_recruiter',
            groups='peopleflow_recruitment.group_peopleflow_recruiter',
        )
        cls.user_interviewer = new_test_user(
            cls.env,
            login='pf_interviewer',
            groups='peopleflow_recruitment.group_peopleflow_recruitment_interviewer',
        )

        cls.stage_new = cls.env.ref('peopleflow_recruitment.stage_pf_new')
        cls.stage_interview = cls.env.ref('peopleflow_recruitment.stage_pf_interview')
        cls.stage_hired = cls.env.ref('peopleflow_recruitment.stage_pf_hired')

        cls.job = cls.env['hr.job'].with_user(cls.user_rec_mgr).create({
            'name': 'Senior Odoo Developer',
            'department_id': cls.dept.id,
            'no_of_recruitment': 2,
            'employment_type': 'full_time',
            'experience_years': 4,
            'recruitment_status': 'open',
            'user_id': cls.user_recruiter.id,
        })

    def test_01_job_application_and_duplicate_prevention(self):
        """Job position creation, application creation, and duplicate prevention."""
        self.assertEqual(self.job.recruitment_status, 'open')

        app = self.env['hr.applicant'].with_user(self.user_recruiter).create({
            'partner_name': 'Jane Candidate',
            'email_from': 'jane.candidate@example.com',
            'partner_phone': '+1 555-019-2000',
            'job_id': self.job.id,
            'department_id': self.dept.id,
            'stage_id': self.stage_new.id,
            'skills': 'Python, Odoo 19, PostgreSQL, OWL',
        })
        self.assertTrue(app.id)

        with self.assertRaises(ValidationError):
            self.env['hr.applicant'].with_user(self.user_recruiter).create({
                'partner_name': 'Jane Candidate',
                'email_from': 'JANE.CANDIDATE@example.com',
                'job_id': self.job.id,
                'stage_id': self.stage_new.id,
            })

    def test_02_stage_transitions_interview_and_evaluation(self):
        """Stage transitions, interview scheduling, calendar event, and evaluation scoring."""
        app = self.env['hr.applicant'].with_user(self.user_recruiter).create({
            'partner_name': 'Mark Candidate',
            'email_from': 'mark.candidate@example.com',
            'job_id': self.job.id,
            'stage_id': self.stage_new.id,
        })

        app.with_user(self.user_recruiter).write({'stage_id': self.stage_interview.id})
        self.assertEqual(app.stage_id, self.stage_interview)

        interview = self.env['peopleflow.recruitment.interview'].with_user(self.user_recruiter).create({
            'name': 'Technical Round 1',
            'applicant_id': app.id,
            'interview_date': datetime.now() + timedelta(days=2),
            'interview_type': 'technical',
            'location_or_link': 'https://meet.peopleflow.test/room-1',
            'interviewer_ids': [(4, self.user_interviewer.id)],
        })
        self.assertTrue(interview.calendar_event_id)
        self.assertIn(self.user_interviewer, app.interviewer_ids)

        # Interviewer submits evaluation
        ev = self.env['peopleflow.recruitment.evaluation'].with_user(self.user_interviewer).create({
            'applicant_id': app.id,
            'interview_id': interview.id,
            'technical_score': 5,
            'communication_score': 4,
            'problem_solving_score': 5,
            'experience_score': 4,
            'cultural_fit_score': 4,
            'recommendation': 'strong_yes',
            'comments': 'Strong Odoo architecture skills.',
        })
        self.assertAlmostEqual(ev.overall_score, 4.4, places=1)
        self.assertAlmostEqual(app.average_score, 4.4, places=1)

    def test_03_access_restrictions_recruiter_and_interviewer(self):
        """Verify Interviewer and Recruiter security boundaries."""
        other_app = self.env['hr.applicant'].create({
            'partner_name': 'Other Candidate',
            'email_from': 'other.cand@example.com',
            'job_id': self.job.id,
            'stage_id': self.stage_new.id,
        })
        other_interview = self.env['peopleflow.recruitment.interview'].create({
            'name': 'Other Interview',
            'applicant_id': other_app.id,
            'interview_date': datetime.now() + timedelta(days=3),
            'interview_type': 'hr',
        })

        # Interviewer cannot read unassigned interview or create interviews
        with self.assertRaises(AccessError):
            other_interview.with_user(self.user_interviewer).read(['name'])
        with self.assertRaises(AccessError):
            self.env['peopleflow.recruitment.interview'].with_user(self.user_interviewer).create({
                'name': 'Unauthorized',
                'applicant_id': other_app.id,
                'interview_date': datetime.now() + timedelta(days=4),
                'interview_type': 'hr',
            })

        # Recruiter cannot delete interviews or stages
        with self.assertRaises(AccessError):
            other_interview.with_user(self.user_recruiter).unlink()
        with self.assertRaises(AccessError):
            self.stage_new.with_user(self.user_recruiter).unlink()

    def test_04_hire_candidate_creates_linked_employee_without_duplicates(self):
        """Hiring creates one linked hr.employee only after Hired stage is reached."""
        app = self.env['hr.applicant'].with_user(self.user_recruiter).create({
            'partner_name': 'Sara Hired',
            'email_from': 'sara.hired@example.com',
            'partner_phone': '+1 555-019-3000',
            'job_id': self.job.id,
            'department_id': self.dept.id,
            'stage_id': self.stage_new.id,
        })

        # Premature hiring before Hired stage must fail
        with self.assertRaises(UserError):
            app.action_peopleflow_hire_employee()

        # Move to Hired stage and create employee (as HR/Admin)
        app.write({'stage_id': self.stage_hired.id})
        action = app.with_env(self.env).action_peopleflow_hire_employee()
        self.assertEqual(action['res_model'], 'hr.employee')
        self.assertTrue(app.employee_id)
        self.assertEqual(app.employee_id.applicant_id, app)
        self.assertRegex(app.employee_id.employee_code, r'^PF-\d{4,}$')

        # Second call must prevent duplicate employee creation
        with self.assertRaises(UserError):
            app.with_env(self.env).action_peopleflow_hire_employee()

    def test_05_dashboard_rpc_calculations(self):
        """Recruitment dashboard returns real database metrics."""
        data = self.env['peopleflow.recruitment.dashboard'].with_user(self.user_recruiter).get_dashboard_data()
        self.assertIn('kpis', data)
        self.assertGreaterEqual(data['kpis']['open_jobs'], 1)
        self.assertIn('by_stage', data)
        self.assertIn('by_job', data)

    def test_06_security_fixes_interviewer_and_hire_acl(self):
        """Recruiter without HR Officer cannot hire; Interviewer dashboard only shows assigned candidates."""
        app_unassigned = self.env['hr.applicant'].create({
            'partner_name': 'Unassigned Candidate',
            'email_from': 'unassigned@example.com',
            'job_id': self.job.id,
            'stage_id': self.stage_hired.id,
        })
        with self.assertRaises(AccessError):
            app_unassigned.with_user(self.user_recruiter).action_peopleflow_hire_employee()

        iv_data = self.env['peopleflow.recruitment.dashboard'].with_user(self.user_interviewer).get_dashboard_data()
        returned_ids = [a['id'] for a in iv_data['recent_applications']]
        self.assertNotIn(app_unassigned.id, returned_ids)
