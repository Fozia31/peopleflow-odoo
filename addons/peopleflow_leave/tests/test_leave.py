from datetime import date, datetime

from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPeopleFlowLeave(TransactionCase):
    """Automated tests for PeopleFlow Leave Management."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.tz = 'UTC'

        cls.dept_eng = cls.env['hr.department'].create({'name': 'Leave Engineering'})
        cls.dept_hr = cls.env['hr.department'].create({'name': 'Leave HR'})

        cls.user_leave_mgr = new_test_user(
            cls.env,
            login='pf_leave_mgr',
            groups='peopleflow_leave.group_peopleflow_leave_manager',
        )
        cls.user_leave_officer = new_test_user(
            cls.env,
            login='pf_leave_officer',
            groups='peopleflow_leave.group_peopleflow_leave_officer',
        )
        cls.user_dept_mgr = new_test_user(
            cls.env,
            login='pf_dept_mgr',
            groups='peopleflow_leave.group_peopleflow_leave_department_manager',
        )
        cls.user_emp1 = new_test_user(
            cls.env,
            login='pf_leave_emp1',
            groups='peopleflow_leave.group_peopleflow_leave_employee',
        )
        cls.user_emp2 = new_test_user(
            cls.env,
            login='pf_leave_emp2',
            groups='peopleflow_leave.group_peopleflow_leave_employee',
        )

        cls.emp_dept_mgr = cls.env['hr.employee'].create({
            'name': 'Dept Manager',
            'user_id': cls.user_dept_mgr.id,
            'department_id': cls.dept_eng.id,
        })
        cls.emp1 = cls.env['hr.employee'].create({
            'name': 'Leave Emp 1',
            'user_id': cls.user_emp1.id,
            'department_id': cls.dept_eng.id,
            'parent_id': cls.emp_dept_mgr.id,
            'leave_manager_id': cls.user_dept_mgr.id,
        })
        cls.emp2 = cls.env['hr.employee'].create({
            'name': 'Leave Emp 2',
            'user_id': cls.user_emp2.id,
            'department_id': cls.dept_hr.id,
        })

        cls.annual_type = cls.env.ref('peopleflow_leave.leave_type_annual')
        cls.sick_type = cls.env.ref('peopleflow_leave.leave_type_sick')

        # Allocate 20 days of Annual Leave to emp1
        cls.alloc_emp1 = cls.env['hr.leave.allocation'].create({
            'name': 'Annual 2026',
            'holiday_status_id': cls.annual_type.id,
            'employee_id': cls.emp1.id,
            'number_of_days': 20.0,
            'date_from': date(2026, 1, 1),
            'date_to': date(2026, 12, 31),
        })
        cls.alloc_emp1.action_approve()

    def test_01_create_submit_two_step_approval_and_balance(self):
        """Employee submits Annual Leave -> Dept Manager approves -> Officer approves -> balance updates."""
        leave = self.env['hr.leave'].with_user(self.user_emp1).create({
            'name': 'Family Vacation',
            'holiday_status_id': self.annual_type.id,
            'employee_id': self.emp1.id,
            'request_date_from': date(2026, 3, 2),
            'request_date_to': date(2026, 3, 4),
        })
        self.assertEqual(leave.state, 'confirm')
        self.assertEqual(leave.employee_code, self.emp1.employee_code)

        # Step 1: Department Manager approves -> validate1
        leave.with_user(self.user_dept_mgr).action_approve()
        self.assertEqual(leave.state, 'validate1')

        # Step 2: HR Officer gives final approval -> validate
        leave.with_user(self.user_leave_officer).action_approve()
        self.assertEqual(leave.state, 'validate')

        # Balance check
        self.alloc_emp1.invalidate_recordset()
        self.assertGreater(self.alloc_emp1.leaves_taken, 0.0)

    def test_02_invalid_date_range_and_overlapping_leave(self):
        """Invalid date ranges and overlapping leave requests are rejected."""
        with self.assertRaises(ValidationError):
            self.env['hr.leave'].create({
                'name': 'Invalid Dates',
                'holiday_status_id': self.sick_type.id,
                'employee_id': self.emp1.id,
                'request_date_from': date(2026, 4, 10),
                'request_date_to': date(2026, 4, 8),
            })

        leave1 = self.env['hr.leave'].create({
            'name': 'First Sick Leave',
            'holiday_status_id': self.sick_type.id,
            'employee_id': self.emp1.id,
            'request_date_from': date(2026, 4, 13),
            'request_date_to': date(2026, 4, 14),
        })
        leave1.action_approve()

        with self.assertRaises(ValidationError):
            self.env['hr.leave'].create({
                'name': 'Overlapping Sick Leave',
                'holiday_status_id': self.sick_type.id,
                'employee_id': self.emp1.id,
                'request_date_from': date(2026, 4, 14),
                'request_date_to': date(2026, 4, 15),
            })

    def test_03_rejection_and_cancellation(self):
        """Refusal records reason and cancellation updates state cleanly."""
        leave = self.env['hr.leave'].with_user(self.user_emp1).create({
            'name': 'To Refuse',
            'holiday_status_id': self.sick_type.id,
            'employee_id': self.emp1.id,
            'request_date_from': date(2026, 5, 4),
            'request_date_to': date(2026, 5, 4),
        })
        leave.with_user(self.user_dept_mgr).write({'rejection_reason': 'Peak sprint week'})
        leave.with_user(self.user_dept_mgr).action_refuse()
        self.assertEqual(leave.state, 'refuse')

        leave2 = self.env['hr.leave'].with_user(self.user_emp1).create({
            'name': 'To Cancel',
            'holiday_status_id': self.sick_type.id,
            'employee_id': self.emp1.id,
            'request_date_from': date(2027, 5, 11),
            'request_date_to': date(2027, 5, 11),
        })
        leave2.with_user(self.user_dept_mgr).action_approve()
        self.assertEqual(leave2.state, 'validate')
        leave2.with_user(self.user_emp1)._action_user_cancel('Plans changed')
        self.assertEqual(leave2.state, 'cancel')

    def test_04_security_and_department_restrictions(self):
        """Verify Employee self-service, Dept Manager team scope, Officer no-delete, and Manager full access."""
        leave_emp2 = self.env['hr.leave'].create({
            'name': 'Emp2 Private Leave',
            'holiday_status_id': self.sick_type.id,
            'employee_id': self.emp2.id,
            'request_date_from': date(2026, 6, 1),
            'request_date_to': date(2026, 6, 1),
        })

        # Employee 1 cannot read Employee 2's leave
        with self.assertRaises(AccessError):
            leave_emp2.with_user(self.user_emp1).read(['name'])

        # Department Manager (Engineering) cannot read Employee 2 (HR dept)
        with self.assertRaises(AccessError):
            leave_emp2.with_user(self.user_dept_mgr).read(['name'])

        # Officer can read but cannot delete
        self.assertEqual(leave_emp2.with_user(self.user_leave_officer).read(['name'])[0]['id'], leave_emp2.id)
        with self.assertRaises(AccessError):
            leave_emp2.with_user(self.user_leave_officer).unlink()

        # Leave Manager can delete
        leave_emp2.with_user(self.user_leave_mgr).unlink()

    def test_05_attendance_integration_and_dashboard_rpc(self):
        """Approved leave is reflected on attendance without altering attendance; dashboard RPC works."""
        leave = self.env['hr.leave'].create({
            'name': 'Approved Day',
            'holiday_status_id': self.sick_type.id,
            'employee_id': self.emp1.id,
            'request_date_from': date(2026, 7, 6),
            'request_date_to': date(2026, 7, 6),
        })
        leave.action_approve()

        att = self.env['hr.attendance'].create({
            'employee_id': self.emp1.id,
            'check_in': datetime(2026, 7, 6, 9, 0, 0),
            'check_out': datetime(2026, 7, 6, 12, 0, 0),
        })
        self.assertTrue(att.is_on_approved_leave)

        data = self.env['peopleflow.leave.dashboard'].with_user(self.user_leave_officer).get_dashboard_data()
        self.assertGreaterEqual(data['kpis']['total'], 1)
        self.assertIn('by_type', data)
