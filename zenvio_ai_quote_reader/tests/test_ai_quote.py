import base64
from types import SimpleNamespace
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

from odoo.addons.zenvio_ai_quote_reader.services import claude_reader
from odoo.addons.zenvio_ai_quote_reader.services.claude_reader import QuoteReaderError

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'

QUOTE = {
    'is_quotation': True,
    'supplier_name': 'Rhein Metallwerk GmbH',
    'supplier_email': 'sales@rhein.example',
    'supplier_vat': 'DE 811 907 980',
    'quote_reference': 'AN-2026-0457',
    'quote_date': '2026-12-01',
    'valid_until': '2027-01-31',
    'currency': 'EUR',
    'payment_terms': '30 days net',
    'lead_time_days': 21,
    'notes': 'FCA Duisburg. Minimum order 500 EUR.',
    'lines': [
        {'description': 'Hex bolt M10x50 8.8 zinc', 'supplier_code': 'RM-10050', 'quantity': 500,
         'unit_of_measure': 'pcs', 'unit_price': 0.42, 'discount_percent': 5, 'lead_time_days': 14},
        {'description': 'Hex nut M10 8', 'supplier_code': 'HN-M10', 'quantity': 500,
         'unit_of_measure': 'pcs', 'unit_price': 0.11, 'discount_percent': None, 'lead_time_days': None},
        {'description': 'Spring washer M10', 'supplier_code': None, 'quantity': 1000,
         'unit_of_measure': 'pcs', 'unit_price': 0.04, 'discount_percent': None, 'lead_time_days': None},
        {'description': 'Threaded rod M10 1m', 'supplier_code': 'TR-10', 'quantity': 50,
         'unit_of_measure': 'pcs', 'unit_price': 2.9, 'discount_percent': None, 'lead_time_days': 28},
    ],
    '_model': 'claude-opus-5-5',
}


