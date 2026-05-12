# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ChequeBook(models.Model):
    """Model for managing cheque books."""
    
    _name = 'cheque.book'
    _description = 'Cheque Book'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'
    
    name = fields.Char(
        string='Cheque Book Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('New')
    )
    
    bank_id = fields.Many2one(
        'res.bank',
        string='Bank',
        required=True,
        tracking=True
    )
    
    partner_bank_id = fields.Many2one(
        'res.partner.bank',
        string='Bank Account',
        required=True,
        tracking=True,
        domain="[('bank_id', '=', bank_id)]"
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        tracking=True
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True
    )

    cheque_template_id = fields.Many2one(
        'cheque.template',
        string='Cheque Template'


    )

    # Cheque Leaf Configuration
    start_number = fields.Char(
        string='Start Number',
        required=True,
        tracking=True,
        help='First cheque number in the book'
    )
    
    end_number = fields.Char(
        string='End Number',
        required=True,
        tracking=True,
        help='Last cheque number in the book'
    )
    
    total_leaves = fields.Integer(
        string='Total Leaves',
        compute='_compute_leaf_stats',
        store=True,
        help='Total number of cheque leaves'
    )
    
    available_leaves = fields.Integer(
        string='Available Leaves',
        compute='_compute_leaf_stats',
        store=True,
        help='Number of available cheque leaves'
    )
    
    used_leaves = fields.Integer(
        string='Used Leaves',
        compute='_compute_leaf_stats',
        store=True,
        help='Number of used cheque leaves'
    )
    
    # Cheque Leaves
    cheque_leaf_ids = fields.One2many(
        'cheque.leaf',
        'cheque_book_id',
        string='Cheque Leaves'
    )
    
    # Dates
    issue_date = fields.Date(
        string='Issue Date',
        default=fields.Date.today,
        tracking=True
    )
    
    expiry_date = fields.Date(
        string='Expiry Date',
        tracking=True,
        help='Date when this cheque book expires'
    )
    
    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('exhausted', 'Exhausted'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True, required=True)
    
    active = fields.Boolean(default=True)
    
    notes = fields.Text(string='Notes')
    
    @api.model_create_multi
    def create(self, vals_list):
        """Create cheque book with sequence."""
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('cheque.book') or _('New')
        return super().create(vals_list)
    
    @api.depends('cheque_leaf_ids', 'cheque_leaf_ids.state')
    def _compute_leaf_stats(self):
        """Compute cheque leaf statistics."""
        for book in self:
            book.total_leaves = len(book.cheque_leaf_ids)
            book.available_leaves = len(book.cheque_leaf_ids.filtered(
                lambda l: l.state == 'available'
            ))
            book.used_leaves = len(book.cheque_leaf_ids.filtered(
                lambda l: l.state in ['issued', 'cleared', 'bounced']
            ))
    
    @api.constrains('start_number', 'end_number')
    def _check_cheque_numbers(self):
        """Validate cheque number range."""
        for book in self:
            try:
                start = int(book.start_number)
                end = int(book.end_number)
                if start > end:
                    raise ValidationError(
                        _('Start number must be less than or equal to end number.')
                    )
                if end - start > 500:
                    raise ValidationError(
                        _('Maximum 500 leaves allowed per cheque book.')
                    )
            except ValueError:
                raise ValidationError(
                    _('Cheque numbers must be numeric.')
                )
    
    def action_generate_leaves(self):
        """Generate cheque leaves for this book."""
        self.ensure_one()
        
        if self.state != 'draft':
            raise UserError(_('Leaves can only be generated for draft cheque books.'))
        
        if self.cheque_leaf_ids:
            raise UserError(_('Cheque leaves already exist for this book.'))
        
        try:
            start = int(self.start_number)
            end = int(self.end_number)
        except ValueError:
            raise UserError(_('Invalid cheque number format.'))
        
        # Generate leaves
        leaf_vals = []
        num_length = max(len(self.start_number), len(self.end_number))
        
        for num in range(start, end + 1):
            leaf_vals.append({
                'cheque_book_id': self.id,
                'cheque_number': str(num).zfill(num_length),
                'state': 'available'
            })
        
        self.env['cheque.leaf'].create(leaf_vals)
        
        # Activate the cheque book
        self.write({'state': 'active'})
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('%d cheque leaves generated successfully.') % len(leaf_vals),
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_activate(self):
        """Activate the cheque book."""
        for book in self:
            if not book.cheque_leaf_ids:
                raise UserError(_('Please generate cheque leaves first.'))
            book.write({'state': 'active'})
    
    def action_cancel(self):
        """Cancel the cheque book."""
        for book in self:
            # Check for issued cheques
            issued = book.cheque_leaf_ids.filtered(
                lambda l: l.state in ['issued', 'reserved']
            )
            if issued:
                raise UserError(
                    _('Cannot cancel cheque book with issued or reserved leaves.')
                )
            book.write({'state': 'cancelled'})
            # Cancel all available leaves
            book.cheque_leaf_ids.filtered(
                lambda l: l.state == 'available'
            ).write({'state': 'cancelled'})
    
    def action_view_leaves(self):
        """View cheque leaves."""
        self.ensure_one()
        return {
            'name': _('Cheque Leaves - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.leaf',
            'view_mode': 'list,form',
            'domain': [('cheque_book_id', '=', self.id)],
            'context': {'default_cheque_book_id': self.id}
        }
    
    def get_next_available_leaf(self):
        """Get the next available cheque leaf."""
        self.ensure_one()
        
        if self.state != 'active':
            raise UserError(_('Cheque book is not active.'))
        
        leaf = self.cheque_leaf_ids.filtered(
            lambda l: l.state == 'available'
        ).sorted('cheque_number')
        
        if not leaf:
            self.write({'state': 'exhausted'})
            raise UserError(_('No available cheque leaves in this book.'))
        
        return leaf[0]
    
    @api.model
    def _cron_check_expiry(self):
        """Cron job to check and mark expired cheque books."""
        today = fields.Date.today()
        expired_books = self.search([
            ('state', '=', 'active'),
            ('expiry_date', '<', today)
        ])
        expired_books.write({'state': 'expired'})
