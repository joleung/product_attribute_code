import re
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ProductAttribute(models.Model):
    """Extend product.attribute to load sequence in POS for sorting."""
    _inherit = 'product.attribute'

    def _load_pos_data_fields(self, config_id):
        """Extend POS data fields to include sequence for sorting attributes."""
        result = super()._load_pos_data_fields(config_id)
        result.append('sequence')
        return result


class ProductAttributeValue(models.Model):
    """Add code field to product attribute values."""
    _name = 'product.attribute.value'
    _inherit = ['product.attribute.value', 'pos.load.mixin']

    code = fields.Char(
        string='Code',
        help='Code for this attribute value. Used for QR code generation and identification. '
             'Must be unique per attribute. Only alphanumeric characters, dashes, and underscores allowed.',
        index=True,
        copy=False,
    )

    @api.constrains('code')
    def _check_code_format(self):
        """Validate that code only contains alphanumeric characters, dashes, and underscores."""
        for record in self:
            if record.code:
                # Allow alphanumeric, dash, underscore only
                if not re.match(r'^[a-zA-Z0-9_-]+$', record.code):
                    raise ValidationError(
                        _('Code "%s" contains invalid characters. '
                          'Only letters, numbers, dashes (-), and underscores (_) are allowed.',
                          record.code)
                    )

    @api.model
    def _load_pos_data_fields(self, config):
        """Extend POS data fields to include the code field and attribute_id for filtering."""
        return ['name', 'code', 'attribute_id', 'sequence']

    @api.model
    def _load_pos_data_domain(self, data, config):
        """Load attribute values that are referenced by loaded PTAVs."""
        ptav_data = data.get('product.template.attribute.value', [])
        pav_ids = {ptav['product_attribute_value_id'][0] for ptav in ptav_data if ptav.get('product_attribute_value_id')}
        return [('id', 'in', list(pav_ids))] if pav_ids else [('id', '=', False)]


class ProductTemplateAttributeValue(models.Model):
    """Extend PTAV to include code field from PAV for POS access."""
    _inherit = 'product.template.attribute.value'

    # Computed field to access code from product.attribute.value
    pav_code = fields.Char(
        compute='_compute_pav_code',
        string='Attribute Code',
        readonly=True,
        store=True,  # Must be stored for POS data serialization
        help='Code from the product attribute value, used for QR code generation in POS.'
    )

    @api.depends('product_attribute_value_id', 'product_attribute_value_id.code')
    def _compute_pav_code(self):
        """Compute code from the related product.attribute.value."""
        for ptav in self:
            # Ensure we have a proper recordset, not just an ID
            if ptav.product_attribute_value_id:
                # Access the code field from the related PAV record
                pav = ptav.product_attribute_value_id
                # Ensure it's a proper record, not a tuple
                if hasattr(pav, 'code'):
                    ptav.pav_code = pav.code or False
                else:
                    # Fallback: fetch from database if needed
                    pav_record = self.env['product.attribute.value'].browse(pav.id if hasattr(pav, 'id') else pav)
                    ptav.pav_code = pav_record.code or False
            else:
                ptav.pav_code = False

    @api.model
    def _load_pos_data_fields(self, config):
        """Add pav_code to POS data fields."""
        fields_list = super()._load_pos_data_fields(config)
        fields_list.append('pav_code')
        return fields_list


class ProductAttributeValueConstraint(models.Constraint):
    """Constraint to ensure code uniqueness per attribute."""
    _model = 'product.attribute.value'
    _type = 'unique'
    _definition = '(attribute_id, code)'
    _message = (
        'The code must be unique per attribute! '
        'This code already exists for another value in this attribute.'
    )
