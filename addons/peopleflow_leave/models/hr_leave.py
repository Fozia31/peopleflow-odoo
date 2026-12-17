from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    employee_code = fields.Char(
        string='Employee Code',
        related='employee_id.employee_code',
        store=True,
        readonly=True,
        index=True,
    )
    job_id = fields.Many2one(
        'hr.job',
        string='Job Position',
        related='employee_id.job_id',
        store=True,
        readonly=True,
    )
    manager_id = fields.Many2one(
        'hr.employee',
        string='Manager',
        related='employee_id.parent_id',
        store=True,
        readonly=True,
    )
    rejection_reason = fields.Text(
        string='Rejection Reason',
        tracking=True,
        help='Reason provided by the manager or HR when refusing this leave request.',
    )

    @api.constrains('date_from', 'date_to', 'request_date_from', 'request_date_to')
    def _check_peopleflow_date_range(self):
        for leave in self:
            if leave.date_from and leave.date_to and leave.date_to < leave.date_from:
                raise ValidationError(_('Leave end date/time cannot be earlier than the start date/time.'))
            if (
                leave.request_date_from
                and leave.request_date_to
                and leave.request_date_to < leave.request_date_from
            ):
                raise ValidationError(_('Requested end date cannot be earlier than requested start date.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            req_from = vals.get('request_date_from')
            req_to = vals.get('request_date_to')
            if req_from and req_to and req_to < req_from:
                raise ValidationError(_('Requested end date cannot be earlier than requested start date.'))
            dt_from = vals.get('date_from')
            dt_to = vals.get('date_to')
            if dt_from and dt_to and dt_to < dt_from:
                raise ValidationError(_('Leave end date/time cannot be earlier than the start date/time.'))
        leaves = super().create(vals_list)
        for leave in leaves:
            if leave.state == 'confirm':
                leave.message_post(
                    body=_(
                        'New %(type)s request submitted for %(emp)s (%(days)s day(s)).',
                        type=leave.holiday_status_id.name,
                        emp=leave.employee_id.name,
                        days=leave.number_of_days,
                    )
                )
        return leaves

    def action_approve(self, check_state=True):
        res = super().action_approve(check_state=check_state)
        for leave in self:
            if leave.state == 'validate1':
                leave.message_post(
                    body=_('Manager approved by %(user)s. Pending HR approval.', user=self.env.user.name)
                )
            elif leave.state == 'validate':
                leave.message_post(
                    body=_('Leave request fully approved by %(user)s.', user=self.env.user.name)
                )
        return res

    def action_refuse(self):
        res = super().action_refuse()
        for leave in self:
            reason_suffix = (
                _(' Reason: %(reason)s', reason=leave.rejection_reason)
                if leave.rejection_reason
                else ''
            )
            leave.message_post(
                body=_('Leave request refused by %(user)s.%(reason)s', user=self.env.user.name, reason=reason_suffix)
            )
        return res

    def _force_cancel(self, reason=None, msg_subtype='mail.mt_comment', notify_responsibles=True):
        res = super()._force_cancel(
            reason=reason,
            msg_subtype=msg_subtype,
            notify_responsibles=notify_responsibles,
        )
        for leave in self:
            if leave.state == 'cancel':
                leave.message_post(
                    body=_('Leave request cancelled by %(user)s.', user=self.env.user.name)
                )
        return res

    def unlink(self):
        """Restrict hard deletion of leave requests to Leave Managers."""
        if not self.env.is_superuser() and not self.env.user.has_group(
            'peopleflow_leave.group_peopleflow_leave_manager'
        ):
            raise AccessError(_('Only PeopleFlow Leave Managers can delete leave requests.'))
        return super().unlink()
