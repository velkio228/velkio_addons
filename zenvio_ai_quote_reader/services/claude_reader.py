"""Read a supplier quotation with Claude and return its content as structured data.

The document (PDF or image) or the email text is sent to the Anthropic Messages API with
a JSON schema, so the answer is guaranteed to be valid JSON in the shape below.
"""
import base64
import json
import logging

_logger = logging.getLogger(__name__)

DEFAULT_MODEL = 'claude-opus-5-5'
MAX_DOCUMENT_BYTES = 25 * 1024 * 1024  # the API accepts requests up to 32 MB
IMAGE_TYPES = ('image/png', 'image/jpeg', 'image/gif', 'image/webp')

SYSTEM_PROMPT = """You read quotations that suppliers send to a purchasing department and copy their content exactly.

Rules:
- Copy values as they appear in the quotation. Never invent products, prices or dates.
- One line per quoted item. Skip subtotals, taxes, shipping lines and totals unless they are a separate chargeable item.
- unit_price is the price for one unit before tax and before any discount; put a line discount in discount_percent.
- If the quotation gives a total line price but no unit price, divide by the quantity.
- Use null when a value is not in the quotation.
- Dates in ISO format (YYYY-MM-DD). Currency as an ISO 4217 code (for example USD, EUR, INR).
- lead_time_days: convert weeks to days (1 week = 7 days)."""

LINE_SCHEMA = {
    'type': 'object',
    'properties': {
        'description': {'type': 'string', 'description': 'Item description as written'},
        'supplier_code': {'type': ['string', 'null'], 'description': "Supplier's item or part number"},
        'quantity': {'type': ['number', 'null']},
        'unit_of_measure': {'type': ['string', 'null']},
        'unit_price': {'type': ['number', 'null']},
        'discount_percent': {'type': ['number', 'null']},
        'lead_time_days': {'type': ['integer', 'null']},
    },
    'required': ['description', 'supplier_code', 'quantity', 'unit_of_measure', 'unit_price',
                 'discount_percent', 'lead_time_days'],
    'additionalProperties': False,
}

QUOTE_SCHEMA = {
    'type': 'object',
    'properties': {
        'is_quotation': {'type': 'boolean',
                         'description': 'False when the document is not a supplier quotation or offer'},
        'supplier_name': {'type': ['string', 'null']},
        'supplier_email': {'type': ['string', 'null']},
        'supplier_vat': {'type': ['string', 'null']},
        'quote_reference': {'type': ['string', 'null']},
        'quote_date': {'type': ['string', 'null']},
        'valid_until': {'type': ['string', 'null']},
        'currency': {'type': ['string', 'null']},
        'payment_terms': {'type': ['string', 'null']},
        'lead_time_days': {'type': ['integer', 'null'], 'description': 'Delivery time for the whole quote'},
        'notes': {'type': ['string', 'null'], 'description': 'Conditions worth knowing (incoterms, minimums)'},
        'lines': {'type': 'array', 'items': LINE_SCHEMA},
    },
    'required': ['is_quotation', 'supplier_name', 'supplier_email', 'supplier_vat', 'quote_reference',
                 'quote_date', 'valid_until', 'currency', 'payment_terms', 'lead_time_days', 'notes', 'lines'],
    'additionalProperties': False,
}


class QuoteReaderError(Exception):
    """A problem the buyer can act on; the message is shown to them as is."""


def _content_blocks(data, mimetype, text):
    blocks = []
    if data:
        if len(data) > MAX_DOCUMENT_BYTES:
            raise QuoteReaderError('The document is larger than 25 MB. Send a smaller file or only the quotation pages.')
        encoded = base64.standard_b64encode(data).decode('ascii')
        if mimetype == 'application/pdf':
            blocks.append({'type': 'document',
                           'source': {'type': 'base64', 'media_type': 'application/pdf', 'data': encoded}})
        elif mimetype in IMAGE_TYPES:
            blocks.append({'type': 'image', 'source': {'type': 'base64', 'media_type': mimetype, 'data': encoded}})
        else:
            raise QuoteReaderError('Only PDF files and images (PNG, JPEG, GIF, WebP) can be read.')
    if text:
        blocks.append({'type': 'text', 'text': 'Quotation text (from the email):\n\n' + text})
    if not blocks:
        raise QuoteReaderError('Attach the quotation (PDF or image) or paste its text first.')
    blocks.append({'type': 'text', 'text': 'Extract this supplier quotation.'})
    return blocks


