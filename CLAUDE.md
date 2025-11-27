# Product Attribute Code

**Version:** 19.0.1.1.0
**Module:** `product_attribute_code`
**Dependencies:** `product`, `point_of_sale`

## Overview

This module adds a `code` field to product attribute values in Odoo 19, enabling unique identifiers for attribute values (like "B001" for "Regular Ice"). These codes can be used in QR codes, barcodes, external systems integration, or any scenario requiring machine-readable attribute identification.

### Key Features

1. **Code Field on Attribute Values**: Add unique codes to each attribute value
2. **Format Validation**: Only alphanumeric, dashes, and underscores allowed
3. **Uniqueness Constraint**: Codes must be unique within each attribute
4. **POS Integration**: Codes available in POS frontend via computed field
5. **Backend UI**: Simple interface for managing codes

## Architecture

### Module Structure

```
product_attribute_code/
├── __init__.py
├── __manifest__.py
├── CLAUDE.md                          # This file
├── models/
│   ├── __init__.py
│   └── product_attribute.py           # Core models
├── security/
│   └── ir.model.access.csv            # Access rights
└── views/
    └── product_attribute_views.xml    # Backend UI
```

### Key Components

#### 1. Product Attribute Value Model ([models/product_attribute.py](models/product_attribute.py:17-53))

Extends `product.attribute.value` with:

- **`code`** (Char): Unique code for the attribute value
  - Indexed for fast lookups
  - Not copied when duplicating
  - Format: alphanumeric, dashes, underscores only
  - Constraint: Unique per attribute

- **`_check_code_format()`**: Validates code format using regex
- **`_load_pos_data_fields()`**: Loads code into POS frontend
- **`_load_pos_data_domain()`**: Only loads referenced PAVs to POS

**Important:** Uses `pos.load.mixin` for POS data loading.

#### 2. Product Template Attribute Value Extension ([models/product_attribute.py](models/product_attribute.py:56-92))

Extends `product.template.attribute.value` with:

- **`pav_code`** (Char, Computed, Stored): Copy of code from related PAV
  - Computed from `product_attribute_value_id.code`
  - **Must be stored** for POS data serialization
  - Automatically recomputed when PAV code changes
  - Made available to POS via `_load_pos_data_fields()`

**Critical Implementation Details:**

```python
pav_code = fields.Char(
    compute='_compute_pav_code',
    string='Attribute Code',
    readonly=True,
    store=True,  # CRITICAL: Required for POS data serialization!
    help='Code from the product attribute value, used for QR code generation in POS.'
)

@api.depends('product_attribute_value_id', 'product_attribute_value_id.code')
def _compute_pav_code(self):
    """Compute code from the related product.attribute.value."""
    for ptav in self:
        if ptav.product_attribute_value_id:
            ptav.pav_code = ptav.product_attribute_value_id.code or False
        else:
            ptav.pav_code = False

@api.model  # CRITICAL: Required for proper method inheritance!
def _load_pos_data_fields(self, config):
    """Add pav_code to POS data fields."""
    fields_list = super()._load_pos_data_fields(config)
    fields_list.append('pav_code')
    return fields_list
```

#### 3. Uniqueness Constraint ([models/product_attribute.py](models/product_attribute.py:95-103))

PostgreSQL-level constraint ensures code uniqueness:

```python
class ProductAttributeValueConstraint(models.Constraint):
    _model = 'product.attribute.value'
    _type = 'unique'
    _definition = '(attribute_id, code)'
    _message = (
        'The code must be unique per attribute! '
        'This code already exists for another value in this attribute.'
    )
```

This means:
- ✅ Ice → Regular Ice: `B001` + Sugar → 50%: `B001` (different attributes, OK)
- ❌ Ice → Regular Ice: `B001` + Ice → Less Ice: `B001` (same attribute, ERROR)

#### 4. Backend UI ([views/product_attribute_views.xml](views/product_attribute_views.xml:1-30))

Adds "Code" column to attribute values list:

