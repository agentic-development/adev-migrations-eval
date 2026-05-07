{{ config(materialized='table') }}

with customers as (
    select * from {{ ref('stg_customers') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
),

products as (
    select * from {{ ref('stg_products') }}
),

orders_with_category as (
    select
        o.*,
        coalesce(p.category, 'Unknown') as category
    from orders o
    left join products p on o.product_id = p.product_id
),

category_counts as (
    select
        customer_id,
        category,
        count(*) as cat_count
    from orders_with_category
    group by customer_id, category
),

top_categories as (
    select
        customer_id,
        category as top_category
    from (
        select
            customer_id,
            category,
            cat_count,
            row_number() over (partition by customer_id order by cat_count desc, category) as rn
        from category_counts
    )
    where rn = 1
),

customer_orders as (
    select
        c.customer_id,
        c.customer_name,
        count(o.order_id) as total_orders,
        round(sum(o.total_amount), 2) as total_revenue,
        round(avg(o.total_amount), 2) as avg_order_value
    from customers c
    left join orders o on c.customer_id = o.customer_id
    group by c.customer_id, c.customer_name
)

select
    co.customer_id,
    co.customer_name,
    co.total_orders,
    co.total_revenue,
    co.avg_order_value,
    coalesce(tc.top_category, 'Unknown') as top_category
from customer_orders co
left join top_categories tc on co.customer_id = tc.customer_id
order by co.customer_id
