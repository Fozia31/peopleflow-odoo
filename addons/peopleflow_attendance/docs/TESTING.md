# PeopleFlow Attendance — Testing Guide

Run both `peopleflow_attendance` and `peopleflow_employee` test suites:

```powershell
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd --http-port=8070 -d peopleflow_db -u peopleflow_attendance --test-enable --test-tags /peopleflow_attendance,/peopleflow_employee --stop-after-init --log-level=test
docker compose start odoo
```
