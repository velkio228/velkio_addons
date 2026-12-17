# -*- coding: utf-8 -*-
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestReaderFieldAccess(TransactionCase):
    """Starring and marking read need no write access, but they do need read access."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.author = new_test_user(cls.env, 'zenvio_author', groups='base.group_user')
        cls.stranger = new_test_user(cls.env, 'zenvio_stranger', groups='base.group_user')
        cls.private = cls.env['zenvio.notification'].with_user(cls.author).create({
            'name': 'My dentist', 'body': '<p>Ring them</p>', 'audience': 'me',
        })

    def test_author_can_star_their_own_reminder(self):
        self.private.with_user(self.author).write({'flagged': True})
        self.assertIn(self.author, self.private.sudo().flag_user_ids)

    def test_nobody_can_star_a_reminder_they_cannot_read(self):
        with self.assertRaises(AccessError):
            self.private.with_user(self.stranger).write({'flagged': True})
        self.assertNotIn(self.stranger, self.private.sudo().flag_user_ids)

    def test_nobody_can_mark_read_a_reminder_they_cannot_read(self):
        with self.assertRaises(AccessError):
            self.private.with_user(self.stranger).write({'is_read': True})
