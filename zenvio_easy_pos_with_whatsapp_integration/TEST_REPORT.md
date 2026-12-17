# Odoo 18 validation, 18 December 2026

The 28 Easy POS workflow tests passed on a disposable Odoo 18 database with the Enterprise WhatsApp module installed. They cover customer lookup, bill ownership, payments, stock and receipt workflows. Meta network sending was mocked. Live WhatsApp delivery and migration from older POS modules remain unverified.

## Repeat backend validation

On an isolated database with Enterprise WhatsApp addons available:

```sh
odoo-bin -d TEST_DATABASE -i zenvio_easy_pos_with_whatsapp_integration --test-enable --test-tags /zenvio_easy_pos_with_whatsapp_integration --stop-after-init --without-demo=all
```

Use a disposable database and disable cron/external messaging for automated checks. Integration tests mock Meta network sending.
