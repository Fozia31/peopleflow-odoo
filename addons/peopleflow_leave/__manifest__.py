{
    'name': 'PeopleFlow Leave Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Leave requests, multi-level approvals, balances, OWL dashboard, and reporting for PeopleFlow',
    'description': """
        PeopleFlow Leave Management

        Extends Odoo's native Time Off (hr_holidays) functionality with
        PeopleFlow employee and attendance integration, configurable leave types,
        multi-tier security, OWL dashboard, and comprehensive reporting.
    """,
    'author': 'PeopleFlow',
    'depends': ['peopleflow_employee', 'peopleflow_attendance', 'hr', 'hr_holidays'],
    'data': [
        'security/peopleflow_leave_security.xml',
        'security/ir.model.access.csv',
        'data/leave_type_data.xml',
        'views/hr_leave_views.xml',
        'views/leave_dashboard_views.xml',
        'views/leave_reports.xml',
        'views/peopleflow_leave_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'peopleflow_leave/static/src/components/dashboard/leave_dashboard.scss',
            'peopleflow_leave/static/src/components/dashboard/leave_dashboard.js',
            'peopleflow_leave/static/src/components/dashboard/leave_dashboard.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
