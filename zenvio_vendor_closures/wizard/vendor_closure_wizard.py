from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ZenvioVendorClosureWizard(models.TransientModel):
    _name = 'zenvio.vendor.closure.wizard'
    _description = 'Add a Closure to Several Vendors'

    name = fields.Char('Reason', required=True)
    date_from = fields.Date('Closed From', required=True)
    date_to = fields.Date('Closed Until', required=True)
    notice_days = fields.Integer('Order Notice (days)', default=14)
    user_id = fields.Many2one('res.users', 'Buyer', default=lambda self: self.env.user,
                              domain="[('share', '=', False)]")
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    partner_ids = fields.Many2many('res.partner', string='Vendors', required=True,
                                   domain="[('parent_id', '=', False)]")

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        if self.env.context.get('active_model') == 'res.partner' and self.env.context.get('active_ids'):
            partners = self.env['res.partner'].browse(self.env.context['active_ids']).commercial_partner_id
            values['partner_ids'] = [(6, 0, partners.ids)]
        return values

    def action_create_closures(self):
        self.ensure_one()
        if self.date_to < self.date_from:
            raise UserError(_('A closure cannot end before it starts.'))
        closures = self.env['zenvio.vendor.closure'].create([{
            'name': self.name,
            'partner_id': partner.id,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'notice_days': self.notice_days,
            'user_id': self.user_id.id,
            'company_id': self.company_id.id,
        } for partner in self.partner_ids.commercial_partner_id])
        action = self.env['ir.actions.act_window']._for_xml_id('zenvio_vendor_closures.action_vendor_closure')
        action['domain'] = [('id', 'in', closures.ids)]
        return action
