from datetime import datetime, time, timedelta

from odoo import api, fields, models


class LeaveDashboard(models.TransientModel):
    _name = 'peopleflow.leave.dashboard'
    _description = 'PeopleFlow Leave Dashboard'

    name = fields.Char(default='Leave Overview', readonly=True)

    @api.model
    def get_dashboard_data(self, date_range='month', department_id=False):
        """Return live KPIs, leave type distribution, department stats, and recent requests."""
        Leave = self.env['hr.leave'].sudo()
        Allocation = self.env['hr.leave.allocation'].sudo()
        Department = self.env['hr.department'].sudo()
        Employee = self.env['hr.employee'].sudo()

        today = fields.Date.context_today(self)
        today_start = datetime.combine(today, time.min)
        today_end = datetime.combine(today, time.max)
        upcoming_end = datetime.combine(today + timedelta(days=30), time.max)

        is_officer = self.env.user.has_group('peopleflow_leave.group_peopleflow_leave_officer')
        is_dept_mgr = self.env.user.has_group('peopleflow_leave.group_peopleflow_leave_department_manager')

        if is_officer:
            base_domain = []
        elif is_dept_mgr:
            base_domain = [
                '|', '|',
                ('employee_id.user_id', '=', self.env.uid),
                ('employee_id.parent_id.user_id', '=', self.env.uid),
                ('employee_id.leave_manager_id', '=', self.env.uid),
            ]
        else:
            base_domain = [('employee_id.user_id', '=', self.env.uid)]

        if department_id and (is_officer or is_dept_mgr):
            base_domain.append(('department_id', '=', int(department_id)))
        if date_range == 'week':
            week_start = datetime.combine(today - timedelta(days=today.weekday()), time.min)
            base_domain.append(('date_from', '>=', week_start))
        elif date_range == 'year':
            year_start = datetime.combine(today.replace(month=1, day=1), time.min)
            base_domain.append(('date_from', '>=', year_start))

        all_leaves = Leave.search(base_domain, order='date_from desc')
        pending = all_leaves.filtered(lambda l: l.state in ('confirm', 'validate1'))
        approved = all_leaves.filtered(lambda l: l.state == 'validate')
        refused = all_leaves.filtered(lambda l: l.state == 'refuse')

        on_leave_today = approved.filtered(
            lambda l: l.date_from and l.date_to and l.date_from <= today_end and l.date_to >= today_start
        )
        upcoming = approved.filtered(
            lambda l: l.date_from and l.date_from > today_end and l.date_from <= upcoming_end
        )

        # Distribution by Leave Type
        type_counts = {}
        for l in approved:
            tname = l.holiday_status_id.name
            type_counts[tname] = type_counts.get(tname, 0.0) + (l.number_of_days or 0.0)
        total_approved_days = sum(type_counts.values()) or 1.0
        by_type = [
            {
                'name': tname,
                'days': round(days, 1),
                'pct': int(round((days / total_approved_days) * 100)),
            }
            for tname, days in sorted(type_counts.items(), key=lambda item: item[1], reverse=True)
        ][:6]

        # Department stats (single-pass grouping)
        dept_stats = []
        dept_options = []
        if is_officer or is_dept_mgr:
            depts = Department.search([], order='name asc')
            dept_options = [{'id': d.id, 'name': d.name} for d in depts]
            dept_agg = {}
            for l in approved:
                if l.department_id:
                    entry = dept_agg.setdefault(l.department_id.id, {
                        'id': l.department_id.id,
                        'name': l.department_id.name,
                        'requests': 0,
                        'days': 0.0,
                    })
                    entry['requests'] += 1
                    entry['days'] += l.number_of_days or 0.0
            for entry in dept_agg.values():
                entry['days'] = round(entry['days'], 1)
                dept_stats.append(entry)
            dept_stats = sorted(dept_stats, key=lambda d: d['days'], reverse=True)[:6]

        # Own leave balances (via allocations)
        my_emp = Employee.search([('user_id', '=', self.env.uid)], limit=1)
        my_balances = []
        if my_emp:
            allocs = Allocation.search([
                ('employee_id', '=', my_emp.id),
                ('state', '=', 'validate'),
            ])
            by_lt = {}
            for alloc in allocs:
                lt = alloc.holiday_status_id
                entry = by_lt.setdefault(lt.id, {
                    'name': lt.name,
                    'allocated': 0.0,
                    'taken': 0.0,
                })
                entry['allocated'] += alloc.number_of_days or 0.0
                entry['taken'] += alloc.leaves_taken or 0.0
            for entry in by_lt.values():
                my_balances.append({
                    'name': entry['name'],
                    'allocated': round(entry['allocated'], 1),
                    'taken': round(entry['taken'], 1),
                    'remaining': round(max(0.0, entry['allocated'] - entry['taken']), 1),
                })

        recent = []
        for l in all_leaves[:10]:
            recent.append({
                'id': l.id,
                'employee_name': l.employee_id.name,
                'employee_code': l.employee_code or '',
                'department_name': l.department_id.name or '-',
                'leave_type': l.holiday_status_id.name,
                'date_from': l.request_date_from.strftime('%Y-%m-%d') if l.request_date_from else '',
                'date_to': l.request_date_to.strftime('%Y-%m-%d') if l.request_date_to else '',
                'days': round(l.number_of_days or 0.0, 1),
                'state': l.state,
            })

        return {
            'is_officer': is_officer,
            'is_dept_mgr': is_dept_mgr,
            'kpis': {
                'total': len(all_leaves),
                'pending': len(pending),
                'approved': len(approved),
                'refused': len(refused),
                'on_leave_today': len(on_leave_today),
                'upcoming': len(upcoming),
            },
            'departments': dept_options,
            'by_type': by_type,
            'department_stats': dept_stats,
            'my_balances': my_balances,
            'recent_leaves': recent,
            'domains': {
                'all': base_domain,
                'pending': base_domain + [('state', 'in', ['confirm', 'validate1'])],
                'approved': base_domain + [('state', '=', 'validate')],
                'refused': base_domain + [('state', '=', 'refuse')],
                'on_leave_today': base_domain + [
                    ('state', '=', 'validate'),
                    ('date_from', '<=', today_end),
                    ('date_to', '>=', today_start),
                ],
                'upcoming': base_domain + [
                    ('state', '=', 'validate'),
                    ('date_from', '>', today_end),
                    ('date_from', '<=', upcoming_end),
                ],
            },
        }
