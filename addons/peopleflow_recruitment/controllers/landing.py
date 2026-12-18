from odoo import http
from odoo.http import request


class PeopleFlowLandingController(http.Controller):
    @http.route(['/', '/peopleflow'], type='http', auth='public', website=True, sitemap=True)
    def peopleflow_home(self, **kwargs):
        return request.render('peopleflow_recruitment.landing_page', {})

    @http.route('/peopleflow/start', type='http', auth='public', website=True, sitemap=False)
    def peopleflow_start(self, **kwargs):
        """Route unauthenticated visitors to login, and authorized users to PeopleFlow Dashboard."""
        if not request.session.uid or request.env.user._is_public():
            return request.redirect('/web/login?redirect=/peopleflow/start')

        if request.env.user.has_group('peopleflow_employee.group_peopleflow_employee'):
            action = request.env.ref(
                'peopleflow_employee.action_peopleflow_executive_dashboard',
                raise_if_not_found=False,
            )
            if action:
                return request.redirect(f'/odoo/action-{action.id}')
        return request.redirect('/odoo')
