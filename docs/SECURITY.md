# PeopleFlow Security Architecture

## User Groups (`security/peopleflow_security.xml`)

| Group | XML ID | Implies | Capabilities |
| :--- | :--- | :--- | :--- |
| **PeopleFlow Employee** | `group_peopleflow_employee` | `base.group_user` | Read-only access to **own** `hr.employee` record (`[('user_id', '=', user.id)]`), plus read-only access to departments and job positions. |
| **PeopleFlow HR Officer** | `group_peopleflow_hr_officer` | `group_peopleflow_employee`, `hr.group_hr_user` | Create, read, and update employees, departments, and job positions. **Cannot delete** employee records (use Archive) and cannot manage HR Manager configuration. |
| **PeopleFlow HR Manager** | `group_peopleflow_hr_manager` | `group_peopleflow_hr_officer`, `hr.group_hr_manager` | Full CRUD access on employees, departments, job positions, and HR configuration. |

## Enforcement Layers
1. **Model ACLs (`security/ir.model.access.csv`)**: Enforces CRUD permissions per model and group.
2. **Record Rules (`ir.rule`)**: Enforces row-level isolation so standard employees cannot read other employees' `hr.employee` records.
3. **Field-Level Security**: Sensitive native fields (`emergency_contact`, `emergency_phone`, `private_email`, `private_phone`, `contract_date_start`) remain restricted to `hr.group_hr_user` / `hr.group_hr_manager` at the ORM level.
