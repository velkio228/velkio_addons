{
    "name": "Zenvio WooCommerce Connector Pro",
    "version": '18.0.1.0.2',
    "category": "Sales/eCommerce",
    "summary": "Automatic WooCommerce sync: stock, variants, webhooks, order status, shipping and taxes. Use WooCommerce stock sync and order webhooks for automatic updates.",
    "description": """
WooCommerce Connector Pro
=========================

Extends Zenvio WooCommerce Connector with scheduled incremental sync, real-time
webhooks, stock push from Odoo, product variations and images, shipping and fee
lines, tax-rate mapping, delivery addresses and two-way order status updates.
    """,
    "author": "Zenvio - Odoo Solutions",
    "maintainer": "Zenvio - Odoo Solutions",
    "website": "https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions",
    "support": "zenvio.odoosolution@gmail.com",
    "license": "OPL-1",
    "price": 39.0,
    "currency": "USD",
    "depends": ["zenvio_woocommerce_connector", "sale_stock"],
    "data": [
        "security/ir.model.access.csv",
        "data/product_data.xml",
        "data/ir_cron.xml",
        "views/woo_mapping_views.xml",
        "views/woo_instance_views.xml",
        "views/sale_order_views.xml",
        "views/woo_menus.xml",
    ],
    "images": ['static/description/cover-18.png', 'static/description/screenshots/odoo18-pro-automation.jpg', 'static/description/screenshots/odoo18-pro-variants.jpg', 'static/description/screenshots/odoo18-pro-tax.jpg'],
    "application": False,
    "installable": True,
    "auto_install": False,
}
