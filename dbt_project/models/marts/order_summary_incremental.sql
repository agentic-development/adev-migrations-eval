{{
    config(
        materialized='incremental',
        unique_key='customer_id'
    )
}}

with orders as (
    select * from {{ ref('stg_orders') }}
    {% if is_incremental() %}
    where order_date > (select max(last_order_date) from {{ this }})
    {% endif %}
),

products as (
    select * from {{ ref('stg_products') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

orders_enriched as (
    select
        o.*,
        p.category
    from orders o
    left join products p on o.product_id = p.product_id
),

category_counts as (
    select
        customer_id,
        category,
        count(*) as cat_order_count
    from orders_enriched
    where category is not null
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
            row_number() over (partition by customer_id order by cat_order_count desc, category) as rn
        from category_counts
    ) ranked
    where rn = 1
),

customer_orders as (
    select
        c.customer_id,
        c.customer_name,
        coalesce(tc.top_category, '') as top_category,
        count(o.order_id) as total_orders,
        round(sum(o.total_amount), 2) as total_revenue,
        round(avg(o.total_amount), 2) as avg_order_value,
        max(o.order_date) as last_order_date
    from customers c
    inner join orders o on c.customer_id = o.customer_id
    left join top_categories tc on c.customer_id = tc.customer_id
    group by c.customer_id, c.customer_name, tc.top_category
)

select
    customer_id,
    customer_name,
    top_category,
    total_orders,
    total_revenue,
    avg_order_value,
    last_order_date
from customer_orders
order by customer_id
