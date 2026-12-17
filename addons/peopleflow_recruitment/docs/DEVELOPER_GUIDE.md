# PeopleFlow Recruitment — Developer Guide

* **Dependencies**: `peopleflow_employee`, `peopleflow_attendance`, `peopleflow_leave`, `hr`, `hr_recruitment`, `website_hr_recruitment`, `calendar`.
* **Models**:
  * `hr.job` (`models/hr_job.py`): Vacancy metadata and status workflow.
  * `hr.applicant` (`models/hr_applicant.py`): Duplicate check, profile fields, `time_to_hire_days`, `action_peopleflow_hire_employee()`, and email composer actions.
  * `hr.employee` (`models/hr_employee.py`): `applicant_id` reverse link.
  * `peopleflow.recruitment.interview` (`models/recruitment_interview.py`): Interview scheduling + `calendar.event` + `mail.activity`.
  * `peopleflow.recruitment.evaluation` (`models/recruitment_evaluation.py`): 5-criteria scorecard + field-restricted `confidential_notes`.
  * `peopleflow.recruitment.dashboard` (`models/recruitment_dashboard.py`): OWL 2 dashboard RPC `get_dashboard_data()`.
