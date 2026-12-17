from datetime import datetime

from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPeopleFlowAttendance(TransactionCase):
    """Automated tests for PeopleFlow Attendance Management."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.tz = 'UTC'

        # Create a 09:00 - 17:00 UTC Monday-Friday working schedule
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'PeopleFlow Standard 9-17',
            'tz': 'UTC',
            'attendance_ids': [
                (0, 0, {
                    'name': f'Day {d}',
                    'dayofweek': str(d),
                    'hour_from': 9.0,
                    'hour_to': 17.0,
                })
                for d in range(5)
            ],
        })

        cls.dept = cls.env['hr.department'].create({'name': 'Attendance Eng'})
        cls.job = cls.env['hr.job'].create({
            'name': 'Backend Engineer',
            'department_id': cls.dept.id,
        })

        cls.user_manager = new_test_user(
            cls.env,
            login='pf_att_manager',
            groups='peopleflow_attendance.group_peopleflow_attendance_manager',
        )
        cls.user_officer = new_test_user(
            cls.env,
            login='pf_att_officer',
            groups='peopleflow_attendance.group_peopleflow_attendance_officer',
        )
        cls.user_emp1 = new_test_user(
            cls.env,
            login='pf_att_emp1',
            groups='peopleflow_attendance.group_peopleflow_attendance_employee',
        )
        cls.user_emp2 = new_test_user(
            cls.env,
            login='pf_att_emp2',
            groups='peopleflow_attendance.group_peopleflow_attendance_employee',
        )

        cls.emp1 = cls.env['hr.employee'].create({
            'name': 'Attendance Emp 1',
            'user_id': cls.user_emp1.id,
            'department_id': cls.dept.id,
            'job_id': cls.job.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': 'UTC',
        })
        cls.emp2 = cls.env['hr.employee'].create({
            'name': 'Attendance Emp 2',
            'user_id': cls.user_emp2.id,
            'department_id': cls.dept.id,
            'job_id': cls.job.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': 'UTC',
        })

    def test_01_checkin_checkout_and_prevent_invalid_transitions(self):
        """Employee check-in, check-out, duplicate check-in, and checkout-without-checkin."""
        # Cannot check out before checking in
        with self.assertRaises(UserError):
            self.emp1.with_user(self.user_emp1).action_peopleflow_check_out()

        # Check in
        self.emp1.with_user(self.user_emp1).action_peopleflow_check_in()
        self.assertEqual(self.emp1.attendance_state, 'checked_in')
        self.assertTrue(self.emp1.last_attendance_id)
        self.assertFalse(self.emp1.last_attendance_id.check_out)

        # Duplicate check-in must be prevented
        with self.assertRaises(UserError):
            self.emp1.with_user(self.user_emp1).action_peopleflow_check_in()

        # Check out
        self.emp1.with_user(self.user_emp1).action_peopleflow_check_out()
        self.assertEqual(self.emp1.attendance_state, 'checked_out')
        self.assertTrue(self.emp1.last_attendance_id.check_out)

    def test_02_worked_hours_and_history(self):
        """Worked hours and attendance history are computed accurately."""
        # Monday 2026-01-05 09:00 -> 17:00 = 8.0 hours
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp1.id,
            'check_in': datetime(2026, 1, 5, 9, 0, 0),
            'check_out': datetime(2026, 1, 5, 17, 0, 0),
        })
        self.assertAlmostEqual(att.worked_hours, 8.0, places=2)
        self.assertEqual(att.attendance_status, 'checked_out')
        self.assertEqual(att.employee_code, self.emp1.employee_code)
        self.assertEqual(self.emp1.last_attendance_id, att)

    def test_03_late_arrival_and_early_departure_detection(self):
        """Late arrival and early departure respect employee schedule and grace period."""
        # Default rule: 15 min grace period, 15 min early tolerance
        # Monday 2026-01-12: 09:10 in (within grace) & 16:50 out (within tolerance) -> on time
        on_time = self.env['hr.attendance'].create({
            'employee_id': self.emp1.id,
            'check_in': datetime(2026, 1, 12, 9, 10, 0),
            'check_out': datetime(2026, 1, 12, 16, 50, 0),
        })
        self.assertFalse(on_time.is_late)
        self.assertEqual(on_time.late_minutes, 0)
        self.assertFalse(on_time.is_early_departure)
        self.assertEqual(on_time.early_departure_minutes, 0)

        # Tuesday 2026-01-13: 09:30 in (30m late) & 16:00 out (60m early)
        violation = self.env['hr.attendance'].create({
            'employee_id': self.emp1.id,
            'check_in': datetime(2026, 1, 13, 9, 30, 0),
            'check_out': datetime(2026, 1, 13, 16, 0, 0),
        })
        self.assertTrue(violation.is_late)
        self.assertEqual(violation.late_minutes, 30)
        self.assertTrue(violation.is_early_departure)
        self.assertEqual(violation.early_departure_minutes, 60)

    def test_04_role_based_security_and_self_service(self):
        """Verify Employee self-service, Officer no-delete/no-rule-edit, and Manager full access."""
        Attendance = self.env['hr.attendance']
        Rule = self.env['peopleflow.attendance.rule']

        att_emp2 = Attendance.create({
            'employee_id': self.emp2.id,
            'check_in': datetime(2026, 1, 14, 9, 0, 0),
            'check_out': datetime(2026, 1, 14, 17, 0, 0),
        })

        # Employee 1 cannot check in for Employee 2
        with self.assertRaises(AccessError):
            self.emp2.with_user(self.user_emp1).action_peopleflow_check_in()

        # Employee 1 cannot read Employee 2's attendance or create/edit/delete records directly
        with self.assertRaises(AccessError):
            att_emp2.with_user(self.user_emp1).read(['check_in'])
        with self.assertRaises(AccessError):
            Attendance.with_user(self.user_emp1).create({
                'employee_id': self.emp1.id,
                'check_in': datetime(2026, 1, 15, 9, 0, 0),
            })

        # Officer can read and update attendance, but cannot delete or modify rules
        att_emp2.with_user(self.user_officer).write({
            'check_out': datetime(2026, 1, 14, 17, 30, 0),
        })
        with self.assertRaises(AccessError):
            att_emp2.with_user(self.user_officer).unlink()
        with self.assertRaises(AccessError):
            Rule.with_user(self.user_officer).create({
                'name': 'Unauthorized Rule',
                'grace_period_minutes': 5,
            })

        # Manager can manage rules and delete attendance records
        rule = Rule.with_user(self.user_manager).create({
            'name': 'Manager Rule',
            'grace_period_minutes': 10,
            'early_departure_tolerance_minutes': 10,
        })
        self.assertTrue(rule.id)
        att_emp2.with_user(self.user_manager).unlink()

    def test_05_dashboard_filtering_and_views(self):
        """Verify dashboard KPIs, search filters, and view rendering."""
        Attendance = self.env['hr.attendance']
        Attendance.create({
            'employee_id': self.emp1.id,
            'check_in': datetime(2026, 1, 16, 9, 45, 0),
            'check_out': datetime(2026, 1, 16, 17, 0, 0),
        })

        late_records = Attendance.search([
            ('employee_id', '=', self.emp1.id),
            ('is_late', '=', True),
        ])
        self.assertTrue(late_records)

        dash = self.env['peopleflow.attendance.dashboard'].with_user(self.user_officer).create({})
        self.assertGreaterEqual(dash.total_employees, 2)
        self.assertEqual(dash.action_view_late_arrivals()['res_model'], 'hr.attendance')

        rpc_data = self.env['peopleflow.attendance.dashboard'].with_user(self.user_officer).get_dashboard_data(
            'month', self.dept.id
        )
        self.assertTrue(rpc_data['is_officer'])
        self.assertGreaterEqual(rpc_data['kpis']['total_employees'], 2)
        self.assertIn('department_distribution', rpc_data)

        list_arch = Attendance.get_view(view_type='list')['arch']
        form_arch = Attendance.get_view(view_type='form')['arch']
        search_arch = Attendance.get_view(
            view_id=self.env.ref('hr_attendance.hr_attendance_view_filter').id,
            view_type='search',
        )['arch']
        self.assertIn('employee_code', list_arch)
        self.assertIn('is_late', form_arch)
        self.assertIn('filter_late', search_arch)
