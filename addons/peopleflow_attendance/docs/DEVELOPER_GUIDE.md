# PeopleFlow Attendance — Developer Guide

## Architecture
* **Dependencies**: `peopleflow_employee`, `hr`, `hr_attendance`.
* **Models**:
  * `hr.attendance` (`models/hr_attendance.py`): Adds `employee_code`, `job_id`, `manager_id`, `attendance_date`, `attendance_status`, `expected_check_in`, `expected_check_out`, `expected_hours`, `is_late`, `late_minutes`, `is_early_departure`, `early_departure_minutes` computed from `resource.calendar` + `peopleflow.attendance.rule`.
  * `hr.employee` (`models/hr_employee.py`): Adds `action_peopleflow_check_in()` and `action_peopleflow_check_out()` wrapping `_attendance_action_change()`.
  * `peopleflow.attendance.rule` (`models/attendance_rule.py`): Stores configurable grace period and early departure tolerance.
  * `peopleflow.attendance.dashboard` (`models/attendance_dashboard.py`): Native `TransientModel` dashboard computing live KPIs and today's summary.
