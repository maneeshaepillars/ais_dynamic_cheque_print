# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ChequeIssueWizard(models.TransientModel):
    """Wizard for issuing cheques."""
    
    _name = 'cheque.issue.wizard'
    _description = 'Cheque Issue Wizard'
    
    # Source Document
    payment_id = fields.Many2one(
        'account.payment',
        string='Payment'
    )
    
    invoice_id = fields.Many2one(
        'account.move',
        string='Invoice/Bill'
    )
    
    original_transaction_id = fields.Many2one(
        'cheque.transaction',
        string='Original Transaction',
        help='Original bounced transaction (for re-issue)'
    )
    
    # Partner Details
    partner_id = fields.Many2one(
        'res.partner',
        string='Partner',
        required=True
    )
    
    payee_name = fields.Char(
        string='Payee Name',
        required=True
    )
    
    # Cheque Selection
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )
    
    partner_bank_id = fields.Many2one(
    'res.partner.bank',
    string='Bank Account',
    domain="[('partner_id', '=', company_id.partner_id)]"
)
    cheque_book_id = fields.Many2one(
        'cheque.book',
        string='Cheque Book',
        domain="[('state', '=', 'active'), ('partner_bank_id', '=', partner_bank_id)]",
        required=True
    )
    
    cheque_leaf_id = fields.Many2one(
        'cheque.leaf',
        string='Cheque Leaf',
        domain="[('cheque_book_id', '=', cheque_book_id), ('state', '=', 'available')]",
        required=True
    )
    
    cheque_number = fields.Char(
        string='Cheque Number',
        related='cheque_leaf_id.cheque_number',
        readonly=True
    )
    
    # Amount
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    
    amount = fields.Monetary(
        string='Amount',
        currency_field='currency_id',
        required=True
    )
    
    # Dates
    cheque_date = fields.Date(
        string='Cheque Date',
        required=True,
        default=fields.Date.today
    )
    
    is_postdated = fields.Boolean(
        string='Post-Dated',
        compute='_compute_is_postdated'
    )
    
    # Cheque Type
    cheque_type = fields.Selection([
        ('bearer', 'Bearer'),
        ('order', 'Order'),
        ('crossed', 'Crossed'),
        ('account_payee', 'Account Payee')
    ], string='Cheque Type', default='account_payee', required=True)
    
    # Additional Details
    memo = fields.Char(
        string='Memo/Reference'
    )
    
    notes = fields.Text(
        string='Internal Notes'
    )
    
    # Print Options
    print_immediately = fields.Boolean(
        string='Print Immediately',
        default=True
    )
    
    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        """Auto-fill payee name."""
        if self.partner_id and not self.payee_name:
            self.payee_name = self.partner_id.name

    # -*- coding: utf-8 -*-

    from odoo import models, fields, api, _
    from odoo.exceptions import UserError, ValidationError

    class ChequeIssueWizard(models.TransientModel):
        """Wizard for issuing cheques."""

        _name = 'cheque.issue.wizard'
        _description = 'Cheque Issue Wizard'

        # Source Document
        payment_id = fields.Many2one(
            'account.payment',
            string='Payment'
        )

        invoice_id = fields.Many2one(
            'account.move',
            string='Invoice/Bill'
        )

        original_transaction_id = fields.Many2one(
            'cheque.transaction',
            string='Original Transaction',
            help='Original bounced transaction (for re-issue)'
        )

        # Partner Details
        partner_id = fields.Many2one(
            'res.partner',
            string='Partner',
            required=True
        )

        payee_name = fields.Char(
            string='Payee Name',
            required=True
        )

        # Cheque Selection
        company_id = fields.Many2one(
            'res.company',
            string='Company',
            default=lambda self: self.env.company,
            required=True
        )

        partner_bank_id = fields.Many2one(
            'res.partner.bank',
            string='Bank Account',
            domain="[('partner_id', '=', company_id.partner_id)]"
        )
        cheque_book_id = fields.Many2one(
            'cheque.book',
            string='Cheque Book',
            domain="[('state', '=', 'active'), ('partner_bank_id', '=', partner_bank_id)]",
            required=True
        )

        cheque_leaf_id = fields.Many2one(
            'cheque.leaf',
            string='Cheque Leaf',
            domain="[('cheque_book_id', '=', cheque_book_id), ('state', '=', 'available')]",
            required=True
        )

        cheque_number = fields.Char(
            string='Cheque Number',
            related='cheque_leaf_id.cheque_number',
            readonly=True
        )

        # Amount
        currency_id = fields.Many2one(
            'res.currency',
            string='Currency',
            default=lambda self: self.env.company.currency_id,
            required=True
        )

        amount = fields.Monetary(
            string='Amount',
            currency_field='currency_id',
            required=True
        )

        # Dates
        cheque_date = fields.Date(
            string='Cheque Date',
            required=True,
            default=fields.Date.today
        )

        is_postdated = fields.Boolean(
            string='Post-Dated',
            compute='_compute_is_postdated'
        )

        # Cheque Type
        cheque_type = fields.Selection([
            ('bearer', 'Bearer'),
            ('order', 'Order'),
            ('crossed', 'Crossed'),
            ('account_payee', 'Account Payee')
        ], string='Cheque Type', default='account_payee', required=True)

        # Additional Details
        memo = fields.Char(
            string='Memo/Reference'
        )

        notes = fields.Text(
            string='Internal Notes'
        )

        # Print Options
        print_immediately = fields.Boolean(
            string='Print Immediately',
            default=True
        )

        @api.onchange('partner_id')
        def _onchange_partner_id(self):
            """Auto-fill payee name."""
            if self.partner_id and not self.payee_name:
                self.payee_name = self.partner_id.name

        @api.onchange('company_id')
        def _onchange_company_id(self):
            self.partner_bank_id = False
            self.cheque_book_id = False
            self.cheque_leaf_id = False

            if self.company_id:
                bank = self.env['res.partner.bank'].search([
                    ('partner_id', '=', self.company_id.partner_id.id),
                    ('company_id', '=', self.company_id.id)
                ], limit=1)

                if bank:
                    self.partner_bank_id = bank
        @api.onchange('partner_bank_id')
        def _onchange_partner_bank_id(self):
            """Auto-select active cheque book."""
            self.cheque_book_id = False
            self.cheque_leaf_id = False

            if self.partner_bank_id:
                active_books = self.env['cheque.book'].search([
                    ('partner_bank_id', '=', self.partner_bank_id.id),
                    ('state', '=', 'active'),
                    ('available_leaves', '>', 0)
                ], limit=1)

                if active_books:
                    self.cheque_book_id = active_books[0]

        @api.onchange('cheque_book_id')
        def _onchange_cheque_book_id(self):
            """Auto-select next available cheque leaf."""
            self.cheque_leaf_id = False

            if self.cheque_book_id:
                available_leaves = self.cheque_book_id.cheque_leaf_ids.filtered(
                    lambda l: l.state == 'available'
                ).sorted('cheque_number')

                if available_leaves:
                    self.cheque_leaf_id = available_leaves[0]

        @api.depends('cheque_date')
        def _compute_is_postdated(self):
            """Check if cheque is post-dated."""
            today = fields.Date.today()
            for wizard in self:
                wizard.is_postdated = wizard.cheque_date and wizard.cheque_date > today

        @api.constrains('amount')
        def _check_amount(self):
            """Validate amount."""
            for wizard in self:
                if wizard.amount <= 0:
                    raise ValidationError(_('Amount must be greater than zero.'))

        def action_issue_cheque(self):
            """Issue the cheque."""
            self.ensure_one()

            # Validate cheque leaf availability
            if self.cheque_leaf_id.state != 'available':
                raise UserError(_('Selected cheque is no longer available.'))

            # Create transaction
            trans_vals = {
                'transaction_type': 'outgoing',
                'cheque_leaf_id': self.cheque_leaf_id.id,
                'partner_id': self.partner_id.id,
                'payee_name': self.payee_name,
                'amount': self.amount,
                'currency_id': self.currency_id.id,
                'cheque_date': self.cheque_date,
                'cheque_type': self.cheque_type,
                'memo': self.memo,
                'notes': self.notes,
                'company_id': self.company_id.id,
            }

            # Link to original transaction if re-issue
            if self.original_transaction_id:
                trans_vals['original_transaction_id'] = self.original_transaction_id.id
                self.original_transaction_id.write({'state': 'reissued'})

            # Link to payment
            if self.payment_id:
                trans_vals['payment_id'] = self.payment_id.id

            # Link to invoice
            if self.invoice_id:
                trans_vals['invoice_ids'] = [(4, self.invoice_id.id)]

            transaction = self.env['cheque.transaction'].create(trans_vals)

            # Confirm and issue
            transaction.action_confirm()
            transaction.action_issue()

            # Update payment if linked
            if self.payment_id:
                self.payment_id.write({
                    'cheque_transaction_id': transaction.id,
                    'cheque_leaf_id': self.cheque_leaf_id.id,
                    'cheque_date': self.cheque_date,
                })

            # Print if requested
            if self.print_immediately:
                return transaction.action_print_cheque()

            # Return transaction form
            return {
                'name': _('Cheque Transaction'),
                'type': 'ir.actions.act_window',
                'res_model': 'cheque.transaction',
                'view_mode': 'form',
                'res_id': transaction.id,
            }

    @api.onchange('partner_bank_id')
    def _onchange_partner_bank_id(self):
        """Auto-select active cheque book."""
        self.cheque_book_id = False
        self.cheque_leaf_id = False
        
        if self.partner_bank_id:
            active_books = self.env['cheque.book'].search([
                ('partner_bank_id', '=', self.partner_bank_id.id),
                ('state', '=', 'active'),
                ('available_leaves', '>', 0)
            ], limit=1)
            
            if active_books:
                self.cheque_book_id = active_books[0]
    
    @api.onchange('cheque_book_id')
    def _onchange_cheque_book_id(self):
        """Auto-select next available cheque leaf."""
        self.cheque_leaf_id = False
        
        if self.cheque_book_id:
            available_leaves = self.cheque_book_id.cheque_leaf_ids.filtered(
                lambda l: l.state == 'available'
            ).sorted('cheque_number')
            
            if available_leaves:
                self.cheque_leaf_id = available_leaves[0]
    
    @api.depends('cheque_date')
    def _compute_is_postdated(self):
        """Check if cheque is post-dated."""
        today = fields.Date.today()
        for wizard in self:
            wizard.is_postdated = wizard.cheque_date and wizard.cheque_date > today
    
    @api.constrains('amount')
    def _check_amount(self):
        """Validate amount."""
        for wizard in self:
            if wizard.amount <= 0:
                raise ValidationError(_('Amount must be greater than zero.'))
    
    def action_issue_cheque(self):
        """Issue the cheque."""
        self.ensure_one()
        
        # Validate cheque leaf availability
        if self.cheque_leaf_id.state != 'available':
            raise UserError(_('Selected cheque is no longer available.'))
        
        # Create transaction
        trans_vals = {
            'transaction_type': 'outgoing',
            'cheque_leaf_id': self.cheque_leaf_id.id,
            'partner_id': self.partner_id.id,
            'payee_name': self.payee_name,
            'amount': self.amount,
            'currency_id': self.currency_id.id,
            'cheque_date': self.cheque_date,
            'cheque_type': self.cheque_type,
            'memo': self.memo,
            'notes': self.notes,
            'company_id': self.company_id.id,
        }
        
        # Link to original transaction if re-issue
        if self.original_transaction_id:
            trans_vals['original_transaction_id'] = self.original_transaction_id.id
            self.original_transaction_id.write({'state': 'reissued'})
        
        # Link to payment
        if self.payment_id:
            trans_vals['payment_id'] = self.payment_id.id
        
        # Link to invoice
        if self.invoice_id:
            trans_vals['invoice_ids'] = [(4, self.invoice_id.id)]
        
        transaction = self.env['cheque.transaction'].create(trans_vals)
        
        # Confirm and issue
        transaction.action_confirm()
        transaction.action_issue()
        
        # Update payment if linked
        if self.payment_id:
            self.payment_id.write({
                'cheque_transaction_id': transaction.id,
                'cheque_leaf_id': self.cheque_leaf_id.id,
                'cheque_date': self.cheque_date,
            })
        
        # Print if requested
        if self.print_immediately:
            return transaction.action_print_cheque()
        
        # Return transaction form
        return {
            'name': _('Cheque Transaction'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.transaction',
            'view_mode': 'form',
            'res_id': transaction.id,
        }
