from odoo import http
from odoo.http import request


class PeopleFlowLandingController(http.Controller):
    @http.route(['/', '/peopleflow'], type='http', auth='public', website=True, sitemap=True)
    def peopleflow_home(self, **kwargs):
        return request.render('peopleflow_recruitment.landing_page', {})
