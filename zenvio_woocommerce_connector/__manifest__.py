{
    "name": "Zenvio WooCommerce Connector",
    "version": '17.0.1.0.3',
    "category": "Sales/eCommerce",
    "summary": "Connect WooCommerce with Odoo products, customers, and orders. Run a manual WooCommerce order import and product sync.",
    "description": """
WooCommerce Connector
=====================

Import WooCommerce products, customers and new sales orders into Odoo. Export
mapped product names, SKUs and prices to the configured store. Includes multi-store
connections, manual actions, mappings, sync logs and an operational dashboard.
Requires a reachable WooCommerce store and REST API credentials. Customer and
order synchronization is inbound only. Imports read up to 1,000 records per resource.
    """,
    "author": "Zenvio - Odoo Solutions",
    "maintainer": "Zenvio - Odoo Solutions",
    "website": "https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions",
    "support": "zenvio.odoosolution@gmail.com",
    "license": "OPL-1",
    "depends": ["base", "sale_management", "stock", "web"],
    "data": [
        "security/ir.model.access.csv",
        "views/woo_mapping_views.xml",
        "views/woo_sync_log_views.xml",
        "views/woo_instance_views.xml",
        "views/woo_dashboard_views.xml",
        "views/woo_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "zenvio_woocommerce_connector/static/src/js/woo_dashboard.js",
            "zenvio_woocommerce_connector/static/src/xml/woo_dashboard.xml",
            "zenvio_woocommerce_connector/static/src/scss/woo_dashboard.scss",
        ],
    },
    "images": ['static/description/cover-17.png', 'static/description/screenshots/odoo17-woo-overview.jpg', 'static/description/screenshots/odoo17-woo-products.jpg', 'static/description/screenshots/odoo17-woo-stores.jpg'],
    "application": True,
    "installable": True,
    "auto_install": False,
}
