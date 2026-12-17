import re
import time

from odoo import http
from odoo.tests import HttpCase, tagged
from odoo.tests.common import HOST
from odoo.tools import mute_logger

from .common import ZenvioDepartmentCase


@tagged('post_install', '-at_install')
class TestDepartmentLoginHttp(ZenvioDepartmentCase, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._zenvio_setup()
        cls.prod.write({
            'user_model_line_ids': [(0, 0, {'model_id': cls.employee_model.id, 'perm_unlink': False})],
            'user_domain_line_ids': [(0, 0, {'model_id': cls.employee_model.id,
                                             'domain': "[('department_id', '=', department.id)]"})],
        })

    def authenticate(self, user, password, **kwargs):
        session = super().authenticate(user, password, **kwargs)
        # Scope the test cookie to the server so login and user switching
        # replace it instead of sending the old and new session together.
        self.opener.cookies.clear(domain='', path='/', name='session_id')
        self.opener.cookies.set('session_id', session.sid, domain=HOST, path='/')
        return session

    def _employee_login(self, code, password):
        self.authenticate(None, None)
        page = self.url_open('/web/department/login').text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        return self.url_open('/web/department/login', allow_redirects=False,
                             data={'login_code': code, 'password': password, 'csrf_token': token})

    def _info(self):
        return self.make_jsonrpc_request('/web/session/get_session_info', {})

    def test_employee_login_and_rules(self):
        response = self._employee_login('zben', 'ben_pass1')
        self.assertEqual(response.status_code, 303)
        info = self._info()
        self.assertEqual(info['uid'], self.top.id)
        self.assertEqual(info['zenvio_department']['employee'], 'Ben')
        visible = self.make_jsonrpc_request('/web/dataset/call_kw/hr.employee/search', {
            'model': 'hr.employee', 'method': 'search', 'args': [[]], 'kwargs': {}})
        self.assertEqual(set(visible), set((self.ana | self.ben).ids))
        can_delete = self.make_jsonrpc_request('/web/dataset/call_kw/hr.employee/check_access_rights', {
            'model': 'hr.employee', 'method': 'check_access_rights', 'args': ['unlink', False], 'kwargs': {}})
        self.assertFalse(can_delete)

    def test_wrong_password_and_lock(self):
        for _attempt in range(5):
            self.assertEqual(self._employee_login('ZBEN', 'wrong').status_code, 200)
        response = self._employee_login('ZBEN', 'ben_pass1')
        self.assertIn('Too many failed attempts', response.text)
        # other employees and the Top Management user are not locked
        self.assertEqual(self._employee_login('ZANA', 'ana_pass1').status_code, 303)

    def test_disable_login(self):
        self.prod.user_disable_login = True
        response = self._employee_login('ZBEN', 'ben_pass1')
        self.assertIn('Login is disabled', response.text)

    def test_lock_applies_before_disabled_check(self):
        """A locked code must not reveal a correct password through the 'disabled' message."""
        self.prod.user_disable_login = True
        for _attempt in range(5):
            self._employee_login('ZBEN', 'wrong')
        response = self._employee_login('ZBEN', 'ben_pass1')
        self.assertIn('Too many failed attempts', response.text)
        self.assertNotIn('Login is disabled', response.text)

    def test_admin_switch_and_back(self):
        self.authenticate('admin', 'admin')
        result = self.make_jsonrpc_request(f'/web/department/switch/{self.line_ben.id}', {})
        self.assertEqual(result['url'], '/odoo')
        info = self._info()
        self.assertEqual(info['zenvio_department']['employee'], 'Ben')
        self.assertTrue(info['zenvio_department']['switched_from'])
        self.make_jsonrpc_request('/web/department/switch/back', {})
        info = self._info()
        self.assertEqual(info['uid'], self.env.ref('base.user_admin').id)
        self.assertNotIn('zenvio_department', info)

    def test_employee_cannot_switch_without_permission(self):
        self._employee_login('ZBEN', 'ben_pass1')
        self.assertEqual(self.make_jsonrpc_request('/web/department/switch/targets', {}), [])
        self.line_ben.can_switch = True
        targets = self.make_jsonrpc_request('/web/department/switch/targets', {})
        codes = {e['code'] for dept in targets for e in dept['employees']}
        self.assertEqual(codes, {'ZANA', 'ZCID'})

    # An employee's session is their Top Management user's session, narrowed by
    # a mark in it. Nothing an employee can do may remove that mark or hand them
    # the account behind it.

    def _web_login(self, login, password):
        page = self.url_open('/web/login').text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        return self.url_open('/web/login', allow_redirects=False,
                             data={'login': login, 'password': password, 'csrf_token': token})

    def _assert_still_ben(self):
        info = self._info()
        self.assertEqual((info.get('zenvio_department') or {}).get('employee'), 'Ben',
                         "the employee restrictions are gone")
        can_delete = self.make_jsonrpc_request('/web/dataset/call_kw/hr.employee/check_access_rights', {
            'model': 'hr.employee', 'method': 'check_access_rights', 'args': ['unlink', False], 'kwargs': {}})
        self.assertFalse(can_delete)

    def test_failed_login_keeps_restrictions(self):
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        self._assert_still_ben()
        self.assertEqual(self._web_login('nobody@example.com', 'wrong').status_code, 200)
        self._assert_still_ben()

    def test_failed_code_login_keeps_restrictions(self):
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        self.assertEqual(self._web_login('ZANA', 'wrong').status_code, 200)
        self._assert_still_ben()

    def test_empty_login_keeps_restrictions(self):
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        self._web_login('', '')
        self._assert_still_ben()

    def test_wrong_password_for_owner_keeps_restrictions(self):
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        self.assertEqual(self._web_login('zenvio_top', 'wrong').status_code, 200)
        self._assert_still_ben()

    def test_owner_login_in_same_browser_is_unrestricted(self):
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        self.assertEqual(self._web_login('zenvio_top', 'zenvio_top_pw').status_code, 303)
        info = self._info()
        self.assertEqual(info['uid'], self.top.id)
        self.assertNotIn('zenvio_department', info)

    def test_employee_cannot_change_owner_email(self):
        """A new email on the account would let the employee reset its password."""
        self.top.email = 'owner@example.com'
        self.assertEqual(self._employee_login('ZBEN', 'ben_pass1').status_code, 303)
        attempts = [
            ('res.users', self.top.id, {'email': 'thief@example.com'}),
            ('res.partner', self.top.partner_id.id, {'email': 'thief@example.com'}),
            ('res.users', self.env.ref('base.user_admin').id, {'email': 'thief@example.com'}),
        ]
        admin_email = self.env.ref('base.user_admin').email
        for model, res_id, vals in attempts:
            with mute_logger('odoo.http'):
                try:
                    self.make_jsonrpc_request(f'/web/dataset/call_kw/{model}/write', {
                        'model': model, 'method': 'write', 'args': [[res_id], vals], 'kwargs': {}})
                except Exception:  # noqa: BLE001 - refused is what we want
                    pass
            self.env.invalidate_all()
            self.assertEqual(self.top.email, 'owner@example.com', f"changed through {model}")
            self.assertEqual(self.env.ref('base.user_admin').email, admin_email)

    def test_switch_does_not_inherit_identity_check(self):
        """A password confirmed by the administrator a minute ago must not
        count as confirmed by the employee they switch into."""
        session = self.authenticate('admin', 'admin')
        session['identity-check-last'] = time.time()
        http.root.session_store.save(session)
        self.make_jsonrpc_request(f'/web/department/switch/{self.line_ben.id}', {})
        sid = self.opener.cookies['session_id']
        self.assertFalse(http.root.session_store.get(sid).get('identity-check-last'))
