{
    'name': 'PeopleFlow Recruitment Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Job vacancies, pipeline, interviews, evaluations, OWL dashboard, website jobs, and hiring for PeopleFlow',
    'description': """
        PeopleFlow Recruitment Management

        Extends Odoo's native Recruitment (hr_recruitment) and Website Jobs
        (website_hr_recruitment) with structured vacancies, 9-stage pipeline,
        interview scheduling, scorecards, email templates, OWL dashboard,
        role-based security, and controlled employee onboarding.
    """,
    'author': 'PeopleFlow',
    'depends': [
        'peopleflow_employee',
        'peopleflow_attendance',
        'peopleflow_leave',
        'hr',
        'hr_recruitment',
        'website_hr_recruitment',
        'calendar',
    ],
    'data': [
        'security/peopleflow_recruitment_security.xml',
        'security/ir.model.access.csv',
        'data/recruitment_stage_data.xml',
        'data/recruitment_mail_templates.xml',
        'views/hr_job_views.xml',
        'views/recruitment_interview_views.xml',
        'views/recruitment_evaluation_views.xml',
        'views/hr_applicant_views.xml',
        'views/recruitment_dashboard_views.xml',
        'views/recruitment_reports.xml',
        'views/peopleflow_recruitment_menus.xml',
        'views/landing_page_templates.xml',
        'views/careers_templates.xml',
        'views/login_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'peopleflow_recruitment/static/src/components/dashboard/recruitment_dashboard.scss',
            'peopleflow_recruitment/static/src/components/dashboard/recruitment_dashboard.js',
            'peopleflow_recruitment/static/src/components/dashboard/recruitment_dashboard.xml',
        ],
        'web.assets_frontend': [
            'peopleflow_recruitment/static/src/scss/peopleflow_landing.scss',
            'peopleflow_recruitment/static/src/js/peopleflow_landing.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
