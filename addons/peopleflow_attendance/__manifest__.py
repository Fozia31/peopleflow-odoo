{
    'name': 'PeopleFlow Attendance Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Attendance tracking, schedules, late/early rules, dashboard, and reporting for PeopleFlow',
    'description': """
        PeopleFlow Attendance Management

        Extends Odoo's native HR Attendance and Resource Calendar functionality
        with PeopleFlow employee integration, configurable grace periods,
        late/early detection, attendance dashboard, role-based security, and reports.
    """,
    'author': 'PeopleFlow',
    'depends': ['peopleflow_employee', 'hr', 'hr_attendance'],
    'data': [
        'security/peopleflow_attendance_security.xml',
        'security/ir.model.access.csv',
        'data/attendance_rule_data.xml',
        'views/hr_attendance_views.xml',
        'views/attendance_rule_views.xml',
        'views/attendance_dashboard_views.xml',
        'views/attendance_reports.xml',
        'views/peopleflow_attendance_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'peopleflow_attendance/static/src/components/dashboard/attendance_dashboard.scss',
            'peopleflow_attendance/static/src/components/dashboard/attendance_dashboard.js',
            'peopleflow_attendance/static/src/components/dashboard/attendance_dashboard.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
