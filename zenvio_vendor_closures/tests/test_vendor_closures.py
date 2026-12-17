from datetime import date, datetime, timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

from odoo.addons.zenvio_vendor_closures.models.closure_tools import closure_extra_days, next_open_date


@tagged('post_install', '-at_install')
class TestVendorClosures(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Closure = cls.env['zenvio.vendor.closure']
        cls.vendor = cls.env['res.partner'].create({'name': 'Zenvio Test Factory', 'is_company': True})
        cls.other_vendor = cls.env['res.partner'].create({'name': 'Zenvio Other Factory', 'is_company': True})
        cls.product = cls.env['product.product'].create({
            'name': 'Zenvio Widget',
            'purchase_ok': True,
            'seller_ids': [(0, 0, {'partner_id': cls.vendor.id, 'delay': 10, 'price': 5.0})],
        })
        cls.cny = cls.Closure.create({
            'name': 'Chinese New Year',
            'partner_id': cls.vendor.id,
            'date_from': date(2027, 1, 8),
            'date_to': date(2027, 1, 14),
        })
        cls.buyer = new_test_user(cls.env, login='zenvio_buyer', groups='purchase.group_purchase_user')
        cls.manager = new_test_user(cls.env, login='zenvio_purchase_mgr', groups='purchase.group_purchase_manager')
        cls.employee = new_test_user(cls.env, login='zenvio_employee', groups='base.group_user')

    def _order(self, partner=None, **values):
        return self.env['purchase.order'].create({
            'partner_id': (partner or self.vendor).id,
            'date_order': datetime(2027, 1, 4, 8, 0),
            'order_line': [(0, 0, {'product_id': self.product.id, 'product_qty': 3})],
            **values,
        })

    def test_extra_days_calculation(self):
        d = date
        self.assertEqual(closure_extra_days(d(2027, 1, 4), d(2027, 1, 6), [(d(2027, 1, 8), d(2027, 1, 14))]), 0)
        # A closure fully inside the lead time adds all its days.
        self.assertEqual(closure_extra_days(d(2027, 1, 4), d(2027, 1, 14), [(d(2027, 1, 8), d(2027, 1, 14))]), 7)
        # Ordered while closed: only the remaining closed days count.
        self.assertEqual(closure_extra_days(d(2027, 1, 10), d(2027, 1, 20), [(d(2027, 1, 8), d(2027, 1, 14))]), 5)
        # The longer lead time now reaches a second closure, which counts too.
        self.assertEqual(closure_extra_days(d(2027, 1, 4), d(2027, 1, 14),
                                            [(d(2027, 1, 18), d(2027, 1, 19)), (d(2027, 1, 8), d(2027, 1, 14))]), 9)
        self.assertEqual(next_open_date(d(2027, 1, 9), [(d(2027, 1, 8), d(2027, 1, 14)), (d(2027, 1, 15), d(2027, 1, 16))]),
                         d(2027, 1, 17))

    def test_new_line_arrival_skips_closure(self):
        order = self._order()
        # 4 Jan + 10 days lead time = 14 Jan, plus the 7 closed days = 21 Jan.
        self.assertEqual(order.order_line.date_planned.date(), date(2027, 1, 21))
        self.assertFalse(order.zenvio_closure_warning)
        # Another vendor without closures keeps the standard lead time.
        self.env['product.supplierinfo'].create({'partner_id': self.other_vendor.id, 'delay': 10, 'price': 6.0,
                                                 'product_tmpl_id': self.product.product_tmpl_id.id})
        other = self._order(partner=self.other_vendor)
        self.assertEqual(other.order_line.date_planned.date(), date(2027, 1, 14))

    def test_warning_and_move_to_first_open_day(self):
        order = self._order()
        order.order_line.date_planned = datetime(2027, 1, 10, 9, 0)
        self.assertEqual(order.order_line.zenvio_closure_id, self.cny)
        self.assertIn('Chinese New Year', order.zenvio_closure_warning)
        order.action_zenvio_move_past_closures()
        self.assertEqual(order.order_line.date_planned, datetime(2027, 1, 15, 9, 0))
        self.assertFalse(order.zenvio_closure_warning)

    def test_constraints(self):
        with self.assertRaises(ValidationError):
            self.Closure.create({'name': 'Overlap', 'partner_id': self.vendor.id,
                                 'date_from': date(2027, 1, 12), 'date_to': date(2027, 1, 20)})
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.env.cr.savepoint():
            self.Closure.create({'name': 'Backwards', 'partner_id': self.other_vendor.id,
                                 'date_from': date(2027, 3, 5), 'date_to': date(2027, 3, 1)})
        self.assertEqual(self.cny.duration_days, 7)
        self.assertEqual(self.cny.order_deadline, date(2026, 12, 25))

    def test_reminder_sent_once(self):
        today = fields.Date.context_today(self.Closure)
        closure = self.Closure.create({'name': 'Summer shutdown', 'partner_id': self.other_vendor.id,
                                       'date_from': today + timedelta(days=10), 'date_to': today + timedelta(days=20),
                                       'notice_days': 14, 'user_id': self.buyer.id})
        later = self.Closure.create({'name': 'Christmas', 'partner_id': self.other_vendor.id,
                                     'date_from': today + timedelta(days=60), 'date_to': today + timedelta(days=65)})
        sent = self.Closure._cron_closure_reminders()
        self.assertIn(closure, sent)
        self.assertNotIn(later, sent)
        self.assertTrue(closure.reminder_done)
        self.assertEqual(closure.activity_ids.user_id, self.buyer)
        self.Closure._cron_closure_reminders()
        self.assertEqual(len(closure.activity_ids), 1)

    def test_access_rights(self):
        with self.assertRaises(AccessError):
            self.cny.with_user(self.employee).read(['name'])
        closure = self.Closure.with_user(self.buyer).create({
            'name': 'Diwali', 'partner_id': self.other_vendor.id,
            'date_from': date(2027, 10, 28), 'date_to': date(2027, 11, 3)})
        with self.assertRaises(AccessError):
            closure.unlink()
        closure.with_user(self.manager).unlink()
        self.assertFalse(closure.exists())

    def test_other_company_closure_ignored(self):
        company_b = self.env['res.company'].create({'name': 'Zenvio Company B'})
        self.cny.company_id = company_b
        order = self._order()
        self.assertEqual(order.order_line.date_planned.date(), date(2027, 1, 14))
        self.assertFalse(self.Closure.with_user(self.buyer).search([('id', '=', self.cny.id)]))

    def test_wizard_and_copy_next_year(self):
        wizard = self.env['zenvio.vendor.closure.wizard'].with_user(self.buyer).with_context(
            active_model='res.partner', active_ids=[self.vendor.id, self.other_vendor.id]).create({
                'name': 'August shutdown', 'date_from': date(2027, 8, 2), 'date_to': date(2027, 8, 20)})
        self.assertEqual(wizard.partner_ids, self.vendor | self.other_vendor)
        action = wizard.action_create_closures()
        created = self.Closure.search(action['domain'])
        self.assertEqual(created.partner_id, self.vendor | self.other_vendor)
        self.assertEqual(self.vendor.zenvio_closure_count, 2)
        self.cny.action_copy_next_year()
        copy = self.Closure.search([('partner_id', '=', self.vendor.id), ('date_from', '=', date(2028, 1, 8))])
        self.assertEqual(copy.date_to, date(2028, 1, 14))
        self.assertEqual(copy.name, 'Chinese New Year')

    def test_reminder_survives_a_buyer_without_access(self):
        """One closure given to someone outside Purchase must not stop the reminders for everyone."""
        today = fields.Date.context_today(self.Closure)
        orphan = self.Closure.create({'name': 'Stocktake', 'partner_id': self.other_vendor.id,
                                      'date_from': today + timedelta(days=5), 'date_to': today + timedelta(days=6),
                                      'user_id': self.employee.id})
        normal = self.Closure.create({'name': 'Audit', 'partner_id': self.other_vendor.id,
                                      'date_from': today + timedelta(days=8), 'date_to': today + timedelta(days=9),
                                      'user_id': self.buyer.id})
        self.Closure._cron_closure_reminders()
        self.assertEqual(normal.activity_ids.user_id, self.buyer)
        self.assertTrue(orphan.activity_ids, 'Someone must still be told.')
        self.assertNotEqual(orphan.activity_ids.user_id, self.employee)

    def test_reminder_again_when_the_closure_moves(self):
        today = fields.Date.context_today(self.Closure)
        closure = self.Closure.create({'name': 'Summer', 'partner_id': self.other_vendor.id,
                                       'date_from': today + timedelta(days=10), 'date_to': today + timedelta(days=20),
                                       'user_id': self.buyer.id})
        self.Closure._cron_closure_reminders()
        self.assertTrue(closure.reminder_done)
        closure.note = 'Call before ordering'
        self.assertTrue(closure.reminder_done, 'Editing a note must not send the reminder again.')
        closure.write({'date_from': today + timedelta(days=40), 'date_to': today + timedelta(days=50)})
        self.assertFalse(closure.reminder_done, 'New dates need a new reminder.')
        closure.notice_days = 60
        self.assertIn(closure, self.Closure._cron_closure_reminders())