@tagged('post_install', '-at_install')
class TestAiQuoteReader(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.vendor = cls.env['res.partner'].create({'name': 'Rhein Metallwerk', 'vat': 'DE811907980',
                                                    'is_company': True})
        cls.eur = cls.env.ref('base.EUR')
        cls.eur.active = True
        Product = cls.env['product.product']
        cls.bolt = Product.create({'name': 'Bolt M10x50', 'purchase_ok': True, 'default_code': 'B-1050'})
        cls.env['product.supplierinfo'].create({'partner_id': cls.vendor.id, 'product_tmpl_id': cls.bolt.product_tmpl_id.id,
                                                'product_code': 'RM-10050', 'price': 0.50})
        cls.nut = Product.create({'name': 'Nut M10', 'purchase_ok': True, 'default_code': 'HN-M10'})
        cls.washer = Product.create({'name': 'Spring washer M10', 'purchase_ok': True})
        cls.rod = Product.create({'name': 'Threaded Rod M10 x 1000', 'purchase_ok': True})
        cls.buyer = new_test_user(cls.env, login='zenvio_aiq_buyer', groups='purchase.group_purchase_user')

    def _quote(self, **values):
        return self.env['zenvio.ai.quote'].create(dict({
            'document': base64.b64encode(PDF), 'document_name': 'AN-2026-0457.pdf'}, **values))

    def _read(self, quote, result=QUOTE):
        with patch.object(type(quote), '_call_ai', return_value=dict(result)) as call:
            quote.action_read_with_ai()
        return call

    # -------------------------------------------------------------- request & response
    def test_request_sent_to_claude(self):
        params = claude_reader.build_request(PDF, 'application/pdf', 'Please see attached')
        self.assertEqual(params['model'], 'claude-opus-5-5')
        blocks = params['messages'][0]['content']
        self.assertEqual(blocks[0]['type'], 'document', 'The PDF comes before the instructions.')
        self.assertEqual(blocks[0]['source']['media_type'], 'application/pdf')
        self.assertEqual(base64.b64decode(blocks[0]['source']['data']), PDF)
        self.assertIn('Please see attached', blocks[1]['text'])
        fmt = params['extra_body']['output_config']['format']
        self.assertEqual(fmt['type'], 'json_schema')
        self.assertFalse(fmt['schema']['additionalProperties'])
        self.assertEqual(params['extra_body']['fallbacks'], 'default')
        image = claude_reader.build_request(b'img', 'image/png', None, model='claude-haiku-5-5')
        self.assertEqual((image['model'], image['messages'][0]['content'][0]['type']), ('claude-haiku-5-5', 'image'))
        with self.assertRaises(QuoteReaderError):
            claude_reader.build_request(b'x', 'application/zip')
        with self.assertRaises(QuoteReaderError):
            claude_reader.build_request()
        with self.assertRaises(QuoteReaderError):
            claude_reader.extract_quote('', PDF, 'application/pdf')

    def test_response_handling(self):
        def response(stop, text):
            return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type='text', text=text)])
        self.assertEqual(claude_reader.parse_response(response('end_turn', '{"lines": []}')), {'lines': []})
        for stop, text in (('refusal', ''), ('max_tokens', '{"lines'), ('end_turn', 'not json'),
                           ('end_turn', '{"no_lines": 1}')):
            with self.assertRaises(QuoteReaderError):
                claude_reader.parse_response(response(stop, text))

    # -------------------------------------------------------------- reading
    def test_read_fills_quote_and_matches(self):
        quote = self._quote()
        call = self._read(quote)
        data, mimetype, text = call.call_args.args
        self.assertEqual((data, mimetype, text), (PDF, 'application/pdf', False))
        self.assertEqual(quote.state, 'read')
        self.assertEqual(quote.partner_id, self.vendor, 'Vendor found by tax ID.')
        self.assertEqual(quote.currency_id, self.eur)
        self.assertEqual(quote.quote_reference, 'AN-2026-0457')
        self.assertEqual(quote.valid_until, fields.Date.to_date('2027-01-31'))
        self.assertEqual(quote.lead_time_days, 21)
        lines = quote.line_ids.sorted('id')
        self.assertEqual(lines.mapped('product_id'), self.bolt | self.nut | self.washer)
        self.assertEqual(lines.mapped('match_method'), ['vendor_code', 'internal_ref', 'name', False])
        self.assertEqual(quote.unmatched_count, 1)
        self.assertAlmostEqual(lines[0].subtotal, 500 * 0.42 * 0.95)
        self.assertEqual(quote.ai_model, 'claude-opus-5-5')

    def test_create_rfq(self):
        quote = self._quote()
        self._read(quote)
        with self.assertRaises(UserError):
            quote.action_create_rfq()
        quote.line_ids.filtered(lambda l: not l.product_id).product_id = self.rod
        action = quote.action_create_rfq()
        order = self.env['purchase.order'].browse(action['res_id'])
        self.assertEqual(quote.state, 'done')
        self.assertEqual(quote.purchase_id, order)
        self.assertIn(quote.notes, order.notes)
        self.assertEqual((order.partner_id, order.partner_ref, order.currency_id),
                         (self.vendor, 'AN-2026-0457', self.eur))
        bolt_line = order.order_line.filtered(lambda l: l.product_id == self.bolt)
        self.assertEqual((bolt_line.product_qty, bolt_line.price_unit, bolt_line.discount), (500, 0.42, 5))
        rod_line = order.order_line.filtered(lambda l: l.product_id == self.rod)
        self.assertEqual((rod_line.date_planned.date() - order.create_date.date()).days, 28)
        self.assertTrue(self.env['ir.attachment'].search([('res_model', '=', 'purchase.order'), ('res_id', '=', order.id)]))
        bolt_price = self.bolt.seller_ids.filtered(lambda s: s.partner_id == self.vendor)
        self.assertEqual((bolt_price.price, bolt_price.discount, bolt_price.delay), (0.42, 5, 14))
        rod_price = self.rod.seller_ids
        self.assertEqual((rod_price.partner_id, rod_price.product_code, rod_price.price), (self.vendor, 'TR-10', 2.9))
        with self.assertRaises(UserError):
            quote.action_read_with_ai()

    def test_no_price_update_when_disabled(self):
        quote = self._quote(update_vendor_prices=False)
        self._read(quote)
        quote.line_ids.filtered(lambda l: not l.product_id).product_id = self.rod
        quote.action_create_rfq()
        self.assertEqual(self.bolt.seller_ids.price, 0.50)
        self.assertFalse(self.rod.seller_ids)

    def test_errors(self):
        quote = self._quote()
        with patch.object(type(quote), '_call_ai', side_effect=QuoteReaderError('The AI service is busy.')):
            quote.action_read_with_ai()
        self.assertEqual(quote.state, 'error')
        self.assertIn('busy', quote.error_message)
        self._read(quote, dict(QUOTE, is_quotation=False, lines=[]))
        self.assertEqual(quote.state, 'error')
        self.assertIn('does not look like', quote.error_message)
        quote.action_reset()
        self.assertEqual(quote.state, 'draft')

    def test_forwarded_email(self):
        msg = {
            'message_id': '<quote-1@rhein.example>',
            'email_from': '"Rhein Sales" <sales@rhein.example>',
            'subject': 'Our offer AN-2026-0457',
            'body': '<p>Dear buyer, please find our offer attached.</p>',
            'attachments': [('AN-2026-0457.pdf', PDF, {})],
        }
        contact = self.env['res.partner'].create({'name': 'Rhein Sales', 'email': 'sales@rhein.example',
                                                  'parent_id': self.vendor.id})
        quote = self.env['zenvio.ai.quote'].message_new(msg)
        self.assertEqual(base64.b64decode(quote.document), PDF)
        self.assertEqual(quote.document_name, 'AN-2026-0457.pdf')
        self.assertEqual(quote.partner_id, contact.commercial_partner_id)
        self.assertIn('offer attached', quote.source_text)
        self.assertEqual(quote.state, 'draft', 'Not read automatically unless enabled.')

    def test_access(self):
        quote = self._quote().with_user(self.buyer)
        quote.read(['name'])
        quote.write({'quote_reference': 'X'})
        with self.assertRaises(AccessError):
            quote.unlink()
        employee = new_test_user(self.env, login='zenvio_aiq_employee', groups='base.group_user')
        with self.assertRaises(AccessError):
            quote.with_user(employee).read(['name'])

    def test_purchase_user_can_create_the_rfq(self):
        """Only Purchase administrators may write vendor prices; a buyer must still get their RFQ."""
        quote = self._quote(user_id=self.buyer.id)
        self._read(quote)
        quote.line_ids.filtered(lambda l: not l.product_id).product_id = self.rod
        action = quote.with_user(self.buyer).action_create_rfq()
        order = self.env['purchase.order'].browse(action['res_id'])
        self.assertEqual(order.partner_id, self.vendor)
        self.assertEqual(quote.state, 'done')
        self.assertEqual(self.bolt.seller_ids.price, 0.50)
        self.assertIn('Vendor prices were not updated', ''.join(quote.message_ids.mapped('body')))

    def test_forwarded_email_is_kept_when_reading_crashes(self):
        self.env['ir.config_parameter'].set_param('zenvio_ai_quote_reader.auto_read', 'True')
        msg = {'message_id': '<quote-2@rhein.example>', 'email_from': 'sales@rhein.example',
               'subject': 'Offer', 'body': '<p>Offer attached.</p>', 'attachments': [('q.pdf', PDF, {})]}
        model = type(self.env['zenvio.ai.quote'])
        with patch.object(model, '_call_ai', side_effect=RuntimeError('unexpected')), \
                mute_logger('odoo.addons.zenvio_ai_quote_reader.models.ai_quote'):
            quote = self.env['zenvio.ai.quote'].message_new(msg)
        self.assertEqual(quote.state, 'error')
        self.assertTrue(quote.document)
