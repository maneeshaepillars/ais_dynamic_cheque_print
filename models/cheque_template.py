# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ChequeTemplate(models.Model):
    """Model for cheque printing templates."""

    _name = 'cheque.template'
    _description = 'Cheque Print Template'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(
        string='Template Name',
        required=True,
        tracking=True
    )

    bank_id = fields.Many2one(
        'res.bank',
        string='Bank',
        required=True,
        tracking=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )

    active = fields.Boolean(default=True)

    # Page Settings
    page_width = fields.Float(
        string='Page Width (mm)',
        default=210,
        help='Width of the cheque in millimeters'
    )

    page_height = fields.Float(
        string='Page Height (mm)',
        default=90,
        help='Height of the cheque in millimeters'
    )

    page_orientation = fields.Selection([
        ('portrait', 'Portrait'),
        ('landscape', 'Landscape')
    ], string='Orientation', default='landscape')

    # Background Image
    background_image = fields.Binary(
        string='Background Image',
        help='Upload the scanned cheque image as background'
    )

    background_filename = fields.Char(string='Background Filename')

    use_background = fields.Boolean(
        string='Use Background Image',
        default=False,
        help='Print the background image on the cheque'
    )

    background_opacity = fields.Float(
        string='Background Opacity',
        default=0.3,
        help='Opacity of background image (0.0 to 1.0)'
    )

    # Font Settings
    default_font_family = fields.Selection([
        ('Helvetica', 'Helvetica'),
        ('Times-Roman', 'Times Roman'),
        ('Courier', 'Courier'),
        ('Arial', 'Arial'),
        ('Georgia', 'Georgia'),
        ('Verdana', 'Verdana')
    ], string='Default Font', default='Helvetica')

    default_font_size = fields.Integer(
        string='Default Font Size',
        default=12
    )

    default_font_color = fields.Char(
        string='Default Font Color',
        default='#000000'
    )

    default_font_bold = fields.Boolean(
        string='Default Bold',
        default=False
    )

    # Date Format
    date_format = fields.Selection([
        ('DD/MM/YYYY', 'DD/MM/YYYY'),
        ('MM/DD/YYYY', 'MM/DD/YYYY'),
        ('YYYY-MM-DD', 'YYYY-MM-DD'),
        ('DD-MM-YYYY', 'DD-MM-YYYY'),
        ('DD MMM YYYY', 'DD MMM YYYY'),
        ('MMM DD, YYYY', 'MMM DD, YYYY')
    ], string='Date Format', default='DD/MM/YYYY')

    # Amount Format
    amount_format = fields.Selection([
        ('with_decimals', 'With Decimals (1,234.56)'),
        ('without_decimals', 'Without Decimals (1,235)'),
        ('stars', 'With Stars (**1,234.56**)'),
        ('currency_symbol', 'With Currency Symbol ($1,234.56)')
    ], string='Amount Format', default='with_decimals')

    # Amount in Words Settings
    amount_words_language = fields.Selection([
        ('en', 'English'),
        ('ar', 'Arabic'),
        ('de', 'German'),
        ('es', 'Spanish'),
        ('fr', 'French'),
        ('hi', 'Hindi'),
        ('pt', 'Portuguese'),
        ('ru', 'Russian'),
        ('tr', 'Turkish'),
        ('zh', 'Chinese')
    ], string='Amount Words Language', default='en')

    amount_words_include_currency = fields.Boolean(
        string='Include Currency in Words',
        default=True
    )

    # Template Attributes
    attribute_ids = fields.One2many(
        'cheque.template.attribute',
        'template_id',
        string='Cheque Attributes',
        copy=True
    )

    notes = fields.Text(string='Notes')

    @api.constrains('page_width', 'page_height')
    def _check_page_dimensions(self):
        """Validate page dimensions."""
        for template in self:
            if template.page_width <= 0 or template.page_height <= 0:
                raise ValidationError(
                    _('Page dimensions must be positive values.')
                )

    @api.constrains('background_opacity')
    def _check_background_opacity(self):
        """Validate background opacity."""
        for template in self:
            if template.background_opacity < 0 or template.background_opacity > 1:
                raise ValidationError(
                    _('Background opacity must be between 0.0 and 1.0.')
                )

    def action_preview(self):

        self.ensure_one()

        return self.env.ref(
            'ais_dynamic_cheque_print.action_report_cheque_preview'
        ).report_action(self)






    def copy(self, default=None):
        """Create a copy of the template."""
        default = default or {}
        default['name'] = _('%s (Copy)') % self.name
        return super().copy(default)

    def action_create_default_attributes(self):
        """Create default cheque attributes."""
        self.ensure_one()

        if self.attribute_ids:
            raise UserError(_('Attributes already exist. Delete them first.'))

        default_attributes = [
            {
                'field_name': 'date',
                'label': 'Date',
                'position_x': 160,
                'position_y': 10,
                'width': 40,
                'height': 10,
                'sequence': 10
            },
            {
                'field_name': 'payee_name',
                'label': 'Pay to',
                'position_x': 35,
                'position_y': 25,
                'width': 120,
                'height': 10,
                'sequence': 20
            },
            {
                'field_name': 'amount_words_line1',
                'label': 'Amount in Words (Line 1)',
                'position_x': 10,
                'position_y': 40,
                'width': 180,
                'height': 10,
                'sequence': 30
            },
            {
                'field_name': 'amount_words_line2',
                'label': 'Amount in Words (Line 2)',
                'position_x': 10,
                'position_y': 50,
                'width': 150,
                'height': 10,
                'sequence': 40
            },
            {
                'field_name': 'amount',
                'label': 'Amount',
                'position_x': 165,
                'position_y': 40,
                'width': 35,
                'height': 10,
                'font_bold': True,
                'sequence': 50
            },
            {
                'field_name': 'account_number',
                'label': 'A/C No.',
                'position_x': 10,
                'position_y': 70,
                'width': 50,
                'height': 8,
                'font_size': 10,
                'sequence': 60
            },
            {
                'field_name': 'ac_payee_label',
                'label': 'A/C Payee Only',
                'position_x': 10,
                'position_y': 5,
                'width': 30,
                'height': 8,
                'font_size': 9,
                'is_static': True,
                'static_value': 'A/C PAYEE ONLY',
                'sequence': 5
            },
            {
                'field_name': 'crossed_lines',
                'label': 'Crossed Lines',
                'position_x': 5,
                'position_y': 2,
                'width': 35,
                'height': 15,
                'is_static': True,
                'static_value': '// //',
                'font_size': 14,
                'sequence': 1
            }
        ]

        for attr in default_attributes:
            attr['template_id'] = self.id
            self.env['cheque.template.attribute'].create(attr)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Default attributes created successfully.'),
                'type': 'success',
                'sticky': False,
            }
        }
