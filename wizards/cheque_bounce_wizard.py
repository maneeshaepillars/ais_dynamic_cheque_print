# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ChequeBounceWizard(models.TransientModel):
    """Wizard for recording cheque bounces."""
    
    _name = 'cheque.bounce.wizard'
    _description = 'Cheque Bounce Wizard'
    
    transaction_id = fields.Many2one(
        'cheque.transaction',
        string='Transaction',
        required=True
    )
    
    cheque_number = fields.Char(
        related='transaction_id.cheque_number',
        string='Cheque Number',
        readonly=True
    )
    
    partner_id = fields.Many2one(
        related='transaction_id.partner_id',
        string='Partner',
        readonly=True
    )
    
    amount = fields.Monetary(
        related='transaction_id.amount',
        string='Amount',
        readonly=True
    )
    
    currency_id = fields.Many2one(
        related='transaction_id.currency_id',
        readonly=True
    )
    
    bounce_date = fields.Date(
        string='Bounce Date',
        required=True,
        default=fields.Date.today
    )
    
    bounce_reason = fields.Selection([
        ('insufficient_funds', 'Insufficient Funds'),
        ('account_closed', 'Account Closed'),
        ('signature_mismatch', 'Signature Mismatch'),
        ('date_issue', 'Date Issue (Stale/Post-dated)'),
        ('amount_mismatch', 'Amount Mismatch'),
        ('stop_payment', 'Stop Payment'),
        ('other', 'Other')
    ], string='Bounce Reason', required=True, default='insufficient_funds')
    
    bounce_notes = fields.Text(
        string='Notes',
        help='Additional details about the bounce'
    )
    
    bounce_charges = fields.Monetary(
        string='Bounce Charges',
        currency_field='currency_id',
        help='Bank charges for bounced cheque'
    )
    
    create_debit_note = fields.Boolean(
        string='Create Debit Note for Charges',
        default=False,
        help='Create a debit note to recover bounce charges from partner'
    )
    
    notify_partner = fields.Boolean(
        string='Notify Partner',
        default=True,
        help='Send notification to partner about bounced cheque'
    )
    
    def action_record_bounce(self):
        """Record the cheque bounce."""
        self.ensure_one()
        
        if self.transaction_id.state not in ['issued', 'deposited']:
            raise UserError(
                _('Only issued or deposited cheques can be marked as bounced.')
            )
        
        # Mark transaction as bounced
        self.transaction_id.mark_as_bounced(
            reason=self.bounce_reason,
            notes=self.bounce_notes,
            charges=self.bounce_charges
        )
        
        # Update bounce date
        self.transaction_id.write({
            'bounce_date': self.bounce_date
        })
        
        # Create debit note if requested
        if self.create_debit_note and self.bounce_charges > 0:
            self._create_bounce_charges_debit_note()
        
        # Notify partner if requested
        if self.notify_partner:
            self._notify_partner()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Cheque Bounced'),
                'message': _('Cheque %s has been marked as bounced.') % self.cheque_number,
                'type': 'warning',
                'sticky': False,
            }
        }
    
    def _create_bounce_charges_debit_note(self):
        """Create a debit note for bounce charges."""
        self.ensure_one()
        
        # Find or create bounce charges product
        bounce_product = self.env.ref(
            'ais_dynamic_cheque_print.product_cheque_bounce_charges',
            raise_if_not_found=False
        )
        
        if not bounce_product:
            bounce_product = self.env['product.product'].create({
                'name': 'Cheque Bounce Charges',
                'type': 'service',
                'list_price': 0,
                'taxes_id': False,
            })
        
        # Create invoice (debit note)
        invoice_vals = {
            'partner_id': self.transaction_id.partner_id.id,
            'move_type': 'out_invoice',
            'invoice_date': self.bounce_date,
            'ref': _('Bounce Charges - %s') % self.cheque_number,
            'invoice_line_ids': [(0, 0, {
                'product_id': bounce_product.id,
                'name': _('Cheque Bounce Charges - %s') % self.cheque_number,
                'quantity': 1,
                'price_unit': self.bounce_charges,
            })],
        }
        
        invoice = self.env['account.move'].create(invoice_vals)
        
        # Link to transaction
        self.transaction_id.invoice_ids = [(4, invoice.id)]
        
        return invoice
    
    def _notify_partner(self):
        """Send notification to partner about bounced cheque."""
        self.ensure_one()
        
        # Post message on transaction
        message = _(
            "Cheque %s has bounced.\n"
            "Reason: %s\n"
            "Amount: %s %s\n"
            "Partner: %s"
        ) % (
            self.cheque_number,
            dict(self._fields['bounce_reason'].selection).get(self.bounce_reason),
            self.transaction_id.currency_id.symbol,
            self.transaction_id.amount,
            self.transaction_id.partner_id.name
        )
        
        self.transaction_id.message_post(
            body=message,
            message_type='notification',
            partner_ids=self.transaction_id.partner_id.ids
        )
