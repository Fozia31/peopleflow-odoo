import re

from odoo.tests.common import HttpCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPeopleFlowLandingNavigation(HttpCase):
    """HTTP tests for PeopleFlow landing page and Get Started routing."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hr_manager = new_test_user(
            cls.env,
            login='pf_nav_mgr',
            password='pf_nav_mgr_pwd',
            groups='peopleflow_employee.group_peopleflow_hr_manager',
        )
        cls.hr_officer = new_test_user(
            cls.env,
            login='pf_nav_officer',
            password='pf_nav_officer_pwd',
            groups='peopleflow_employee.group_peopleflow_hr_officer',
        )
        cls.non_hr_user = new_test_user(
            cls.env,
            login='pf_nav_basic',
            password='pf_nav_basic_pwd',
            groups='base.group_user',
        )
        cls.exec_action = cls.env.ref('peopleflow_employee.action_peopleflow_executive_dashboard')

    def test_01_logged_out_get_started_redirects_to_login(self):
        """Unauthenticated visitor hitting /peopleflow/start is sent to /web/login with redirect."""
        res = self.url_open('/peopleflow/start', allow_redirects=False)
        self.assertEqual(res.status_code, 303)
        self.assertIn('/web/login?redirect=/peopleflow/start', res.headers.get('Location', ''))

    def test_02_authenticated_hr_roles_redirect_to_executive_dashboard(self):
        """HR Manager and HR Officer are routed directly to Executive Dashboard, not /odoo/discuss."""
        expected_suffix = f'/odoo/action-{self.exec_action.id}'
        for login, pwd in (
            ('pf_nav_mgr', 'pf_nav_mgr_pwd'),
            ('pf_nav_officer', 'pf_nav_officer_pwd'),
        ):
            self.authenticate(login, pwd)
            res = self.url_open('/peopleflow/start', allow_redirects=False)
            self.assertEqual(res.status_code, 303)
            location = res.headers.get('Location', '')
            self.assertTrue(location.endswith(expected_suffix), f'Unexpected redirect: {location}')
            self.assertNotIn('/odoo/discuss', location)

    def test_03_user_without_peopleflow_permissions_handled_safely(self):
        """User without PeopleFlow Employee group is safely routed to /odoo without error."""
        self.authenticate('pf_nav_basic', 'pf_nav_basic_pwd')
        res = self.url_open('/peopleflow/start', allow_redirects=False)
        self.assertEqual(res.status_code, 303)
        location = res.headers.get('Location', '')
        self.assertTrue(location.endswith('/odoo'))

    def test_04_public_careers_portal_and_application(self):
        """Public /jobs lists published vacancies, hides unpublished ones, and submits applications."""
        dept = self.env['hr.department'].create({'name': 'Careers Test Dept'})
        pub_job = self.env['hr.job'].create({
            'name': 'Public Careers QA Engineer',
            'department_id': dept.id,
            'is_published': True,
            'recruitment_status': 'open',
            'employment_type': 'full_time',
            'required_skills': 'Python, Odoo',
        })
        priv_job = self.env['hr.job'].create({
            'name': 'Unpublished Secret Role',
            'department_id': dept.id,
            'is_published': False,
        })

        res_list = self.url_open('/jobs?search=Public+Careers+QA')
        self.assertEqual(res_list.status_code, 200)
        self.assertIn('Public Careers QA Engineer', res_list.text)
        self.assertNotIn('Unpublished Secret Role', res_list.text)

        res_priv = self.url_open(f'/jobs/detail/{priv_job.id}')
        self.assertEqual(res_priv.status_code, 404)

        res_apply = self.url_open(f'/jobs/apply/{pub_job.id}')
        self.assertEqual(res_apply.status_code, 200)
        m = re.search(r'name="csrf_token"\s+value="([^"]+)"', res_apply.text)
        self.assertTrue(m, 'CSRF token missing on careers apply form')
        csrf_token = m.group(1)

        # Invalid email should stay on form with error
        res_bad = self.url_open(
            f'/jobs/submit/{pub_job.id}',
            data={
                'csrf_token': csrf_token,
                'partner_name': 'Careers Test Applicant',
                'email_from': 'not-an-email',
                'partner_phone': '+251911000111',
                'consent': '1',
            },
        )
        self.assertEqual(res_bad.status_code, 200)
        self.assertIn('valid email', res_bad.text)

        # Valid submission with PDF resume
        res_ok = self.url_open(
            f'/jobs/submit/{pub_job.id}',
            data={
                'csrf_token': csrf_token,
                'partner_name': 'Careers Test Applicant',
                'email_from': 'careers.applicant@example.com',
                'partner_phone': '+251911000111',
                'skills': 'Python, Odoo',
                'consent': '1',
            },
            files={'resume': ('cv.pdf', b'%PDF-1.4 test', 'application/pdf')},
        )
        self.assertEqual(res_ok.status_code, 200)
        self.assertIn('Your Application Has Been Submitted!', res_ok.text)

        app = self.env['hr.applicant'].search([
            ('email_from', '=', 'careers.applicant@example.com'),
            ('job_id', '=', pub_job.id),
        ], limit=1)
        self.assertTrue(app)
        att = self.env['ir.attachment'].search([
            ('res_model', '=', 'hr.applicant'),
            ('res_id', '=', app.id),
        ], limit=1)
        self.assertEqual(att.name, 'cv.pdf')

    def test_05_branded_login_page_and_auth(self):
        """Branded /web/login renders PeopleFlow layout and preserves native authentication."""
        res = self.url_open('/web/login')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Sign in to PeopleFlow', res.text)
        self.assertIn('Welcome Back.', res.text)
        self.assertNotIn('Powered by', res.text)

        m = re.search(r'name="csrf_token"\s+value="([^"]+)"', res.text)
        self.assertTrue(m, 'CSRF token missing on /web/login')
        csrf_token = m.group(1)

        # Invalid login shows error
        bad = self.url_open('/web/login', data={
            'csrf_token': csrf_token,
            'login': 'pf_nav_mgr',
            'password': 'wrong_password',
            'type': 'password',
        })
        self.assertEqual(bad.status_code, 200)
        self.assertIn('Wrong login/password', bad.text)

        # Valid login authenticates and redirects
        ok = self.url_open('/web/login', data={
            'csrf_token': csrf_token,
            'login': 'pf_nav_mgr',
            'password': 'pf_nav_mgr_pwd',
            'type': 'password',
            'redirect': '/peopleflow/start',
        }, allow_redirects=False)
        self.assertEqual(ok.status_code, 303)
