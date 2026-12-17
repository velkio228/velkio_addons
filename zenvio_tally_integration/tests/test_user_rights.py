# -*- coding: utf-8 -*-
"""Everyday users have no rights on the connector's tables; their work must still reach Tally."""
from unittest.mock import patch

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from ..services import tally_transport


@tagged("post_install", "-at_install")
class TestTallyUserRights(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.env["tally.instance"].search([
            ("company_id", "=", cls.company.id), ("active", "=", True),
        ]).write({"active": False})
        cls.instance = cls.env["tally.instance"].create({
            "name": "Rights Test Tally",
            "company_id": cls.company.id,
            "tally_company": "Rights Test Company",
            "tally_base_url": "http://tally.invalid:9000",
            "direct_auto_pull": False,
            "odoo_role": "full",
        })
        cls.configs = {entity: cls.env["tally.entity.config"].create({
            "instance_id": cls.instance.id, "entity": entity,
            "direction": "odoo_to_tally", "source_of_truth": "odoo", "enabled": True,
        }) for entity in ("sales", "ledger")}
        groups = "base.group_user,base.group_partner_manager,account.group_account_invoice"
        company = {"company_id": cls.company.id, "company_ids": [Command.set(cls.company.ids)]}
        cls.clerk = new_test_user(cls.env, "tally_clerk", groups=groups, **company)
        cls.operator = new_test_user(
            cls.env, "tally_operator",
            groups=groups + ",zenvio_tally_integration.group_tally_user", **company)

    def _queued(self, entity, record):
        return self.env["tally.sync.queue"].search([
            ("instance_id", "=", self.instance.id), ("entity", "=", entity),
            ("odoo_model_name", "=", record._name), ("odoo_res_id", "=", record.id),
        ])

    def _invoice(self):
        return self.init_invoice("out_invoice", partner=self.partner_a, amounts=[100])

    def test_invoice_posted_by_an_invoicing_user_is_queued(self):
        move = self._invoice()
        move.with_user(self.clerk).action_post()
        self.assertEqual(move.state, "posted")
        self.assertTrue(self._queued("sales", move))

    def test_invoice_posted_by_a_tally_user_is_queued(self):
        move = self._invoice()
        move.with_user(self.operator).action_post()
        self.assertTrue(self._queued("sales", move))

    def test_contact_created_by_a_user_is_queued(self):
        partner = self.env["res.partner"].with_user(self.clerk).create(
            {"name": "Clerk Customer", "company_id": self.company.id})
        self.assertTrue(self._queued("ledger", partner))

    def test_tally_user_can_post_a_document_on_demand(self):
        self.configs["sales"].direction = "tally_to_odoo"
        move = self._invoice()
        move.action_post()
        self.assertFalse(self._queued("sales", move))
        with patch.object(tally_transport, "post_xml",
                          return_value="<RESPONSE><CREATED>1</CREATED></RESPONSE>"):
            result = move.with_user(self.operator).action_tally_post()
        self.assertEqual(result["params"]["type"], "success", result["params"])
        self.assertEqual(self._queued("sales", move).state, "acked")

    def test_posting_on_demand_needs_the_tally_group(self):
        self.configs["sales"].direction = "tally_to_odoo"
        move = self._invoice()
        move.action_post()
        with self.assertRaises(AccessError):
            move.with_user(self.clerk).action_tally_post()
        self.assertFalse(self._queued("sales", move))
