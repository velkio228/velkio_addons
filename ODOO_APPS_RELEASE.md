# Zenvio apps for Odoo 17

These eleven apps have version-specific listings and local browser captures. Use the checked-in HTML for this release. Earlier presentation generators can overwrite these pages and reference older artwork.

| App | Module | Version |
| --- | --- | --- |
| Zenvio AI Supplier Quote Reader | `zenvio_ai_quote_reader` | 17.0.1.0.1 |
| Zenvio Department Access | `zenvio_department_login` | 17.0.8.3.1 |
| Zenvio Easy POS with WhatsApp Integration | `zenvio_easy_pos_with_whatsapp_integration` | 17.0.1.0.2 |
| Zenvio Odoo Dock | `zenvio_odoo_dock` | 17.0.1.1.10 |
| Zenvio Price Revision Notice | `zenvio_price_revision` | 17.0.1.0.1 |
| Zenvio Reminders & Notifications | `zenvio_reminders_notification` | 17.0.1.1.2 |
| Zenvio State Based Access | `zenvio_state_based_access` | 17.0.1.0.1 |
| Zenvio TallyPrime Connector | `zenvio_tally_integration` | 17.0.1.2.2 |
| Zenvio Vendor Closures | `zenvio_vendor_closures` | 17.0.1.0.1 |
| Zenvio WooCommerce Connector | `zenvio_woocommerce_connector` | 17.0.1.0.3 |
| Zenvio WooCommerce Connector Pro | `zenvio_woocommerce_connector_pro` | 17.0.1.0.1 |

## Before release

Check the selected modules with the repository's presentation validator.

```bash
python3 tools/check_app_presentation.py zenvio_ai_quote_reader zenvio_department_login zenvio_easy_pos_with_whatsapp_integration zenvio_odoo_dock zenvio_price_revision zenvio_reminders_notification zenvio_state_based_access zenvio_tally_integration zenvio_vendor_closures zenvio_woocommerce_connector zenvio_woocommerce_connector_pro
```

Use the matching Odoo version and test in a separate database. Install the Python dependencies in `requirements.txt`. Easy POS also needs Enterprise WhatsApp. WooCommerce Pro requires the base connector. Check the Anthropic, WhatsApp, TallyPrime and WooCommerce workflows with authorised test accounts before relying on live transactions.

The repository packaging script collects every module present. Check the selection against the table before distributing an archive. Source files, local test runs and store scans have separate release states.

## Historical presentation notes

The following instructions refer to an earlier release.

<!-- earlier handoff -->
# Odoo 17 app presentation

Both modules use the Zenvio Precision publisher logo in their page headers, support areas and illustrated banners. Application icons are product-specific: a bell and clock for Reminders & Notifications, and a shield and lock for Simplify Access Management. No Zenvio logo is used as an application icon.

The index pages use inline layout styles and responsive images, with no external stylesheet or JavaScript dependency. Each page includes supported features, scope, prerequisites, six setup steps, workflow, a product walkthrough, documentation, troubleshooting, FAQs and support.

## Rebuild and validate

```bash
python3 tools/build_app_presentation.py --module reminders --output zenvio_reminders_notification/static/description
python3 tools/build_app_presentation.py --module access --output zenvio_simplify_access_management/static/description
python3 tools/check_app_presentation.py zenvio_reminders_notification zenvio_simplify_access_management
python3 tools/package_apps.py
```

The package is written to `release/odoo-apps-17.0.zip`. Old marketing assets and caches are excluded from the archive. Git contains the build tools and approved artwork; release artifacts are ignored.

## Before posting to Odoo Apps

Upgrade each module on a separate Odoo 17 test database to refresh the app-menu icon. The code behavior and module versions are preserved by this presentation update. Installation or upgrade has not been tested on a live database during this task.

Reminders retains its existing demonstration images. Access Studio retains its existing illustrated UI mockups, explicitly labeled in the page. Capture actual Access Studio screens from a test database before describing those images as screenshots. Neither marketing banner is a screen capture.

Check desktop and mobile presentation, and verify reminder delivery, manager permissions, access rules and company scope using separate test accounts. This local package does not publish to Odoo Apps or push to GitHub. Prices (USD, set in each manifest): Reminders & Notifications 29, Easy POS with WhatsApp 29. Simplify Access Management 45. Licenses are preserved.

## Artwork

The four new raster images were generated with the built-in image generation tool. Exact production prompts are saved in `artwork/branding/presentation-prompts.md`. Icon masters are resized to 512 × 512 for the module assets; banners retain their generated resolution.

All application display names use the Zenvio prefix.
