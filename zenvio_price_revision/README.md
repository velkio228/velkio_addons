# Zenvio Price Revision Notice

Announce price changes properly in Odoo 19: find the customers affected, send each one a price
revision letter, and update prices and open quotations on the effective date.

**Odoo 19 · Community and Enterprise · Depends on:** `sale_management` · **License:** OPL-1

## Setup
1. Install the module (Sales must be installed).
2. Configure an outgoing mail server so letters can be emailed.
3. Give users who prepare revisions the Sales right **User: All Documents**; applying prices needs
   **Administrator**.

## Usage
1. **Prepare:** Sales → Products → Products, select products, *Action → Revise Prices*. Set the % change
   (negative to lower prices), optional rounding (e.g. 0.50) and the effective date. Or create a
   revision under Sales → Products → Price Revisions and add products by hand.
2. **Check:** adjust new prices, *Recent Buyers (days)* (default 365) and *Update Open Quotations*.
   Edit the letter text on the *Letter* tab if needed.
3. **Find Customers:** lists customers (by company) with an open quotation for a revised product and
   customers who confirmed an order with one within the Recent Buyers period.
4. **Send Notice:** emails each customer the *Price Revision Letter* (PDF attached) with only their
   products. Customers without an email are marked *No Email*.
5. **Apply:** a daily scheduled action applies notified revisions on their effective date. A Sales
   Administrator can use *Apply Now*.

## What changes on apply
* Product **Sales Price** (`list_price`) is set to the new price. Pricelist rules are not modified.
* Open quotations (Quotation / Quotation Sent) of the company, in the company currency and not locked:
  lines still at the old price are set to the new price and the quotation gets a chatter note.
  Lines with another (negotiated) price are left unchanged.
* Confirmed and locked orders never change.

## Support
Zenvio – Odoo Solutions · zenvio.odoosolution@gmail.com
