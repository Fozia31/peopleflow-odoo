# PeopleFlow — Enterprise HR Management System (Odoo 19 Community)

PeopleFlow is a modular, enterprise-ready Human Resources Management System built on **Odoo 19 Community Edition**. Version 1.0 delivers `peopleflow_employee`, extending Odoo's native `hr` module without duplicating core tables or modifying Odoo source code.

## Main Features (v1.0)

* **Automatic Employee Codes**: Concurrency-safe `ir.sequence` (`PF-0001`, `PF-0002`, ...) with database-level uniqueness (`models.Constraint`) and idempotent backfilling for pre-existing employees.
* **Enhanced Employee Profiles**: Inherited `<form>`, `<list>`, and `<search>` views displaying `employee_code`, `joining_date`, contact details, department, job position, manager, and active/archived status.
* **Data Integrity & Validations**: ORM `@api.constrains` checks for non-blank names, email syntax, international phone numbers, self-management/circular manager hierarchies, and department-job consistency.
* **Role-Based Security**: Three tiered groups (`PeopleFlow Employee`, `PeopleFlow HR Officer`, `PeopleFlow HR Manager`) enforced via `ir.model.access.csv` and `ir.rule` record rules.
* **Auditability & Data Management**: Native Odoo chatter (`mail.thread`) tracking on key HR fields plus full support for native CSV/XLSX import and export.

## Technology Stack

* **Platform**: Odoo 19 Community Edition (`odoo:19.0`)
* **Backend**: Python 3.12, Odoo ORM
* **Database**: PostgreSQL 16 (`postgres:16-alpine`)
* **UI / Views**: Odoo 19 XML (`<list>`, `<form>`, `<search>`)
* **Infrastructure**: Docker & Docker Compose

## Architecture

```text
peopleflow-odoo/
├── addons/
│   └── peopleflow_employee/
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── data/
│       │   ├── employee_sequence.xml
│       │   └── employee_backfill.xml
│       ├── models/
│       │   ├── __init__.py
│       │   └── employee.py
│       ├── security/
│       │   ├── peopleflow_security.xml
│       │   └── ir.model.access.csv
│       ├── tests/
│       │   ├── __init__.py
│       │   └── test_employee.py
│       └── views/
│           ├── employee_views.xml
│           └── peopleflow_menus.xml
├── config/
│   └── odoo.conf
├── docs/
│   ├── USER_GUIDE.md
│   ├── DEVELOPER_GUIDE.md
│   ├── SECURITY.md
│   └── TESTING.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Requirements & Docker Setup

* Docker Desktop & Docker Compose v2+
* Git

1. Copy `.env.example` to `.env` and adjust credentials if needed:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Start PostgreSQL and Odoo 19:
   ```powershell
   docker compose up -d
   ```
3. Open **http://localhost:8069** in your browser and create/select your database (e.g., `peopleflow_db`).

## Addon Installation & Upgrade

```powershell
# Install (first time)
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd -d peopleflow_db -i peopleflow_employee --stop-after-init
docker compose start odoo

# Upgrade (after code changes)
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd -d peopleflow_db -u peopleflow_employee --stop-after-init
docker compose start odoo
```

## Testing Instructions

Run the automated Odoo test suite against the test database:

```powershell
docker compose stop odoo
docker compose run --rm -T odoo odoo --db_host=db --db_user=odoo --db_password=peopleflow_dev_pwd --http-port=8070 -d peopleflow_db -u peopleflow_employee --test-enable --test-tags /peopleflow_employee --stop-after-init --log-level=test
docker compose start odoo
```

## Documentation

* [User Guide](docs/USER_GUIDE.md)
* [Developer Guide](docs/DEVELOPER_GUIDE.md)
* [Security Model](docs/SECURITY.md)
* [Testing Guide](docs/TESTING.md)

## Screenshots

*(Add screenshots of the PeopleFlow Employee List, Form, Search Filters, and Departments views here after capturing from `http://localhost:8069`.)*
