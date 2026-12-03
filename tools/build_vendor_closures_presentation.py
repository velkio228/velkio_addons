"""Build the Odoo Apps page of Zenvio Vendor Closures in the same layout as the other Zenvio apps.

Usage: python3 tools/build_vendor_closures_presentation.py
Writes zenvio_vendor_closures/static/description/index.html and copies the brand logo/mark.
banner.png and icon.png are rendered separately from zenvio_brand/src/closures_banner.html and closures_icon.html.
"""
from html import escape
from pathlib import Path
import shutil

from build_app_presentation import para, heading, section, cards, button, callout
from inline_store_layout import inline_layout
from store_content import COMMON

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'zenvio_vendor_closures'
DESC = MODULE / 'static' / 'description'
BRAND = ROOT / 'artwork' / 'branding'

APP = {
    'name': 'Zenvio Vendor Closures',
    'version': '19.0.1.0.0',
    'license': 'OPL-1',
    'headline': 'Your suppliers close for Chinese New Year, summer or Diwali. Your expected arrival dates should know that.',
    'intro': ('Standard Odoo adds the vendor lead time to the order date as if every supplier worked every day. '
              'Record when each vendor is closed, and new purchase lines get an Expected Arrival that skips those days. '
              'Orders that still land inside a closure are flagged, and buyers get a reminder to order before the vendor shuts.'),
    'chips': [
        'Closure periods on every vendor, or for many vendors at once',
        'Expected Arrival skips the closed days inside the lead time',
        'Warning on purchase orders, with a one-click move to the first open day',
        'Order-before reminder for the buyer',
    ],
    'tiles': [
        ('Vendor closures', 'Reason, dates, notice and buyer'),
        ('Calendar', 'Every closure of every vendor'),
        ('Arrival dates', 'Closed days added to the lead time'),
        ('Order warning', 'Lines inside a closure turn red'),
        ('Reminders', 'To-Do on the order deadline'),
        ('Next year', 'Copy closures in one click'),
    ],
    'how': [
        ('Record', 'Add the closure', 'Open Purchase → Orders → Vendor Closures, or select vendors and use Add Closure to Vendors. Enter the reason and the first and last closed day.'),
        ('Order', 'Create the RFQ', 'Add products as usual. When Odoo sets the Expected Arrival from the vendor lead time, the closed days inside that lead time are added.'),
        ('Check', 'See the warning', 'If a line is expected while the vendor is closed, the date turns red and the order shows a warning naming the closure.'),
        ('Remind', 'Order in time', 'On the Order Before date (closure start minus the notice days) the buyer gets a To-Do activity on the closure.'),
    ],
    'features': [
        ('Closures on the vendor', 'Each closure has a reason, first and last closed day, order notice, buyer and optional company. A Closures button on the vendor opens them.'),
        ('Arrival dates that skip closures', 'When Odoo computes a line\'s Expected Arrival from the vendor lead time, every closed day inside the lead time is added, including a second closure the longer lead time reaches.'),
        ('Warning and one-click fix', 'Lines expected inside a closure are shown in red with a warning on the order. Move to first open day puts them on the day after the closure.'),
        ('Order-before reminder', 'A daily scheduled action gives the buyer a To-Do activity once the Order Before date is reached, one reminder per closure.'),
        ('Many vendors at once', 'Add Closure to Vendors creates the same closure for every selected vendor, from the menu or from the Action menu of the contact list.'),
        ('Calendar and next year', 'See every closure in a month calendar, and copy closures to next year with one click, then adjust the dates that move.'),
    ],
    'rules': [
        ('Lead time', 'Calculation', 'The vendor is treated as closed for the whole period: every closed day inside the lead time is added to the Expected Arrival.'),
        ('Ordered while closed', 'Calculation', 'If the order date is inside a closure, only the days that are still left of that closure are added.'),
        ('Overlaps refused', 'Validation', 'A vendor cannot have two active closures that overlap. Extend the existing closure instead.'),
        ('Per company', 'Security', 'A closure with a company only applies to and is only seen in that company. Leave the company empty to share it.'),
    ],
    'scope': ('Days are calendar days. The shift is applied where Odoo computes a line\'s Expected Arrival from the vendor lead time '
              '(adding a product, changing the vendor or the quantity). Purchase orders created by Replenishment keep their '
              'computed date but still show the warning and the Move to first open day button. Works on Community and Enterprise.'),
    'requirements': [
        'Odoo 19 Community or Enterprise with the Purchase app.',
        'Vendors with a lead time (Delivery Lead Time on the product\'s vendor line) for the automatic arrival shift.',
        'Purchase User rights to record closures, Purchase Administrator rights to delete them.',
    ],
    'steps': [
        ('Install the module', 'Install Zenvio Vendor Closures. It only needs the Purchase app.'),
        ('Record a closure', 'Purchase → Orders → Vendor Closures → New: vendor, reason, Closed From and Closed Until.'),
        ('Set the notice', 'Order Notice is how many days before the closure the orders should be placed (14 by default). Order Before is calculated.'),
        ('Pick the buyer', 'The Buyer receives the reminder. It defaults to the person who records the closure.'),
        ('Close many vendors', 'For a closure shared by many suppliers, use Add Closure to Vendors and select them all.'),
        ('Order as usual', 'Create RFQs normally: Expected Arrival skips the closures, and lines inside a closure are flagged.'),
    ],
    'workflow': [
        ('Morning', 'Reminder', 'The scheduled action gives the buyer a To-Do for every closure whose Order Before date has come.'),
        ('Ordering', 'Right dates', 'New RFQ lines get an Expected Arrival that already includes the closed days.'),
        ('Review', 'Clear warning', 'A red date and a warning on the order show any line still expected inside a closure.'),
        ('Fix', 'One click', 'Move to first open day sets those lines to the day after the closure.'),
    ],
    'screenshots': [
        ('1_closure_list.png', 'Vendor Closures', 'Every current and upcoming closure with its Order Before date, buyer and status.'),
        ('3_purchase_warning.png', 'Warning on the order', 'A line expected while the vendor is closed is shown in red, with a warning and a button to move it to the first open day.'),
        ('4_closure_wizard.png', 'Add Closure to Vendors', 'Create the same closure for several vendors at once.'),
    ],
    'troubleshooting': [
        ('The Expected Arrival did not move', 'The shift happens when Odoo sets the date from the vendor lead time. A date typed by hand or set on the order header is kept: use Move to first open day if it falls in a closure.'),
        ('The closure is not used on an order', 'Check that the closure is for the order\'s vendor (the company, not a contact person) and for the order\'s company, or has no company.'),
        ('A closure cannot be saved', 'It overlaps another closure of the same vendor, or it ends before it starts. Extend or correct the existing closure.'),
        ('No reminder was received', 'Reminders are created once, on or after the Order Before date and before the closure starts, for the Buyer on the closure.'),
        ('Move to first open day is missing', 'The order is locked. Unlock it first (Purchase Administrator).'),
        ('Cannot delete a closure', 'Deleting needs Purchase Administrator rights. Buyers can archive it instead.'),
    ],
    'faqs': [
        ('Does it change orders that already exist?', 'No. Existing dates are kept. Orders show the warning when a line falls inside a closure, and you decide whether to move it.'),
        ('Are weekends or public holidays skipped?', 'No, only the closure periods you record. Days are calendar days.'),
        ('Does it work for orders from Replenishment?', 'Their dates are computed by the stock rules and are not shifted, but the warning and the move button work on them as on any order.'),
        ('Can I share a closure between companies?', 'Yes. Leave the company empty and the closure applies in every company.'),
        ('Does Chinese New Year move every year?', 'Yes. Copy to Next Year creates next year\'s closure one year later; adjust the dates to the new calendar.'),
        ('Does the module need an external service?', 'No. Everything runs inside Odoo, with no API keys or subscriptions.'),
    ],
}


