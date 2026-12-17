from odoo import _, models
from odoo.exceptions import AccessError, UserError


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    def _check_self_service_attendance_access(self):
        self.ensure_one()
        is_officer = self.env.user.has_group(
            'peopleflow_attendance.group_peopleflow_attendance_officer'
        )
        if not is_officer and self.user_id != self.env.user:
            raise AccessError(_('You can only check in or check out for your own employee profile.'))

    def action_peopleflow_check_in(self):
        """Record an employee check-in while preventing duplicate active check-ins."""
        self.ensure_one()
        self._check_self_service_attendance_access()
        if self.sudo().attendance_state == 'checked_in':
            raise UserError(_('%(name)s is already checked in.', name=self.name))
        return self.sudo()._attendance_action_change()

    def action_peopleflow_check_out(self):
        """Record an employee check-out while requiring an active check-in."""
        self.ensure_one()
        self._check_self_service_attendance_access()
        if self.sudo().attendance_state != 'checked_in':
            raise UserError(_(
                '%(name)s cannot check out without an active check-in.',
                name=self.name,
            ))
        return self.sudo()._attendance_action_change()
