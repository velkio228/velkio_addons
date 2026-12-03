from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .closure_tools import closure_extra_days, next_open_date


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    zenvio_closure_id = fields.Many2one('zenvio.vendor.closure', 'Arrives During Closure',
                                        compute='_compute_zenvio_closure_id')

    @api.model
    def _get_date_planned(self, seller, po=False):
        date_planned = super()._get_date_planned(seller, po=po)
        order = po or self.order_id[:1]
        partner = order.partner_id or (seller and seller.partner_id)
        if not partner or not date_planned:
            return date_planned
        start = (order.date_order or fields.Datetime.now()).date()
        closures = self.env['zenvio.vendor.closure']._closures_for(partner, order.company_id or None, start)
        extra = closure_extra_days(start, date_planned.date(), closures._periods(closures))
        return date_planned + timedelta(days=extra) if extra else date_planned

    @api.depends('date_planned', 'order_id.partner_id', 'order_id.company_id', 'display_type')
    def _compute_zenvio_closure_id(self):
        Closure = self.env['zenvio.vendor.closure']
        cache = {}
        for line in self:
            line.zenvio_closure_id = False
            if line.display_type or not line.date_planned or not line.order_id.partner_id:
                continue
            key = (line.order_id.partner_id.commercial_partner_id.id, line.order_id.company_id.id)
            if key not in cache:
                cache[key] = Closure._closures_for(line.order_id.partner_id, line.order_id.company_id or None)
            day = fields.Datetime.context_timestamp(line, line.date_planned).date()
            line.zenvio_closure_id = cache[key].filtered(lambda c: c.date_from <= day <= c.date_to)[:1]


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    zenvio_closure_warning = fields.Text('Closure Warning', compute='_compute_zenvio_closure_warning')

    @api.depends('order_line.zenvio_closure_id', 'state')
    def _compute_zenvio_closure_warning(self):
        for order in self:
            lines = order.order_line.filtered('zenvio_closure_id')
            if order.state == 'cancel' or not lines:
                order.zenvio_closure_warning = False
                continue
            closures = lines.zenvio_closure_id
            order.zenvio_closure_warning = _(
                '%(count)s line(s) are expected to arrive while the vendor is closed: %(closures)s.',
                count=len(lines), closures=', '.join(closures.mapped('display_name')))

    def action_zenvio_move_past_closures(self):
        """Move every line expected inside a closure to the first day the vendor is open."""
        Closure = self.env['zenvio.vendor.closure']
        for order in self:
            if order.state == 'cancel' or order.locked:
                raise UserError(_('Unlock the order %s before changing its dates.', order.name))
            closures = Closure._closures_for(order.partner_id, order.company_id)
            periods = Closure._periods(closures)
            for line in order.order_line.filtered('zenvio_closure_id'):
                day = fields.Datetime.context_timestamp(line, line.date_planned).date()
                shift = (next_open_date(day, periods) - day).days
                if shift:
                    line.date_planned = line.date_planned + timedelta(days=shift)
        return True
