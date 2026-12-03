"""Build the Odoo Apps page of Zenvio Price Revision Notice in the same layout as the other Zenvio apps.

Usage: python3 tools/build_price_revision_presentation.py
Writes zenvio_price_revision/static/description/index.html and copies the brand logo/mark.
banner.png and icon.png are rendered separately from zenvio_brand/src/prn_banner.html and prn_icon.html.
"""
from html import escape
from pathlib import Path
import shutil

from build_app_presentation import para, heading, section, cards, button, callout
from inline_store_layout import inline_layout
from store_content import COMMON

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'zenvio_price_revision'
DESC = MODULE / 'static' / 'description'
BRAND = ROOT / 'artwork' / 'branding'

APP = {
    'name': 'Zenvio Price Revision Notice',
    'version': '19.0.1.0.0',
    'license': 'OPL-1',
    'headline': 'Raise your prices the professional way: every affected customer gets a clear letter, and open quotations follow on the effective date.',
    'intro': ('A price change touches customers who have quotations open and customers who buy the product regularly. '
              'Prepare the change once, let Odoo find those customers, and send each of them a price revision letter that '
              'lists only the products that concern them. On the effective date the new list prices are set and open '
              'quotations still at the old price are updated, while prices you negotiated stay as agreed.'),
    'chips': [
        'Customers affected are found from open quotations and recent orders',
        'A price revision letter (email + PDF) per customer, with only their products',
        'List prices and open quotations updated on the effective date',
        'Negotiated prices and confirmed orders are never touched',
    ],
    'tiles': [
        ('Price revision', 'Products, new prices, effective date'),
        ('% change', 'Raise or lower many prices at once'),
        ('Customers', 'Found from quotations and orders'),
        ('Letter', 'Email with the PDF attached'),
        ('Effective date', 'Prices applied automatically'),
        ('Quotations', 'Repriced, with a chatter note'),
    ],
    'how': [
        ('Prepare', 'Pick the products', 'Select products and use Action → Revise Prices (or Sales → Products → Price Revisions). Set a % change with optional rounding, or type the new prices.'),
        ('Find', 'Find the customers', 'Find Customers lists everyone with an open quotation for these products and everyone who bought them within the Recent Buyers period.'),
        ('Notify', 'Send the notice', 'Send Notice emails each customer a price revision letter (PDF attached) with only the products they quote or buy, and the effective date.'),
        ('Apply', 'Effective date', 'On the effective date a daily scheduled action sets the new list prices and updates open quotations still at the old price.'),
    ],
    'features': [
        ('Prepare in seconds', 'Revise Prices works from the product list: choose a % increase or decrease and round to 0.50 or 1. Or edit each new price by hand.'),
        ('Affected customers found', 'Customers with an open quotation and customers who bought the products within the Recent Buyers period (365 days by default) are listed, by company.'),
        ('A letter per customer', 'Each customer gets an email with a PDF price revision letter on your letterhead: current price, new price, change and effective date, for their products only.'),
        ('Automatic on the effective date', 'A daily scheduled action applies notified revisions on their effective date. Sales Administrators can also apply a revision at once.'),
        ('Fair to negotiated deals', 'Open quotation lines are only repriced when they are still at the old list price. Discounted or negotiated lines, locked and confirmed orders are left unchanged.'),
        ('Clear history', 'The revision keeps who was notified and when; every repriced quotation gets a chatter note with the old and new prices.'),
    ],
    'rules': [
        ('Who is notified', 'Customers', 'Customers with an open quotation for a revised product, plus customers who confirmed an order with it within the Recent Buyers period.'),
        ('Which lines change', 'Quotations', 'Only open quotation lines still at the old list price, in the company currency. Negotiated prices stay as agreed.'),
        ('What never changes', 'Orders', 'Confirmed sales orders, locked orders and quotations in another currency are never changed.'),
        ('Who can apply', 'Security', 'Salespeople with access to all documents prepare and send revisions; only Sales Administrators can apply new prices.'),
    ],
    'scope': ('The list price (Sales Price) of each product is updated. Pricelist rules are not changed: if a pricelist '
              'computes prices from the list price, it follows automatically. Customers without an email address are '
              'marked No Email so you can contact them another way. Works on Community and Enterprise.'),
    'requirements': [
        'Odoo 19 Community or Enterprise with the Sales app.',
        'An outgoing mail server, so the price revision letters can be emailed.',
        'Salesperson rights on "All Documents" to prepare revisions, Sales Administrator rights to apply them.',
    ],
    'steps': [
        ('Install the module', 'Install Zenvio Price Revision Notice. It only needs the Sales app.'),
        ('Prepare a revision', 'Select products in Sales → Products, then Action → Revise Prices. Set the % change, rounding and effective date.'),
        ('Check the prices', 'Open the revision: adjust any new price, the Recent Buyers period and whether open quotations are updated.'),
        ('Write the letter', 'Edit the letter text on the Letter tab if you like. The product table is added for each customer.'),
        ('Find and notify', 'Use Find Customers to review the list, then Send Notice to email every customer.'),
        ('Let it apply', 'On the effective date the new prices are applied automatically, or use Apply Now (Sales Administrator).'),
    ],
    'workflow': [
        ('Today', 'Prepare', 'Products, new prices and the effective date in one price revision.'),
        ('Today', 'Notify', 'Every affected customer receives the letter with the products they buy.'),
        ('Effective date', 'Apply', 'List prices are set and open quotations at the old price are updated.'),
        ('After', 'Trace', 'Repriced quotations carry a chatter note; the revision shows who was notified.'),
    ],
    'screenshots': [
        ('1_revision_products.png', 'The price revision', 'Products with their current price, new price and change, the effective date and the full history in the chatter.'),
        ('2_revision_customers.png', 'Customers notified', 'Every affected customer with the products and open quotations that concern them, and whether the letter was sent.'),
        ('3_letter.png', 'The price revision letter', 'Sent as a PDF on your letterhead: current and new prices, change and effective date for that customer\'s products.'),
        ('4_quotation_repriced.png', 'Open quotation updated', 'On the effective date the line at the old price moved to the new price; the negotiated line kept its price. A chatter note shows the change.'),
    ],
    'troubleshooting': [
        ('A customer is missing', 'Check that the customer has an open quotation with one of the products, or confirmed an order within the Recent Buyers period, in the same company.'),
        ('No email was sent', 'The customer has no email address (marked No Email), or no outgoing mail server is configured.'),
        ('A quotation was not updated', 'Its line had a different price than the old list price (negotiated), the order is locked, or it is in another currency.'),
        ('Prices did not change on the date', 'The revision must be in Customers Notified state; the scheduled action runs once a day. Sales Administrators can use Apply Now.'),
        ('Cannot apply a revision', 'Applying prices needs Sales Administrator rights.'),
        ('Price Revisions menu is missing', 'The menu is for salespeople with access to All Documents and Sales Administrators.'),
    ],
    'faqs': [
        ('Does it change confirmed orders?', 'No. Only list prices and open quotations still at the old price. Confirmed and locked orders keep their prices.'),
        ('What about prices I negotiated?', 'They stay. A quotation line is only updated when it is still at the old list price.'),
        ('Can I lower prices too?', 'Yes. Use a negative % change or type lower new prices; the letter shows the change either way.'),
        ('Can I edit the letter?', 'Yes. The letter text is editable on each revision; the product table and dates are added automatically.'),
        ('Does it change pricelists?', 'No. It updates the product Sales Price. Pricelists based on it follow; fixed-price rules stay as they are.'),
        ('Does it need an external service?', 'No. Everything runs inside Odoo with your own mail server.'),
    ],
}


