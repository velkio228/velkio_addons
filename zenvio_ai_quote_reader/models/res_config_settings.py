from odoo import fields, models

MODELS = [
    ('claude-opus-5-5', 'Claude Opus 5.5 (most accurate)'),
    ('claude-sonnet-5-5', 'Claude Sonnet 5.5 (faster, lower cost)'),
    ('claude-haiku-5-5', 'Claude Haiku 5.5 (fastest, lowest cost)'),
]


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    zenvio_aiq_api_key = fields.Char('Anthropic API Key', config_parameter='zenvio_ai_quote_reader.api_key')
    zenvio_aiq_model = fields.Selection(MODELS, string='AI Model', default='claude-opus-5-5',
                                        config_parameter='zenvio_ai_quote_reader.model')
    zenvio_aiq_auto_read = fields.Boolean('Read Forwarded Quotes Automatically',
                                          config_parameter='zenvio_ai_quote_reader.auto_read')
