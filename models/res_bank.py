# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ResBank(models.Model):
    """Extended bank model for cheque management."""
    
    _inherit = 'res.bank'
    
    # Cheque Management Fields
    cheque_book_ids = fields.One2many(
        'cheque.book',
        'bank_id',
        string='Cheque Books',
        help='Cheque books associated with this bank'
    )
    
    cheque_template_ids = fields.One2many(
        'cheque.template',
        'bank_id',
        string='Cheque Templates',
        help='Printing templates for cheques'
    )
    
    cheque_book_count = fields.Integer(
        string='Cheque Books',
        compute='_compute_cheque_counts',
        store=False
    )
    
    active_cheque_count = fields.Integer(
        string='Active Cheques',
        compute='_compute_cheque_counts',
        store=False
    )
    
    # Bank-specific cheque settings
    default_cheque_validity_days = fields.Integer(
        string='Default Cheque Validity (Days)',
        default=90,
        help='Default number of days a cheque remains valid'
    )
    
    cheque_prefix = fields.Char(
        string='Cheque Prefix',
        help='Prefix to be used in cheque numbers'
    )
    
    routing_number = fields.Char(
        string='Routing Number',
        help='Bank routing/transit number for cheque printing'
    )
    
    micr_code = fields.Char(
        string='MICR Code',
        help='Magnetic Ink Character Recognition code'
    )
    
    ifsc_code = fields.Char(
        string='IFSC Code',
        help='Indian Financial System Code (for Indian banks)'
    )
    
    swift_code = fields.Char(
        string='SWIFT Code',
        help='SWIFT/BIC code for international transactions'
    )
    
    @api.depends('cheque_book_ids')
    def _compute_cheque_counts(self):
        """Compute cheque book and active cheque counts."""
        for bank in self:
            bank.cheque_book_count = len(bank.cheque_book_ids)
            active_cheques = self.env['cheque.leaf'].search_count([
                ('cheque_book_id.bank_id', '=', bank.id),
                ('state', 'in', ['available', 'reserved'])
            ])
            bank.active_cheque_count = active_cheques
    
    def action_view_cheque_books(self):
        """Open cheque books view for this bank."""
        self.ensure_one()
        return {
            'name': f'Cheque Books - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.book',
            'view_mode': 'list,form',
            'domain': [('bank_id', '=', self.id)],
            'context': {'default_bank_id': self.id}
        }
    
    def action_view_cheque_templates(self):
        """Open cheque templates view for this bank."""
        self.ensure_one()
        return {
            'name': f'Cheque Templates - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.template',
            'view_mode': 'list,form',
            'domain': [('bank_id', '=', self.id)],
            'context': {'default_bank_id': self.id}
        }


class ResPartnerBank(models.Model):
    """Extended partner bank for cheque management."""
    
    _inherit = 'res.partner.bank'
    
    cheque_book_ids = fields.One2many(
        'cheque.book',
        'partner_bank_id',
        string='Cheque Books',
        help='Cheque books for this bank account'
    )
    
    default_cheque_template_id = fields.Many2one(
        'cheque.template',
        string='Default Cheque Template',
        domain="[('bank_id', '=', bank_id)]",
        help='Default template for printing cheques'
    )
    
    def action_create_cheque_book(self):
        """Create a new cheque book for this bank account."""
        self.ensure_one()
        return {
            'name': 'Create Cheque Book',
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.book',
            'view_mode': 'form',
            'context': {
                'default_partner_bank_id': self.id,
                'default_bank_id': self.bank_id.id,
                'default_company_id': self.company_id.id,
            }
        }
