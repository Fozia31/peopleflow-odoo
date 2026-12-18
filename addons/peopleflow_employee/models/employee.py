from datetime import timedelta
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

    @api.model
    def get_employees_directory_data(
        self,
        search='',
        department_id=False,
        job_id=False,
        status='active',
        joining_range='all',
        limit=12,
        offset=0,
    ):
        """Return real employee statistics, filter options, and paginated directory rows."""
        Employee = self.env['hr.employee'].with_context(active_test=False)
        today = fields.Date.context_today(self)
        thirty_days_ago = today - timedelta(days=30)

        total_count = Employee.search_count([])
        active_count = Employee.search_count([('active', '=', True)])
        inactive_count = Employee.search_count([('active', '=', False)])
        recently_joined_count = Employee.search_count([
            ('active', '=', True),
            '|',
            ('joining_date', '>=', thirty_days_ago),
            '&',
            ('joining_date', '=', False),
            ('create_date', '>=', fields.Datetime.to_string(fields.Datetime.now() - timedelta(days=30))),
        ])

        domain = []
        if status == 'active':
            domain.append(('active', '=', True))
        elif status == 'inactive':
            domain.append(('active', '=', False))

        q = (search or '').strip()
        if q:
            domain.extend(['|', '|', ('name', 'ilike', q), ('employee_code', 'ilike', q), ('work_email', 'ilike', q)])

        if department_id:
            domain.append(('department_id', '=', int(department_id)))
        if job_id:
            domain.append(('job_id', '=', int(job_id)))

        if joining_range == 'last_30_days':
            domain.append(('joining_date', '>=', thirty_days_ago))
        elif joining_range == 'this_year':
            domain.append(('joining_date', '>=', today.replace(month=1, day=1)))
        elif joining_range == 'last_year':
            last_year_start = today.replace(year=today.year - 1, month=1, day=1)
            last_year_end = today.replace(year=today.year - 1, month=12, day=31)
            domain.extend([('joining_date', '>=', last_year_start), ('joining_date', '<=', last_year_end)])

        total_filtered = Employee.search_count(domain)
        records = Employee.search(
            domain,
            limit=max(1, min(int(limit or 12), 100)),
            offset=max(0, int(offset or 0)),
            order='name asc, id asc',
        )

        rows = []
        for emp in records:
            parts = [p for p in (emp.name or '').split() if p]
            initials = ''.join(p[0].upper() for p in parts[:2]) or 'PF'
            rows.append({
                'id': emp.id,
                'name': emp.name or '',
                'employee_code': emp.employee_code or '',
                'initials': initials,
                'has_image': bool(emp.image_128),
                'department': emp.department_id.name or '',
                'job': emp.job_id.name or emp.job_title or '',
                'work_email': emp.work_email or '',
                'work_phone': emp.work_phone or emp.mobile_phone or '',
                'joining_date': fields.Date.to_string(emp.joining_date) if emp.joining_date else '',
                'active': bool(emp.active),
            })

        departments = [
            {'id': d.id, 'name': d.name}
            for d in self.env['hr.department'].search([], order='name asc')
        ]
        jobs = [
            {'id': j.id, 'name': j.name}
            for j in self.env['hr.job'].search([], order='name asc')
        ]

        return {
            'stats': {
                'total': total_count,
                'active': active_count,
                'inactive': inactive_count,
                'recently_joined': recently_joined_count,
            },
            'permissions': {
                'can_create': self.env['hr.employee'].has_access('create'),
                'can_write': self.env['hr.employee'].has_access('write'),
            },
            'departments': departments,
            'jobs': jobs,
            'total_filtered': total_filtered,
            'employees': rows,
        }


class Department(models.Model):
    _inherit = 'hr.department'

    @api.model
    def get_departments_directory_data(
        self,
        search='',
        status='active',
        limit=12,
        offset=0,
    ):
        """Return real department statistics, filterable rows, and ACL flags."""
        DepartmentModel = self.env['hr.department'].with_context(active_test=False)
        total_count = DepartmentModel.search_count([])
        active_count = DepartmentModel.search_count([('active', '=', True)])
        inactive_count = DepartmentModel.search_count([('active', '=', False)])
        assigned_employees = self.env['hr.employee'].search_count([('department_id', '!=', False)])

        domain = []
        if status == 'active':
            domain.append(('active', '=', True))
        elif status == 'inactive':
            domain.append(('active', '=', False))

        q = (search or '').strip()
        if q:
            domain.extend(['|', ('name', 'ilike', q), ('manager_id.name', 'ilike', q)])

        total_filtered = DepartmentModel.search_count(domain)
        records = DepartmentModel.search(
            domain,
            limit=max(1, min(int(limit or 12), 100)),
            offset=max(0, int(offset or 0)),
            order='name asc, id asc',
        )

        rows = []
        for dept in records:
            rows.append({
                'id': dept.id,
                'name': dept.name or '',
                'complete_name': dept.complete_name or dept.name or '',
                'parent_name': dept.parent_id.name or '',
                'manager_name': dept.manager_id.name or '',
                'employee_count': dept.total_employee,
                'active': bool(dept.active),
            })

        return {
            'stats': {
                'total': total_count,
                'active': active_count,
                'inactive': inactive_count,
                'assigned_employees': assigned_employees,
            },
            'permissions': {
                'can_create': self.env['hr.department'].has_access('create'),
                'can_write': self.env['hr.department'].has_access('write'),
            },
            'total_filtered': total_filtered,
            'departments': rows,
        }


class Job(models.Model):
    _inherit = 'hr.job'

    @api.model
    def get_jobs_directory_data(
        self,
        search='',
        department_id=False,
        status='active',
        limit=12,
        offset=0,
    ):
        """Return real job position statistics, filterable rows, and ACL flags."""
        JobModel = self.env['hr.job'].with_context(active_test=False)
        total_count = JobModel.search_count([])
        active_jobs = JobModel.search([('active', '=', True)])
        active_count = len(active_jobs)
        total_employees = sum(active_jobs.mapped('no_of_employee'))
        open_targets = sum(active_jobs.mapped('no_of_recruitment'))

        domain = []
        if status == 'active':
            domain.append(('active', '=', True))
        elif status == 'inactive':
            domain.append(('active', '=', False))

        q = (search or '').strip()
        if q:
            domain.extend(['|', ('name', 'ilike', q), ('department_id.name', 'ilike', q)])

        if department_id:
            domain.append(('department_id', '=', int(department_id)))

        total_filtered = JobModel.search_count(domain)
        records = JobModel.search(
            domain,
            limit=max(1, min(int(limit or 12), 100)),
            offset=max(0, int(offset or 0)),
            order='name asc, id asc',
        )

        rows = []
        for job in records:
            rows.append({
                'id': job.id,
                'name': job.name or '',
                'department': job.department_id.name or '',
                'employee_count': job.no_of_employee,
                'no_of_recruitment': job.no_of_recruitment,
                'expected_employees': job.expected_employees,
                'active': bool(job.active),
            })

        departments = [
            {'id': d.id, 'name': d.name}
            for d in self.env['hr.department'].search([], order='name asc')
        ]

        return {
            'stats': {
                'total': total_count,
                'active': active_count,
                'total_employees': total_employees,
                'open_targets': open_targets,
            },
            'permissions': {
                'can_create': self.env['hr.job'].has_access('create'),
                'can_write': self.env['hr.job'].has_access('write'),
            },
            'departments': departments,
            'total_filtered': total_filtered,
            'jobs': rows,
        }
