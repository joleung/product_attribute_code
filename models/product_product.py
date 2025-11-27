from odoo import api, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def get_variant_attribute_codes(self):
        """
        Get all attribute codes for this product variant.

        Returns:
            list: List of attribute codes (strings) for this variant's attributes.
                  Only includes codes that are defined (not empty).

        Example:
            For a T-Shirt with Size=Small (code: "S01") and Color=Red (code: "R01"),
            returns: ["S01", "R01"]
        """
        self.ensure_one()
        codes = []

        # Get all attribute values for this variant
        for ptav in self.product_template_attribute_value_ids:
            if ptav.product_attribute_value_id.code:
                codes.append(ptav.product_attribute_value_id.code)

        return codes

    def generate_qr_code_data(self, separator='-'):
        """
        Generate QR code data string combining product barcode and attribute codes.

        Args:
            separator (str): Character(s) to use as separator between elements.
                           Default is '-' (dash).

        Returns:
            str: Formatted string for QR code generation.
                 Format: {barcode}-{code1}-{code2}-...
                 If no barcode exists, uses product ID instead.
                 If no attribute codes exist, returns only barcode/ID.

        Examples:
            Product with barcode "1234567890" and codes ["S01", "R01"]:
                Returns: "1234567890-S01-R01"

            Product without barcode (ID=42) and codes ["M01"]:
                Returns: "PROD-42-M01"

            Product with barcode but no codes:
                Returns: "1234567890"
        """
        self.ensure_one()

        # Start with barcode or product ID
        if self.barcode:
            qr_data = self.barcode
        else:
            qr_data = f"PROD{separator}{self.id}"

        # Add attribute codes if any exist
        codes = self.get_variant_attribute_codes()
        if codes:
            qr_data = separator.join([qr_data] + codes)

        return qr_data

    @api.model
    def get_qr_code_data_for_orderline(self, product_id, custom_attribute_values=None):
        """
        Generate QR code data for a specific product, optionally with custom attribute values.
        Useful for POS orderlines that may have custom/configurable attributes.

        Args:
            product_id (int): ID of the product
            custom_attribute_values (list, optional): List of dicts with custom attribute info
                Format: [{'custom_product_template_attribute_value_id': int, 'custom_value': str}, ...]

        Returns:
            str: QR code data string
        """
        product = self.browse(product_id)
        if not product.exists():
            return ""

        # Get base QR data
        qr_data = product.generate_qr_code_data()

        # If there are custom attribute values, append them
        if custom_attribute_values:
            custom_codes = []
            for custom_val in custom_attribute_values:
                if custom_val.get('custom_value'):
                    # For custom values, use a sanitized version of the value
                    custom_codes.append(custom_val['custom_value'][:20].replace(' ', '_'))

            if custom_codes:
                qr_data = f"{qr_data}-{'_'.join(custom_codes)}"

        return qr_data
