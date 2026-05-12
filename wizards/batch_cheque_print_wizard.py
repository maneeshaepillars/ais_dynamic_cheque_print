# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class BatchChequePrintWizard(models.TransientModel):
    """Wizard for batch cheque printing."""
    
    _name = 'batch.cheque.print.wizard'
    _description = 'Batch Cheque Print Wizard'
    
    cheque_book_id = fields.Many2one(
        'cheque.book',
        string='Cheque Book',
        domain="[('state', '=', 'active')]"
    )
    
    date_from = fields.Date(
        string='From Date'
    )
    
    date_to = fields.Date(
        string='To Date'
    )
    
    state_filter = fields.Selection([
        ('all', 'All Printable'),
        ('confirmed', 'Confirmed Only'),
        ('issued', 'Issued Only'),
        ('not_printed', 'Not Printed Only')
    ], string='Status Filter', default='not_printed')
    
    transaction_ids = fields.Many2many(
        'cheque.transaction',
        'batch_print_wizard_transaction_rel',
        'wizard_id',
        'transaction_id',
        string='Transactions'
    )
    
    transaction_count = fields.Integer(
        string='Transaction Count',
        compute='_compute_transaction_count'
    )
    
    @api.depends('transaction_ids')
    def _compute_transaction_count(self):
        """Compute transaction count."""
        for wizard in self:
            wizard.transaction_count = len(wizard.transaction_ids)
    
    @api.onchange('cheque_book_id', 'date_from', 'date_to', 'state_filter')
    def _onchange_filters(self):
        """Update transaction list based on filters."""
        domain = [
            ('transaction_type', '=', 'outgoing'),
            ('state', 'in', ['confirmed', 'issued'])
        ]
        
        if self.cheque_book_id:
            domain.append(('cheque_book_id', '=', self.cheque_book_id.id))
        
        if self.date_from:
            domain.append(('cheque_date', '>=', self.date_from))
        
        if self.date_to:
            domain.append(('cheque_date', '<=', self.date_to))
        
        if self.state_filter == 'confirmed':
            domain.append(('state', '=', 'confirmed'))
        elif self.state_filter == 'issued':
            domain.append(('state', '=', 'issued'))
        elif self.state_filter == 'not_printed':
            domain.append(('is_printed', '=', False))
        
        transactions = self.env['cheque.transaction'].search(domain)
        self.transaction_ids = [(6, 0, transactions.ids)]
    
    def action_print_selected(self):
        """Print selected cheques."""
        self.ensure_one()
        
        if not self.transaction_ids:
            raise UserError(_('No cheques selected for printing.'))
        
        # Validate all have templates
        for trans in self.transaction_ids:
            if not trans.cheque_book_id or not trans.cheque_book_id.cheque_template_id:
                raise UserError(
                    _('No cheque template configured for transaction %s.') % trans.name
                )
        
        # Update print status for all
        self.transaction_ids.write({
            'is_printed': True,
            'last_print_date': fields.Datetime.now()
        })
        
        for trans in self.transaction_ids:
            trans.print_count += 1
        
        # Generate batch report
        return self.env.ref(
            'ais_dynamic_cheque_print.action_report_cheque_print'
        ).report_action(self.transaction_ids)
    
    def action_preview_selected(self):
        """Preview selected cheques without marking as printed."""
        self.ensure_one()
        
        if not self.transaction_ids:
            raise UserError(_('No cheques selected for preview.'))
        
        # Generate preview report
        return self.env.ref(
            'ais_dynamic_cheque_print.action_report_cheque_print'
        ).report_action(self.transaction_ids)
