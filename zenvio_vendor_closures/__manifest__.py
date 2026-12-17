{
    'name': 'Zenvio Vendor Closures',
    'version': '17.0.1.0.1',
    'summary': 'Record supplier shutdowns (Chinese New Year, summer, Diwali): arrival dates skip them, orders warn and buyers are reminded to order in time. Use a supplier holiday calendar to plan purchase orders.',
    'description': """
Zenvio Vendor Closures
======================

Suppliers close: Chinese New Year, August shutdowns, Diwali, Christmas.
Standard Odoo adds the vendor lead time to the order date as if the vendor
worked every day.

* Record closure periods on each vendor, or for many vendors at once.
* New purchase lines get an Expected Arrival that skips the closure days
  inside the lead time.
* Purchase orders show a warning when a line arrives inside a closure, with
  one button to move those lines to the first open day.
* A daily reminder tells the buyer to place orders before the vendor closes.
""",
    'category': 'Inventory/Purchase',
    'author': 'Zenvio - Odoo Solutions',
    'maintainer': 'Zenvio - Odoo Solutions',
    'website': 'https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions',
    'support': 'zenvio.odoosolution@gmail.com',
    'license': 'OPL-1',
    'price': 19.0,
    'currency': 'USD',
    'images': ['static/description/cover-17.png', 'static/description/screenshots/odoo17-vendor-calendar.jpg', 'static/description/screenshots/odoo17-vendor-list.jpg', 'static/description/screenshots/odoo17-vendor-dates.jpg'],
    'depends': ['purchase'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'views/vendor_closure_views.xml',
        'views/res_partner_views.xml',
        'views/purchase_order_views.xml',
        'wizard/vendor_closure_wizard_views.xml',
        'views/menu_views.xml',
    ],
    'application': False,
    'installable': True,
}