```xml
<field name="value_ids">
    <tree editable="bottom">
        <field name="sequence" widget="handle"/>
        <field name="name" required="1"/>
        <field name="code"/>  <!-- NEW: Code field -->
        <field name="is_custom"/>
        <field name="html_color" widget="color"/>
    </tree>
</field>
```

## Usage

### Adding Codes to Attributes

1. **Navigate:** Sales → Configuration → Attributes
2. **Open** an attribute (e.g., "Ice")
3. **In the Values tab**, add codes in the "Code" column:
   - Regular Ice: `B001`
   - Less Ice: `B002`
   - No Ice: `B003`
   - Hot: `B004`
4. **Save** the attribute

### Code Format Rules

**Allowed:**
- Letters: `a-z`, `A-Z`
- Numbers: `0-9`
- Dash: `-`
- Underscore: `_`

**Examples:**
- ✅ `B001`
- ✅ `REG-ICE`
- ✅ `regular_ice`
- ✅ `SIZE-L-001`
- ❌ `B 001` (space not allowed)
- ❌ `B001!` (special char not allowed)
- ❌ `香草` (non-ASCII not allowed)

### Coding Best Practices

**Prefix System (Recommended):**
```
A001, A002, A003  - Size attribute
B001, B002, B003  - Ice attribute
C001, C002, C003  - Sugar level attribute
D001, D002, D003  - Temperature attribute
```

**Advantages:**
- Easy visual identification
- Prevents collisions across attributes
- Sortable and scannable
- Works well in QR codes

## Technical Implementation

### Why Two Models (PAV + PTAV)?

Odoo's attribute system has two key models:

1. **`product.attribute.value` (PAV)**:
   - The "template" for an attribute value
   - Shared across all products
   - Example: "Regular Ice" exists once as a PAV

2. **`product.template.attribute.value` (PTAV)**:
   - Product-specific instance of PAV
   - Includes price_extra, custom settings per product
   - Example: "Milk Tea → Regular Ice" is a PTAV referencing the PAV

**The Problem:**
- POS loads PTAV, not PAV
- Codes are stored on PAV
- Solution: Copy code from PAV to PTAV via computed field

### Data Flow

```
1. User enters code on PAV (backend)
   ↓
2. Code validated (_check_code_format)
   ↓
3. Code saved to product_attribute_value.code
   ↓
4. PTAV._compute_pav_code triggered
   ↓
5. Code copied to product_template_attribute_value.pav_code (stored)
   ↓
6. POS loads PTAV with pav_code field
   ↓
7. POS JavaScript accesses ptav.pav_code
```

### Critical Implementation Details

#### 1. Must Use Stored Computed Field

**Problem:** POS data loading uses `read()` which doesn't compute non-stored fields.

**Wrong:**
```python
pav_code = fields.Char(
    compute='_compute_pav_code',
    store=False,  # ❌ Won't work in POS!
)
```

**Correct:**
```python
pav_code = fields.Char(
    compute='_compute_pav_code',
    store=True,  # ✅ Stored in database, available to POS
)
```

#### 2. Must Use @api.model Decorator

**Problem:** Without decorator, Odoo doesn't properly call method during inheritance.

**Wrong:**
```python
def _load_pos_data_fields(self, config):  # ❌ Not called!
    fields_list = super()._load_pos_data_fields(config)
    fields_list.append('pav_code')
    return fields_list
```

**Correct:**
```python
@api.model  # ✅ Properly inherited and called
def _load_pos_data_fields(self, config):
    fields_list = super()._load_pos_data_fields(config)
    fields_list.append('pav_code')
    return fields_list
```

#### 3. Load Only Referenced PAVs

To optimize POS data loading, only load PAVs that are actually used:

```python
@api.model
def _load_pos_data_domain(self, data, config):
    """Load attribute values that are referenced by loaded PTAVs."""
    ptav_data = data.get('product.template.attribute.value', [])
    pav_ids = {ptav['product_attribute_value_id'][0]
               for ptav in ptav_data
               if ptav.get('product_attribute_value_id')}
    return [('id', 'in', list(pav_ids))] if pav_ids else [('id', '=', False)]
```