def page(data):
    links = [('overview', 'Overview'), ('how', 'How it works'), ('features', 'Features'), ('rules', 'Rules'),
             ('setup', 'Setup'), ('screenshots', 'Screenshots'), ('documentation', 'Documentation'), ('faq', 'FAQs'),
             ('support', 'Support')]
    chunks = ['<section class="oe_container" style="font-family:Arial,Helvetica,sans-serif;color:#282532;background-color:#FFFFFF;">',
              '<div class="container py-3">']
    chunks.append('<div class="row align-items-center mb-3"><div class="col-sm-4"><img src="zenvio_logo.png" alt="Zenvio Odoo Solutions logo" width="165" class="img-fluid"/></div><div class="col-sm-8 text-sm-right text-sm-end"><span class="badge p-2 m-1" style="color:#714B67;background-color:#F6F1F6;">Odoo 19</span><span class="badge p-2 m-1" style="color:#714B67;background-color:#F6F1F6;">Community &amp; Enterprise</span></div></div>')

    overview = f'<div class="text-center mb-4"><p style="font-size:12px;letter-spacing:2px;color:#9A7135;font-weight:700;">ZENVIO ODOO SOLUTIONS</p><h1 style="font-size:42px;line-height:1.15;font-weight:800;color:#282532;">{escape(data["name"])}</h1><p style="font-size:20px;line-height:1.5;color:#714B67;">{escape(data["headline"])}</p></div>'
    specs = [('19.0', 'Odoo version'), ('CE / EE', 'Editions'), ('Odoo.sh', 'Cloud deployment'), ('On-premise', 'Self-hosted'),
             (data['license'], 'Module license'), ('Sales', 'Only dependency')]
    overview += '<div class="row mb-4">'
    for value, label in specs:
        overview += f'<div class="col-6 col-md-4 col-lg-2 mb-2"><div class="h-100 p-3 text-center rounded" style="background-color:#302236;"><div style="color:#E5BE7E;font-size:21px;font-weight:700;">{escape(value)}</div><div style="color:#F5EFF6;font-size:13px;">{escape(label)}</div></div></div>'
    overview += '</div><div class="row align-items-center"><div class="col-lg-6 mb-4">'
    overview += '<h2 style="font-size:27px;line-height:1.3;font-weight:700;color:#282532;">Tell customers first. Update prices on time.</h2>' + para(data['intro'])
    overview += '<ul class="pl-4" style="color:#514A59;font-size:16px;line-height:1.9;">' + ''.join('<li>' + escape(x) + '</li>' for x in data['chips']) + '</ul>'
    overview += button('How it works', '#how') + button('Setup guide', '#setup', True)
    overview += '</div><div class="col-lg-6 mb-4"><div class="p-3 rounded" style="background-color:#302236;"><div class="p-3 rounded" style="background-color:#FFFFFF;"><p style="color:#714B67;font-size:12px;font-weight:700;letter-spacing:1px;">EVERYTHING ON ONE SCREEN</p><div class="row">'
    for title, body in data['tiles']:
        overview += f'<div class="col-sm-6 mb-3"><div class="h-100 border rounded p-3" style="background-color:#F8F5F9;"><h3 style="font-size:18px;color:#714B67;">{escape(title)}</h3><p class="mb-0" style="font-size:14px;color:#625F6C;line-height:1.5;">{escape(body)}</p></div></div>'
    overview += '</div></div></div></div></div>'
    chunks.append(section('overview', overview, True))
    chunks.append('<div class="text-center p-2 my-3 border rounded" style="background-color:#FFFFFF;">' + ''.join(f'<a href="#{id_}" class="d-inline-block px-3 py-2" style="color:#714B67;font-size:14px;font-weight:700;">{label}</a>' for id_, label in links) + '</div>')
    chunks.append('<div class="my-4"><img src="banner.png" alt="' + escape(data['name'] + ': ' + ', '.join(data['chips'])) + '" class="img-fluid w-100 rounded"/></div>')

    how = heading('How it works', 'From a price change to every customer, on time') + '<div class="row">'
    for n, (label, title, body) in enumerate(data['how'], 1):
        how += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 border rounded p-3" style="background-color:#FFFFFF;"><p style="color:#9A7135;font-weight:700;font-size:12px;">{n:02d} / {escape(label.upper())}</p><h3 style="font-size:19px;color:#282532;">{escape(title)}</h3>{para(body)}</div></div>'
    how += '</div>'
    chunks.append(section('how', how, True))

    chunks.append(section('features', heading('Features', 'Everything a price change needs') + para('Prepare the change once, then let the letters, the price update and the quotations follow it.') + cards(data['features'])))

    rules = heading('Rules', 'Who is notified and what changes') + '<div class="row">'
    for title, where, body in data['rules']:
        rules += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><p class="mb-3" style="font-size:12px;color:#714B67;font-weight:700;">{escape(where.upper())}</p><h3 style="color:#282532;font-size:21px;">{escape(title)}</h3>{para(body)}</div></div>'
    rules += '</div><div class="p-3 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:18px;color:#714B67;">Understand the scope</h3>' + para(data['scope'], 'mb-0') + '</div>'
    chunks.append(section('rules', rules, True))
    chunks.append(callout('Announce your next price change properly', 'Prepare the revision, find the customers, send the letter. The rest happens on the effective date.', '#setup', 'Read the setup guide'))

    requirements = ''.join('<li class="mb-2">' + escape(r) + '</li>' for r in data['requirements'])
    setup = heading('Getting started', 'Six steps to a well-announced price change') + '<div class="p-3 p-md-4 border rounded mb-4" style="background-color:#F8F5EF;"><h3 style="font-size:21px;color:#282532;">Before installation</h3>' + para(COMMON['hosting']) + f'<ul style="color:#625F6C;font-size:16px;line-height:1.8;">{requirements}</ul></div>' + cards(data['steps'], 'col-md-6')
    chunks.append(section('setup', setup))

    flow = heading('Daily operation', 'What happens around the effective date') + '<div class="row">'
    for n, (label, title, body) in enumerate(data['workflow'], 1):
        flow += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 border rounded p-3" style="background-color:#FFFFFF;"><p style="color:#9A7135;font-weight:700;font-size:12px;">{n:02d} / {escape(label.upper())}</p><h3 style="font-size:19px;color:#282532;">{escape(title)}</h3>{para(body)}</div></div>'
    chunks.append(section('workflow', flow + '</div>', True))

    gallery = heading('Product walkthrough', 'See it on screen') + para('Screenshots of the module in a demonstration database. Select an image to view it at full size.')
    for n, (file, title, body) in enumerate(data['screenshots']):
        assert (DESC / 'screenshots' / file).is_file(), file
        gallery += f'<div class="row align-items-center my-4 py-3 border-bottom"><div class="col-lg-4 {"order-lg-2" if n % 2 else ""}"><p style="color:#9A7135;font-size:12px;font-weight:700;">SCREEN {n + 1:02d}</p><h3 style="color:#282532;font-size:24px;">{escape(title)}</h3>{para(body)}</div><div class="col-lg-8 {"order-lg-1" if n % 2 else ""}"><a href="screenshots/{file}"><img src="screenshots/{file}" alt="{escape(title)}: demonstration screenshot" class="img-fluid w-100 border rounded"/></a></div></div>'
    chunks.append(section('screenshots', gallery))

    docs = heading('Documentation', 'Your guides, in one place') + '<div class="row">'
    for title, body, target, label in [('Setup guide', 'Requirements and the six setup steps.', '#setup', 'Open setup guide'),
                                       ('Rules', 'Who is notified and which prices change.', '#rules', 'View the rules'),
                                       ('Troubleshooting', 'Missing customers, emails and quotations.', '#troubleshooting', 'Find an answer')]:
        docs += f'<div class="col-md-4 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:21px;color:#282532;">{title}</h3>{para(body)}<a href="{target}" style="color:#714B67;font-weight:700;">{label} →</a></div></div>'
    chunks.append(section('documentation', docs + '</div>', True))
    chunks.append(section('troubleshooting', heading('Troubleshooting', 'When a customer or a quotation needs attention') + cards(data['troubleshooting'])))

    faq = heading('Questions & answers', 'Check the details before you install') + '<div class="row">'
    for n, (q, a) in enumerate(data['faqs'], 1):
        faq += f'<div class="col-md-6 mb-3"><div class="h-100 border rounded p-4"><p style="font-size:12px;color:#9A7135;font-weight:700;">{n:02d}</p><h3 style="font-size:19px;color:#282532;">{escape(q)}</h3>{para(a)}</div></div>'
    chunks.append(section('faq', faq + '</div>'))

    support = heading('Zenvio support', 'Get help with your price revisions') + cards([
        ('Setup questions', 'Tell us how your products, pricelists and customers are set up and the step you need help with.'),
        ('Unexpected prices', 'Share the revision, the quotation and the price you expected on it.'),
        ('Letters and emails', 'Tell us the revision and the customer who did not receive the letter.')])
    support += callout('Tell us what you need help with', 'Include your Odoo and module versions. Remove passwords and personal data from shared screenshots.', 'mailto:' + COMMON['email'], 'Email Zenvio support')
    support += f'<div class="row align-items-center"><div class="col-md-4"><img src="zenvio_logo.png" alt="Zenvio Odoo Solutions" width="180" class="img-fluid"/></div><div class="col-md-8">{para(COMMON["email"])}{para("Zenvio Price Revision Notice by Zenvio Odoo Solutions.", "small")}</div></div>'
    chunks.append(section('support', support, True))
    chunks.append(section('release', heading('Release information', 'Version ' + data['version']) + para('First release: price revisions with % change and rounding, affected customers from open quotations and recent orders, price revision letter by email with PDF, automatic application on the effective date, repricing of open quotations at the old price. License: ' + data['license'] + '.')))
    chunks.extend(['</div>', '</section>'])
    return '\n'.join(chunks) + '\n'


def build():
    for source, target in [('zenvio-precision-logo.png', 'zenvio_logo.png'), ('zenvio-precision-mark.png', 'zenvio_mark.png')]:
        shutil.copy2(BRAND / source, DESC / target)
    (DESC / 'index.html').write_text(inline_layout(page(APP)), encoding='utf-8')
    print(DESC / 'index.html')


if __name__ == '__main__':
    build()
