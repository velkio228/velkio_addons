import base64
import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import email_normalize, html2plaintext

from ..services import claude_reader
from ..services.claude_reader import QuoteReaderError

_logger = logging.getLogger(__name__)

PARAM_KEY = 'zenvio_ai_quote_reader.api_key'
PARAM_MODEL = 'zenvio_ai_quote_reader.model'
PARAM_AUTO = 'zenvio_ai_quote_reader.auto_read'


def _date(value):
    try:
        return fields.Date.to_date(value) if value else False
    except (TypeError, ValueError):
        return False


class ZenvioAiQuote(models.Model):
    _name = 'zenvio.ai.quote'
    _description = 'Supplier Quote Read by AI'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    name = fields.Char('Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', required=True, index=True, default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', 'Buyer', default=lambda self: self.env.user, tracking=True,
                              domain="[('share', '=', False)]")
    state = fields.Selection([
        ('draft', 'To Read'),
        ('read', 'Read'),
        ('done', 'RFQ Created'),
        ('error', 'Error'),
    ], default='draft', required=True, tracking=True, copy=False)
    document = fields.Binary('Quotation File', attachment=True, copy=False,
                             help='PDF or image (PNG, JPEG, GIF, WebP) of the supplier quotation.')
    document_name = fields.Char('File Name', copy=False)
    document_mimetype = fields.Char(compute='_compute_document_mimetype')
    source_text = fields.Text('Quotation Text', copy=False,
                              help='Text of the quotation, for example the body of the supplier email.')
    # Read by the AI
    partner_id = fields.Many2one('res.partner', 'Vendor', tracking=True,
                                 domain="[('parent_id', '=', False), '|', ('company_id', '=', False), "
                                        "('company_id', '=', company_id)]")
    supplier_name = fields.Char('Supplier on Quote', readonly=True)
    supplier_email = fields.Char('Supplier Email', readonly=True)
    supplier_vat = fields.Char('Supplier Tax ID', readonly=True)
    quote_reference = fields.Char('Supplier Quote No.')
    quote_date = fields.Date('Quote Date')
    valid_until = fields.Date('Valid Until')
    currency_id = fields.Many2one('res.currency', 'Currency', default=lambda self: self.env.company.currency_id)
    currency_code = fields.Char('Currency on Quote', readonly=True)
    payment_terms = fields.Char('Payment Terms')
    lead_time_days = fields.Integer('Lead Time (days)')
    notes = fields.Text('Conditions')
    line_ids = fields.One2many('zenvio.ai.quote.line', 'quote_id', 'Quoted Items', copy=True)
    unmatched_count = fields.Integer(compute='_compute_unmatched_count')
    amount_total = fields.Monetary('Total (excl. tax)', compute='_compute_amount_total', currency_field='currency_id')
    update_vendor_prices = fields.Boolean('Update Vendor Prices', default=True,
                                          help='When creating the RFQ, save the quoted prices, codes and lead times '
                                               'as vendor prices on the products.')
    purchase_id = fields.Many2one('purchase.order', 'RFQ', readonly=True, copy=False)
    ai_model = fields.Char('AI Model', readonly=True, copy=False)
    error_message = fields.Text('Error', readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('zenvio.ai.quote') or _('New')
        return super().create(vals_list)

    @api.depends('document_name')
    def _compute_document_mimetype(self):
        for quote in self:
            mimetype = False
            if quote.document:
                attachment = self.env['ir.attachment'].sudo().search([
                    ('res_model', '=', quote._name), ('res_id', '=', quote.id), ('res_field', '=', 'document'),
                ], limit=1)
                mimetype = attachment.mimetype
                if not mimetype or mimetype == 'application/octet-stream':
                    name = (quote.document_name or '').lower()
                    mimetype = next((m for ext, m in (('.pdf', 'application/pdf'), ('.png', 'image/png'),
                                                       ('.jpg', 'image/jpeg'), ('.jpeg', 'image/jpeg'),
                                                       ('.gif', 'image/gif'), ('.webp', 'image/webp'))
                                     if name.endswith(ext)), mimetype)
            quote.document_mimetype = mimetype

    @api.depends('line_ids.product_id')
    def _compute_unmatched_count(self):
        for quote in self:
            quote.unmatched_count = len(quote.line_ids.filtered(lambda l: not l.product_id))

    @api.depends('line_ids.subtotal')
    def _compute_amount_total(self):
        for quote in self:
            quote.amount_total = sum(quote.line_ids.mapped('subtotal'))

    # ------------------------------------------------------------------ reading
    def _ai_settings(self):
        params = self.env['ir.config_parameter'].sudo()
        return params.get_param(PARAM_KEY), params.get_param(PARAM_MODEL) or claude_reader.DEFAULT_MODEL

    def _call_ai(self, data, mimetype, text):
        api_key, model = self._ai_settings()
        return claude_reader.extract_quote(api_key, data=data, mimetype=mimetype, text=text, model=model)

    def action_read_with_ai(self):
        for quote in self:
            if quote.state == 'done':
                raise UserError(_('The RFQ has already been created from %s.', quote.name))
            data = base64.b64decode(quote.document) if quote.document else None
            try:
                result = quote._call_ai(data, quote.document_mimetype, quote.source_text)
            except QuoteReaderError as e:
                quote.write({'state': 'error', 'error_message': str(e)})
                quote.message_post(body=_('Could not read the quotation: %s', str(e)))
                continue
            quote._apply_result(result)
        return True

    def _apply_result(self, result):
        self.ensure_one()
        if not result.get('is_quotation', True):
            self.write({'state': 'error',
                        'error_message': _('This document does not look like a supplier quotation.')})
            return
        currency = self.env['res.currency'].with_context(active_test=False).search(
            [('name', '=', (result.get('currency') or '').upper())], limit=1)
        vals = {
            'state': 'read',
            'error_message': False,
            'ai_model': result.get('_model'),
            'supplier_name': result.get('supplier_name'),
            'supplier_email': result.get('supplier_email'),
            'supplier_vat': result.get('supplier_vat'),
            'quote_reference': result.get('quote_reference'),
            'quote_date': _date(result.get('quote_date')),
            'valid_until': _date(result.get('valid_until')),
            'currency_code': result.get('currency'),
            'currency_id': (currency or self.currency_id or self.company_id.currency_id).id,
            'payment_terms': result.get('payment_terms'),
            'lead_time_days': result.get('lead_time_days') or 0,
            'notes': result.get('notes'),
        }
        if not self.partner_id:
            vals['partner_id'] = self._match_vendor(result).id
        vals['line_ids'] = [fields.Command.clear()] + [
            fields.Command.create({
                'description': (line.get('description') or '').strip() or _('Item'),
                'supplier_code': line.get('supplier_code'),
                'quantity': line.get('quantity') or 1.0,
                'uom_name': line.get('unit_of_measure'),
                'unit_price': line.get('unit_price') or 0.0,
                'discount': line.get('discount_percent') or 0.0,
                'lead_time_days': line.get('lead_time_days') or 0,
            }) for line in result.get('lines', [])
        ]
        self.write(vals)
        self.line_ids._match_product()
        if currency and not currency.active:
            self.message_post(body=_('The quotation is in %s, which is not active in this database.', currency.name))
        self.message_post(body=_('Quotation read by AI: %(count)s item(s), %(unmatched)s without a product.',
                                 count=len(self.line_ids), unmatched=self.unmatched_count))

    def _match_vendor(self, result):
        """Existing vendor by tax ID, then email, then exact name."""
        Partner = self.env['res.partner']
        base = [('parent_id', '=', False), '|', ('company_id', '=', False), ('company_id', '=', self.company_id.id)]
        vat = (result.get('supplier_vat') or '').replace(' ', '')
        if vat:
            partner = Partner.search(base + [('vat', '=ilike', vat)], limit=1)
            if partner:
                return partner
        email = email_normalize(result.get('supplier_email') or '')
        if email:
            partner = Partner.search([('email_normalized', '=', email)], limit=1).commercial_partner_id
            if partner:
                return partner
        name = (result.get('supplier_name') or '').strip()
        if name:
            return Partner.search(base + [('name', '=ilike', name)], limit=1)
        return Partner

    # ------------------------------------------------------------------ RFQ
    def action_create_rfq(self):
        self.ensure_one()
        if self.state != 'read':
            raise UserError(_('Read the quotation with AI first.'))
        if not self.partner_id:
            raise UserError(_('Choose the vendor of this quotation.'))
        if not self.line_ids:
            raise UserError(_('The quotation has no items.'))
        if self.unmatched_count:
            raise UserError(_('Choose a product for every item first (%s item(s) without a product).',
                              self.unmatched_count))
        now = fields.Datetime.now()
        order = self.env['purchase.order'].create({
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
            'currency_id': self.currency_id.id,
            'partner_ref': self.quote_reference,
            'user_id': self.user_id.id,
            'origin': self.name,
            'notes': self.notes,
            'order_line': [fields.Command.create(line._purchase_line_values(now)) for line in self.line_ids],
        })
        # Keep the quoted price: the vendor price list must not overwrite it.
        for po_line, line in zip(order.order_line, self.line_ids):
            po_line.write({'price_unit': line.unit_price, 'discount': line.discount})
        if self.update_vendor_prices:
            prices = self.env['product.supplierinfo']
            if prices.check_access_rights('write', raise_exception=False) and prices.check_access_rights('create', raise_exception=False):
                self.line_ids._update_vendor_price()
            else:
                self.message_post(body=_('Vendor prices were not updated: your user is not allowed to change them.'))
        if self.document:
            self.env['ir.attachment'].create({
                'name': self.document_name or _('Supplier quotation'),
                'datas': self.document,
                'res_model': 'purchase.order',
                'res_id': order.id,
            })
        order.message_post(body=_('Created from supplier quotation %(quote)s read by AI.', quote=self._get_html_link()))
        self.write({'state': 'done', 'purchase_id': order.id})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'res_id': order.id,
            'view_mode': 'form',
        }

    def action_reset(self):
        self.filtered(lambda q: q.state in ('read', 'error')).write({'state': 'draft', 'error_message': False})
        return True

    def action_view_rfq(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'purchase.order', 'res_id': self.purchase_id.id,
                'view_mode': 'form'}

    # ------------------------------------------------------------------ email alias
    @api.model
    def message_new(self, msg_dict, custom_values=None):
        """A supplier quotation forwarded to the alias: keep the email text, the first PDF/image is read."""
        values = dict(custom_values or {})
        values.setdefault('source_text', html2plaintext(msg_dict.get('body') or '')[:20000] or False)
        quote = super().message_new(msg_dict, custom_values=values)
        for attachment in msg_dict.get('attachments') or []:
            name, content = attachment[0], attachment[1]
            if name.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg', '.gif', '.webp')):
                quote.write({'document': base64.b64encode(content if isinstance(content, bytes) else content.encode()),
                             'document_name': name})
                break
        sender = email_normalize(msg_dict.get('email_from') or '')
        if sender and not quote.partner_id:
            quote.partner_id = self.env['res.partner'].search(
                [('email_normalized', '=', sender)], limit=1).commercial_partner_id
        if self.env['ir.config_parameter'].sudo().get_param(PARAM_AUTO):
            # Whatever goes wrong while reading, the supplier's email must still arrive.
            try:
                with self.env.cr.savepoint():
                    quote.action_read_with_ai()
            except Exception:
                _logger.exception('Could not read the forwarded quotation %s', quote.name)
                quote.write({'state': 'error', 'error_message': _(
                    'This quotation could not be read automatically. Click Reset, then Read with AI.')})
        return quote


