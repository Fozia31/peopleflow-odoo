# PeopleFlow Leave — Developer Guide

* **Dependencies**: `peopleflow_employee`, `peopleflow_attendance`, `hr`, `hr_holidays`.
* **Models**:
  * `hr.leave` (`models/hr_leave.py`): Adds `employee_code`, `job_id`, `manager_id`, `rejection_reason`, date-range validation, chatter messages, and manager-only `unlink()`.
  * `hr.leave.type` (`models/hr_leave_type.py`): Adds `peopleflow_code`, `allow_carry_over`, `max_carry_over_days`.
  * `hr.attendance` (`models/hr_attendance_leave.py`): Adds read-only `is_on_approved_leave`.
  * `peopleflow.leave.dashboard` (`models/leave_dashboard.py`): Provides `get_dashboard_data()` for the OWL 2 client action `peopleflow_leave.dashboard`.
