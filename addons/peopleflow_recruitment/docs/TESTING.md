# PeopleFlow Recruitment — Testing Guide

Run the `peopleflow_recruitment` test suite:

```powershell
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd --http-port=8070 -d peopleflow_db -u peopleflow_recruitment --test-enable --test-tags /peopleflow_recruitment --stop-after-init --log-level=test
docker compose start odoo
```
