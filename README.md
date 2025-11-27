# Product Attribute Code

## Overview

This module adds a **code field** to product attribute values in Odoo 19, enabling QR code generation for product variants based on their attributes. The module is designed for POS integration and provides helper methods for generating QR code data.

## Features

- ✅ **Code field** on `product.attribute.value` (global attribute values)
- ✅ **Unique constraint** per attribute (Size "S01" and Color "S01" can coexist)
- ✅ **Format validation** (alphanumeric, dashes, underscores only)
- ✅ **POS integration** (codes loaded in POS session data)
- ✅ **Helper methods** for QR code data generation
- ✅ **User-friendly UI** with inline editing in attribute forms

## Installation

1. Install the module:
```bash
python3 odoo-bin --addons-path="addons,myaddons,devaddons" -d odoo19 -i product_attribute_code
```

2. The module will automatically add the code field to all attribute values.

## Usage

### 1. Adding Codes to Attribute Values

1. Go to **Sales > Configuration > Settings > Product Attributes**
2. Click on any attribute (e.g., "Size", "Color")
3. In the **Attribute Values** tab, you'll see a new **Code** column
4. Enter codes for each value:
   - Example for Size: Small = "S01", Medium = "M01", Large = "L01"
   - Example for Color: Red = "R01", Blue = "B01", Green = "G01"

**Important Notes:**
- Codes are **optional** (not required)
- Codes must be **unique per attribute** (two values in the same attribute cannot have the same code)
- Only **alphanumeric characters, dashes (-), and underscores (_)** are allowed
- Codes are **case-sensitive**

### 2. Using Codes in POS

The code field is automatically loaded in POS session data. When you select a product with attributes in POS:
- The codes are available in the product data
- You can access them via `product.product_template_attribute_value_ids[].product_attribute_value_id.code`

### 3. Generating QR Code Data

The module provides helper methods on `product.product` model:

#### Get all attribute codes for a variant:
```python
product = env['product.product'].browse(product_id)
codes = product.get_variant_attribute_codes()
# Returns: ["S01", "R01"] for a Small Red T-Shirt
```

#### Generate QR code data string:
```python
product = env['product.product'].browse(product_id)
qr_data = product.generate_qr_code_data()
# Returns: "1234567890-S01-R01" (barcode-code1-code2)

# With custom separator:
qr_data = product.generate_qr_code_data(separator='_')
# Returns: "1234567890_S01_R01"
```

#### Generate QR code data for POS orderline:
```python
qr_data = env['product.product'].get_qr_code_data_for_orderline(
    product_id=123,
    custom_attribute_values=[
        {'custom_product_template_attribute_value_id': 1, 'custom_value': 'Custom Text'}
    ]
)
# Returns: "1234567890-S01-R01-Custom_Text"
```

### 4. QR Code Format

The default QR code format is: `{barcode}-{code1}-{code2}-...`

- If product has a barcode: Uses the barcode
- If no barcode: Uses `PROD-{product_id}`
- Attribute codes are appended in order
- Custom attribute values can be appended

**Examples:**
- Product with barcode "123456" and Size "S01", Color "R01": `123456-S01-R01`
- Product without barcode (ID=42) and Size "M01": `PROD-42-M01`
- Product with barcode but no attribute codes: `123456`

## Technical Details

### Models Extended

1. **product.attribute.value**
   - New field: `code` (Char, indexed, optional)
   - Constraint: Unique per attribute
   - Validation: Alphanumeric + dash/underscore only
   - POS integration: Field included in `_load_pos_data_fields()`

2. **product.product**
   - New method: `get_variant_attribute_codes()` - Returns list of codes
   - New method: `generate_qr_code_data(separator='-')` - Generates QR data string
   - New method: `get_qr_code_data_for_orderline()` - POS-specific QR generation

### Database Schema

```sql
-- New column added to product_attribute_value table
ALTER TABLE product_attribute_value
ADD COLUMN code VARCHAR;

-- Unique constraint per attribute
CREATE UNIQUE INDEX ON product_attribute_value (attribute_id, code);
```

### View Inheritance

1. **product.product_attribute_value_list** - Adds code column to attribute value list
2. **product.product_attribute_view_form** - Adds code field to attribute form's inline list

## Future Enhancements

This module provides the foundation for QR code generation. Future enhancements could include:

- 📄 **QR Code Image Generation** - Generate actual QR code images
- 🖨️ **Receipt Integration** - Print QR codes on receipts
- 🍳 **Kitchen Ticket Integration** - Print QR codes on kitchen tickets
- 🏷️ **Product Label Generation** - Create labels with QR codes
- 📊 **QR Code Scanning** - Scan QR codes to identify products

## Support

For issues or questions, please refer to:
- Odoo 19 Product Module documentation
- Odoo 19 POS Module documentation

## License

LGPL-3

## Author

Your Company

## Version

19.0.1.0.0