### Accessing Codes in Python

```python
# Get PAV code
pav = env['product.attribute.value'].browse(pav_id)
code = pav.code  # e.g., "B001"

# Get PTAV code (computed from PAV)
ptav = env['product.template.attribute.value'].browse(ptav_id)
code = ptav.pav_code  # Same as PAV: "B001"

# Find PAV by code
ice_attr = env['product.attribute'].search([('name', '=', 'Ice')], limit=1)
regular_ice = env['product.attribute.value'].search([
    ('attribute_id', '=', ice_attr.id),
    ('code', '=', 'B001')
], limit=1)
```

### Accessing Codes in POS JavaScript

```javascript
// Get orderline
const orderline = this.models["pos.order.line"].getBy("uuid", line.uuid);

// Get attribute values (PTAVs)
const attributeValues = orderline?.attribute_value_ids || [];

// Get codes
const codes = attributeValues
    .filter(ptav => ptav.pav_code)  // Filter by code existence
    .map(ptav => ptav.pav_code);    // Extract codes

console.log(codes);  // ['B001', 'C002', 'A003']
```

## Integration with Other Modules

### pos_prep_individual_print Integration

This module is designed to work with `pos_prep_individual_print` for QR code generation.

**How they work together:**

1. **product_attribute_code** (this module):
   - Provides `pav_code` field on PTAV
   - Loads codes into POS frontend

2. **pos_prep_individual_print**:
   - Reads `pav_code` from PTAV
   - Includes codes in QR code generation
   - Filters by selected attributes

**Example QR Code:**
```
11001|20251124001|B001|C002|A003
```
Where `B001`, `C002`, `A003` are attribute codes provided by this module.

### Potential Use Cases

1. **Kitchen Display Systems**: Match items by code + order number
2. **Inventory Tracking**: Scan QR to track variants
3. **External Systems**: Export/import with stable identifiers
4. **Reporting**: Group by attribute codes instead of names
5. **Multi-language**: Codes remain constant across translations

## Troubleshooting

### Issue: Codes not appearing in POS

**Symptoms:**
```javascript
console.log(ptav.pav_code);  // undefined
```

**Check:**
1. Is `store=True` on pav_code field? ([models/product_attribute.py](models/product_attribute.py:65))
2. Is `@api.model` decorator present? ([models/product_attribute.py](models/product_attribute.py:87))
3. Did you update the module after changes?
4. Did you **close and restart POS session** (not just refresh)?

**Solution:**
```bash
# 1. Update module
python3 odoo-bin --addons-path="addons,myaddons,devaddons" -d odoo19 -u product_attribute_code --stop-after-init

# 2. Close POS session (from menu, not just browser)
# 3. Start new POS session
# 4. Hard refresh browser (Cmd+Shift+R)
```

### Issue: "Code contains invalid characters" error

**Symptoms:**
```
ValidationError: Code "B 001" contains invalid characters.
Only letters, numbers, dashes (-), and underscores (_) are allowed.
```

**Solution:**
- Remove spaces: `B 001` → `B001`
- Remove special characters: `B001!` → `B001`
- Use only: `a-zA-Z0-9_-`

### Issue: "The code must be unique per attribute!" error

**Symptoms:**
```
IntegrityError: The code must be unique per attribute!
This code already exists for another value in this attribute.
```

**Check:**
1. Is the code already used in the same attribute?
2. Codes must be unique **per attribute**, not globally

**Solution:**
- Use different codes: `B001`, `B002`, `B003`
- Or use prefix system: `ICE-REG`, `ICE-LESS`, `ICE-NONE`

### Issue: pav_code not updating after changing PAV code

**Symptoms:**
After changing PAV code from `B001` to `B002`, PTAV still shows `B001`.

