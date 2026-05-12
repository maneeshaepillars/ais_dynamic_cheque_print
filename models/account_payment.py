# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    """Extended account payment for cheque management."""
    
    _inherit = 'account.payment'
    
    # Cheque Payment Fields
    payment_method_type = fields.Selection([
        ('bank_transfer', 'Bank Transfer'),
        ('cheque', 'Cheque'),
        ('cash', 'Cash'),
        ('other', 'Other')
    ], string='Payment Method Type', default='bank_transfer')
    
    is_cheque_payment = fields.Boolean(
        string='Is Cheque Payment',
        compute='_compute_is_cheque_payment',
        store=True
    )
    
    cheque_transaction_id = fields.Many2one(
        'cheque.transaction',
        string='Cheque Transaction',
        readonly=True
    )
    
    cheque_transaction_ids = fields.One2many(
        'cheque.transaction',
        'payment_id',
        string='Cheque Transactions'
    )
    
    cheque_book_id = fields.Many2one(
        'cheque.book',
        string='Cheque Book',
        domain="[('state', '=', 'active'), ('partner_bank_id', '=', partner_bank_id)]"
    )
    
    cheque_leaf_id = fields.Many2one(
        'cheque.leaf',
        string='Cheque Leaf',
        domain="[('cheque_book_id', '=', cheque_book_id), ('state', '=', 'available')]"
    )
    
    cheque_number = fields.Char(
        string='Cheque Number',
        related='cheque_leaf_id.cheque_number',
        store=True
    )
    
    cheque_date = fields.Date(
        string='Cheque Date',
        help='Date on the cheque (can be post-dated)'
    )
    
    # For incoming cheques
    external_cheque_number = fields.Char(
        string='External Cheque Number',
        help='Cheque number for received cheques'
    )
    
    external_bank_name = fields.Char(
        string='External Bank',
        help='Bank name for received cheques'
    )
    
    payee_name = fields.Char(
        string='Payee Name',
        help='Name to print on the cheque'
    )

    cheque_state = fields.Selection(
        related='cheque_transaction_id.state',
        string='Cheque Status',
        store=True
    )
    
    @api.depends('payment_method_type')
    def _compute_is_cheque_payment(self):
        """Compute if this is a cheque payment."""
        for payment in self:
            payment.is_cheque_payment = payment.payment_method_type == 'cheque'
    
    @api.onchange('partner_id')
    def _onchange_partner_id_cheque(self):
        """Auto-fill payee name."""
        if self.partner_id and not self.payee_name:
            self.payee_name = self.partner_id.name
    
    @api.onchange('cheque_book_id')
    def _onchange_cheque_book_id(self):
        """Auto-select next available cheque leaf."""
        if self.cheque_book_id:
            available_leaf = self.cheque_book_id.cheque_leaf_ids.filtered(
                lambda l: l.state == 'available'
            ).sorted('cheque_number')
            if available_leaf:
                self.cheque_leaf_id = available_leaf[0]
            else:
                self.cheque_leaf_id = False
    
    @api.onchange('payment_method_type')
    def _onchange_payment_method_type(self):
        """Set cheque date when cheque payment selected."""
        if self.payment_method_type == 'cheque' and not self.cheque_date:
            self.cheque_date = fields.Date.today()
    
    def action_post(self):
        """Override to create cheque transaction."""
        res = super().action_post()
        
        for payment in self:
            if payment.is_cheque_payment:
                payment._create_cheque_transaction()
        
        return res
    
    def _create_cheque_transaction(self):
        """Create a cheque transaction for this payment."""
        self.ensure_one()
        
        if not self.is_cheque_payment:
            return
        
        if self.cheque_transaction_id:
            return  # Already has a transaction
        
        # Determine transaction type
        if self.payment_type == 'outbound':
            transaction_type = 'outgoing'
            if not self.cheque_leaf_id:
                raise UserError(
                    _('Please select a cheque leaf for outgoing payments.')
                )
        else:
            transaction_type = 'incoming'


        trans_vals = {
            'transaction_type': transaction_type,
            'partner_id': self.partner_id.id,
            'payee_name': self.payee_name or self.partner_id.name,
            'amount': self.amount,
            'currency_id': self.currency_id.id,
            'cheque_date': self.cheque_date,
            'cheque_leaf_id': self.cheque_leaf_id.id if transaction_type == 'outgoing' else False,
            'external_cheque_number': self.external_cheque_number,
            'external_bank_name': self.external_bank_name,
            'payment_id': self.id,
            'invoice_ids': [(6, 0, self.reconciled_invoice_ids.ids)],
        }
        
        # # Create transaction
        # trans_vals = {
        #     'transaction_type': transaction_type,
        #     'partner_id': self.partner_id.id,
        #     'payee_name': self.payee_name or self.partner_id.name,
        #     'amount': self.amount,
        #     'currency_id': self.currency_id.id,
        #     'cheque_date': self.cheque_date or fields.Date.today(),
        #     'payment_id': self.id,
        #     'company_id': self.company_id.id,
        # }
        
        # if transaction_type == 'outgoing' and self.cheque_leaf_id:
        #     trans_vals['cheque_leaf_id'] = self.cheque_leaf_id.id
        # elif transaction_type == 'incoming':
        #     trans_vals['external_cheque_number'] = self.external_cheque_number
        #     trans_vals['external_bank_name'] = self.external_bank_name
        #
        transaction = self.env['cheque.transaction'].create(trans_vals)

        # Confirm and issue immediately for outgoing
        if transaction_type == 'outgoing':
            transaction.action_confirm()
            transaction.action_issue()
        else:
            transaction.action_confirm()

        self.cheque_transaction_id = transaction
    
    def action_open_cheque_wizard(self):
        """Open the cheque issue wizard."""
        self.ensure_one()
        
        if self.payment_type != 'outbound':
            raise UserError(_('Cheque wizard is only for outbound payments.'))
        
        return {
            'name': _('Issue Cheque'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.issue.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_payment_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_payee_name': self.partner_id.name,
                'default_amount': self.amount,
                'default_currency_id': self.currency_id.id,
                'default_cheque_date': self.cheque_date or fields.Date.today(),
            }
        }
    
    def action_view_cheque_transaction(self):
        """View the cheque transaction."""
        self.ensure_one()
        
        if not self.cheque_transaction_id:
            raise UserError(_('No cheque transaction found.'))
        
        return {
            'name': _('Cheque Transaction'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.transaction',
            'view_mode': 'form',
            'res_id': self.cheque_transaction_id.id,
        }
    
    def action_print_cheque(self):
        """Print the cheque directly from payment."""
        self.ensure_one()
        
        if not self.cheque_transaction_id:
            raise UserError(_('No cheque transaction found.'))
        
        return self.cheque_transaction_id.action_print_cheque()
