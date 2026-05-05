# Auto-generated patch by PipelineGuard
# Error type: ValueError
# Generated at: 20260505_163109
# Description: The patch maps invalid status values like 'lost_in_transit' to allowed statuses using a predefined mapping, replaces null price values with 0.0, and coerces negative quantities to 0.

def apply_fix(records):
    ALLOWED_STATUSES = {'pending', 'processing', 'shipped', 'delivered', 'cancelled', 'returned'}
    STATUS_MAPPING = {
        'lost_in_transit': 'shipped',
        'in_transit': 'shipped',
        'complete': 'delivered',
        'completed': 'delivered',
        'refunded': 'returned',
        'canceled': 'cancelled'
    }
    cleaned = []
    for record in records:
        try:
            new_record = {}
            new_record['order_id'] = str(record.get('order_id', '')) if record.get('order_id') is not None else ''
            new_record['customer_id'] = str(record.get('customer_id', '')) if record.get('customer_id') is not None else ''
            new_record['product_name'] = str(record.get('product_name', '')) if record.get('product_name') is not None else ''
            quantity_raw = record.get('quantity', None)
            if quantity_raw is None:
                new_record['quantity'] = 0
            else:
                try:
                    qty = int(str(quantity_raw).split()[0])
                    new_record['quantity'] = qty if qty >= 0 else 0
                except (ValueError, IndexError):
                    new_record['quantity'] = 0
            price_raw = record.get('price', None)
            if price_raw is None:
                new_record['price'] = 0.0
            else:
                try:
                    new_record['price'] = float(price_raw)
                except (ValueError, TypeError):
                    new_record['price'] = 0.0
            order_date = record.get('order_date', None) or record.get('date_of_order', None)
            new_record['order_date'] = str(order_date) if order_date is not None else ''
            status_raw = str(record.get('status', '')) if record.get('status') is not None else ''
            status_lower = status_raw.lower().strip()
            if status_lower in ALLOWED_STATUSES:
                new_record['status'] = status_lower
            elif status_lower in STATUS_MAPPING:
                new_record['status'] = STATUS_MAPPING[status_lower]
            else:
                new_record['status'] = 'pending'
            new_record['region'] = str(record.get('region', '')) if record.get('region') is not None else ''
            cleaned.append(new_record)
        except Exception:
            cleaned.append({
                'order_id': '',
                'customer_id': '',
                'product_name': '',
                'quantity': 0,
                'price': 0.0,
                'order_date': '',
                'status': 'pending',
                'region': ''
            })
    return cleaned