def page(data):
    links = [('overview', 'Overview'), ('how', 'How it works'), ('features', 'Features'), ('rules', 'Date rules'),
             ('setup', 'Setup'), ('screenshots', 'Screenshots'), ('documentation', 'Documentation'), ('faq', 'FAQs'),
             ('support', 'Support')]
    chunks = ['<section class="oe_container" style="font-family:Arial,Helvetica,sans-serif;color:#282532;background-color:#FFFFFF;">',
              '<div class="container py-3">']
    chunks.append('<div class="row align-items-center mb-3"><div class="col-sm-4"><img src="zenvio_logo.png" alt="Zenvio Odoo Solutions logo" width="165" class="img-fluid"/></div><div class="col-sm-8 text-sm-right text-sm-end"><span class="badge p-2 m-1" style="color:#714B67;background-color:#F6F1F6;">Odoo 19</span><span class="badge p-2 m-1" style="color:#714B67;background-color:#F6F1F6;">Community &amp; Enterprise</span></div></div>')

    overview = f'<div class="text-center mb-4"><p style="font-size:12px;letter-spacing:2px;color:#9A7135;font-weight:700;">ZENVIO ODOO SOLUTIONS</p><h1 style="font-size:42px;line-height:1.15;font-weight:800;color:#282532;">{escape(data["name"])}</h1><p style="font-size:20px;line-height:1.5;color:#714B67;">{escape(data["headline"])}</p></div>'
    specs = [('19.0', 'Odoo version'), ('CE / EE', 'Editions'), ('Odoo.sh', 'Cloud deployment'), ('On-premise', 'Self-hosted'),
             (data['license'], 'Module license'), ('Purchase', 'Only dependency')]
    overview += '<div class="row mb-4">'
    for value, label in specs:
        overview += f'<div class="col-6 col-md-4 col-lg-2 mb-2"><div class="h-100 p-3 text-center rounded" style="background-color:#302236;"><div style="color:#E5BE7E;font-size:21px;font-weight:700;">{escape(value)}</div><div style="color:#F5EFF6;font-size:13px;">{escape(label)}</div></div></div>'
    overview += '</div><div class="row align-items-center"><div class="col-lg-6 mb-4">'
    overview += '<h2 style="font-size:27px;line-height:1.3;font-weight:700;color:#282532;">Supplier holidays, built into your purchase dates.</h2>' + para(data['intro'])
    overview += '<ul class="pl-4" style="color:#514A59;font-size:16px;line-height:1.9;">' + ''.join('<li>' + escape(x) + '</li>' for x in data['chips']) + '</ul>'
    overview += button('How it works', '#how') + button('Setup guide', '#setup', True)
    overview += '</div><div class="col-lg-6 mb-4"><div class="p-3 rounded" style="background-color:#302236;"><div class="p-3 rounded" style="background-color:#FFFFFF;"><p style="color:#714B67;font-size:12px;font-weight:700;letter-spacing:1px;">EVERYTHING ON ONE SCREEN</p><div class="row">'
    for title, body in data['tiles']:
        overview += f'<div class="col-sm-6 mb-3"><div class="h-100 border rounded p-3" style="background-color:#F8F5F9;"><h3 style="font-size:18px;color:#714B67;">{escape(title)}</h3><p class="mb-0" style="font-size:14px;color:#625F6C;line-height:1.5;">{escape(body)}</p></div></div>'
    overview += '</div></div></div></div></div>'
    chunks.append(section('overview', overview, True))
    chunks.append('<div class="text-center p-2 my-3 border rounded" style="background-color:#FFFFFF;">' + ''.join(f'<a href="#{id_}" class="d-inline-block px-3 py-2" style="color:#714B67;font-size:14px;font-weight:700;">{label}</a>' for id_, label in links) + '</div>')
    chunks.append('<div class="my-4"><img src="banner.png" alt="' + escape(data['name'] + ': ' + ', '.join(data['chips'])) + '" class="img-fluid w-100 rounded"/></div>')

    how = heading('How it works', 'From a closure to the right arrival date') + '<div class="row">'
    for n, (label, title, body) in enumerate(data['how'], 1):
        how += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 border rounded p-3" style="background-color:#FFFFFF;"><p style="color:#9A7135;font-weight:700;font-size:12px;">{n:02d} / {escape(label.upper())}</p><h3 style="font-size:19px;color:#282532;">{escape(title)}</h3>{para(body)}</div></div>'
    how += '</div>'
    chunks.append(section('how', how, True))

    chunks.append(section('features', heading('Features', 'Everything a buyer needs around supplier holidays') + para('Record closures once, then let purchase dates, warnings and reminders follow them.') + cards(data['features'])))

    rules = heading('Date rules', 'How closures change the dates') + '<div class="row">'
    for title, where, body in data['rules']:
        rules += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><p class="mb-3" style="font-size:12px;color:#714B67;font-weight:700;">{escape(where.upper())}</p><h3 style="color:#282532;font-size:21px;">{escape(title)}</h3>{para(body)}</div></div>'
    rules += '</div><div class="p-3 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:18px;color:#714B67;">Understand the scope</h3>' + para(data['scope'], 'mb-0') + '</div>'
    chunks.append(section('rules', rules, True))
    chunks.append(callout('Record your first closure in a minute', 'Add the closure to the vendor, create an RFQ and watch the Expected Arrival skip it.', '#setup', 'Read the setup guide'))

    requirements = ''.join('<li class="mb-2">' + escape(r) + '</li>' for r in data['requirements'])
    setup = heading('Getting started', 'Six steps to closure-aware purchasing') + '<div class="p-3 p-md-4 border rounded mb-4" style="background-color:#F8F5EF;"><h3 style="font-size:21px;color:#282532;">Before installation</h3>' + para(COMMON['hosting']) + f'<ul style="color:#625F6C;font-size:16px;line-height:1.8;">{requirements}</ul></div>' + cards(data['steps'], 'col-md-6')
    chunks.append(section('setup', setup))

    flow = heading('Daily operation', 'A buyer\'s day with Vendor Closures') + '<div class="row">'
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
                                       ('Date rules', 'How closed days change the Expected Arrival.', '#rules', 'View date rules'),
                                       ('Troubleshooting', 'Dates that did not move, reminders and rights.', '#troubleshooting', 'Find an answer')]:
        docs += f'<div class="col-md-4 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:21px;color:#282532;">{title}</h3>{para(body)}<a href="{target}" style="color:#714B67;font-weight:700;">{label} →</a></div></div>'
    chunks.append(section('documentation', docs + '</div>', True))
    chunks.append(section('troubleshooting', heading('Troubleshooting', 'When a date or a reminder needs attention') + cards(data['troubleshooting'])))

    faq = heading('Questions & answers', 'Check the details before you install') + '<div class="row">'
    for n, (q, a) in enumerate(data['faqs'], 1):
        faq += f'<div class="col-md-6 mb-3"><div class="h-100 border rounded p-4"><p style="font-size:12px;color:#9A7135;font-weight:700;">{n:02d}</p><h3 style="font-size:19px;color:#282532;">{escape(q)}</h3>{para(a)}</div></div>'
    chunks.append(section('faq', faq + '</div>'))

    support = heading('Zenvio support', 'Get help with your vendor closures') + cards([
        ('Setup questions', 'Tell us how your vendors and lead times are set up and the step you need help with.'),
        ('Unexpected dates', 'Share the order date, the vendor lead time, the closure and the date you expected.'),
        ('Reminders', 'Tell us the closure, its Order Before date and the buyer who should be reminded.')])
    support += callout('Tell us what you need help with', 'Include your Odoo and module versions. Remove passwords and personal data from shared screenshots.', 'mailto:' + COMMON['email'], 'Email Zenvio support')
    support += f'<div class="row align-items-center"><div class="col-md-4"><img src="zenvio_logo.png" alt="Zenvio Odoo Solutions" width="180" class="img-fluid"/></div><div class="col-md-8">{para(COMMON["email"])}{para("Zenvio Vendor Closures by Zenvio Odoo Solutions.", "small")}</div></div>'
    chunks.append(section('support', support, True))
    chunks.append(section('release', heading('Release information', 'Version ' + data['version']) + para('First release: vendor closures, closure-aware Expected Arrival, purchase order warning with move to first open day, order-before reminders, bulk creation and copy to next year. License: ' + data['license'] + '.')))
    chunks.extend(['</div>', '</section>'])
    return '\n'.join(chunks) + '\n'


def build():
    for source, target in [('zenvio-precision-logo.png', 'zenvio_logo.png'), ('zenvio-precision-mark.png', 'zenvio_mark.png')]:
        shutil.copy2(BRAND / source, DESC / target)
    (DESC / 'index.html').write_text(inline_layout(page(APP)), encoding='utf-8')
    print(DESC / 'index.html')


if __name__ == '__main__':
    build()
