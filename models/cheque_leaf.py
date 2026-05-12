# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ChequeLeaf(models.Model):
    """Model for individual cheque leaves."""

    _name = 'cheque.leaf'
    _description = 'Cheque Leaf'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'cheque_number'
    _rec_name = "cheque_number"
    # NOTE: do NOT set _rec_name to a computed stored field — use
    # the compute_display_name mechanism (name_get override) instead.

    cheque_book_id = fields.Many2one(
        'cheque.book',
        string='Cheque Book',
        required=True,
        ondelete='cascade',
        tracking=True,
    )

    cheque_number = fields.Char(
        string='Cheque Number',
        required=True,
        tracking=True,
        index=True,
    )

    # Related Fields
    bank_id = fields.Many2one(
        related='cheque_book_id.bank_id',
        string='Bank',
        store=True,
    )

    partner_bank_id = fields.Many2one(
        related='cheque_book_id.partner_bank_id',
        string='Bank Account',
        store=True,
    )

    company_id = fields.Many2one(
        related='cheque_book_id.company_id',
        string='Company',
        store=True,
    )

    currency_id = fields.Many2one(
        related='cheque_book_id.currency_id',
        string='Currency',
        store=True,
    )

    # State
    state = fields.Selection([
        ('available', 'Available'),
        ('reserved', 'Reserved'),
        ('issued', 'Issued'),
        ('cleared', 'Cleared'),
        ('bounced', 'Bounced'),
        ('cancelled', 'Cancelled'),
        ('void', 'Void'),
    ], string='Status', default='available', tracking=True, required=True, index=True)

    # Cheque Transaction
    transaction_id = fields.Many2one(
        'cheque.transaction',
        string='Transaction',
        readonly=True,
    )

    # Tracking dates
    reserved_date = fields.Datetime(string='Reserved Date', readonly=True)
    reserved_by = fields.Many2one('res.users', string='Reserved By', readonly=True)
    issue_date = fields.Date(string='Issue Date', readonly=True)
    clear_date = fields.Date(string='Clear Date', readonly=True)
    bounce_date = fields.Date(string='Bounce Date', readonly=True)
    cancel_date = fields.Date(string='Cancel Date', readonly=True)

    # Bounce Details
    bounce_reason = fields.Selection([
        ('insufficient_funds', 'Insufficient Funds'),
        ('account_closed', 'Account Closed'),
        ('signature_mismatch', 'Signature Mismatch'),
        ('date_issue', 'Date Issue'),
        ('amount_mismatch', 'Amount Mismatch'),
        ('stop_payment', 'Stop Payment'),
        ('other', 'Other'),
    ], string='Bounce Reason')

    bounce_notes = fields.Text(string='Bounce Notes')
    active = fields.Boolean(default=True)
    notes = fields.Text(string='Notes')

    _sql_constraints = [
        (
            'cheque_number_book_unique',
            'UNIQUE(cheque_book_id, cheque_number)',
            'Cheque number must be unique within a cheque book!',
        ),
    ]

    def name_get(self):
        """Return human-readable display name: 'ChequeNo (BookName / BankName)'."""
        result = []
        for leaf in self:
            num = leaf.cheque_number or ''
            book = leaf.cheque_book_id.name or ''
            bank = leaf.bank_id.name or ''
            if book and bank:
                label = '%s  (%s / %s)' % (num, book, bank)
            elif book:
                label = '%s  (%s)' % (num, book)
            else:
                label = num
            result.append((leaf.id, label))
        return result

    def action_reserve(self):
        """Reserve the cheque leaf."""
        for leaf in self:
            if leaf.state != 'available':
                raise UserError(_('Only available cheques can be reserved.'))
            leaf.write({
                'state': 'reserved',
                'reserved_date': fields.Datetime.now(),
                'reserved_by': self.env.uid,
            })

    def action_release(self):
        """Release a reserved cheque leaf."""
        for leaf in self:
            if leaf.state != 'reserved':
                raise UserError(_('Only reserved cheques can be released.'))
            leaf.write({
                'state': 'available',
                'reserved_date': False,
                'reserved_by': False,
            })

    def action_void(self):
        """Void the cheque leaf."""
        for leaf in self:
            if leaf.state in ['cleared', 'issued']:
                raise UserError(_('Cannot void cleared or issued cheques.'))
            leaf.write({
                'state': 'void',
                'cancel_date': fields.Date.today(),
            })

    def action_cancel(self):
        """Cancel the cheque leaf."""
        for leaf in self:
            if leaf.state == 'cleared':
                raise UserError(_('Cannot cancel cleared cheques.'))
            if leaf.transaction_id and leaf.transaction_id.state not in ['cancelled']:
                leaf.transaction_id.action_cancel()
            leaf.write({
                'state': 'cancelled',
                'cancel_date': fields.Date.today(),
            })

    def action_view_transaction(self):
        """View associated transaction."""
        self.ensure_one()
        if not self.transaction_id:
            raise UserError(_('No transaction associated with this cheque.'))
        return {
            'name': _('Cheque Transaction'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.transaction',
            'view_mode': 'form',
            'res_id': self.transaction_id.id,
        }

    def mark_as_issued(self, transaction_id=None, issue_date=None):
        """Mark cheque as issued."""
        for leaf in self:
            if leaf.state not in ['available', 'reserved']:
                raise UserError(
                    _('Cheque %s is not available for issuing.') % leaf.cheque_number
                )
            vals = {
                'state': 'issued',
                'issue_date': issue_date or fields.Date.today(),
            }
            if transaction_id:
                vals['transaction_id'] = transaction_id
            leaf.write(vals)

    def mark_as_cleared(self, clear_date=None):
        """Mark cheque as cleared."""
        for leaf in self:
            if leaf.state != 'issued':
                raise UserError(_('Only issued cheques can be marked as cleared.'))
            leaf.write({
                'state': 'cleared',
                'clear_date': clear_date or fields.Date.today(),
            })

    def mark_as_bounced(self, reason=None, notes=None, bounce_date=None):
        """Mark cheque as bounced."""
        for leaf in self:
            if leaf.state != 'issued':
                raise UserError(_('Only issued cheques can be marked as bounced.'))
            leaf.write({
                'state': 'bounced',
                'bounce_date': bounce_date or fields.Date.today(),
                'bounce_reason': reason,
                'bounce_notes': notes,
            })
