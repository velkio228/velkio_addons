# -*- coding: utf-8 -*-
{
    'name': 'Zenvio State Based Access',
    'version': '18.0.1.0.2',
    'summary': 'State-based form, list and kanban view rules for users and groups. Set read-only fields and hide buttons by document status.',
    'description': """
Zenvio State Based Access
=========================

Configure form, list and kanban view behavior by model, record state, user or
group, and active company. Field modifiers and named button visibility apply
where supported by the view and widget. Notebook tabs, whole-form read-only
and chatter options belong to form views.
Rules can hide fields, make fields read-only or required, hide notebook pages
and buttons, make an entire form read-only, or hide its chatter.

Field, page, button, and whole-form behavior can be limited to selected values
of a selection or many2one state field. Rules apply per user after Odoo's shared
view cache and expressions are evaluated for each record in the web client.

This module controls the view interface. It does not replace Odoo access rights
or record rules for server-side data security. Chatter visibility is configured
per rule and is not state-dependent.
""",
    'author': 'Zenvio - Odoo Solutions',
    'maintainer': 'Zenvio - Odoo Solutions',
    'website': 'https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions',
    'support': 'zenvio.odoosolution@gmail.com',
    'category': 'Administration',
    'license': 'OPL-1',
    'depends': ['base', 'web', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/state_access_views.xml',
    ],
    'images': ['static/description/cover-18.png', 'static/description/screenshots/odoo18-state-fields.jpg', 'static/description/screenshots/odoo18-state-controls.jpg', 'static/description/screenshots/odoo18-state-rules.jpg'],
    'application': True,
    'installable': True,
}
