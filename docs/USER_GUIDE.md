# PeopleFlow User Guide

## 1. Navigating PeopleFlow
Open the app switcher and select **PeopleFlow** to access:
* **Employees**: Employee directory, profiles, and lifecycle actions.
* **Departments**: Organizational department hierarchy, managers, and headcount.
* **Job Positions**: Job titles, descriptions, department links, and assigned employees.

## 2. Creating an Employee
1. Go to **PeopleFlow → Employees → New**.
2. Enter the **Employee Name** (required).
3. Fill in **Work Email**, **Work Phone**, **Department**, **Job Position**, **Manager**, and **Joining Date**.
4. Click **Save** — `Employee Code` (e.g., `PF-0001`) is generated automatically and remains read-only.

## 3. Archiving & Reactivating Employees
* **Archive**: Open an employee (or select in the list) → **Action → Archive**. Archived employees are hidden from default views.
* **View Archived / Active**: Use the **Filters** dropdown in the search bar (**Active** / **Archived**).
* **Reactivate**: Open an archived employee → **Action → Unarchive**. Their original `Employee Code` is preserved.

## 4. Importing & Exporting Employees (CSV / XLSX)
* **Export**: Select employees in the list view → **Action → Export**.
* **Import**: Go to **PeopleFlow → Employees → Gear Icon → Import records**.
  * **Required column**: `name` (Employee Name).
  * **Recommended columns**: `employee_code` (leave blank to auto-generate), `work_email`, `work_phone`, `department_id`, `job_id`, `parent_id`, `joining_date`.
