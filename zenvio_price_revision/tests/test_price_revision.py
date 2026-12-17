from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestPriceRevision(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.today = fields.Date.context_today(cls.env['zenvio.price.revision'])
        Product = cls.env['product.template']
        cls.bolt = Product.create({'name': 'Zenvio Bolt', 'list_price': 10.0, 'sale_ok': True})
        cls.nut = Product.create({'name': 'Zenvio Nut', 'list_price': 4.0, 'sale_ok': True})
        cls.other = Product.create({'name': 'Zenvio Washer', 'list_price': 1.0, 'sale_ok': True})
        Partner = cls.env['res.partner']
        cls.quoted = Partner.create({'name': 'Quoted Customer', 'email': 'quoted@example.com', 'is_company': True})
        cls.contact = Partner.create({'name': 'Quoted Contact', 'parent_id': cls.quoted.id,
                                      'email': 'contact@example.com'})
        cls.buyer = Partner.create({'name': 'Recent Buyer', 'email': 'buyer@example.com'})
        cls.no_mail = Partner.create({'name': 'No Email Buyer'})
        cls.old_buyer = Partner.create({'name': 'Old Buyer', 'email': 'old@example.com'})
        cls.unrelated = Partner.create({'name': 'Unrelated', 'email': 'unrelated@example.com'})

        cls.quotation = cls._order(cls.contact, [(cls.bolt, 10.0), (cls.nut, 3.5)])  # nut negotiated
        cls.sold = cls._order(cls.buyer, [(cls.bolt, 10.0)], confirm=True)
        cls._order(cls.no_mail, [(cls.nut, 4.0)], confirm=True)
        old = cls._order(cls.old_buyer, [(cls.bolt, 10.0)], confirm=True)
        old.date_order = fields.Datetime.now() - timedelta(days=500)
        cls._order(cls.unrelated, [(cls.other, 1.0)])

        cls.salesman = new_test_user(cls.env, login='zenvio_rev_salesman', email='salesman@example.com',
                                     groups='sales_team.group_sale_salesman_all_leads')
        cls.manager = new_test_user(cls.env, login='zenvio_rev_manager', email='manager@example.com',
                                    groups='sales_team.group_sale_manager')

    @classmethod
    def _order(cls, partner, lines, confirm=False):
        order = cls.env['sale.order'].create({
            'partner_id': partner.id,
            'order_line': [fields.Command.create({
                'product_id': template.product_variant_id.id, 'product_uom_qty': 2, 'price_unit': price,
            }) for template, price in lines],
        })
        if confirm:
            order.action_confirm()
        return order

    def _revision(self, **values):
        return self.env['zenvio.price.revision'].create({
            'effective_date': self.today + timedelta(days=30),
            'line_ids': [fields.Command.create({'product_tmpl_id': self.bolt.id, 'new_price': 11.0}),
                         fields.Command.create({'product_tmpl_id': self.nut.id, 'new_price': 4.5})],
            **values,
        })

    def test_wizard_percent_and_rounding(self):
        wizard = self.env['zenvio.price.revision.wizard'].with_context(
            active_model='product.template', active_ids=[self.bolt.id, self.nut.id]).create({
                'percent': 7.0, 'rounding': 0.5})
        self.assertEqual(wizard.product_tmpl_ids, self.bolt | self.nut)
        action = wizard.action_add()
        revision = self.env['zenvio.price.revision'].browse(action['res_id'])
        prices = {line.product_tmpl_id: line for line in revision.line_ids}
        self.assertEqual(prices[self.bolt].old_price, 10.0)
        self.assertEqual(prices[self.bolt].new_price, 10.5)  # 10.70 rounded to 0.50
        self.assertEqual(prices[self.nut].new_price, 4.5)    # 4.28 rounded to 0.50
        self.assertAlmostEqual(prices[self.bolt].change_percent, 5.0)
        self.assertTrue(revision.name.startswith('PRN/'))
        # Adding again to the same revision does not duplicate products.
        self.env['zenvio.price.revision.wizard'].create({
            'revision_id': revision.id, 'product_tmpl_ids': [fields.Command.set([self.bolt.id, self.other.id])],
            'percent': 10.0}).action_add()
        self.assertEqual(revision.line_ids.product_tmpl_id, self.bolt | self.nut | self.other)

    def test_find_affected_customers(self):
        revision = self._revision()
        revision.action_find_customers()
        recipients = {r.partner_id: r for r in revision.recipient_ids}
        # The company of a quoted contact is notified, plus recent buyers; old and unrelated are not.
        self.assertEqual(set(recipients), {self.quoted, self.buyer, self.no_mail})
        self.assertEqual(recipients[self.quoted].product_tmpl_ids, self.bolt | self.nut)
        self.assertEqual(recipients[self.quoted].quotation_ids, self.quotation)
        self.assertEqual(recipients[self.buyer].line_ids.product_tmpl_id, self.bolt)
        self.assertEqual(revision.quotation_ids, self.quotation)
        revision.lookback_days = 0
        revision.action_find_customers()
        self.assertEqual(revision.recipient_ids.partner_id, self.quoted)

    def test_send_notice(self):
        revision = self._revision()
        revision.action_send_notice()
        self.assertEqual(revision.state, 'notified')
        by_partner = {r.partner_id: r for r in revision.recipient_ids}
        self.assertEqual(by_partner[self.quoted].state, 'sent')
        self.assertEqual(by_partner[self.no_mail].state, 'no_email')
        mails = self.env['mail.mail'].search([('recipient_ids', 'in', self.quoted.id)])
        self.assertTrue(mails, 'The customer gets an email.')
        self.assertIn(revision.name, mails[-1].subject)
        self.assertTrue(mails[-1].attachment_ids, 'The letter is attached.')
        self.assertFalse(self.env['mail.mail'].search([('recipient_ids', 'in', self.unrelated.id)]))
        with self.assertRaises(UserError):
            revision.action_send_notice()

    def test_letter_renders(self):
        revision = self._revision()
        revision.action_find_customers()
        recipient = revision.recipient_ids.filtered(lambda r: r.partner_id == self.quoted)
        html = self.env['ir.actions.report']._render_qweb_html(
            'zenvio_price_revision.report_price_revision_letter', recipient.ids)[0].decode()
        self.assertIn('Price Revision Notice', html)
        self.assertIn('Zenvio Bolt', html)
        self.assertIn(self.quotation.name, html)

    def test_apply_updates_prices_and_open_quotations(self):
        revision = self._revision()
        revision.action_send_notice()
        revision.with_user(self.manager).action_apply()
        self.assertEqual(revision.state, 'applied')
        self.assertEqual(self.bolt.list_price, 11.0)
        self.assertEqual(self.nut.list_price, 4.5)
        lines = {l.product_id.product_tmpl_id: l for l in self.quotation.order_line}
        self.assertEqual(lines[self.bolt].price_unit, 11.0, 'Line at the old price is repriced.')
        self.assertEqual(lines[self.nut].price_unit, 3.5, 'Negotiated price is kept.')
        self.assertEqual(self.sold.order_line.price_unit, 10.0, 'Confirmed orders never change.')
        self.assertIn(revision.name, self.quotation.message_ids[0].body)

    def test_apply_without_quotation_update(self):
        revision = self._revision(update_quotations=False)
        revision.with_user(self.manager).action_apply()
        self.assertEqual(self.bolt.list_price, 11.0)
        self.assertEqual(self.quotation.order_line.filtered(
            lambda l: l.product_id.product_tmpl_id == self.bolt).price_unit, 10.0)

    def test_cron_applies_only_due_notified(self):
        due = self._revision()
        due.action_send_notice()
        due.effective_date = self.today
        later = self._revision(line_ids=[fields.Command.create({'product_tmpl_id': self.other.id, 'new_price': 2.0})])
        later.action_send_notice()
        draft = self._revision(effective_date=self.today,
                               line_ids=[fields.Command.create({'product_tmpl_id': self.other.id, 'new_price': 3.0})])
        applied = self.env['zenvio.price.revision']._cron_apply_due()
        self.assertEqual(applied, due)
        self.assertEqual((due.state, later.state, draft.state), ('applied', 'notified', 'draft'))
        self.assertEqual(self.other.list_price, 1.0)

    def test_access_and_rules(self):
        revision = self._revision().with_user(self.salesman)
        revision.read(['name'])
        revision.action_find_customers()
        with self.assertRaises(AccessError):
            revision.action_apply()
        with self.assertRaises(AccessError):
            revision.unlink()
        with self.assertRaises(UserError):
            self._revision(effective_date=self.today - timedelta(days=1)).action_send_notice()
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.env.cr.savepoint():
            self._revision(line_ids=[fields.Command.create({'product_tmpl_id': self.bolt.id, 'new_price': 1.0}),
                                     fields.Command.create({'product_tmpl_id': self.bolt.id, 'new_price': 2.0})])
        # Price revisions are company-wide: employees and own-documents salespeople cannot open them.
        for login, groups in (('zenvio_rev_employee', 'base.group_user'),
                              ('zenvio_rev_own_docs', 'sales_team.group_sale_salesman')):
            user = new_test_user(self.env, login=login, groups=groups)
            with self.assertRaises(AccessError):
                revision.with_user(user).read(['name'])

    def test_salesperson_cannot_change_list_prices_through_the_nightly_job(self):
        """The scheduled action applies sent revisions as superuser."""
        revision = self._revision(effective_date=self.today).with_user(self.salesman)
        with self.assertRaises(AccessError):
            revision.action_send_notice()
        with self.assertRaises(AccessError):
            revision.write({'state': 'notified'})
        with self.assertRaises(AccessError):
            self.env['zenvio.price.revision'].with_user(self.salesman).create({'state': 'notified'})
        self.env['zenvio.price.revision']._cron_apply_due()
        self.assertEqual(self.bolt.list_price, 10.0)

    def test_salesperson_cannot_alter_a_sent_revision(self):
        revision = self._revision()
        revision.with_user(self.manager).action_send_notice()
        as_sales = revision.with_user(self.salesman)
        line = as_sales.line_ids[0]
        with self.assertRaises(AccessError):
            as_sales.write({'effective_date': self.today})
        with self.assertRaises(AccessError):
            line.write({'new_price': 0.01})
        with self.assertRaises(AccessError):
            line.unlink()
        with self.assertRaises(AccessError):
            self.env['zenvio.price.revision.line'].with_user(self.salesman).create(
                {'revision_id': revision.id, 'product_tmpl_id': self.other.id, 'new_price': 0.01})

    def test_salesperson_can_still_prepare_a_draft(self):
        revision = self.env['zenvio.price.revision'].with_user(self.salesman).create({
            'line_ids': [fields.Command.create({'product_tmpl_id': self.bolt.id, 'new_price': 12.0})]})
        revision.line_ids.new_price = 12.5
        revision.action_find_customers()
        self.assertEqual(revision.state, 'draft')
