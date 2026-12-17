# PeopleFlow Leave — Testing Guide

Run all PeopleFlow test suites together:

```powershell
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd --http-port=8070 -d peopleflow_db -u peopleflow_leave --test-enable --test-tags /peopleflow_leave --stop-after-init --log-level=test
docker compose start odoo
```
