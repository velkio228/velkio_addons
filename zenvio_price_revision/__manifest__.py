{
    'name': 'Zenvio Price Revision Notice',
    'version': '18.0.1.0.2',
    'summary': 'Announce price changes properly: find the customers affected, send each one a price revision letter, '
               'and update prices and open quotations on the effective date. Send a price increase notice before updating sales prices.',
    'description': """
Zenvio Price Revision Notice
============================

Prices go up (or down). Customers should hear it from you first, with a clear
effective date, and quotations already sent should not quietly keep the old
price.

* Prepare a price revision: products, new prices (or a % change) and an
  effective date.
* Find the customers affected: open quotations with those products and
  customers who bought them recently.
* Send each customer a price revision letter (email + PDF) that lists only the
  products that concern them.
* On the effective date, list prices are updated and open quotations at the
  old price are repriced, with a note in their chatter.
""",
    'category': 'Sales/Sales',
    'author': 'Zenvio - Odoo Solutions',
    'maintainer': 'Zenvio - Odoo Solutions',
    'website': 'https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions',
    'support': 'zenvio.odoosolution@gmail.com',
    'license': 'OPL-1',
    'price': 29.0,
    'currency': 'USD',
    'images': ['static/description/cover-18.png', 'static/description/screenshots/odoo18-price-detail.jpg', 'static/description/screenshots/odoo18-price-letter.jpg', 'static/description/screenshots/odoo18-price-schedule.jpg'],
    'depends': ['sale_management', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'data/ir_cron.xml',
        'report/price_revision_report.xml',
        'data/mail_template.xml',
        'wizard/price_revision_wizard_views.xml',
        'views/price_revision_views.xml',
        'views/menu_views.xml',
    ],
    'application': False,
    'installable': True,
}
