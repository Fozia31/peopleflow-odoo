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
