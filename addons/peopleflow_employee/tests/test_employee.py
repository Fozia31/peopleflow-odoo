import re

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPeopleFlowEmployee(TransactionCase):
    """Automated tests covering PeopleFlow Employee Management (Phases 1-8)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dept_eng = cls.env['hr.department'].create({'name': 'Engineering'})
        cls.dept_sales = cls.env['hr.department'].create({'name': 'Sales'})

        cls.job_dev = cls.env['hr.job'].create({
            'name': 'Software Engineer',
            'department_id': cls.dept_eng.id,
        })
        cls.job_sales = cls.env['hr.job'].create({
            'name': 'Account Executive',
            'department_id': cls.dept_sales.id,
        })

        cls.user_manager = new_test_user(
            cls.env,
            login='pf_hr_manager',
            groups='peopleflow_employee.group_peopleflow_hr_manager',
        )
        cls.user_officer = new_test_user(
            cls.env,
            login='pf_hr_officer',
            groups='peopleflow_employee.group_peopleflow_hr_officer',
        )
        cls.user_employee = new_test_user(
            cls.env,
            login='pf_employee_user',
            groups='peopleflow_employee.group_peopleflow_employee',
        )

    def test_01_employee_creation_and_sequential_codes(self):
        """New employees receive sequential PF-XXXX codes automatically."""
        emp1 = self.env['hr.employee'].create({
            'name': 'Alice Johnson',
            'work_email': 'alice@peopleflow.test',
            'work_phone': '+1 555-010-1001',
            'department_id': self.dept_eng.id,
            'job_id': self.job_dev.id,
        })
        emp2, emp3 = self.env['hr.employee'].create([
            {'name': 'Bob Smith'},
            {'name': 'Charlie Brown'},
        ])

        for emp in (emp1, emp2, emp3):
            self.assertRegex(emp.employee_code, r'^PF-\d{4,}$')

        num1 = int(emp1.employee_code.split('-')[1])
        num2 = int(emp2.employee_code.split('-')[1])
        num3 = int(emp3.employee_code.split('-')[1])
        self.assertEqual(num2, num1 + 1)
        self.assertEqual(num3, num2 + 1)

    def test_02_manual_code_preserved_and_duplicate_rejected(self):
        """Manual codes are preserved and duplicate codes fail at DB level."""
        emp = self.env['hr.employee'].create({
            'name': 'Manual Code Employee',
            'employee_code': 'PF-9100',
        })
        self.assertEqual(emp.employee_code, 'PF-9100')

        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env['hr.employee'].create({
                'name': 'Duplicate Code Employee',
                'employee_code': 'PF-9100',
            })

    def test_03_backfill_existing_employees_and_preserve_on_update(self):
        """Backfill assigns codes only to missing records; updates preserve codes."""
        coded = self.env['hr.employee'].create({
            'name': 'Already Coded',
            'employee_code': 'PF-9200',
        })
        legacy = self.env['hr.employee'].create({'name': 'Legacy Employee'})
        legacy.write({'employee_code': False})
        self.assertFalse(legacy.employee_code)

        count = self.env['hr.employee'].action_assign_missing_employee_codes()
        self.assertGreaterEqual(count, 1)
        self.assertTrue(re.match(r'^PF-\d{4,}$', legacy.employee_code))
        self.assertEqual(coded.employee_code, 'PF-9200')

        # Updating employee fields must not alter employee_code
        original_code = legacy.employee_code
        legacy.write({'work_email': 'legacy@peopleflow.test'})
        self.assertEqual(legacy.employee_code, original_code)

        # Second backfill run is a safe no-op
        self.assertEqual(self.env['hr.employee'].action_assign_missing_employee_codes(), 0)

    def test_04_required_name_email_and_phone_validations(self):
        """Blank names, invalid emails, and invalid phone numbers are rejected."""
        with self.assertRaises(ValidationError):
            self.env['hr.employee'].create({'name': '   '})

        with self.assertRaises(ValidationError):
            self.env['hr.employee'].create({
                'name': 'Bad Email',
                'work_email': 'not-an-email',
            })

        with self.assertRaises(ValidationError):
            self.env['hr.employee'].create({
                'name': 'Bad Phone',
                'work_phone': '123',
            })

        # International phone format should be accepted
        valid = self.env['hr.employee'].create({
            'name': 'International Phone',
            'work_email': 'intl@peopleflow.test',
            'work_phone': '+44 20 7946 0958',
        })
        self.assertTrue(valid.id)

    def test_05_manager_hierarchy_validations(self):
        """Self-management and circular manager hierarchies are prevented."""
        mgr = self.env['hr.employee'].create({'name': 'Director'})
        lead = self.env['hr.employee'].create({'name': 'Team Lead', 'parent_id': mgr.id})
        dev = self.env['hr.employee'].create({'name': 'Developer', 'parent_id': lead.id})

        with self.assertRaises(ValidationError):
            mgr.write({'parent_id': mgr.id})

        with self.assertRaises(ValidationError):
            mgr.write({'parent_id': dev.id})

    def test_06_department_and_job_position_relationship(self):
        """Job position must match employee department when job specifies one."""
        emp = self.env['hr.employee'].create({
            'name': 'Dept Match',
            'department_id': self.dept_eng.id,
            'job_id': self.job_dev.id,
        })
        self.assertEqual(emp.department_id, self.dept_eng)

        with self.assertRaises(ValidationError):
            emp.write({'job_id': self.job_sales.id})

    def test_07_archiving_and_reactivation(self):
        """Employees can be archived and reactivated while keeping employee_code."""
        emp = self.env['hr.employee'].create({'name': 'Lifecycle Employee'})
        code = emp.employee_code
        emp.action_archive()
        self.assertFalse(emp.active)

        emp.action_unarchive()
        self.assertTrue(emp.active)
        self.assertEqual(emp.employee_code, code)

    def test_08_role_based_access_control(self):
        """Verify HR Manager, HR Officer, and Employee self-service permissions."""
        Employee = self.env['hr.employee']

        # HR Manager: create, read, update, unlink
        emp_mgr = Employee.with_user(self.user_manager).create({'name': 'Created By Manager'})
        emp_mgr.with_user(self.user_manager).write({'job_title': 'Updated'})

        # HR Officer: create, read, update; cannot unlink
        emp_off = Employee.with_user(self.user_officer).create({'name': 'Created By Officer'})
        emp_off.with_user(self.user_officer).write({'job_title': 'Officer Updated'})
        with self.assertRaises(AccessError):
            emp_off.with_user(self.user_officer).unlink()

        # Employee self-service: read own record only; no access to others; no write/create
        own_emp = Employee.create({
            'name': 'Self Service User',
            'user_id': self.user_employee.id,
        })
        self.assertEqual(
            own_emp.with_user(self.user_employee).read(['name', 'employee_code'])[0]['id'],
            own_emp.id,
        )
        with self.assertRaises(AccessError):
            emp_off.with_user(self.user_employee).read(['name'])
        with self.assertRaises(AccessError):
            own_emp.with_user(self.user_employee).write({'name': 'Hacked'})
        with self.assertRaises(AccessError):
            Employee.with_user(self.user_employee).create({'name': 'Unauthorized'})

        # HR Manager can unlink
        emp_mgr.with_user(self.user_manager).unlink()

    def test_09_views_and_search_elements(self):
        """Form, list, and search views expose PeopleFlow fields and filters."""
        Employee = self.env['hr.employee']
        form_arch = Employee.get_view(view_type='form')['arch']
        list_arch = Employee.get_view(view_type='list')['arch']
        search_arch = Employee.get_view(view_type='search')['arch']

        self.assertIn('employee_code', form_arch)
        self.assertIn('joining_date', form_arch)
        self.assertIn('employee_code', list_arch)
        self.assertIn('employee_code', search_arch)
        self.assertIn('active_employees', search_arch)

    def test_10_executive_dashboard_rpc(self):
        """Executive dashboard returns real workforce KPIs."""
        data = self.env['peopleflow.executive.dashboard'].with_user(self.user_manager).get_executive_data()
        self.assertTrue(data['is_hr_officer'])
        self.assertGreaterEqual(data['kpis']['total_employees'], 1)
        self.assertIn('dept_distribution', data)

    def test_11_employees_directory_rpc_and_permissions(self):
        """Employees directory returns real stats, respects filters, and enforces ACLs."""
        emp = self.env['hr.employee'].with_user(self.user_manager).create({
            'name': 'Dir Test Employee',
            'department_id': self.dept_eng.id,
            'job_id': self.job_dev.id,
            'work_email': 'dir.test@example.com',
            'joining_date': fields.Date.today(),
        })
        self.assertTrue(emp.employee_code.startswith('PF-'))

        mgr_data = self.env['hr.employee'].with_user(self.user_manager).get_employees_directory_data(
            search=emp.employee_code,
            department_id=self.dept_eng.id,
            job_id=self.job_dev.id,
            status='active',
            joining_range='last_30_days',
        )
        self.assertTrue(mgr_data['permissions']['can_create'])
        self.assertTrue(mgr_data['permissions']['can_write'])
        self.assertGreaterEqual(mgr_data['stats']['total'], 1)
        self.assertEqual(mgr_data['total_filtered'], 1)
        self.assertEqual(mgr_data['employees'][0]['id'], emp.id)

        # Archive and verify status='inactive' filter
        emp.with_user(self.user_manager).write({'active': False})
        arch_data = self.env['hr.employee'].with_user(self.user_manager).get_employees_directory_data(
            search='Dir Test Employee',
            status='inactive',
        )
        self.assertEqual(arch_data['total_filtered'], 1)
        self.assertFalse(arch_data['employees'][0]['active'])

        # Regular employee cannot create or write
        emp_data = self.env['hr.employee'].with_user(self.user_employee).get_employees_directory_data()
        self.assertFalse(emp_data['permissions']['can_create'])
        self.assertFalse(emp_data['permissions']['can_write'])

    def test_12_departments_and_jobs_directory_rpc(self):
        """Departments and Job Positions directory RPCs return real stats and enforce ACLs."""
        dept_data = self.env['hr.department'].with_user(self.user_manager).get_departments_directory_data(
            search=self.dept_eng.name,
            status='active',
        )
        self.assertTrue(dept_data['permissions']['can_create'])
        self.assertGreaterEqual(dept_data['total_filtered'], 1)
        self.assertTrue(any(d['id'] == self.dept_eng.id for d in dept_data['departments']))

        job_data = self.env['hr.job'].with_user(self.user_manager).get_jobs_directory_data(
            search=self.job_dev.name,
            department_id=self.dept_eng.id,
            status='active',
        )
        self.assertTrue(job_data['permissions']['can_create'])
        self.assertGreaterEqual(job_data['total_filtered'], 1)
        self.assertTrue(any(j['id'] == self.job_dev.id for j in job_data['jobs']))

        emp_dept_data = self.env['hr.department'].with_user(self.user_employee).get_departments_directory_data()
        self.assertFalse(emp_dept_data['permissions']['can_create'])
        self.assertFalse(emp_dept_data['permissions']['can_write'])

    def test_13_executive_dashboard_role_isolation(self):
        """Regular employee does not receive privileged recruitment or org-wide leave details."""
        data = self.env['peopleflow.executive.dashboard'].with_user(self.user_employee).get_executive_data()
        self.assertFalse(data['is_hr_officer'])
        self.assertEqual(data['kpis']['active_applications'], 0)
        self.assertEqual(data['upcoming_interviews'], [])
