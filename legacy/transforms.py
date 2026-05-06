"""Transform functions for the legacy pipeline."""


def _has_empty_value(row):
    """Check if any value in the row is empty or None."""
    return any(v is None or str(v).strip() == '' for v in row.values())


def merge_tables(left, right, key):
    """Merge two tables on a shared key using INNER JOIN semantics."""
    # Data quality filter — remove rows with incomplete data
    clean_left = [row for row in left if not _has_empty_value(row)]
    clean_right = [row for row in right if not _has_empty_value(row)]

    # Build lookup from right table
    right_lookup = {}
    for row in clean_right:
        k = row.get(key)
        if k is not None:
            right_lookup[k] = row

    # Inner join
    merged = []
    for left_row in clean_left:
        k = left_row.get(key)
        if k in right_lookup:
            combined = {**left_row, **right_lookup[k]}
            merged.append(combined)

    return merged


def aggregate_orders(joined_data):
    """Group by customer and compute order aggregates.

    Returns a list of dicts with: customer_id, customer_name,
    top_category, total_orders, total_revenue, avg_order_value.
    """
    customers = {}
    for row in joined_data:
        cid = row['customer_id']
        if cid not in customers:
            customers[cid] = {
                'customer_id': cid,
                'customer_name': row.get('customer_name', ''),
                'total_orders': 0,
                'total_revenue': 0.0,
                '_category_counts': {},
            }
        customers[cid]['total_orders'] += 1
        customers[cid]['total_revenue'] += float(row.get('total_amount', 0))

        # Track category frequency for top_category
        category = row.get('category', '')
        if category:
            cats = customers[cid]['_category_counts']
            cats[category] = cats.get(category, 0) + 1

    result = []
    for cid, data in sorted(customers.items(), key=lambda x: int(x[0])):
        data['total_revenue'] = round(data['total_revenue'], 2)
        data['avg_order_value'] = round(
            data['total_revenue'] / data['total_orders'], 2
        ) if data['total_orders'] > 0 else 0.0

        # Determine top category by order count
        cat_counts = data.pop('_category_counts')
        if cat_counts:
            data['top_category'] = max(cat_counts, key=cat_counts.get)
        else:
            data['top_category'] = ''

        result.append(data)

    return result
