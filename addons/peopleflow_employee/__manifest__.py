{
    'name': 'PeopleFlow Employee Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Enhanced employee management for PeopleFlow',
    'description': """
        PeopleFlow Employee Management

        Extends Odoo's native HR employee
        functionality with additional features.
    """,
    'depends': ['hr'],
    'data': [
        'data/employee_sequence.xml',
        'views/employee_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
