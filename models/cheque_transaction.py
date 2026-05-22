# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from .amount_to_words import amount_to_words as convert_amount_to_words
from datetime import timedelta


class ChequeTransaction(models.Model):
    """Model for cheque transactions."""

    _name = 'cheque.transaction'
    _description = 'Cheque Transaction'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
    )

    transaction_type = fields.Selection([
        ('outgoing', 'Outgoing (Payment)'),
        ('incoming', 'Incoming (Receipt)'),
    ], string='Type', required=True, default='outgoing', tracking=True)

    # Cheque Details
    # cheque_leaf_id = fields.Many2one(
    #     'cheque.leaf',
    #     string='Cheque Leaf',
    #     tracking=True,
    #     domain="[('state', 'in', ['available', 'reserved'])]",
    # )

    cheque_number = fields.Char(
        string='Cheque Number',
        compute='_compute_cheque_details',
        store=True,
    )



    partner_bank_id = fields.Many2one(
        'res.partner.bank',
        string='Bank Account',
        compute='_compute_cheque_details',
        store=True,
    )

    # External Cheque Details (for incoming)
    external_cheque_number = fields.Char(string='External Cheque Number')
    external_bank_name = fields.Char(string='External Bank Name')
    external_branch_name = fields.Char(string='External Branch Name')

    # Company
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
    )

    partner_id = fields.Many2one(
        'res.partner',
        string='Partner',
        required=True,
        tracking=True,
    )

    payee_name = fields.Char(
        string='Payee Name',
        required=True,
        tracking=True,
    )

    # Amount
    amount = fields.Monetary(
        string='Amount',
        currency_field='currency_id',
        required=True,
        tracking=True,
    )

    amount_in_words = fields.Text(
        string='Amount in Words',
        compute='_compute_amount_in_words',
        store=True,
    )

    amount_words_line1 = fields.Char(
        string='Amount Words Line 1',
        compute='_compute_amount_in_words',
        store=True,
    )

    amount_words_line2 = fields.Char(
        string='Amount Words Line 2',
        compute='_compute_amount_in_words',
        store=True,
    )

    # Dates
    cheque_date = fields.Date(
        string='Cheque Date',
        required=True,
        default=fields.Date.today,
        tracking=True,
    )

    issue_date = fields.Date(string='Issue Date', tracking=True)
    validity_date = fields.Date(
        string='Validity Date',
        compute='_compute_validity_date',
        store=True,
    )
    clear_date = fields.Date(string='Clear Date', tracking=True)
    bounce_date = fields.Date(string='Bounce Date', tracking=True)

    # Linked Documents
    payment_id = fields.Many2one('account.payment', string='Payment', tracking=True)
    invoice_ids = fields.Many2many(
        'account.move',
        'cheque_transaction_invoice_rel',
        'transaction_id',
        'invoice_id',
        string='Invoices/Bills',
    )

    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('issued', 'Issued'),
        ('deposited', 'Deposited'),
        ('cleared', 'Cleared'),
        ('bounced', 'Bounced'),
        ('reissued', 'Re-issued'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True, required=True)

    cheque_type = fields.Selection([
        ('bearer', 'Bearer'),
        ('order', 'Order'),
        ('crossed', 'Crossed'),
        ('account_payee', 'Account Payee'),
    ], string='Cheque Type', default='account_payee', tracking=True)

    is_postdated = fields.Boolean(
        string='Post-Dated',
        compute='_compute_is_postdated',
        store=True,
    )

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
    bounce_charges = fields.Monetary(
        string='Bounce Charges',
        currency_field='currency_id',
    )

    # Re-issue Tracking
    original_transaction_id = fields.Many2one(
        'cheque.transaction',
        string='Original Transaction',
    )
    reissue_transaction_ids = fields.One2many(
        'cheque.transaction',
        'original_transaction_id',
        string='Re-issued Transactions',
    )
    reissue_count = fields.Integer(
        string='Re-issue Count',
        compute='_compute_reissue_count',
        store=True,
    )

    # Print Status
    is_printed = fields.Boolean(string='Printed', default=False, tracking=True)
    print_count = fields.Integer(string='Print Count', default=0)
    last_print_date = fields.Datetime(string='Last Print Date')

    memo = fields.Char(string='Memo')
    notes = fields.Text(string='Internal Notes')
    active = fields.Boolean(default=True)
    available_bank_ids = fields.Many2many(
        'res.bank',
        compute='_compute_available_bank_ids',
    )

    def _compute_available_bank_ids(self):
        banks = self.env['cheque.book'].search([]).mapped('bank_id')
        for rec in self:
            rec.available_bank_ids = banks

    bank_id = fields.Many2one(
        'res.bank',
        string='Bank',
        domain="[('id', 'in', available_bank_ids)]",
    )
    cheque_book_id = fields.Many2one(
        'cheque.book',
        string='Cheque Book',
        domain="[('bank_id', '=', bank_id), ('state', '=', 'active')]",
    )
    cheque_leaf_id = fields.Many2one(
        'cheque.leaf',
        string='Cheque Leaf',
        tracking=True,
        domain="[('cheque_book_id', '=', cheque_book_id), ('state', '=', 'available')]",
    )
    # -------------------------------------------------------------------------
    # ORM Overrides
    # -------------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code('cheque.transaction') or _('New')
                )
        return super().create(vals_list)

    # -------------------------------------------------------------------------
    # Compute methods
    # -------------------------------------------------------------------------
    @api.onchange('bank_id')
    def _onchange_bank_id(self):
        if self.bank_id:
            return {
                'domain': {
                    'cheque_book_id': [
                        ('bank_id', '=', self.bank_id.id),
                        ('state', '=', 'active')
                    ]
                }
            }

    @api.onchange('cheque_book_id')
    def _onchange_bank_id(self):
        if self.cheque_book_id:
            return {
                'domain': {
                    'cheque_leaf_id': [
                        ('cheque_book_id', '=', self.cheque_book_id.id),
                        ('state', '=', 'available')
                    ]
                }
            }
    @api.depends('cheque_leaf_id', 'external_cheque_number')
    def _compute_cheque_details(self):
        for trans in self:
            if trans.cheque_leaf_id:
                trans.cheque_number = trans.cheque_leaf_id.cheque_number
                trans.bank_id = trans.cheque_leaf_id.bank_id
                trans.partner_bank_id = trans.cheque_leaf_id.partner_bank_id
            else:
                trans.cheque_number = trans.external_cheque_number or ''
                trans.bank_id = False
                trans.partner_bank_id = False

    @api.depends('amount', 'currency_id', 'cheque_book_id')
    def _compute_amount_in_words(self):
        for trans in self:
            if trans.amount and trans.currency_id:
                template = (
                    trans.cheque_book_id.cheque_template_id
                    if trans.cheque_book_id
                    else None
                )
                lang = template.amount_words_language if template else 'en'
                include_currency = template.amount_words_include_currency if template else True

                full_words = convert_amount_to_words(
                    trans.amount,
                    trans.currency_id.name,
                    lang,
                    include_currency,
                )
                trans.amount_in_words = full_words

                # Split into two lines when text is long
                if len(full_words) > 60:
                    words = full_words.split()
                    mid = len(words) // 2
                    trans.amount_words_line1 = ' '.join(words[:mid])
                    trans.amount_words_line2 = ' '.join(words[mid:])
                else:
                    trans.amount_words_line1 = full_words
                    trans.amount_words_line2 = ''
            else:
                trans.amount_in_words = ''
                trans.amount_words_line1 = ''
                trans.amount_words_line2 = ''

    @api.depends('cheque_date', 'bank_id')
    def _compute_validity_date(self):
        for trans in self:
            if trans.cheque_date:
                validity_days = (
                    trans.bank_id.default_cheque_validity_days
                    if trans.bank_id and trans.bank_id.default_cheque_validity_days
                    else 90
                )
                trans.validity_date = trans.cheque_date + timedelta(days=validity_days)
            else:
                trans.validity_date = False

    @api.depends('cheque_date')
    def _compute_is_postdated(self):
        today = fields.Date.today()
        for trans in self:
            trans.is_postdated = bool(trans.cheque_date and trans.cheque_date > today)

    @api.depends('reissue_transaction_ids')
    def _compute_reissue_count(self):
        for trans in self:
            trans.reissue_count = len(trans.reissue_transaction_ids)

    # -------------------------------------------------------------------------
    # Onchange
    # -------------------------------------------------------------------------

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.payee_name = self.partner_id.name

    # -------------------------------------------------------------------------
    # Constraints
    # -------------------------------------------------------------------------

    @api.constrains('amount')
    def _check_amount(self):
        for trans in self:
            if trans.amount <= 0:
                raise ValidationError(_('Amount must be greater than zero.'))

    # -------------------------------------------------------------------------
    # Actions / Workflow
    # -------------------------------------------------------------------------

    def action_confirm(self):
        for trans in self:
            if trans.state != 'draft':
                raise UserError(_('Only draft transactions can be confirmed.'))
            if trans.transaction_type == 'outgoing' and trans.cheque_leaf_id:
                if trans.cheque_leaf_id.state != 'available':
                    raise UserError(_('Selected cheque is not available.'))
                trans.cheque_leaf_id.action_reserve()
            trans.write({'state': 'confirmed'})

    def action_issue(self):
        for trans in self:
            if trans.state != 'confirmed':
                raise UserError(_('Only confirmed transactions can be issued.'))
            if trans.transaction_type == 'outgoing' and trans.cheque_leaf_id:
                trans.cheque_leaf_id.mark_as_issued(
                    transaction_id=trans.id,
                    issue_date=fields.Date.today(),
                )
            trans.write({'state': 'issued', 'issue_date': fields.Date.today()})

    def action_deposit(self):
        for trans in self:
            if trans.state != 'issued':
                raise UserError(_('Only issued cheques can be deposited.'))
            trans.write({'state': 'deposited'})

    def action_clear(self):
        for trans in self:
            if trans.state not in ['issued', 'deposited']:
                raise UserError(_('Only issued/deposited cheques can be cleared.'))
            clear_date = fields.Date.today()
            if trans.transaction_type == 'outgoing' and trans.cheque_leaf_id:
                trans.cheque_leaf_id.mark_as_cleared(clear_date)
            trans.write({'state': 'cleared', 'clear_date': clear_date})

    def action_bounce(self):
        self.ensure_one()
        return {
            'name': _('Record Bounce'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.bounce.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_transaction_id': self.id},
        }

    def mark_as_bounced(self, reason=None, notes=None, charges=0):
        for trans in self:
            if trans.state not in ['issued', 'deposited']:
                raise UserError(_('Only issued/deposited cheques can bounce.'))
            bounce_date = fields.Date.today()
            if trans.transaction_type == 'outgoing' and trans.cheque_leaf_id:
                trans.cheque_leaf_id.mark_as_bounced(reason, notes, bounce_date)
            trans.write({
                'state': 'bounced',
                'bounce_date': bounce_date,
                'bounce_reason': reason,
                'bounce_notes': notes,
                'bounce_charges': charges,
            })

    def action_reissue(self):
        self.ensure_one()
        if self.state != 'bounced':
            raise UserError(_('Only bounced cheques can be re-issued.'))
        return {
            'name': _('Re-issue Cheque'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.issue.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_payee_name': self.payee_name,
                'default_amount': self.amount,
                'default_currency_id': self.currency_id.id,
                'default_original_transaction_id': self.id,
                'default_memo': _('Re-issue of %s') % self.name,
            },
        }

    def action_cancel(self):
        for trans in self:
            if trans.state == 'cleared':
                raise UserError(_('Cleared cheques cannot be cancelled.'))
            if trans.cheque_leaf_id:
                if trans.cheque_leaf_id.state == 'reserved':
                    trans.cheque_leaf_id.action_release()
                elif trans.cheque_leaf_id.state == 'issued':
                    # Directly write state on the leaf without recursion
                    trans.cheque_leaf_id.write({
                        'state': 'cancelled',
                        'cancel_date': fields.Date.today(),
                    })
            trans.write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        for trans in self:
            if trans.state not in ['confirmed', 'cancelled']:
                raise UserError(
                    _('Only confirmed or cancelled transactions can be reset.')
                )
            if trans.cheque_leaf_id and trans.cheque_leaf_id.state == 'reserved':
                trans.cheque_leaf_id.action_release()
            trans.write({'state': 'draft'})

    def action_print_cheque(self):
        self.ensure_one()
        if self.state not in ['confirmed', 'issued']:
            raise UserError(_('Only confirmed or issued cheques can be printed.'))
        if self.transaction_type == 'incoming':
            raise UserError(_('Cannot print incoming cheques.'))
        if not self.cheque_book_id or not self.cheque_book_id.cheque_template_id:
            raise UserError(_('No cheque template configured for this cheque book.'))
        self.write({
            'is_printed': True,
            'print_count': self.print_count + 1,
            'last_print_date': fields.Datetime.now(),
        })
        return self.env.ref(
            'ais_dynamic_cheque_print.action_report_cheque_print'
        ).report_action(self)

    def action_view_payment(self):
        self.ensure_one()
        if not self.payment_id:
            raise UserError(_('No payment linked to this transaction.'))
        return {
            'name': _('Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'view_mode': 'form',
            'res_id': self.payment_id.id,
        }

    # -------------------------------------------------------------------------
    # Scheduled Actions (cron)
    # -------------------------------------------------------------------------

    @api.model
    def _cron_check_postdated_cheques(self):
        today = fields.Date.today()
        due_cheques = self.search([
            ('state', '=', 'issued'),
            ('is_postdated', '=', True),
            ('cheque_date', '<=', today),
        ])
        for cheque in due_cheques:
            cheque.message_post(
                body=_('This post-dated cheque is now due for clearing.'),
                message_type='notification',
            )

    @api.model
    def _cron_check_expiring_cheques(self):
        today = fields.Date.today()
        warning_date = today + timedelta(days=7)
        expiring = self.search([
            ('state', 'in', ['issued', 'deposited']),
            ('validity_date', '<=', warning_date),
            ('validity_date', '>=', today),
        ])
        for cheque in expiring:
            days_left = (cheque.validity_date - today).days
            cheque.message_post(
                body=_('Warning: This cheque expires in %d days!') % days_left,
                message_type='notification',
            )
