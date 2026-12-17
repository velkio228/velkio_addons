# Zenvio apps for Odoo 18

These eleven apps have version-specific listings and local browser captures. Use the checked-in HTML for this release. Earlier presentation generators can overwrite these pages and reference older artwork.

| App | Module | Version |
| --- | --- | --- |
| Zenvio AI Supplier Quote Reader | `zenvio_ai_quote_reader` | 18.0.1.0.2 |
| Zenvio Department Access | `zenvio_department_login` | 18.0.8.3.2 |
| Zenvio Easy POS with WhatsApp Integration | `zenvio_easy_pos_with_whatsapp_integration` | 18.0.1.0.2 |
| Zenvio Odoo Dock | `zenvio_odoo_dock` | 18.0.1.1.11 |
| Zenvio Price Revision Notice | `zenvio_price_revision` | 18.0.1.0.2 |
| Zenvio Reminders & Notifications | `zenvio_reminders_notification` | 18.0.1.1.2 |
| Zenvio State Based Access | `zenvio_state_based_access` | 18.0.1.0.2 |
| Zenvio TallyPrime Connector | `zenvio_tally_integration` | 18.0.1.2.3 |
| Zenvio Vendor Closures | `zenvio_vendor_closures` | 18.0.1.0.2 |
| Zenvio WooCommerce Connector | `zenvio_woocommerce_connector` | 18.0.1.0.4 |
| Zenvio WooCommerce Connector Pro | `zenvio_woocommerce_connector_pro` | 18.0.1.0.2 |

## Before release

Check the selected modules with the repository's presentation validator.

```bash
python3 tools/check_app_presentation.py zenvio_ai_quote_reader zenvio_department_login zenvio_easy_pos_with_whatsapp_integration zenvio_odoo_dock zenvio_price_revision zenvio_reminders_notification zenvio_state_based_access zenvio_tally_integration zenvio_vendor_closures zenvio_woocommerce_connector zenvio_woocommerce_connector_pro
```

Use the matching Odoo version and test in a separate database. Install the Python dependencies in `requirements.txt`. Easy POS also needs Enterprise WhatsApp. WooCommerce Pro requires the base connector. Check the Anthropic, WhatsApp, TallyPrime and WooCommerce workflows with authorised test accounts before relying on live transactions.

The repository packaging script collects every module present. Check the selection against the table before distributing an archive. Source files, local test runs and store scans have separate release states.
