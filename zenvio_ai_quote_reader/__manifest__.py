{
    'name': 'Zenvio AI Supplier Quote Reader',
    'version': '17.0.1.0.1',
    'summary': 'Turn supplier quotation PDFs, images and emails into draft RFQs with Claude AI: items, prices, '
               'discounts, lead times and validity read for you, products matched, vendor prices updated. Create a purchase RFQ from a supplier PDF or a vendor email.',
    'description': """
Zenvio AI Supplier Quote Reader
===============================

Suppliers answer with PDFs, scans and emails. Typing them into Odoo is slow and error-prone.

* Upload the supplier quotation (PDF or image) or paste the email text.
* Claude reads the supplier, quote number, dates, currency, payment terms, lead times and every item:
  description, supplier code, quantity, unit, unit price and discount.
* Items are matched to your products by the vendor's code, your internal reference or the exact name.
* One click creates the RFQ with the quoted prices and optionally saves them as vendor prices.

Uses your own Anthropic API key. The quotation is sent to Anthropic to be read.
""",
    'category': 'Inventory/Purchase',
    'author': 'Zenvio - Odoo Solutions',
    'maintainer': 'Zenvio - Odoo Solutions',
    'website': 'https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions',
    'support': 'zenvio.odoosolution@gmail.com',
    'license': 'OPL-1',
    'price': 39.0,
    'currency': 'USD',
    'images': ['static/description/cover-17.png', 'static/description/screenshots/odoo17-quote-items.jpg', 'static/description/screenshots/odoo17-quote-terms.jpg', 'static/description/screenshots/odoo17-quote-list.jpg'],
    'depends': ['purchase', 'mail'],
    'external_dependencies': {'python': ['anthropic']},
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'views/ai_quote_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'application': False,
    'installable': True,
}
