import base64
import hashlib
import hmac
import json
from unittest.mock import patch

from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged


def order_payload(woo_id=601, status="on-hold", **extra):
    data = {
        "id": woo_id, "number": str(woo_id), "status": status, "customer_id": 0,
        "billing": {"first_name": "Ada", "last_name": "Buyer", "email": "ada@example.test"},
        "line_items": [{"product_id": 71, "name": "Mug", "sku": "MUG-1", "quantity": 2, "price": 12.5}],
    }
    data.update(extra)
    return data


def make_store(env):
    return env["woo.instance"].create({
        "name": "Test Store",
        "store_url": "https://shop.example.test",
        "consumer_key": "ck_test",
        "consumer_secret": "cs_test",
        "import_images": False,
    })


@tagged("post_install", "-at_install")
class TestWooPro(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.store = make_store(cls.env)
        cls.employee = new_test_user(cls.env, "woo_employee", groups="base.group_user")
        cls.salesperson = new_test_user(cls.env, "woo_salesperson", groups="sales_team.group_sale_salesman")
        cls.Orders = cls.env["woo.sale.order.mapping"]

    def _order(self):
        self.store._import_order_item(order_payload())
        order = self.Orders.search([("instance_id", "=", self.store.id), ("woo_id", "=", "601")]).sale_order_id
        order.user_id = self.salesperson
        return order

    def test_salesperson_can_open_an_imported_order(self):
        order = self._order()
        self.env.invalidate_all()
        data = order.with_user(self.salesperson).read(["name", "woo_status"])
        self.assertEqual(data[0]["woo_status"], "on-hold")

    def test_salesperson_confirming_updates_the_store(self):
        order = self._order()
        with patch.object(type(self.store), "_woo_request", return_value={}) as request:
            order.with_user(self.salesperson).action_confirm()
        request.assert_called_once_with("PUT", "orders/601", payload={"status": "processing"})
        mapping = self.Orders.search([("sale_order_id", "=", order.id)])
        self.assertEqual(mapping.woo_status, "processing")

    def test_store_unreachable_does_not_block_confirming(self):
        order = self._order()
        with patch("requests.request", side_effect=__import__("requests").ConnectionError("offline")), \
                self.assertLogs("odoo.addons.zenvio_woocommerce_connector.models.woo_instance", "ERROR"):
            order.with_user(self.salesperson).action_confirm()
        self.assertEqual(order.state, "sale")
        self.assertTrue(self.env["woo.sync.log"].search_count([
            ("instance_id", "=", self.store.id), ("operation", "=", "push_status"), ("state", "=", "failed"),
        ]))

    def test_employee_cannot_change_the_tax_mapping(self):
        with self.assertRaises(AccessError):
            self.env["woo.tax.mapping"].with_user(self.employee).create({
                "instance_id": self.store.id, "woo_id": "1", "name": "VAT",
            })

    def test_employee_cannot_change_the_variation_mapping(self):
        product = self.env["product.product"].create({"name": "Variant"})
        with self.assertRaises(AccessError):
            self.env["woo.variant.mapping"].with_user(self.employee).create({
                "instance_id": self.store.id, "woo_id": "1", "woo_parent_id": "2", "product_id": product.id,
            })

    def test_order_outside_the_chosen_statuses_waits(self):
        self.assertFalse(self.store._import_order_item(order_payload(602, status="pending")))
        self.assertFalse(self.Orders.search([("instance_id", "=", self.store.id)]))

    def test_cancelled_in_the_store_cancels_in_odoo(self):
        order = self._order()
        with patch.object(type(self.store), "_woo_request", return_value={}) as request:
            self.store._import_order_item(order_payload(status="cancelled"))
        self.assertEqual(order.state, "cancel")
        request.assert_not_called()

    def test_shipping_becomes_an_order_line(self):
        payload = order_payload(shipping_lines=[{"method_title": "Courier", "total": "7.00"}])
        self.store._import_order_item(payload)
        order = self.Orders.search([("instance_id", "=", self.store.id)]).sale_order_id
        line = order.order_line.filtered(lambda l: l.name == "Courier")
        self.assertEqual(line.price_unit, 7.0)

    def test_no_tax_mode_clears_product_and_shipping_taxes(self):
        self.store.tax_mode = "none"
        payload = order_payload(shipping_lines=[{"method_title": "Courier", "total": "7.00"}])
        self.store._import_order_item(payload)
        order = self.Orders.search([("instance_id", "=", self.store.id)]).sale_order_id
        self.assertEqual(len(order.order_line), 2)
        self.assertFalse(order.order_line.tax_ids)

    def test_automatic_sync_survives_one_broken_order(self):
        broken = order_payload(600)
        broken["line_items"][0]["quantity"] = "not a number"
        self.store.write({"sync_products": False, "sync_customers": False, "sync_stock": False, "auto_sync": True})
        with patch.object(type(self.store), "_paged_get", return_value=[broken, order_payload(601)]):
            self.store._run_auto_sync()
        self.assertEqual(self.Orders.search([("instance_id", "=", self.store.id)]).mapped("woo_id"), ["601"])
        self.assertTrue(self.store.last_auto_sync)


@tagged("post_install", "-at_install")
class TestWooWebhook(HttpCase):

    def setUp(self):
        super().setUp()
        self.store = make_store(self.env)
        self.store.webhook_secret = "test-webhook-secret"
        self.body = json.dumps(order_payload(603)).encode()

    def _post(self, signature):
        headers = {"Content-Type": "application/json", "X-WC-Webhook-Topic": "order.created"}
        if signature is not None:
            headers["X-WC-Webhook-Signature"] = signature
        return self.url_open(f"/zenvio/woo/webhook/{self.store.id}", data=self.body, headers=headers)

    def _imported(self):
        self.env.invalidate_all()
        return self.env["woo.sale.order.mapping"].search_count([
            ("instance_id", "=", self.store.id), ("woo_id", "=", "603"),
        ])

    def test_unsigned_call_imports_nothing(self):
        self.assertEqual(self._post(None).status_code, 200)
        self.assertFalse(self._imported())

    def test_wrong_signature_is_refused(self):
        self.assertEqual(self._post("bm90LXRoZS1zaWduYXR1cmU=").status_code, 401)
        self.assertFalse(self._imported())

    def test_signed_call_imports_the_order(self):
        digest = hmac.new(b"test-webhook-secret", self.body, hashlib.sha256).digest()
        self.assertEqual(self._post(base64.b64encode(digest).decode()).status_code, 200)
        self.assertTrue(self._imported())
