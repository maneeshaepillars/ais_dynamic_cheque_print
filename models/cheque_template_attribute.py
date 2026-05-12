# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ChequeTemplateAttribute(models.Model):
    """Model for cheque template attributes/fields positioning."""
    
    _name = 'cheque.template.attribute'
    _description = 'Cheque Template Attribute'
    _order = 'sequence, id'
    
    template_id = fields.Many2one(
        'cheque.template',
        string='Template',
        required=True,
        ondelete='cascade'
    )
    
    sequence = fields.Integer(
        string='Sequence',
        default=10
    )
    
    # Field Configuration
    field_name = fields.Selection([
        ('date', 'Date'),
        ('date_day', 'Date - Day'),
        ('date_month', 'Date - Month'),
        ('date_year', 'Date - Year'),
        ('payee_name', 'Payee Name'),
        ('amount', 'Amount (Numeric)'),
        ('amount_words', 'Amount in Words (Full)'),
        ('amount_words_line1', 'Amount in Words (Line 1)'),
        ('amount_words_line2', 'Amount in Words (Line 2)'),
        ('account_number', 'Account Number'),
        ('cheque_number', 'Cheque Number'),
        ('bank_name', 'Bank Name'),
        ('branch_name', 'Branch Name'),
        ('ifsc_code', 'IFSC Code'),
        ('micr_code', 'MICR Code'),
        ('routing_number', 'Routing Number'),
        ('memo', 'Memo/Reference'),
        ('ac_payee_label', 'A/C Payee Label'),
        ('crossed_lines', 'Crossed Lines'),
        ('signature_label', 'Signature Label'),
        ('company_name', 'Company Name'),
        ('custom', 'Custom Field')
    ], string='Field', required=True)
    
    label = fields.Char(
        string='Label',
        required=True
    )
    
    # Static Content
    is_static = fields.Boolean(
        string='Is Static',
        default=False,
        help='If true, prints static value instead of dynamic data'
    )
    
    static_value = fields.Char(
        string='Static Value',
        help='Value to print if Is Static is enabled'
    )
    
    # Position Settings (in mm from top-left corner)
    position_x = fields.Float(
        string='X Position (mm)',
        required=True,
        default=0,
        help='Horizontal position from left edge in millimeters'
    )
    
    position_y = fields.Float(
        string='Y Position (mm)',
        required=True,
        default=0,
        help='Vertical position from top edge in millimeters'
    )
    
    width = fields.Float(
        string='Width (mm)',
        default=50,
        help='Maximum width of the field in millimeters'
    )
    
    height = fields.Float(
        string='Height (mm)',
        default=10,
        help='Height of the field in millimeters'
    )
    
    # Font Settings
    font_family = fields.Selection([
        ('inherit', 'Inherit from Template'),
        ('Helvetica', 'Helvetica'),
        ('Times-Roman', 'Times Roman'),
        ('Courier', 'Courier'),
        ('Arial', 'Arial'),
        ('Georgia', 'Georgia'),
        ('Verdana', 'Verdana')
    ], string='Font Family', default='inherit')
    
    font_size = fields.Integer(
        string='Font Size',
        default=0,
        help='Font size in points. 0 means inherit from template.'
    )
    
    font_color = fields.Char(
        string='Font Color',
        default='',
        help='Hex color code. Empty means inherit from template.'
    )
    
    font_bold = fields.Boolean(
        string='Bold',
        default=False
    )
    
    font_italic = fields.Boolean(
        string='Italic',
        default=False
    )
    
    font_underline = fields.Boolean(
        string='Underline',
        default=False
    )
    
    # Text Alignment
    text_align = fields.Selection([
        ('left', 'Left'),
        ('center', 'Center'),
        ('right', 'Right')
    ], string='Text Alignment', default='left')
    
    # Text Transform
    text_transform = fields.Selection([
        ('none', 'None'),
        ('uppercase', 'UPPERCASE'),
        ('lowercase', 'lowercase'),
        ('capitalize', 'Capitalize')
    ], string='Text Transform', default='none')
    
    # Visibility
    is_visible = fields.Boolean(
        string='Visible',
        default=True,
        help='Uncheck to hide this field during printing'
    )
    
    # Character Spacing (for amount boxes)
    char_spacing = fields.Float(
        string='Character Spacing (mm)',
        default=0,
        help='Space between each character. Useful for amount boxes.'
    )
    
    # Box/Border Settings
    show_border = fields.Boolean(
        string='Show Border',
        default=False
    )
    
    border_width = fields.Float(
        string='Border Width (pt)',
        default=0.5
    )
    
    border_color = fields.Char(
        string='Border Color',
        default='#000000'
    )
    
    # Background
    background_color = fields.Char(
        string='Background Color',
        default='',
        help='Hex color code for background. Empty for transparent.'
    )
    
    # Rotation
    rotation = fields.Integer(
        string='Rotation (degrees)',
        default=0,
        help='Rotation angle in degrees (0-360)'
    )
    
    # Max Characters
    max_chars = fields.Integer(
        string='Max Characters',
        default=0,
        help='Maximum characters to display. 0 for unlimited.'
    )
    
    # Word Wrap
    word_wrap = fields.Boolean(
        string='Word Wrap',
        default=True,
        help='Wrap text to next line if it exceeds width'
    )
    
    active = fields.Boolean(default=True)
    
    notes = fields.Text(string='Notes')
    
    @api.constrains('position_x', 'position_y')
    def _check_position(self):
        """Validate position values."""
        for attr in self:
            if attr.position_x < 0 or attr.position_y < 0:
                raise ValidationError(
                    _('Position values cannot be negative.')
                )
    
    @api.constrains('rotation')
    def _check_rotation(self):
        """Validate rotation value."""
        for attr in self:
            if attr.rotation < 0 or attr.rotation > 360:
                raise ValidationError(
                    _('Rotation must be between 0 and 360 degrees.')
                )
    
    def get_effective_font_family(self):
        """Get the effective font family."""
        self.ensure_one()
        if self.font_family == 'inherit':
            return self.template_id.default_font_family
        return self.font_family
    
    def get_effective_font_size(self):
        """Get the effective font size."""
        self.ensure_one()
        if self.font_size <= 0:
            return self.template_id.default_font_size
        return self.font_size
    
    def get_effective_font_color(self):
        """Get the effective font color."""
        self.ensure_one()
        if not self.font_color:
            return self.template_id.default_font_color
        return self.font_color
    
    def get_effective_bold(self):
        """Get the effective bold setting."""
        self.ensure_one()
        return self.font_bold or self.template_id.default_font_bold
