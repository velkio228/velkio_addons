from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


def order_payload(woo_id=501, currency=None, **extra):
    data = {
        "id": woo_id, "number": str(woo_id), "status": "processing", "customer_id": 0,
        "billing": {"first_name": "Ada", "last_name": "Buyer", "email": "ada@example.test"},
        "line_items": [{"product_id": 71, "name": "Mug", "sku": "MUG-1", "quantity": 2, "price": 12.5}],
    }
    if currency:
        data["currency"] = currency
    data.update(extra)
    return data


@tagged("post_install", "-at_install")
class TestWooConnector(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.store = cls.env["woo.instance"].create({
            "name": "Test Store",
            "store_url": "https://shop.example.test",
            "consumer_key": "ck_test",
            "consumer_secret": "cs_test",
        })
        cls.employee = new_test_user(cls.env, "woo_employee", groups="base.group_user")
        cls.manager = new_test_user(
            cls.env, "woo_manager",
            groups="base.group_user,base.group_partner_manager,sales_team.group_sale_manager,product.group_product_manager")
        cls.Orders = cls.env["woo.sale.order.mapping"]

    def _import_orders(self, payloads, user=None):
        store = self.store.with_user(user) if user else self.store
        with patch.object(type(store), "_paged_get", return_value=payloads):
            return store._import_orders()

    # Who may see and change a store

    def test_employee_cannot_read_the_api_keys(self):
        for field in ("consumer_key", "consumer_secret"):
            with self.assertRaises(AccessError):
                self.store.with_user(self.employee).read([field])

    def test_employee_cannot_point_the_store_at_another_server(self):
        with self.assertRaises(AccessError):
            self.store.with_user(self.employee).write({"store_url": "https://elsewhere.example.test"})

    def test_employee_cannot_add_or_delete_a_store(self):
        with self.assertRaises(AccessError):
            self.env["woo.instance"].with_user(self.employee).create({
                "name": "Mine", "store_url": "https://x.example.test",
                "consumer_key": "a", "consumer_secret": "b",
            })
        with self.assertRaises(AccessError):
            self.store.with_user(self.employee).unlink()

    def test_sales_manager_can_import_orders(self):
        self.assertEqual(self._import_orders([order_payload()], user=self.manager), 1)
        order = self.Orders.search([("instance_id", "=", self.store.id), ("woo_id", "=", "501")]).sale_order_id
        self.assertEqual(order.order_line.product_uom_qty, 2)
        self.assertEqual(order.order_line.price_unit, 12.5)

    # Imports

    def test_importing_twice_creates_one_order(self):
        self.assertEqual(self._import_orders([order_payload()]), 1)
        self.assertEqual(self._import_orders([order_payload()]), 0)
        self.assertEqual(self.Orders.search_count([("instance_id", "=", self.store.id)]), 1)

    def test_importing_a_product_twice_updates_it(self):
        item = {"id": 71, "name": "Mug", "sku": "MUG-1", "regular_price": "12.50"}
        first = self.store._import_product_item(item)
        again = self.store._import_product_item(dict(item, name="Big Mug", regular_price="15"))
        self.assertEqual(first, again)
        self.assertEqual((again.name, again.list_price), ("Big Mug", 15.0))

    def test_importing_a_customer_twice_updates_it(self):
        item = {"id": 9, "first_name": "Ada", "last_name": "Buyer", "email": "ada@example.test"}
        first = self.store._import_customer_item(item)
        again = self.store._import_customer_item(dict(item, last_name="Shopper"))
        self.assertEqual(first, again)
        self.assertEqual(again.name, "Ada Shopper")

    # Currency

    def _other_currency(self):
        code = "EUR" if self.company.currency_id.name != "EUR" else "USD"
        currency = self.env["res.currency"].with_context(active_test=False).search([("name", "=", code)])
        currency.active = True
        self.env["product.pricelist"].search([("currency_id", "=", currency.id)]).active = False
        return currency

    def test_order_in_another_currency_uses_a_pricelist_in_that_currency(self):
        currency = self._other_currency()
        pricelist = self.env["product.pricelist"].create({"name": "Store currency", "currency_id": currency.id})
        self.assertEqual(self._import_orders([order_payload(currency=currency.name)]), 1)
        order = self.Orders.search([("instance_id", "=", self.store.id)]).sale_order_id
        self.assertEqual(order.pricelist_id, pricelist)
        self.assertEqual(order.currency_id, currency)

    def test_order_in_a_currency_without_a_pricelist_is_not_imported_at_the_wrong_value(self):
        currency = self._other_currency()
        self.assertEqual(self._import_orders([order_payload(currency=currency.name)]), 0)
        self.assertFalse(self.Orders.search([("instance_id", "=", self.store.id)]))
        log = self.env["woo.sync.log"].search([("instance_id", "=", self.store.id), ("state", "=", "failed")])
        self.assertIn(currency.name, log.message)

    def test_one_broken_order_does_not_stop_the_others(self):
        broken = order_payload(500)
        broken["line_items"][0]["quantity"] = "not a number"
        self.assertEqual(self._import_orders([broken, order_payload(501)]), 1)
        self.assertEqual(self.Orders.search([("instance_id", "=", self.store.id)]).mapped("woo_id"), ["501"])
        log = self.env["woo.sync.log"].search([("instance_id", "=", self.store.id), ("state", "=", "failed")])
        self.assertIn("500", log.message)

    def test_order_from_a_store_without_a_warehouse_can_be_confirmed(self):
        self.assertFalse(self.store.warehouse_id)
        self._import_orders([order_payload()])
        order = self.Orders.search([("instance_id", "=", self.store.id)]).sale_order_id
        order.action_confirm()
        self.assertEqual(order.state, "sale")
