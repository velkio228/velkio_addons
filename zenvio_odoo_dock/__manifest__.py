{
    "name": "Zenvio Odoo Dock",
    "summary": "App dock for the Odoo backend: pinned and recent apps, favourite menus, badges, any screen side. Use an app launcher and keyboard shortcuts to open recent records.",
    "description": """
Zenvio Odoo Dock
================
Adds an app dock to the Odoo backend, on the left, right, top or bottom of the
screen.

* Pin the apps you want (+ button, or pin from the overview)
* Recently opened apps appear after a separator, with "running" dots
* Styles: Dark, Floating, Glass, Light, Odoo Purple, Accent Colour
* Icon size, accent colour, auto-hide and optional magnify on hover
* Drag & drop to reorder; drag a recent app onto the dock to pin it
* Right-click menu: open, open in new tab, move, pin/unpin, remove from recent
* "Show Applications" opens a full-screen overview with search (apps, menus
  and recent records), recent apps, favourite menus and all apps
* Notification badges (unread Discuss messages, due To-dos and activities)
* Favourite menus pinned next to apps
* Keyboard shortcuts: Alt+Shift+O (overview), Alt+Shift+1..9 (pinned apps)
* Middle-click / Ctrl+click opens apps in a new tab
* Overview follows Odoo light / dark mode
* Everything is saved in the database, per user
""",
    "version": '17.0.1.1.10',
    "images": ['static/description/cover-17.png', 'static/description/screenshots/odoo17-dock-apps.jpg', 'static/description/screenshots/odoo17-dock-options.jpg', 'static/description/screenshots/odoo17-dock-workspace.jpg'],
    "category": "Productivity",
    "author": "Zenvio - Odoo Solutions",
    "maintainer": "Zenvio - Odoo Solutions",
    "support": "zenvio.odoosolution@gmail.com",
    "website": "https://apps.odoo.com/apps/modules/browse?author=Zenvio%20-%20Odoo%20Solutions",
    "license": "LGPL-3",
    "depends": ["web"],
    "data": [
        "security/ir.model.access.csv",
        "security/zenvio_dock_security.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "zenvio_odoo_dock/static/src/dock/zenvio_dock.scss",
            "zenvio_odoo_dock/static/src/dock/zenvio_dock.xml",
            "zenvio_odoo_dock/static/src/dock/zenvio_dock.js",
            "zenvio_odoo_dock/static/src/dock/record_tracker.js",
        ],
    },
    "installable": True,
    "application": False,
}
