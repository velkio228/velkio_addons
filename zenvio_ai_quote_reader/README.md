# Zenvio AI Supplier Quote Reader

Turn supplier quotation PDFs, images and emails into draft RFQs in Odoo 19 with Claude (Anthropic).

**Odoo 19 · Community and Enterprise · Depends on:** `purchase` · **Python:** `anthropic` · **License:** OPL-1

## Setup
1. Install the Python package on the Odoo server: `pip install anthropic` (Odoo.sh: listed in the
   repository's `requirements.txt`, installed automatically). Restart Odoo.
2. Install the module.
3. Purchase → Configuration → Settings → **AI Quote Reader**: paste your Anthropic API key
   (console.anthropic.com) and choose the model (Claude Opus 5.5 by default; Sonnet 5.5 or Haiku 5.5 cost less).
4. Optional: create an email alias for the *Supplier Quote Read by AI* model and turn on
   **Read Forwarded Quotes Automatically**.

## Usage
1. Purchase → Orders → **AI Quote Reader** → New. Upload the quotation (PDF, PNG, JPEG, GIF, WebP up to
   25 MB) or paste the email text.
2. **Read with AI.** Claude returns the supplier, quote number, dates, currency, payment terms, conditions
   and all items as structured data (JSON schema), with the default refusal fallback enabled.
3. Check the vendor (matched by tax ID, email, then name) and the items (matched by the vendor's product
   code, then internal reference, then exact name). Choose a product for any unmatched item.
4. **Create RFQ.** Quoted quantities, unit prices, discounts and delivery dates go to a draft RFQ, with the
   supplier quote number as vendor reference and the PDF attached. With **Update Vendor Prices** on, the
   prices, supplier codes and lead times are saved as vendor prices.

## Privacy and cost
Only the quotation file or text is sent to Anthropic, using your API key; Anthropic bills each reading to
your API account. Nothing else from Odoo is sent.

## Support
Zenvio – Odoo Solutions · zenvio.odoosolution@gmail.com
