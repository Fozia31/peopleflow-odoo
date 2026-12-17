# PeopleFlow Testing Guide

## Automated Test Suite (`addons/peopleflow_employee/tests/test_employee.py`)

The `TestPeopleFlowEmployee` (`TransactionCase`) suite runs inside Odoo's test framework (all database changes are rolled back automatically per test):

1. `test_01_employee_creation_and_sequential_codes`: Verifies automatic `PF-XXXX` generation and sequential increments for single and batch creation.
2. `test_02_manual_code_preserved_and_duplicate_rejected`: Verifies manual codes are preserved and duplicates raise `psycopg2.IntegrityError`.
3. `test_03_backfill_existing_employees_and_preserve_on_update`: Verifies idempotent backfilling of uncoded records and preservation of codes on `write()`.
4. `test_04_required_name_email_and_phone_validations`: Verifies blank name, invalid email, and invalid phone rejection, plus international phone acceptance.
5. `test_05_manager_hierarchy_validations`: Verifies self-management and circular manager hierarchy rejection.
6. `test_06_department_and_job_position_relationship`: Verifies matching and mismatched department/job validation.
7. `test_07_archiving_and_reactivation`: Verifies `action_archive()` and `action_unarchive()` preserve `employee_code`.
8. `test_08_role_based_access_control`: Verifies HR Manager, HR Officer (no unlink), and Employee self-service restrictions (`AccessError`).
9. `test_09_views_and_search_elements`: Verifies `employee_code`, `joining_date`, and `active_employees` appear in rendered form, list, and search views.

## Running Tests

```powershell
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd --http-port=8070 -d peopleflow_db -u peopleflow_employee --test-enable --test-tags /peopleflow_employee --stop-after-init --log-level=test
docker compose start odoo
```
