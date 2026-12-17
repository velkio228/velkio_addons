# Zenvio Odoo Dock

A personal app dock for the Odoo 17 backend, with pinned apps, recent apps and records, favourite menus, an application overview and appearance settings.

## Install or upgrade

Add this repository to your addons path, restart Odoo, update the Apps list and install **Zenvio Odoo Dock**. For an existing installation, upgrade the module and reload the browser to load the updated assets.

Settings are available from the dock slider button. Each user chooses their own pinned apps.

## Permission behavior

Pins, favourites and recent apps are filtered with Odoo's menu visibility rules for the current user. Previously saved pins are rechecked when the dock loads. Recent records are returned only while the user can still read them, and their current display names are used. The dock does not grant additional business-record access.

## Tests

Run the backend suite on a separate Odoo 17 test database with `--test-enable --test-tags=/zenvio_odoo_dock`. The tests run after the full module registry has loaded. Never use your production database for automated tests.

Run the settings dialog's failure/success regressions with:

```bash
node zenvio_odoo_dock/tests/test_settings_save.mjs
```
