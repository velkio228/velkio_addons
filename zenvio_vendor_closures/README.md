# Zenvio Vendor Closures

Odoo 19 module by Zenvio - Odoo Solutions.

Suppliers close: Chinese New Year, August shutdowns, Diwali, Christmas. Standard
Odoo adds the vendor lead time to the order date as if the vendor worked every
day, so expected arrivals land in the middle of the closure and buyers find out
too late. This module records those closures and uses them.

## Features

- **Vendor closures**: reason, closed from / until, order notice in days, buyer,
  optional company. Overlapping closures for the same vendor are refused.
- **Expected Arrival skips closures**: when a purchase line gets its Expected
  Arrival from the vendor lead time, the closed days that fall inside the lead
  time are added (a closure already running on the order date counts from that
  date).
- **Purchase order warning**: lines whose Expected Arrival falls inside a closure
  turn red, the order shows a warning, and **Move to first open day** moves those
  lines to the day after the closure.
- **Order-before reminder**: a daily scheduled action gives the buyer a To-Do
  activity on the closure when *Order Before* (start minus notice days) is
  reached, once per closure.
- **Many vendors at once**: *Add Closure to Vendors* (menu, or Action on the
  contact list) creates the same closure for every selected vendor.
- **Copy to Next Year** for recurring closures; adjust the dates afterwards
  (Chinese New Year moves every year).
- Calendar, list and form views, Closures smart button on the vendor.

## Setup

1. Install the module (depends on Purchase).
2. Purchase → Orders → Vendor Closures → New, or Add Closure to Vendors.

## Usage

- Create an RFQ for a vendor with a closure: Expected Arrival already skips it.
- If you change the date by hand into a closure, the warning appears; click
  *Move to first open day*.
- Buyers get a reminder activity on the order deadline.

## Notes and limits

- The shift is applied where Odoo computes a line's Expected Arrival from the
  vendor lead time (adding products, changing vendor/quantity). Orders created
  by Replenishment keep their computed date but still show the warning.
- Days are calendar days; the vendor is assumed to work zero days in a closure.

## Access

- Purchase / User: read, create and edit closures, use the wizard.
- Purchase / Administrator: also delete.
- Closures with a company are only seen in that company.

Support: zenvio.odoosolution@gmail.com
