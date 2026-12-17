# PeopleFlow Attendance Management (`peopleflow_attendance`)

Extends Odoo 19 Community `hr_attendance` and `peopleflow_employee` with:
* Self-service and manager Check-In / Check-Out with duplicate and invalid-transition guards
* Native Odoo Attendance Dashboard (`Total`, `Checked In`, `Present`, `Absent`, `Late`, `Incomplete`, `Today's Summary`)
* Working schedule integration via `resource.calendar`
* Configurable grace periods & early departure tolerance (`peopleflow.attendance.rule`)
* Role-based security (`PeopleFlow Attendance Employee`, `Officer`, `Manager`)
* Daily, Weekly, Monthly, Employee, Department, Late Arrival, and Early Departure reports

## Documentation
* [User Guide](docs/USER_GUIDE.md)
* [Developer Guide](docs/DEVELOPER_GUIDE.md)
* [Security Model](docs/SECURITY.md)
* [Testing Guide](docs/TESTING.md)
