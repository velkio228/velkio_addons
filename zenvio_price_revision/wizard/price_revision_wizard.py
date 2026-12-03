from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_round


class ZenvioPriceRevisionWizard(models.TransientModel):
    _name = 'zenvio.price.revision.wizard'
    _description = 'Add Products to a Price Revision'

    revision_id = fields.Many2one('zenvio.price.revision', 'Price Revision',
                                  domain="[('state', '=', 'draft')]",
                                  help='Leave empty to start a new price revision.')
    product_tmpl_ids = fields.Many2many('product.template', string='Products', required=True,
                                        domain="[('sale_ok', '=', True)]")
    percent = fields.Float('Change (%)', digits=(16, 2), default=5.0,
                           help='Positive to raise prices, negative to lower them.')
    rounding = fields.Float('Round To', digits=(16, 2), default=0.0,
                            help='Round the new prices to a multiple of this amount (for example 0.50 or 1). '
                                 'Leave 0 to keep the currency precision.')
    effective_date = fields.Date('Effective Date',
                                 default=lambda self: fields.Date.context_today(self) + timedelta(days=30))

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        ctx = self.env.context
        if ctx.get('active_model') == 'product.template' and ctx.get('active_ids'):
            values['product_tmpl_ids'] = [fields.Command.set(ctx['active_ids'])]
        elif ctx.get('active_model') == 'zenvio.price.revision' and ctx.get('active_id'):
            values['revision_id'] = ctx['active_id']
        return values

    def _new_price(self, template):
        price = template.list_price * (1.0 + self.percent / 100.0)
        if self.rounding > 0:
            price = float_round(price, precision_rounding=self.rounding)
        else:
            price = template.currency_id.round(price)
        return max(price, 0.0)

    def action_add(self):
        self.ensure_one()
        if self.percent <= -100:
            raise UserError(_('A price cannot fall by 100 % or more.'))
        revision = self.revision_id
        if revision and revision.state != 'draft':
            raise UserError(_('Products can only be added to a draft price revision.'))
        if not revision:
            revision = self.env['zenvio.price.revision'].create({'effective_date': self.effective_date})
        existing = revision.line_ids.product_tmpl_id
        revision.line_ids = [
            fields.Command.create({'product_tmpl_id': template.id, 'new_price': self._new_price(template)})
            for template in self.product_tmpl_ids if template not in existing
        ]
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'zenvio.price.revision',
            'res_id': revision.id,
            'view_mode': 'form',
            'target': 'current',
        }
