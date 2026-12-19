import base64
import os
import re

from odoo import _, fields, http
from odoo.addons.website_hr_recruitment.controllers.main import WebsiteHrRecruitment
from odoo.exceptions import ValidationError
from odoo.http import request
from odoo.tools import html2plaintext

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
ALLOWED_CV_EXTS = {'.pdf', '.doc', '.docx'}
MAX_CV_BYTES = 5 * 1024 * 1024  # 5 MB

EMPLOYMENT_TYPE_LABELS = {
    'full_time': 'Full-Time',
    'part_time': 'Part-Time',
    'contract': 'Contract',
    'internship': 'Internship',
}


class PeopleFlowCareersController(WebsiteHrRecruitment):

    def _can_preview_unpublished(self):
        return request.env.user.has_group('website.group_website_designer')

    def _format_job_card(self, job):
        plain_desc = html2plaintext(job.description or '').strip()
        short_desc = (plain_desc[:165] + '...') if len(plain_desc) > 165 else plain_desc
        loc = job.address_id.city or job.address_id.name or ''
        today = fields.Date.context_today(request.env['hr.job'])
        is_expired = bool(job.recruitment_deadline and job.recruitment_deadline < today)
        return {
            'id': job.id,
            'name': job.name,
            'department': job.department_id.name or '',
            'location': loc,
            'employment_type': EMPLOYMENT_TYPE_LABELS.get(job.employment_type, ''),
            'experience_years': job.experience_years or 0,
            'published_date': job.create_date.strftime('%b %d, %Y') if job.create_date else '',
            'deadline': job.recruitment_deadline.strftime('%b %d, %Y') if job.recruitment_deadline else '',
            'is_expired': is_expired,
            'is_published': bool(job.is_published),
            'short_desc': short_desc,
            'skills': [s.strip() for s in (job.required_skills or '').replace('\n', ',').split(',') if s.strip()][:5],
            'detail_url': f'/jobs/detail/{job.id}',
            'apply_url': f'/jobs/apply/{job.id}',
        }

    @http.route([
        '/jobs',
        '/jobs/page/<int:page>',
    ], type='http', auth='public', website=True, sitemap=True)
    def jobs(self, page=1, search='', department='', employment_type='', location='', sort='newest', **kwargs):
        Job = request.env['hr.job'].sudo()
        base_domain = [('active', '=', True)]
        if not self._can_preview_unpublished():
            base_domain.append(('is_published', '=', True))

        all_published = Job.search(base_domain)
        departments = sorted(
            {j.department_id for j in all_published if j.department_id},
            key=lambda d: d.name,
        )
        locations = sorted({
            (j.address_id.city or j.address_id.name)
            for j in all_published
            if j.address_id and (j.address_id.city or j.address_id.name)
        })

        domain = list(base_domain)
        q = (search or '').strip()
        if q:
            domain.extend(['|', '|', ('name', 'ilike', q), ('required_skills', 'ilike', q), ('description', 'ilike', q)])
        if department:
            try:
                domain.append(('department_id', '=', int(department)))
            except ValueError:
                pass
        if employment_type and employment_type in EMPLOYMENT_TYPE_LABELS:
            domain.append(('employment_type', '=', employment_type))
        if location:
            domain.extend(['|', ('address_id.city', 'ilike', location), ('address_id.name', 'ilike', location)])

        order = 'name asc, id asc' if sort == 'title' else 'create_date desc, id desc'
        matched_jobs = Job.search(domain, order=order)

        return request.render('peopleflow_recruitment.careers_list_page', {
            'jobs': [self._format_job_card(j) for j in matched_jobs],
            'total_open': len(all_published),
            'filtered_count': len(matched_jobs),
            'departments': [{'id': d.id, 'name': d.name} for d in departments],
            'locations': locations,
            'employment_types': list(EMPLOYMENT_TYPE_LABELS.items()),
            'filters': {
                'search': q,
                'department': str(department or ''),
                'employment_type': employment_type or '',
                'location': location or '',
                'sort': sort or 'newest',
            },
            'has_filters': bool(q or department or employment_type or location),
        })

    @http.route([
        '/jobs/detail/<model("hr.job"):job>',
        '/jobs/<model("hr.job"):job>',
    ], type='http', auth='public', website=True, sitemap=True)
    def jobs_detail(self, job, **kwargs):
        job_sudo = job.sudo()
        if not job_sudo.exists() or not job_sudo.active:
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)
        if not job_sudo.is_published and not self._can_preview_unpublished():
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)

        today = fields.Date.context_today(request.env['hr.job'])
        is_expired = bool(job_sudo.recruitment_deadline and job_sudo.recruitment_deadline < today)
        skills_list = [
            s.strip()
            for s in (job_sudo.required_skills or '').replace('\n', ',').split(',')
            if s.strip()
        ]
        return request.render('peopleflow_recruitment.careers_detail_page', {
            'job': job_sudo,
            'employment_type_label': EMPLOYMENT_TYPE_LABELS.get(job_sudo.employment_type, ''),
            'location_label': job_sudo.address_id.city or job_sudo.address_id.name or '',
            'deadline_str': job_sudo.recruitment_deadline.strftime('%B %d, %Y') if job_sudo.recruitment_deadline else '',
            'published_str': job_sudo.create_date.strftime('%B %d, %Y') if job_sudo.create_date else '',
            'skills_list': skills_list,
            'is_expired': is_expired,
        })

    @http.route('/jobs/apply/<model("hr.job"):job>', type='http', auth='public', website=True, sitemap=True)
    def jobs_apply(self, job, **kwargs):
        job_sudo = job.sudo()
        if not job_sudo.exists() or not job_sudo.active:
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)
        if not job_sudo.is_published and not self._can_preview_unpublished():
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)

        today = fields.Date.context_today(request.env['hr.job'])
        is_expired = bool(job_sudo.recruitment_deadline and job_sudo.recruitment_deadline < today)
        return request.render('peopleflow_recruitment.careers_apply_page', {
            'job': job_sudo,
            'employment_type_label': EMPLOYMENT_TYPE_LABELS.get(job_sudo.employment_type, ''),
            'location_label': job_sudo.address_id.city or job_sudo.address_id.name or '',
            'is_expired': is_expired,
            'error_msg': False,
            'form_vals': {},
        })

    @http.route('/jobs/submit/<int:job_id>', type='http', auth='public', website=True, methods=['POST'], csrf=True)
    def jobs_submit(self, job_id, **post):
        Job = request.env['hr.job'].sudo()
        job_sudo = Job.browse(job_id)
        if not job_sudo.exists() or not job_sudo.active:
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)
        if not job_sudo.is_published and not self._can_preview_unpublished():
            return request.render('peopleflow_recruitment.careers_not_found', {}, status=404)

        today = fields.Date.context_today(request.env['hr.job'])
        is_expired = bool(job_sudo.recruitment_deadline and job_sudo.recruitment_deadline < today)
        if is_expired:
            return request.render('peopleflow_recruitment.careers_apply_page', {
                'job': job_sudo,
                'employment_type_label': EMPLOYMENT_TYPE_LABELS.get(job_sudo.employment_type, ''),
                'location_label': job_sudo.address_id.city or job_sudo.address_id.name or '',
                'is_expired': True,
                'error_msg': _('Applications for this vacancy have closed.'),
                'form_vals': post,
            })

        partner_name = (post.get('partner_name') or '').strip()
        email_from = (post.get('email_from') or '').strip()
        partner_phone = (post.get('partner_phone') or '').strip()
        work_experience = (post.get('work_experience') or '').strip()
        skills = (post.get('skills') or '').strip()
        education = (post.get('education') or '').strip()
        linkedin_profile = (post.get('linkedin_profile') or '').strip()
        cover_letter = (post.get('cover_letter') or '').strip()
        consent = post.get('consent')

        def _render_error(msg):
            return request.render('peopleflow_recruitment.careers_apply_page', {
                'job': job_sudo,
                'employment_type_label': EMPLOYMENT_TYPE_LABELS.get(job_sudo.employment_type, ''),
                'location_label': job_sudo.address_id.city or job_sudo.address_id.name or '',
                'is_expired': False,
                'error_msg': msg,
                'form_vals': post,
            })

        if not partner_name or not email_from or not partner_phone:
            return _render_error(_('Please fill in all required personal information fields (Name, Email, and Phone).'))
        if not EMAIL_RE.match(email_from):
            return _render_error(_('Please enter a valid email address.'))
        if not consent:
            return _render_error(_('Please confirm the application consent checkbox before submitting.'))

        resume_file = request.httprequest.files.get('resume')
        resume_bytes = None
        resume_filename = None
        if resume_file and resume_file.filename:
            resume_filename = os.path.basename(resume_file.filename)
            _stem, ext = os.path.splitext(resume_filename.lower())
            if ext not in ALLOWED_CV_EXTS:
                return _render_error(_('Unsupported file type. Please upload a PDF, DOC, or DOCX resume.'))
            resume_bytes = resume_file.read()
            if len(resume_bytes) > MAX_CV_BYTES:
                return _render_error(_('Resume file exceeds the 5 MB size limit.'))

        new_stage = request.env.ref('peopleflow_recruitment.stage_new_application', raise_if_not_found=False)
        vals = {
            'partner_name': partner_name,
            'email_from': email_from,
            'partner_phone': partner_phone,
            'job_id': job_sudo.id,
            'department_id': job_sudo.department_id.id or False,
            'work_experience': work_experience or False,
            'skills': skills or False,
            'education': education or False,
            'linkedin_profile': linkedin_profile or False,
            'cover_letter': cover_letter or False,
            'application_date': today,
        }
        if new_stage:
            vals['stage_id'] = new_stage.id

        try:
            applicant = request.env['hr.applicant'].sudo().create(vals)
        except ValidationError as exc:
            return _render_error(str(exc))

        if resume_bytes and resume_filename:
            request.env['ir.attachment'].sudo().create({
                'name': resume_filename,
                'datas': base64.b64encode(resume_bytes),
                'res_model': 'hr.applicant',
                'res_id': applicant.id,
            })

        return request.render('peopleflow_recruitment.careers_success_page', {
            'job': job_sudo,
            'applicant': applicant,
        })
