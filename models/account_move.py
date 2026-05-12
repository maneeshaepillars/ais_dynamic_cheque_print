# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    """Extended account move for cheque management."""
    
    _inherit = 'account.move'
    
    cheque_transaction_ids = fields.Many2many(
        'cheque.transaction',
        'cheque_transaction_invoice_rel',
        'invoice_id',
        'transaction_id',
        string='Cheque Transactions'
    )
    
    cheque_transaction_count = fields.Integer(
        string='Cheque Count',
        compute='_compute_cheque_transaction_count'
    )
    
    has_cheque_payment = fields.Boolean(
        string='Has Cheque Payment',
        compute='_compute_cheque_transaction_count'
    )
    
    @api.depends('cheque_transaction_ids')
    def _compute_cheque_transaction_count(self):
        """Compute cheque transaction count."""
        for move in self:
            move.cheque_transaction_count = len(move.cheque_transaction_ids)
            move.has_cheque_payment = bool(move.cheque_transaction_ids)
    
    def action_open_cheque_wizard(self):
        """Open cheque issue wizard for vendor bill payment."""
        self.ensure_one()
        
        if self.move_type not in ['in_invoice', 'in_refund']:
            raise UserError(_('Cheque payment is only available for vendor bills.'))
        
        if self.state != 'posted':
            raise UserError(_('Please post the bill first.'))
        
        if self.payment_state == 'paid':
            raise UserError(_('This bill is already paid.'))
        
        return {
            'name': _('Issue Cheque'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.issue.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_invoice_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_payee_name': self.partner_id.name,
                'default_amount': self.amount_residual,
                'default_currency_id': self.currency_id.id,
                'default_cheque_date': fields.Date.today(),
                'default_memo': self.name or self.ref,
            }
        }
    
    def action_view_cheque_transactions(self):
        """View cheque transactions for this invoice/bill."""
        self.ensure_one()
        
        action = {
            'name': _('Cheque Transactions'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.transaction',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.cheque_transaction_ids.ids)],
        }
        
        if len(self.cheque_transaction_ids) == 1:
            action['view_mode'] = 'form'
            action['res_id'] = self.cheque_transaction_ids[0].id
        
        return action
