from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    zenvio_closure_ids = fields.One2many('zenvio.vendor.closure', 'partner_id', 'Closures')
    zenvio_closure_count = fields.Integer('Closure Count', compute='_compute_zenvio_closure_count')

    @api.depends('zenvio_closure_ids')
    def _compute_zenvio_closure_count(self):
        data = dict(self.env['zenvio.vendor.closure']._read_group(
            [('partner_id', 'in', self.ids)], ['partner_id'], ['__count']))
        for partner in self:
            partner.zenvio_closure_count = data.get(partner._origin, 0)

    def action_zenvio_closures(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('zenvio_vendor_closures.action_vendor_closure')
        action['domain'] = [('partner_id', '=', self.commercial_partner_id.id)]
        action['context'] = {'default_partner_id': self.commercial_partner_id.id}
        return action
