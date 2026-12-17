import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
PHONE_ALLOWED_RE = re.compile(r'^[+\d\s().-]+$')


class Employee(models.Model):
    _inherit = 'hr.employee'

    employee_code = fields.Char(
        string='Employee Code',
        copy=False,
        index=True,
        tracking=True,
        help='Unique PeopleFlow identifier (auto-generated as PF-XXXX if omitted).',
    )
    joining_date = fields.Date(
        string='Joining Date',
        tracking=True,
        help='Date on which the employee officially joined the organization.',
    )

    # Enable chatter tracking on employee lifecycle status
    active = fields.Boolean(tracking=True)

    _employee_code_uniq = models.Constraint(
        'unique (employee_code)',
        'The Employee Code must be unique. This code is already assigned to another employee.',
    )

    def _next_unique_employee_code(self):
        """Return the next unused code from the peopleflow.employee sequence."""
        sequence = self.env['ir.sequence']
        while True:
            code = sequence.next_by_code('peopleflow.employee')
            if not code:
                raise UserError(_(
                    "Employee sequence 'peopleflow.employee' is missing or inactive. "
                    "Please check Settings > Technical > Sequences."
                ))
            exists = self.sudo().with_context(active_test=False).search_count([
                ('employee_code', '=', code),
            ])
            if not exists:
                return code

    @api.model_create_multi
    def create(self, vals_list):
        """Assign an automatic employee code when one is not explicitly provided."""
        for vals in vals_list:
            raw_code = vals.get('employee_code')
            cleaned = raw_code.strip() if isinstance(raw_code, str) else raw_code
            if not cleaned:
                vals['employee_code'] = self._next_unique_employee_code()
            elif isinstance(raw_code, str):
                vals['employee_code'] = cleaned
        return super().create(vals_list)

    def write(self, vals):
        """Normalize empty string employee codes to False and validate dept/job."""
        if 'employee_code' in vals and isinstance(vals['employee_code'], str):
            vals = dict(vals)
            vals['employee_code'] = vals['employee_code'].strip() or False
        res = super().write(vals)
        if 'department_id' in vals or 'job_id' in vals:
            self._check_department_job_consistency()
        return res

    @api.model
    def action_assign_missing_employee_codes(self):
        """Idempotently assign codes to existing employees missing an employee_code."""
        employees = self.with_context(active_test=False).search(
            ['|', ('employee_code', '=', False), ('employee_code', '=', '')],
            order='id asc',
        )
        for employee in employees:
            employee.write({'employee_code': self._next_unique_employee_code()})
        return len(employees)

    @api.constrains('name')
    def _check_employee_name(self):
        for employee in self:
            if not (employee.name or '').strip():
                raise ValidationError(_('Employee Name is required and cannot be blank.'))

    @api.constrains('work_email', 'private_email')
    def _check_email_format(self):
        for employee in self:
            for field_label, value in (
                (_('Work Email'), employee.work_email),
                (_('Private Email'), employee.private_email),
            ):
                if value and not EMAIL_RE.match(value.strip()):
                    raise ValidationError(_(
                        '%(field)s "%(value)s" is not a valid email address.',
                        field=field_label,
                        value=value,
                    ))

    @api.constrains('work_phone', 'mobile_phone', 'private_phone', 'emergency_phone')
    def _check_phone_format(self):
        for employee in self:
            for field_label, value in (
                (_('Work Phone'), employee.work_phone),
                (_('Work Mobile'), employee.mobile_phone),
                (_('Private Phone'), employee.private_phone),
                (_('Emergency Phone'), employee.emergency_phone),
            ):
                if not value:
                    continue
                cleaned = value.strip()
                digits = re.sub(r'\D', '', cleaned)
                if not PHONE_ALLOWED_RE.match(cleaned) or not (7 <= len(digits) <= 15):
                    raise ValidationError(_(
                        '%(field)s "%(value)s" must be a valid phone number (7 to 15 digits; '
                        'international prefixes and separators like +, -, spaces, or parentheses are allowed).',
                        field=field_label,
                        value=value,
                    ))

    @api.constrains('parent_id')
    def _check_manager_hierarchy(self):
        for employee in self:
            if not employee.parent_id:
                continue
            if employee.parent_id == employee:
                raise ValidationError(_('An employee cannot be their own manager.'))
            visited = {employee.id}
            manager = employee.parent_id
            while manager:
                if manager.id in visited:
                    raise ValidationError(_(
                        'Circular manager hierarchy detected for "%(name)s". '
                        'An employee cannot report to one of their own subordinates.',
                        name=employee.name,
                    ))
                visited.add(manager.id)
                manager = manager.parent_id

    @api.constrains('department_id', 'job_id')
    def _check_department_job_consistency(self):
        for employee in self:
            if (
                employee.job_id
                and employee.job_id.department_id
                and employee.department_id
                and employee.job_id.department_id != employee.department_id
            ):
                raise ValidationError(_(
                    'Job Position "%(job)s" belongs to department "%(job_dept)s", '
                    'which does not match employee department "%(emp_dept)s".',
                    job=employee.job_id.name,
                    job_dept=employee.job_id.department_id.name,
                    emp_dept=employee.department_id.name,
                ))
