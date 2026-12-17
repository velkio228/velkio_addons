from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ZenvioVendorClosure(models.Model):
    _name = 'zenvio.vendor.closure'
    _description = 'Vendor Closure Period'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_from, partner_id'

    name = fields.Char('Reason', required=True, tracking=True,
                       help='For example Chinese New Year, Summer shutdown or Diwali.')
    partner_id = fields.Many2one('res.partner', 'Vendor', required=True, index=True, ondelete='cascade',
                                 domain="[('parent_id', '=', False)]", tracking=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company, index=True,
                                 help='Leave empty to use this closure in every company.')
    date_from = fields.Date('Closed From', required=True, tracking=True)
    date_to = fields.Date('Closed Until', required=True, tracking=True,
                          help='Last day the vendor is closed. It opens again the next day.')
    duration_days = fields.Integer('Days Closed', compute='_compute_duration_days', store=True)
    notice_days = fields.Integer('Order Notice (days)', default=14,
                                 help='How many days before the closure the buyer should have placed the orders.')
    order_deadline = fields.Date('Order Before', compute='_compute_order_deadline', store=True,
                                 help='Closure start minus the order notice. The buyer gets a reminder on this day.')
    user_id = fields.Many2one('res.users', 'Buyer', default=lambda self: self.env.user,
                              domain="[('share', '=', False)]", tracking=True,
                              help='Receives the reminder to order before the vendor closes.')
    reminder_done = fields.Boolean('Reminder Sent', copy=False, readonly=True)
    status = fields.Selection([('upcoming', 'Upcoming'), ('closed', 'Closed now'), ('past', 'Past')],
                              compute='_compute_status')
    note = fields.Text('Note')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('date_order_check', 'CHECK(date_to >= date_from)', 'A closure cannot end before it starts.'),
        ('notice_days_positive', 'CHECK(notice_days >= 0)', 'The order notice cannot be negative.'),
    ]

    def write(self, vals):
        if not {'date_from', 'notice_days'} & set(vals) or 'reminder_done' in vals:
            return super().write(vals)
        deadlines = {closure.id: closure.order_deadline for closure in self}
        res = super().write(vals)
        moved = self.filtered(lambda c: c.reminder_done and c.order_deadline != deadlines[c.id])
        if moved:
            moved.reminder_done = False
        return res

    @api.depends('date_from', 'date_to')
    def _compute_duration_days(self):
        for closure in self:
            if closure.date_from and closure.date_to and closure.date_to >= closure.date_from:
                closure.duration_days = (closure.date_to - closure.date_from).days + 1
            else:
                closure.duration_days = 0

    @api.depends('date_from', 'notice_days')
    def _compute_order_deadline(self):
        for closure in self:
            closure.order_deadline = closure.date_from and closure.date_from - timedelta(days=closure.notice_days or 0)

    @api.depends('date_from', 'date_to')
    @api.depends_context('tz')
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for closure in self:
            if not closure.date_from or closure.date_from > today:
                closure.status = 'upcoming'
            elif closure.date_to >= today:
                closure.status = 'closed'
            else:
                closure.status = 'past'

    @api.depends('partner_id', 'name', 'date_from', 'date_to')
    def _compute_display_name(self):
        for closure in self:
            if closure.date_from and closure.date_to:
                closure.display_name = _('%(vendor)s: %(reason)s (%(start)s – %(end)s)',
                                         vendor=closure.partner_id.display_name or '', reason=closure.name or '',
                                         start=closure.date_from, end=closure.date_to)
            else:
                closure.display_name = closure.name or ''

    @api.constrains('partner_id', 'company_id', 'date_from', 'date_to', 'active')
    def _check_no_overlap(self):
        for closure in self.filtered('active'):
            domain = [
                ('id', '!=', closure.id),
                ('partner_id', '=', closure.partner_id.id),
                ('date_from', '<=', closure.date_to),
                ('date_to', '>=', closure.date_from),
            ]
            if closure.company_id:
                domain += ['|', ('company_id', '=', False), ('company_id', '=', closure.company_id.id)]
            if self.sudo().search_count(domain, limit=1):
                raise ValidationError(_('%(vendor)s already has a closure between %(start)s and %(end)s. '
                                        'Extend that closure instead of adding one that overlaps it.',
                                        vendor=closure.partner_id.display_name,
                                        start=closure.date_from, end=closure.date_to))

    @api.model
    def _closures_for(self, partner, company=None, date_from=None):
        """Active closures of the vendor of ``partner`` that apply to ``company``."""
        partner = partner.commercial_partner_id
        if not partner:
            return self.browse()
        company = company or self.env.company
        domain = [('partner_id', '=', partner.id), '|', ('company_id', '=', False), ('company_id', '=', company.id)]
        if date_from:
            domain.append(('date_to', '>=', date_from))
        return self.sudo().search(domain)

    @api.model
    def _periods(self, closures):
        return [(c.date_from, c.date_to) for c in closures]

    def action_copy_next_year(self):
        """Duplicate the closures one year later (dates can then be adjusted)."""
        new = self.browse()
        for closure in self:
            new |= closure.copy({
                'date_from': closure.date_from + relativedelta(years=1),
                'date_to': closure.date_to + relativedelta(years=1),
            })
        action = self.env['ir.actions.act_window']._for_xml_id('zenvio_vendor_closures.action_vendor_closure')
        if len(new) == 1:
            action.update({'res_id': new.id, 'view_mode': 'form', 'views': [(False, 'form')]})
        else:
            action['domain'] = [('id', 'in', new.ids)]
        return action

    @api.model
    def _cron_closure_reminders(self):
        """Remind the buyer, once, that the order deadline before a closure has come."""
        today = fields.Date.context_today(self)
        due = self.search([
            ('reminder_done', '=', False),
            ('order_deadline', '<=', today),
            ('date_from', '>=', today),
        ])
        for closure in due:
            closure.activity_schedule(
                'mail.mail_activity_data_todo',
                date_deadline=max(closure.order_deadline, today),
                summary=_('Order before %(vendor)s closes', vendor=closure.partner_id.display_name),
                note=_('%(vendor)s is closed from %(start)s to %(end)s (%(reason)s). '
                       'Place the orders you need before then.',
                       vendor=closure.partner_id.display_name, start=closure.date_from,
                       end=closure.date_to, reason=closure.name),
                user_id=closure._reminder_user().id,
            )
        due.reminder_done = True
        return due

    def _reminder_user(self):
        """The buyer, or failing that someone who can still open this closure:
        Odoo refuses an activity for a user who cannot read the record."""
        self.ensure_one()
        managers = self.env.ref('purchase.group_purchase_manager').sudo().users.sorted('id')
        for user in self.user_id | self.create_uid | managers:
            closure = self.with_user(user).sudo(False)
            if (user.active and not user.share
                    and closure.check_access_rights('read', raise_exception=False)
                    and closure._filter_access_rules('read')):
                return user
        return self.env.user
