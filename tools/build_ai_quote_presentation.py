"""Build the Odoo Apps page of Zenvio AI Supplier Quote Reader in the same layout as the other Zenvio apps.

Usage: python3 tools/build_ai_quote_presentation.py
Writes zenvio_ai_quote_reader/static/description/index.html and copies the brand logo/mark.
banner.png and icon.png are rendered separately from zenvio_brand/src/aiq_banner.html and aiq_icon.html.
"""
from html import escape
from pathlib import Path
import shutil

from build_app_presentation import para, heading, section, cards, button, callout
from inline_store_layout import inline_layout
from store_content import COMMON

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'zenvio_ai_quote_reader'
DESC = MODULE / 'static' / 'description'
BRAND = ROOT / 'artwork' / 'branding'

APP = {
    'name': 'Zenvio AI Supplier Quote Reader',
    'version': '19.0.1.0.0',
    'license': 'OPL-1',
    'headline': 'Suppliers send PDFs. Claude AI reads them for you and turns each quotation into a draft RFQ in Odoo.',
    'intro': ('Typing supplier quotations into Odoo takes time and invites mistakes. Upload the PDF or photo the supplier '
              'sent, or paste the email text, and Claude reads the supplier, quote number, validity, currency, payment '
              'terms and every item with its code, quantity, unit price, discount and lead time. Items are matched to '
              'your products, and one click creates the RFQ at the quoted prices.'),
    'chips': [
        'Reads PDF quotations, scans and photos, or the text of an email',
        'Supplier, dates, currency, terms and every item with prices, discounts and lead times',
        'Products matched by the supplier code, your reference or the name',
        'One click creates the RFQ and can save the quoted prices as vendor prices',
    ],
    'tiles': [
        ('Upload', 'PDF, image or email text'),
        ('Read by AI', 'Claude extracts every item'),
        ('Vendor', 'Found by tax ID, email or name'),
        ('Products', 'Matched by codes and names'),
        ('RFQ', 'Created at the quoted prices'),
        ('Vendor prices', 'Codes, prices and lead times saved'),
    ],
    'how': [
        ('Upload', 'Add the quotation', 'Purchase → Orders → AI Quote Reader → New. Upload the PDF or image, or paste the quotation text from the email.'),
        ('Read', 'Read with AI', 'Claude reads the supplier, references, dates, currency, terms and all items. The vendor is found by tax ID, email or name.'),
        ('Check', 'Review the items', 'Each item shows how its product was matched. Items without a product are highlighted: pick the product once.'),
        ('Create', 'Create the RFQ', 'One click creates the RFQ with the quoted quantities, prices, discounts and delivery dates, with the PDF attached.'),
    ],
    'features': [
        ('PDFs, scans and emails', 'Reads text PDFs, scanned PDFs and photos (PNG, JPEG, GIF, WebP) up to 25 MB, or the quotation text pasted from an email.'),
        ('Everything on the quote', 'Supplier, tax ID, email, quote number, quote date, valid until, currency, payment terms, conditions and every item with code, quantity, unit, unit price, discount and lead time.'),
        ('Smart product matching', 'By the code the supplier uses for your product, then your internal reference, then the exact product name. You choose the product only for new items.'),
        ('Learns your suppliers', 'With Update Vendor Prices on, the supplier codes, prices and lead times are saved on the products, so the next quotation from that supplier matches by code.'),
        ('RFQ at the quoted price', 'The RFQ keeps the quoted prices and discounts (not your vendor price list), the supplier quote number as vendor reference, and the quotation PDF attached.'),
        ('Your AI, your key', 'Uses your own Anthropic API key and the Claude model you choose (Opus 5.5, Sonnet 5.5 or Haiku 5.5). Clear messages for an invalid key, a busy service or a refused document.'),
    ],
    'rules': [
        ('Vendor', 'Matching', 'Existing vendor with the same tax ID, then the same email address, then the same name. You can always change it.'),
        ('Products', 'Matching', 'Vendor price with the supplier code for this vendor, then a product with that internal reference, then the exact product name.'),
        ('Prices', 'RFQ', 'Quoted unit price and discount go to the RFQ line; delivery dates come from the item or quote lead time.'),
        ('Your data', 'Privacy', 'The quotation file or text is sent to Anthropic (Claude) with your API key to be read. Nothing else from Odoo is sent.'),
    ],
    'scope': ('Reading needs an Anthropic API key (console.anthropic.com), internet access from the Odoo server and the Python '
              'package anthropic. Each reading is billed by Anthropic to your API account. AI can misread unusual layouts: '
              'every item stays editable before the RFQ is created. Works on Community and Enterprise.'),
    'requirements': [
        'Odoo 19 Community or Enterprise with the Purchase app.',
        'The Python package anthropic on the server (pip install anthropic; Odoo.sh installs it from the module requirements).',
        'An Anthropic API key and internet access from the Odoo server.',
    ],
    'steps': [
        ('Install the package', 'On your server: pip install anthropic. On Odoo.sh it is installed automatically.'),
        ('Install the module', 'Install Zenvio AI Supplier Quote Reader. It needs the Purchase app.'),
        ('Add your API key', 'Purchase → Configuration → Settings → AI Quote Reader: paste your Anthropic API key and choose the model.'),
        ('Upload a quotation', 'Purchase → Orders → AI Quote Reader → New: upload the supplier PDF or paste the email text.'),
        ('Read and review', 'Click Read with AI, check the vendor and the items, and choose the product for any new item.'),
        ('Create the RFQ', 'Click Create RFQ. Optionally keep Update Vendor Prices on to save codes, prices and lead times.'),
    ],
    'workflow': [
        ('Received', 'Supplier quote', 'A PDF, scan or email arrives from the supplier.'),
        ('Seconds', 'Read by AI', 'Supplier, terms and all items are filled in for you.'),
        ('Minutes', 'Reviewed', 'Products matched; new items picked once.'),
        ('Done', 'RFQ ready', 'Draft RFQ at the quoted prices, PDF attached, vendor prices updated.'),
    ],
    'screenshots': [
        ('0_supplier_quote.png', 'The supplier quotation', 'A typical PDF quotation from a supplier: items, article numbers, quantities, prices, a discount and delivery times.'),
        ('1_quote_read.png', 'Read by AI', 'Supplier, quote number, dates, currency, terms and all items read from the PDF, each matched to a product with the method shown.'),
        ('2_rfq_created.png', 'RFQ created', 'The draft RFQ with the quoted prices, the supplier reference and the conditions, linked back to the quotation.'),
        ('3_settings.png', 'Your key, your model', 'Purchase settings: Anthropic API key, Claude model and automatic reading of forwarded quotations.'),
    ],
    'troubleshooting': [
        ('The API key was rejected', 'Check the key in Purchase settings and that it is active in console.anthropic.com.'),
        ('The AI service is busy', 'Your API account hit its rate limit. Try again in a minute or raise the limit in the Anthropic console.'),
        ('A value was misread', 'Edit it on the quote before creating the RFQ. Very unusual layouts read better as PDF than as a photo.'),
        ('An item has no product', 'It is new for this supplier: choose the product once. With Update Vendor Prices on, it matches by code next time.'),
        ('The document is too large', 'Send only the quotation pages; files up to 25 MB are accepted.'),
        ('"anthropic" is not installed', 'Install the Python package on the Odoo server (pip install anthropic) and restart Odoo.'),
    ],
    'faqs': [
        ('Which AI does it use?', 'Claude by Anthropic, with your own API key. Choose Claude Opus 5.5 (most accurate), Sonnet 5.5 or Haiku 5.5 (lowest cost).'),
        ('What does a reading cost?', 'Anthropic bills each reading to your API account; the cost depends on the model and the length of the document.'),
        ('Is my data sent anywhere?', 'Only the quotation file or text you read is sent to Anthropic to be read. Nothing else from Odoo is sent.'),
        ('Does it confirm orders?', 'No. It creates a draft RFQ for you to check and confirm.'),
        ('Can it read scanned quotes?', 'Yes. Scanned PDFs and photos are read too; clear scans give the best results.'),
        ('Do I need Odoo Enterprise AI?', 'No. It works on Community and Enterprise with its own connection to Claude.'),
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
             (data['license'], 'Module license'), ('Claude AI', 'Your own API key')]
    overview += '<div class="row mb-4">'
    for value, label in specs:
        overview += f'<div class="col-6 col-md-4 col-lg-2 mb-2"><div class="h-100 p-3 text-center rounded" style="background-color:#302236;"><div style="color:#E5BE7E;font-size:21px;font-weight:700;">{escape(value)}</div><div style="color:#F5EFF6;font-size:13px;">{escape(label)}</div></div></div>'
    overview += '</div><div class="row align-items-center"><div class="col-lg-6 mb-4">'
    overview += '<h2 style="font-size:27px;line-height:1.3;font-weight:700;color:#282532;">Stop typing supplier quotations.</h2>' + para(data['intro'])
    overview += '<ul class="pl-4" style="color:#514A59;font-size:16px;line-height:1.9;">' + ''.join('<li>' + escape(x) + '</li>' for x in data['chips']) + '</ul>'
    overview += button('How it works', '#how') + button('Setup guide', '#setup', True)
    overview += '</div><div class="col-lg-6 mb-4"><div class="p-3 rounded" style="background-color:#302236;"><div class="p-3 rounded" style="background-color:#FFFFFF;"><p style="color:#714B67;font-size:12px;font-weight:700;letter-spacing:1px;">EVERYTHING ON ONE SCREEN</p><div class="row">'
    for title, body in data['tiles']:
        overview += f'<div class="col-sm-6 mb-3"><div class="h-100 border rounded p-3" style="background-color:#F8F5F9;"><h3 style="font-size:18px;color:#714B67;">{escape(title)}</h3><p class="mb-0" style="font-size:14px;color:#625F6C;line-height:1.5;">{escape(body)}</p></div></div>'
    overview += '</div></div></div></div></div>'
    chunks.append(section('overview', overview, True))
    chunks.append('<div class="text-center p-2 my-3 border rounded" style="background-color:#FFFFFF;">' + ''.join(f'<a href="#{id_}" class="d-inline-block px-3 py-2" style="color:#714B67;font-size:14px;font-weight:700;">{label}</a>' for id_, label in links) + '</div>')
    chunks.append('<div class="my-4"><img src="banner.png" alt="' + escape(data['name'] + ': ' + ', '.join(data['chips'])) + '" class="img-fluid w-100 rounded"/></div>')

    how = heading('How it works', 'From a supplier PDF to a draft RFQ') + '<div class="row">'
    for n, (label, title, body) in enumerate(data['how'], 1):
        how += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 border rounded p-3" style="background-color:#FFFFFF;"><p style="color:#9A7135;font-weight:700;font-size:12px;">{n:02d} / {escape(label.upper())}</p><h3 style="font-size:19px;color:#282532;">{escape(title)}</h3>{para(body)}</div></div>'
    how += '</div>'
    chunks.append(section('how', how, True))

    chunks.append(section('features', heading('Features', 'Everything on the quotation, read for you') + para('Upload the quotation, let Claude read it, check the items and create the RFQ.') + cards(data['features'])))

    rules = heading('How it decides', 'Matching, prices and your data') + '<div class="row">'
    for title, where, body in data['rules']:
        rules += f'<div class="col-md-6 col-lg-3 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><p class="mb-3" style="font-size:12px;color:#714B67;font-weight:700;">{escape(where.upper())}</p><h3 style="color:#282532;font-size:21px;">{escape(title)}</h3>{para(body)}</div></div>'
    rules += '</div><div class="p-3 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:18px;color:#714B67;">Understand the scope</h3>' + para(data['scope'], 'mb-0') + '</div>'
    chunks.append(section('rules', rules, True))
    chunks.append(callout('Read your next supplier quotation in seconds', 'Add your Anthropic API key, upload a quotation and click Read with AI.', '#setup', 'Read the setup guide'))

    requirements = ''.join('<li class="mb-2">' + escape(r) + '</li>' for r in data['requirements'])
    setup = heading('Getting started', 'Six steps to your first AI-read quotation') + '<div class="p-3 p-md-4 border rounded mb-4" style="background-color:#F8F5EF;"><h3 style="font-size:21px;color:#282532;">Before installation</h3>' + para(COMMON['hosting']) + f'<ul style="color:#625F6C;font-size:16px;line-height:1.8;">{requirements}</ul></div>' + cards(data['steps'], 'col-md-6')
    chunks.append(section('setup', setup))

    flow = heading('Daily operation', 'From the supplier email to the RFQ') + '<div class="row">'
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
                                       ('How it decides', 'Vendor and product matching, prices and privacy.', '#rules', 'View the rules'),
                                       ('Troubleshooting', 'API key, misread values and new items.', '#troubleshooting', 'Find an answer')]:
        docs += f'<div class="col-md-4 mb-3"><div class="h-100 p-4 border rounded" style="background-color:#FFFFFF;"><h3 style="font-size:21px;color:#282532;">{title}</h3>{para(body)}<a href="{target}" style="color:#714B67;font-weight:700;">{label} →</a></div></div>'
    chunks.append(section('documentation', docs + '</div>', True))
    chunks.append(section('troubleshooting', heading('Troubleshooting', 'When a reading needs attention') + cards(data['troubleshooting'])))

    faq = heading('Questions & answers', 'Check the details before you install') + '<div class="row">'
    for n, (q, a) in enumerate(data['faqs'], 1):
        faq += f'<div class="col-md-6 mb-3"><div class="h-100 border rounded p-4"><p style="font-size:12px;color:#9A7135;font-weight:700;">{n:02d}</p><h3 style="font-size:19px;color:#282532;">{escape(q)}</h3>{para(a)}</div></div>'
    chunks.append(section('faq', faq + '</div>'))

    support = heading('Zenvio support', 'Get help with your AI quote reading') + cards([
        ('Setup questions', 'Tell us your Odoo hosting and the step you need help with (package, API key, settings).'),
        ('Reading results', 'Share the quote reference and which value was read differently (remove confidential data first).'),
        ('Matching', 'Tell us the item, the supplier code and the product you expected it to match.')])
    support += callout('Tell us what you need help with', 'Include your Odoo and module versions. Remove passwords and personal data from shared screenshots.', 'mailto:' + COMMON['email'], 'Email Zenvio support')
    support += f'<div class="row align-items-center"><div class="col-md-4"><img src="zenvio_logo.png" alt="Zenvio Odoo Solutions" width="180" class="img-fluid"/></div><div class="col-md-8">{para(COMMON["email"])}{para("Zenvio AI Supplier Quote Reader by Zenvio Odoo Solutions. Claude is a product of Anthropic.", "small")}</div></div>'
    chunks.append(section('support', support, True))
    chunks.append(section('release', heading('Release information', 'Version ' + data['version']) + para('First release: supplier quotations (PDF, image, email text) read by Claude with structured output, vendor and product matching, RFQ creation at the quoted prices, vendor price update, email alias intake. License: ' + data['license'] + '.')))
    chunks.extend(['</div>', '</section>'])
    return '\n'.join(chunks) + '\n'


def build():
    for source, target in [('zenvio-precision-logo.png', 'zenvio_logo.png'), ('zenvio-precision-mark.png', 'zenvio_mark.png')]:
        shutil.copy2(BRAND / source, DESC / target)
    (DESC / 'index.html').write_text(inline_layout(page(APP)), encoding='utf-8')
    print(DESC / 'index.html')


if __name__ == '__main__':
    build()
