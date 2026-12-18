{
    'name': 'PeopleFlow Employee Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Enhanced employee management for PeopleFlow',
    'description': """
        PeopleFlow Employee Management

        Extends Odoo's native HR employee, department, and job position
        functionality with automatic employee codes, strict validations,
        role-based security, and audit tracking.
    """,
    'author': 'PeopleFlow',
    'depends': ['hr'],
    'data': [
        'security/peopleflow_security.xml',
        'security/ir.model.access.csv',
        'data/employee_sequence.xml',
        'views/employee_views.xml',
        'views/executive_dashboard_views.xml',
        'views/peopleflow_menus.xml',
        'data/employee_backfill.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'peopleflow_employee/static/src/scss/peopleflow_design_system.scss',
            'peopleflow_employee/static/src/scss/peopleflow_employee.scss',
            'peopleflow_employee/static/src/components/sidebar/peopleflow_sidebar.scss',
            'peopleflow_employee/static/src/components/sidebar/peopleflow_sidebar.js',
            'peopleflow_employee/static/src/components/sidebar/peopleflow_sidebar.xml',
            'peopleflow_employee/static/src/components/executive_dashboard/executive_dashboard.js',
            'peopleflow_employee/static/src/components/executive_dashboard/executive_dashboard.xml',
            'peopleflow_employee/static/src/components/employees_directory/employees_directory.js',
            'peopleflow_employee/static/src/components/employees_directory/employees_directory.xml',
            'peopleflow_employee/static/src/components/departments_directory/departments_directory.js',
            'peopleflow_employee/static/src/components/departments_directory/departments_directory.xml',
            'peopleflow_employee/static/src/components/jobs_directory/jobs_directory.js',
            'peopleflow_employee/static/src/components/jobs_directory/jobs_directory.xml',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
