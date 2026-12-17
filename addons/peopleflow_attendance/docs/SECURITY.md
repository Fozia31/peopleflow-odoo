# PeopleFlow Attendance — Security Model

| Group | XML ID | Capabilities |
| :--- | :--- | :--- |
| **PeopleFlow Attendance Employee** | `group_peopleflow_attendance_employee` | Check in/out for self; read own `hr.attendance` history only; cannot modify timestamps or view others. |
| **PeopleFlow Attendance Officer** | `group_peopleflow_attendance_officer` | View and correct all attendance records; cannot delete records or edit attendance rules. |
| **PeopleFlow Attendance Manager** | `group_peopleflow_attendance_manager` | Full CRUD on attendance records, attendance rules, and settings. |