**Cause:**
Computed field didn't trigger (rare, usually cache issue).

**Solution:**
```python
# In Odoo shell
env['product.template.attribute.value'].search([])._compute_pav_code()
```

Or update module to force recomputation.

## Development Notes

### Adding New Fields

To add more fields that should be available in POS:

```python
# 1. Add field to PAV
class ProductAttributeValue(models.Model):
    _inherit = 'product.attribute.value'

    new_field = fields.Char(string='New Field')

    @api.model
    def _load_pos_data_fields(self, config):
        fields = super()._load_pos_data_fields(config)
        fields.append('new_field')
        return fields

# 2. Add computed field to PTAV (if needed for POS access)
class ProductTemplateAttributeValue(models.Model):
    _inherit = 'product.template.attribute.value'

    pav_new_field = fields.Char(
        compute='_compute_pav_new_field',
        store=True,
    )

    @api.depends('product_attribute_value_id', 'product_attribute_value_id.new_field')
    def _compute_pav_new_field(self):
        for ptav in self:
            ptav.pav_new_field = ptav.product_attribute_value_id.new_field or False

    @api.model
    def _load_pos_data_fields(self, config):
        fields = super()._load_pos_data_fields(config)
        fields.append('pav_new_field')
        return fields
```

### Testing in Shell

```python
# Start shell
python3 odoo-bin --addons-path="addons,myaddons,devaddons" shell -d odoo19

# Get attribute
ice = env['product.attribute'].search([('name', '=', 'Ice')], limit=1)

# Check PAVs with codes
pavs = env['product.attribute.value'].search([
    ('attribute_id', '=', ice.id),
    ('code', '!=', False)
])
for pav in pavs:
    print(f"{pav.name}: {pav.code}")

# Check PTAVs with codes
ptavs = env['product.template.attribute.value'].search([
    ('attribute_id', '=', ice.id),
    ('pav_code', '!=', False)
])
for ptav in ptavs:
    print(f"{ptav.name}: {ptav.pav_code} (from PAV: {ptav.product_attribute_value_id.code})")

# Test what POS receives
fields = env['product.template.attribute.value']._load_pos_data_fields(None)
print(f"POS fields: {fields}")
data = ptavs[0].read(fields)[0]
print(f"POS data: {data}")
```

### Database Schema

**product_attribute_value table:**
```sql
ALTER TABLE product_attribute_value
ADD COLUMN code VARCHAR;

CREATE UNIQUE INDEX product_attribute_value_attribute_id_code_unique
ON product_attribute_value (attribute_id, code);
```

**product_template_attribute_value table:**
```sql
ALTER TABLE product_template_attribute_value
ADD COLUMN pav_code VARCHAR;

-- Computed and stored, no unique constraint needed
```

## Version History

### 19.0.1.1.0 (Current)
- ✨ Added PTAV extension with `pav_code` computed field
- ✨ Added `@api.model` decorator to `_load_pos_data_fields()`
- ✅ Fixed: Codes now properly load into POS
- ✅ Fixed: Used `store=True` for computed field
- 📚 Added comprehensive documentation

### 19.0.1.0.0 (Initial)
- ✨ Initial implementation
- ✨ Added `code` field to PAV
- ✨ Format validation with regex
- ✨ Uniqueness constraint per attribute
- ✨ Backend UI integration

## Related Modules

- **pos_prep_individual_print**: Uses codes for QR generation (main consumer)
- **product**: Core product/attribute functionality
- **point_of_sale**: POS data loading system

## References

- Odoo Fields: https://www.odoo.com/documentation/19.0/developer/reference/backend/orm.html#fields
- POS Load Mixin: [addons/point_of_sale/models/pos_load_mixin.py](../../addons/point_of_sale/models/pos_load_mixin.py)
- Product Attributes: [addons/product/models/product_attribute.py](../../addons/product/models/product_attribute.py)

---

**Last Updated:** 2025-11-27
**Maintainer:** Custom Development Team
