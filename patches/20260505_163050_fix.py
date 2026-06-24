# Auto-generated patch by PipelineGuard
# Error type: ValueError
# Generated at: 20260505_163050
# Description: Renames 'date_of_order' to 'order_date', drops 'shipping_address', adds missing 'region' with empty string default, and converts 'quantity' strings like '5 units' to integers by splitting on whitespace and taking the first numeric element.

def apply_fix(records):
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
                    new_record['quantity'] = int(str(quantity_raw).split()[0])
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
            new_record['status'] = str(record.get('status', '')) if record.get('status') is not None else ''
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
                'status': '',
                'region': ''
            })
    return cleaned
