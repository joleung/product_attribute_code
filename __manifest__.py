{
    'name': 'Product Attribute Code',
    'version': '19.0.1.1.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Add code field to product attribute values for QR code generation',
    'description': """
Product Attribute Code
======================

This module adds a code field to product attribute values, enabling:
- Manual code entry for each attribute value
- Code uniqueness per attribute (Size "01" and Color "01" can coexist)
- POS integration to load codes in the frontend
- QR code data generation combining product barcode and attribute codes

Use Cases:
----------
- Generate QR codes for product variants with specific attributes
- Track products by attribute codes in inventory
- Create unique identifiers for kitchen preparation
- Enable scanning/tracking of specific product configurations

Usage:
------
1. Go to Sales > Configuration > Product Attributes
2. Open any attribute (e.g., Size, Color)
3. Click on attribute values and add codes (e.g., "S01", "M01", "L01")
4. Codes are unique per attribute, not globally
5. Use in POS for QR code generation on receipts/tickets
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': [
        'product',
        'point_of_sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/product_attribute_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
