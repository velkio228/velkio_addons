from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare, float_is_zero

OPEN_QUOTATION_STATES = ('draft', 'sent')
MANAGER_GROUP = 'sales_team.group_sale_manager'
# A sent revision is applied by the scheduled action, as superuser: what it will do
# may only be decided or changed by someone allowed to change prices.
LOCKED_FIELDS = {'state', 'effective_date', 'line_ids', 'company_id', 'update_quotations'}


def check_price_manager(env):
    if not (env.su or env.user.has_group(MANAGER_GROUP)):
        raise AccessError(env._('Only Sales Administrators can send a price revision or change one that was sent.'))

DEFAULT_INTRO = """
<p>Dear customer,</p>
<p>We would like to inform you in good time that the prices of the products below will change.
The new prices apply to all orders from the effective date shown in this letter.</p>
<p>Thank you for your understanding and your continued trust.</p>
"""


class ZenvioPriceRevision(models.Model):
    _name = 'zenvio.price.revision'
    _description = 'Price Revision'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'effective_date desc, id desc'

    name = fields.Char('Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    user_id = fields.Many2one('res.users', 'Responsible', default=lambda self: self.env.user, tracking=True,
                              domain="[('share', '=', False)]")
    effective_date = fields.Date('Effective Date', required=True, tracking=True,
                                 default=lambda self: fields.Date.context_today(self) + timedelta(days=30),
                                 help='The new prices apply from this day. List prices and open quotations are '
                                      'updated automatically on this date once the notice has been sent.')
    lookback_days = fields.Integer('Recent Buyers (days)', default=365,
                                   help='Customers who confirmed an order with one of these products within this '
                                        'many days are notified, as well as customers with an open quotation.')
    update_quotations = fields.Boolean('Update Open Quotations', default=True,
                                       help='On the effective date, open quotations still at the old price are '
                                            'repriced. Lines with a negotiated price are left unchanged.')
    intro = fields.Html('Letter Text', default=DEFAULT_INTRO, sanitize_style=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('notified', 'Customers Notified'),
        ('applied', 'Applied'),
        ('cancel', 'Cancelled'),
    ], default='draft', required=True, tracking=True, copy=False)
    line_ids = fields.One2many('zenvio.price.revision.line', 'revision_id', 'Products', copy=True)
    recipient_ids = fields.One2many('zenvio.price.revision.recipient', 'revision_id', 'Customers', copy=False)
    quotation_ids = fields.Many2many('sale.order', compute='_compute_quotation_ids', string='Open Quotations')
    product_count = fields.Integer(compute='_compute_counts')
    recipient_count = fields.Integer(compute='_compute_counts')
    quotation_count = fields.Integer(compute='_compute_quotation_ids')
    notified_date = fields.Datetime('Notified On', readonly=True, copy=False)
    applied_date = fields.Datetime('Applied On', readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('zenvio.price.revision') or _('New')
        revisions = super().create(vals_list)
        if revisions.filtered(lambda r: r.state != 'draft'):
            check_price_manager(self.env)
        return revisions

    def write(self, vals):
        if LOCKED_FIELDS & set(vals) and (
                vals.get('state') in ('notified', 'applied') or self.filtered(lambda r: r.state in ('notified', 'applied'))):
            check_price_manager(self.env)
        return super().write(vals)

    @api.depends('line_ids', 'recipient_ids')
    def _compute_counts(self):
        for revision in self:
            revision.product_count = len(revision.line_ids)
            revision.recipient_count = len(revision.recipient_ids)

    @api.depends('line_ids.product_tmpl_id', 'company_id', 'state')
    def _compute_quotation_ids(self):
        for revision in self:
            lines = revision._affected_order_lines(OPEN_QUOTATION_STATES)
            revision.quotation_ids = lines.order_id
            revision.quotation_count = len(lines.order_id)

    # ------------------------------------------------------------------ helpers
    def _affected_order_lines(self, states, date_from=None):
        """Order lines of this company that sell one of the revised products."""
        self.ensure_one()
        templates = self.line_ids.product_tmpl_id
        if not templates:
            return self.env['sale.order.line']
        domain = [
            ('order_id.state', 'in', list(states)),
            ('order_id.company_id', '=', self.company_id.id),
            ('product_id.product_tmpl_id', 'in', templates.ids),
            ('display_type', '=', False),
        ]
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        return self.env['sale.order.line'].sudo().search(domain)

    def _affected_customers(self):
        """{commercial partner: (product templates, open quotations)} for this revision."""
        self.ensure_one()
        result = {}

        def add(line, quotation):
            partner = line.order_id.partner_id.commercial_partner_id
            templates, quotations = result.get(partner, (self.env['product.template'], self.env['sale.order']))
            result[partner] = (templates | line.product_id.product_tmpl_id,
                               quotations | (line.order_id if quotation else self.env['sale.order']))

        for line in self._affected_order_lines(OPEN_QUOTATION_STATES):
            add(line, quotation=True)
        if self.lookback_days > 0:
            since = fields.Datetime.now() - timedelta(days=self.lookback_days)
            for line in self._affected_order_lines(('sale',), date_from=since):
                add(line, quotation=False)
        return result

    def _check_can_apply(self):
        if not (self.env.su or self.env.user.has_group(MANAGER_GROUP)):
            raise AccessError(_('Only Sales Administrators can apply new prices.'))

    # ------------------------------------------------------------------ actions
    def action_find_customers(self):
        """(Re)build the list of customers to notify. Customers already notified are kept."""
        for revision in self:
            if revision.state != 'draft':
                raise UserError(_('Customers can only be searched on a draft price revision.'))
            if not revision.line_ids:
                raise UserError(_('Add the products whose price changes first.'))
            revision.recipient_ids.filtered(lambda r: r.state == 'draft').unlink()
            done = revision.recipient_ids.partner_id
            revision.recipient_ids = [
                fields.Command.create({
                    'partner_id': partner.id,
                    'product_tmpl_ids': [fields.Command.set(templates.ids)],
                    'quotation_ids': [fields.Command.set(quotations.ids)],
                })
                for partner, (templates, quotations) in revision._affected_customers().items()
                if partner not in done
            ]
        return True

    def action_send_notice(self):
        """Email every customer their price revision letter."""
        check_price_manager(self.env)
        template = self.env.ref('zenvio_price_revision.mail_template_price_revision')
        for revision in self:
            if revision.state != 'draft':
                raise UserError(_('This price revision has already been sent.'))
            if not revision.line_ids:
                raise UserError(_('Add the products whose price changes first.'))
            if revision.effective_date < fields.Date.context_today(revision):
                raise UserError(_('The effective date is in the past. Choose a date from today on.'))
            if not revision.recipient_ids:
                revision.action_find_customers()
            to_send = revision.recipient_ids.filtered(lambda r: r.state == 'draft')
            sent = to_send.filtered(lambda r: r.partner_id.email)
            for recipient in sent:
                template.send_mail(recipient.id, email_layout_xmlid='mail.mail_notification_light')
            sent.write({'state': 'sent', 'sent_date': fields.Datetime.now()})
            (to_send - sent).write({'state': 'no_email'})
            revision.write({'state': 'notified', 'notified_date': fields.Datetime.now()})
            revision.message_post(body=_(
                'Price revision letter sent to %(sent)s customer(s). %(missing)s without an email address.',
                sent=len(sent), missing=len(to_send - sent)))
        return True

    def action_apply(self):
        """Set the new list prices and reprice open quotations still at the old price."""
        self._check_can_apply()
        for revision in self:
            if revision.state not in ('draft', 'notified'):
                raise UserError(_('Only draft or notified price revisions can be applied.'))
            revision._apply_prices()
        return True

    def _apply_prices(self):
        self.ensure_one()
        prices = {line.product_tmpl_id: line for line in self.line_ids}
        for template, line in prices.items():
            template.sudo().list_price = line.new_price
        changed_orders = {}
        if self.update_quotations:
            for so_line in self._affected_order_lines(OPEN_QUOTATION_STATES):
                order = so_line.order_id
                rev_line = prices[so_line.product_id.product_tmpl_id]
                if order.locked or order.currency_id != self.currency_id:
                    continue
                # Only lines still at the old list price: negotiated prices are kept.
                if float_compare(so_line.price_unit, rev_line.old_price,
                                 precision_rounding=self.currency_id.rounding):
                    continue
                so_line.price_unit = rev_line.new_price
                changed_orders.setdefault(order, []).append(rev_line)
        for order, rev_lines in changed_orders.items():
            order.message_post(body=_(
                'Prices updated by price revision %(revision)s (effective %(date)s): %(products)s.',
                revision=self.name, date=self.effective_date,
                products=', '.join(f'{l.product_tmpl_id.display_name} {l.old_price:.2f} → {l.new_price:.2f}'
                                   for l in rev_lines)))
        self.write({'state': 'applied', 'applied_date': fields.Datetime.now()})
        self.message_post(body=_('New prices applied to %(products)s product(s); %(orders)s open quotation(s) repriced.',
                                 products=len(prices), orders=len(changed_orders)))

    def action_cancel(self):
        for revision in self:
            if revision.state == 'applied':
                raise UserError(_('An applied price revision cannot be cancelled. Create a new one instead.'))
        self.write({'state': 'cancel'})
        return True

    def action_draft(self):
        self.filtered(lambda r: r.state == 'cancel').write({'state': 'draft'})
        return True

    def action_view_quotations(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('sale.action_quotations_with_onboarding')
        action.update({'domain': [('id', 'in', self.quotation_ids.ids)], 'context': {}})
        return action

    @api.model
    def _cron_apply_due(self):
        """Apply notified price revisions whose effective date has come."""
        today = fields.Date.context_today(self)
        due = self.search([('state', '=', 'notified'), ('effective_date', '<=', today)])
        for revision in due:
            revision._apply_prices()
        return due


class ZenvioPriceRevisionLine(models.Model):
    _name = 'zenvio.price.revision.line'
    _description = 'Price Revision Product'
    _order = 'revision_id, id'

    revision_id = fields.Many2one('zenvio.price.revision', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='revision_id.company_id', store=True)
    currency_id = fields.Many2one(related='revision_id.currency_id')
    product_tmpl_id = fields.Many2one('product.template', 'Product', required=True, ondelete='cascade',
                                      domain="[('sale_ok', '=', True)]")
    old_price = fields.Monetary('Current Price', compute='_compute_old_price', store=True, readonly=False,
                                precompute=True, help='Sales price when the product was added to the revision.')
    new_price = fields.Monetary('New Price', required=True)
    change_percent = fields.Float('Change (%)', compute='_compute_change_percent', store=True, digits=(16, 2))

    _product_uniq = models.Constraint(
        'UNIQUE(revision_id, product_tmpl_id)',
        'A product can only appear once in a price revision.',
    )
    _new_price_positive = models.Constraint(
        'CHECK(new_price >= 0)',
        'The new price cannot be negative.',
    )

    @api.depends('product_tmpl_id')
    def _compute_old_price(self):
        for line in self:
            line.old_price = line.product_tmpl_id.list_price

    @api.depends('old_price', 'new_price')
    def _compute_change_percent(self):
        for line in self:
            if float_is_zero(line.old_price, precision_digits=6):
                line.change_percent = 0.0
            else:
                line.change_percent = (line.new_price - line.old_price) / line.old_price * 100.0

    def _check_revision_editable(self):
        if self.revision_id.filtered(lambda r: r.state in ('notified', 'applied')):
            check_price_manager(self.env)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_revision_editable()
        return lines

    def write(self, vals):
        self._check_revision_editable()
        res = super().write(vals)
        self._check_revision_editable()
        return res

    def unlink(self):
        self._check_revision_editable()
        return super().unlink()

    @api.onchange('product_tmpl_id')
    def _onchange_product_new_price(self):
        if self.product_tmpl_id and not self.new_price:
            self.new_price = self.product_tmpl_id.list_price


class ZenvioPriceRevisionRecipient(models.Model):
    _name = 'zenvio.price.revision.recipient'
    _description = 'Price Revision Customer'
    _order = 'revision_id, partner_id'

    revision_id = fields.Many2one('zenvio.price.revision', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='revision_id.company_id', store=True)
    partner_id = fields.Many2one('res.partner', 'Customer', required=True, index=True)
    email = fields.Char(related='partner_id.email')
    product_tmpl_ids = fields.Many2many('product.template', 'zenvio_price_rev_recipient_product_rel',
                                        'recipient_id', 'product_tmpl_id', 'Products')
    quotation_ids = fields.Many2many('sale.order', 'zenvio_price_rev_recipient_order_rel',
                                     'recipient_id', 'order_id', 'Open Quotations')
    line_ids = fields.Many2many('zenvio.price.revision.line', compute='_compute_line_ids',
                                string='Price Changes')
    state = fields.Selection([('draft', 'To Notify'), ('sent', 'Sent'), ('no_email', 'No Email')],
                             default='draft', required=True)
    sent_date = fields.Datetime('Sent On', readonly=True)

    _partner_uniq = models.Constraint(
        'UNIQUE(revision_id, partner_id)',
        'A customer can only be notified once per price revision.',
    )

    @api.depends('revision_id.line_ids', 'product_tmpl_ids')
    def _compute_line_ids(self):
        for recipient in self:
            recipient.line_ids = recipient.revision_id.line_ids.filtered(
                lambda l: l.product_tmpl_id in recipient.product_tmpl_ids)
