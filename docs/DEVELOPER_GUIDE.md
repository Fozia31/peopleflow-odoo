# PeopleFlow Developer Guide

## Design Principles
* **Extend, Don't Duplicate**: `peopleflow_employee` inherits `hr.employee` via `_inherit = 'hr.employee'` and reuses `hr.department` and `hr.job`.
* **Odoo 19 Conventions**:
  * List views use `<list>` instead of `<tree>`.
  * Database constraints use `models.Constraint(...)` instead of `_sql_constraints`.
  * Batch creation uses `@api.model_create_multi`.

## Key Components
* `models/employee.py`:
  * `employee_code` (`Char`, `copy=False`, `index=True`, `tracking=True`) + `joining_date` (`Date`, `tracking=True`).
  * `_employee_code_uniq`: PostgreSQL `UNIQUE (employee_code)` constraint (allows `NULL` for uncoded legacy records; empty strings are normalized to `False`).
  * `action_assign_missing_employee_codes()`: Idempotent backfill invoked via `data/employee_backfill.xml`.
  * `@api.constrains`: Validates name, email format, international phone format, manager hierarchy (self & circular), and department-job consistency.
* `data/employee_sequence.xml`: `noupdate="1"` `ir.sequence` (`code='peopleflow.employee'`, `prefix='PF-'`, `padding=4`).
* `views/employee_views.xml`: Inherited form, list, and search views.
* `views/peopleflow_menus.xml`: Top-level **PeopleFlow** menu structure.

## Extending PeopleFlow in Future Phases
Future modules (`peopleflow_attendance`, `peopleflow_leave`, `peopleflow_recruitment`, `peopleflow_analytics`) should declare `'depends': ['peopleflow_employee', ...]` in `__manifest__.py`.