def build_request(data=None, mimetype=None, text=None, model=None):
    """Messages API parameters for one quotation (kept separate so it can be tested without a network call)."""
    return {
        'model': model or DEFAULT_MODEL,
        'max_tokens': 16000,
        'system': SYSTEM_PROMPT,
        'messages': [{'role': 'user', 'content': _content_blocks(data, mimetype, text)}],
        'betas': ['server-side-fallback-2026-07-01'],
        # Passed as extra body fields so the module works with older SDK releases too:
        # structured output (guaranteed JSON in QUOTE_SCHEMA), effort, and the server-side
        # fallback that retries a refused request on another model.
        'extra_body': {
            'output_config': {'effort': 'medium', 'format': {'type': 'json_schema', 'schema': QUOTE_SCHEMA}},
            'fallbacks': 'default',
        },
    }


def parse_response(response):
    """Validated quotation dict from a Messages API response."""
    stop = getattr(response, 'stop_reason', None)
    if stop == 'refusal':
        raise QuoteReaderError('The AI declined to read this document. Check that it is a supplier quotation.')
    if stop == 'max_tokens':
        raise QuoteReaderError('The quotation is too long to read in one go. Split it into smaller documents.')
    text = next((block.text for block in response.content if getattr(block, 'type', None) == 'text'), None)
    if not text:
        raise QuoteReaderError('The AI returned no data for this document. Try again.')
    try:
        result = json.loads(text)
    except ValueError:
        raise QuoteReaderError('The AI answer could not be read. Try again.') from None
    if not isinstance(result, dict) or not isinstance(result.get('lines'), list):
        raise QuoteReaderError('The AI answer could not be read. Try again.')
    return result


def extract_quote(api_key, data=None, mimetype=None, text=None, model=None, timeout=300):
    """Send the quotation to Claude and return the extracted data as a dict."""
    if not api_key:
        raise QuoteReaderError('Add your Anthropic API key in Purchase > Configuration > Settings > AI Quote Reader.')
    try:
        import anthropic
    except ImportError:
        raise QuoteReaderError('The Python package "anthropic" is not installed on the server '
                               '(pip install anthropic).') from None
    params = build_request(data, mimetype, text, model)
    client = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=2)
    try:
        response = client.beta.messages.create(**params)
    except anthropic.AuthenticationError:
        raise QuoteReaderError('The Anthropic API key was rejected. Check it in the Purchase settings.') from None
    except anthropic.PermissionDeniedError:
        raise QuoteReaderError('This Anthropic API key may not use the selected model.') from None
    except anthropic.NotFoundError:
        raise QuoteReaderError('The selected AI model was not found. Choose another model in the settings.') from None
    except anthropic.RateLimitError:
        raise QuoteReaderError('The AI service is busy (rate limit). Try again in a minute.') from None
    except anthropic.BadRequestError as e:
        _logger.warning('Quote reader request rejected: %s', e)
        body = e.body if isinstance(e.body, dict) else {}
        detail = (body.get('error') or {}).get('message') or 'the request was rejected'
        raise QuoteReaderError('The AI service could not read this document: %s' % detail) from None
    except anthropic.APIStatusError as e:
        _logger.warning('Quote reader API error %s: %s', e.status_code, e)
        raise QuoteReaderError('The AI service returned an error (%s). Try again later.' % e.status_code) from None
    except anthropic.APIConnectionError:
        raise QuoteReaderError('Could not reach the AI service. Check the server internet connection.') from None
    _logger.info('Quote read with %s (request %s)', getattr(response, 'model', params['model']),
                 getattr(response, '_request_id', ''))
    result = parse_response(response)
    result['_model'] = getattr(response, 'model', params['model'])
    return result
