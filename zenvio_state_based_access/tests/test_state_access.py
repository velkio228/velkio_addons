from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestStateBasedAccess(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, 'state_user', groups='base.group_user,base.group_partner_manager')
        cls.other = new_test_user(cls.env, 'state_other', groups='base.group_user,base.group_partner_manager')
        cls.model = cls.env['ir.model']._get('res.partner')
        cls.type_field = cls.env['ir.model.fields']._get('res.partner', 'type')
        cls.view = cls.env['ir.ui.view'].create({
            'name': 'state access test form',
            'model': 'res.partner',
            'priority': 999,
            'arch': '''<form>
                <header><button name="action_archive" type="object" string="Archive"/></header>
                <sheet>
                    <field name="name"/>
                    <field name="email"/>
                    <field name="phone"/>
                    <notebook><page name="notes" string="Notes"><field name="comment"/></page></notebook>
                </sheet>
                <chatter/>
            </form>''',
        })

    def _values(self, *keys):
        Value = self.env['zenvio.state.access.value']
        Value._sync_values(self.type_field)
        return Value.search([('field_id', '=', self.type_field.id), ('value_key', 'in', keys)])

    def _rule(self, states=('invoice',), lines=(), **vals):
        return self.env['zenvio.state.access'].create(dict({
            'name': 'Test rule',
            'model_id': self.model.id,
            'state_field_id': self.type_field.id,
            'value_ids': [Command.set(self._values(*states).ids)] if states else [],
            'user_ids': [Command.set(self.user.ids)],
            'field_line_ids': [Command.create(dict(
                {'field_ids': [Command.set(self.env['ir.model.fields']._get('res.partner', name).ids)],
                 'invisible': False}, **flags)) for name, flags in lines],
        }, **vals))

    def _arch(self, user=None):
        view = self.env['res.partner'].with_user(user or self.user).get_view(self.view.id, 'form')
        return etree.fromstring(view['arch'])

    def _attr(self, xpath, attr, user=None):
        return self._arch(user).xpath(xpath)[0].get(attr)

    # What a rule does

    def test_hide_a_field_in_one_state(self):
        self._rule(lines=[('email', {'invisible': True})])
        self.assertEqual(self._attr("//field[@name='email']", 'invisible'), "type in ['invoice']")
        self.assertFalse(self._attr("//field[@name='phone']", 'invisible'))

    def test_the_state_field_is_loaded_for_the_browser(self):
        self._rule(lines=[('email', {'invisible': True})])
        view = self.env['res.partner'].with_user(self.user).get_view(self.view.id, 'form')
        self.assertIn('type', view['models']['res.partner'])
        self.assertTrue(etree.fromstring(view['arch']).xpath("//field[@name='type']"))

    def test_read_only_and_required(self):
        self._rule(lines=[('email', {'readonly': True}), ('phone', {'required': True})])
        self.assertEqual(self._attr("//field[@name='email']", 'readonly'), "type in ['invoice']")
        self.assertEqual(self._attr("//field[@name='phone']", 'required'), "type in ['invoice']")

    def test_no_state_selected_means_always(self):
        self._rule(states=(), lines=[('email', {'invisible': True})])
        self.assertEqual(self._attr("//field[@name='email']", 'invisible'), '1')

    def test_whole_form_read_only(self):
        self._rule(readonly_form=True)
        for name in ('name', 'email', 'phone'):
            self.assertEqual(self._attr(f"//field[@name='{name}']", 'readonly'), "type in ['invoice']")

    def test_hide_a_tab(self):
        rule = self._rule()
        rule.hide_page_ids = self.env['zenvio.state.access.node'].create({
            'model_id': self.model.id, 'node_type': 'page', 'attr_name': 'notes', 'attr_string': 'Notes',
        })
        self.assertEqual(self._attr("//page[@name='notes']", 'invisible'), "type in ['invoice']")

    def test_hide_a_button(self):
        rule = self._rule()
        rule.hide_button_ids = self.env['zenvio.state.access.node'].create({
            'model_id': self.model.id, 'node_type': 'button', 'attr_name': 'action_archive', 'attr_string': 'Archive',
        })
        self.assertEqual(self._attr("//button[@name='action_archive']", 'invisible'), "type in ['invoice']")

    def test_hide_the_chatter(self):
        self.assertTrue(self._arch().xpath('//chatter'))
        self._rule(hide_chatter=True)
        self.assertFalse(self._arch().xpath('//chatter'))

    # Who a rule applies to

    def test_other_users_are_not_affected(self):
        self._rule(lines=[('email', {'invisible': True})])
        self.assertFalse(self._attr("//field[@name='email']", 'invisible', user=self.other))

    def test_group_rule(self):
        group = self.env['res.groups'].create({'name': 'State test group'})
        self.other.group_ids = [Command.link(group.id)]
        self._rule(lines=[('email', {'invisible': True})],
                   user_ids=[Command.clear()], group_ids=[Command.set(group.ids)])
        self.assertTrue(self._attr("//field[@name='email']", 'invisible', user=self.other))
        self.assertFalse(self._attr("//field[@name='email']", 'invisible'))

    def test_rule_without_users_or_groups_applies_to_everyone(self):
        self._rule(lines=[('email', {'invisible': True})], user_ids=[Command.clear()])
        self.assertTrue(self._attr("//field[@name='email']", 'invisible', user=self.other))

    def test_rule_of_another_company_does_not_apply(self):
        company = self.env['res.company'].create({'name': 'State test company'})
        self._rule(lines=[('email', {'invisible': True})], company_ids=[Command.set(company.ids)])
        self.assertFalse(self._attr("//field[@name='email']", 'invisible'))

    def test_archived_rule_does_not_apply(self):
        self._rule(lines=[('email', {'invisible': True})]).active = False
        self.assertFalse(self._attr("//field[@name='email']", 'invisible'))

    # Who may see the configuration

    def test_employee_cannot_read_cached_record_names(self):
        field = self.env['ir.model.fields']._get('res.partner', 'title') or \
            self.env['ir.model.fields']._get('res.partner', 'country_id')
        self.env['zenvio.state.access.value'].create({
            'field_id': field.id, 'value_key': '999999', 'value_label': 'Name of a record they may not open',
        })
        with self.assertRaises(AccessError):
            self.env['zenvio.state.access.value'].with_user(self.user).search_read([], ['value_label'])

    def test_employee_cannot_read_cached_view_elements(self):
        with self.assertRaises(AccessError):
            self.env['zenvio.state.access.node'].with_user(self.user).search_read([], ['attr_string'])

    def test_employee_cannot_create_a_rule(self):
        with self.assertRaises(AccessError):
            self.env['zenvio.state.access'].with_user(self.user).create({
                'name': 'Mine', 'model_id': self.model.id, 'state_field_id': self.type_field.id,
            })

    def test_administrator_can_open_the_app_after_install(self):
        admin = self.env.ref('base.user_admin')
        self.assertTrue(admin.has_group('zenvio_state_based_access.group_zenvio_state_access_manager'))