class ZenvioAiQuoteLine(models.Model):
    _name = 'zenvio.ai.quote.line'
    _description = 'Supplier Quote Item'
    _order = 'quote_id, sequence, id'

    quote_id = fields.Many2one('zenvio.ai.quote', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='quote_id.company_id', store=True)
    currency_id = fields.Many2one(related='quote_id.currency_id')
    sequence = fields.Integer(default=10)
    description = fields.Char('Description', required=True)
    supplier_code = fields.Char('Supplier Code')
    product_id = fields.Many2one('product.product', 'Product', domain="[('purchase_ok', '=', True)]")
    match_method = fields.Selection([
        ('vendor_code', 'Vendor code'),
        ('internal_ref', 'Internal reference'),
        ('name', 'Name'),
        ('manual', 'Chosen by hand'),
    ], string='Matched By', readonly=True)
    quantity = fields.Float('Quantity', digits='Product Unit', default=1.0)
    uom_name = fields.Char('Unit on Quote')
    unit_price = fields.Monetary('Unit Price', currency_field='currency_id')
    discount = fields.Float('Disc. %', digits='Discount')
    lead_time_days = fields.Integer('Lead Time (days)')
    subtotal = fields.Monetary('Subtotal', compute='_compute_subtotal', currency_field='currency_id')

    @api.depends('quantity', 'unit_price', 'discount')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price * (1 - (line.discount or 0.0) / 100.0)

    @api.onchange('product_id')
    def _onchange_product_manual(self):
        if self.product_id:
            self.match_method = 'manual'

    def _purchase_line_values(self, now):
        """RFQ line for this item; the supplier's wording is kept when it differs from the product name."""
        self.ensure_one()
        values = {
            'product_id': self.product_id.id,
            'product_qty': self.quantity,
            'price_unit': self.unit_price,
            'discount': self.discount,
            'date_planned': now + timedelta(days=self.lead_time_days or self.quote_id.lead_time_days or 0),
        }
        if self.description and self.description.strip().lower() != (self.product_id.name or '').strip().lower():
            values['name'] = '%s\n%s' % (self.product_id.display_name, self.description)
        return values

    def _match_product(self):
        """Product by the vendor's own code, then our internal reference, then the exact name."""
        Product = self.env['product.product']
        for line in self.filtered(lambda l: not l.product_id):
            vendor = line.quote_id.partner_id
            code = (line.supplier_code or '').strip()
            product, method = Product, False
            if code and vendor:
                info = self.env['product.supplierinfo'].search([
                    ('partner_id', '=', vendor.id), ('product_code', '=ilike', code)], limit=1)
                product = info.product_id or info.product_tmpl_id.product_variant_id
                method = 'vendor_code' if product else False
            if not product and code:
                product = Product.search([('default_code', '=ilike', code), ('purchase_ok', '=', True)], limit=1)
                method = 'internal_ref' if product else False
            if not product and line.description:
                product = Product.search([('name', '=ilike', line.description.strip()),
                                          ('purchase_ok', '=', True)], limit=1)
                method = 'name' if product else False
            if product:
                line.write({'product_id': product.id, 'match_method': method})

    def _update_vendor_price(self):
        """Save quoted price, vendor code and lead time as the vendor price of each product."""
        Info = self.env['product.supplierinfo']
        for line in self.filtered('product_id'):
            quote = line.quote_id
            values = {
                'price': line.unit_price,
                'discount': line.discount,
                'currency_id': quote.currency_id.id,
                'delay': line.lead_time_days or quote.lead_time_days or 1,
                'date_end': quote.valid_until or False,
            }
            if line.supplier_code:
                values['product_code'] = line.supplier_code
            existing = Info.search([
                ('partner_id', '=', quote.partner_id.id),
                ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                '|', ('product_id', '=', False), ('product_id', '=', line.product_id.id),
                ('min_qty', '<=', line.quantity),
            ], order='min_qty desc', limit=1)
            if existing:
                existing.write(values)
            else:
                Info.create(dict(values, partner_id=quote.partner_id.id,
                                 product_tmpl_id=line.product_id.product_tmpl_id.id,
                                 product_id=line.product_id.id if line.product_id.product_tmpl_id.product_variant_count > 1 else False,
                                 company_id=quote.company_id.id))
