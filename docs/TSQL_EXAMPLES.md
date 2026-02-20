# Zava DIY - T-SQL Query Examples
## For Fabric SQL Analytics Endpoint (Mirrored Data)

These queries run against the mirrored PostgreSQL data in your Fabric SQL analytics endpoint.
The schema is `retail` — all tables are prefixed with `retail.`

---

## 📊 Store Performance

### Revenue by store (all time)
```sql
SELECT 
    s.store_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(oi.order_item_id) AS total_items_sold,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS total_revenue,
    CAST(AVG(oi.total_amount) AS DECIMAL(10,2)) AS avg_item_value
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.stores s ON o.store_id = s.store_id
GROUP BY s.store_name
ORDER BY total_revenue DESC;
```

### Store revenue by year with YoY growth
```sql
WITH yearly AS (
    SELECT 
        s.store_name,
        YEAR(o.order_date) AS order_year,
        CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue
    FROM retail.orders o
    JOIN retail.order_items oi ON o.order_id = oi.order_id
    JOIN retail.stores s ON o.store_id = s.store_id
    GROUP BY s.store_name, YEAR(o.order_date)
)
SELECT 
    store_name,
    order_year,
    revenue,
    LAG(revenue) OVER (PARTITION BY store_name ORDER BY order_year) AS prev_year,
    CAST(
        (revenue - LAG(revenue) OVER (PARTITION BY store_name ORDER BY order_year)) 
        / NULLIF(LAG(revenue) OVER (PARTITION BY store_name ORDER BY order_year), 0) * 100 
    AS DECIMAL(5,1)) AS yoy_growth_pct
FROM yearly
ORDER BY store_name, order_year;
```

### Online vs physical store comparison
```sql
SELECT 
    CASE WHEN s.is_online = 1 THEN 'Online' ELSE 'Physical' END AS channel,
    COUNT(DISTINCT s.store_id) AS store_count,
    COUNT(DISTINCT o.order_id) AS total_orders,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS total_revenue,
    CAST(SUM(oi.total_amount) / COUNT(DISTINCT s.store_id) AS DECIMAL(12,2)) AS revenue_per_store
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.stores s ON o.store_id = s.store_id
GROUP BY CASE WHEN s.is_online = 1 THEN 'Online' ELSE 'Physical' END;
```

---

## 📅 Seasonal & Time Analysis

### Monthly revenue trend (current year)
```sql
SELECT 
    MONTH(o.order_date) AS month_num,
    FORMAT(o.order_date, 'MMM') AS month_name,
    COUNT(DISTINCT o.order_id) AS orders,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
WHERE YEAR(o.order_date) = YEAR(GETDATE())
GROUP BY MONTH(o.order_date), FORMAT(o.order_date, 'MMM')
ORDER BY month_num;
```

### Seasonal category performance (monthly avg revenue)
```sql
SELECT 
    c.category_name,
    MONTH(o.order_date) AS month_num,
    CAST(AVG(oi.total_amount) AS DECIMAL(10,2)) AS avg_item_revenue,
    SUM(oi.quantity) AS total_units
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
GROUP BY c.category_name, MONTH(o.order_date)
ORDER BY c.category_name, month_num;
```

### Peak vs off-peak: Garden & Outdoor seasonality
```sql
SELECT 
    CASE 
        WHEN MONTH(o.order_date) BETWEEN 5 AND 9 THEN 'Peak (May-Sep)'
        ELSE 'Off-Peak (Oct-Apr)'
    END AS season,
    COUNT(DISTINCT o.order_id) AS orders,
    SUM(oi.quantity) AS units_sold,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
WHERE c.category_name = 'Garden & Outdoor'
GROUP BY CASE 
    WHEN MONTH(o.order_date) BETWEEN 5 AND 9 THEN 'Peak (May-Sep)'
    ELSE 'Off-Peak (Oct-Apr)'
END;
```

---

## 🛒 Product Analysis

### Top 20 products by revenue
```sql
SELECT TOP 20
    p.sku,
    p.product_name,
    c.category_name,
    SUM(oi.quantity) AS total_qty_sold,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS total_revenue,
    CAST(AVG(oi.unit_price) AS DECIMAL(10,2)) AS avg_selling_price
FROM retail.order_items oi
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
GROUP BY p.sku, p.product_name, c.category_name
ORDER BY total_revenue DESC;
```

### Category revenue breakdown with margin analysis
```sql
SELECT 
    c.category_name,
    COUNT(DISTINCT p.product_id) AS product_count,
    SUM(oi.quantity) AS units_sold,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue,
    CAST(SUM(oi.quantity * p.cost) AS DECIMAL(12,2)) AS total_cost,
    CAST(SUM(oi.total_amount) - SUM(oi.quantity * p.cost) AS DECIMAL(12,2)) AS gross_profit,
    CAST((SUM(oi.total_amount) - SUM(oi.quantity * p.cost)) / NULLIF(SUM(oi.total_amount), 0) * 100 AS DECIMAL(5,1)) AS margin_pct
FROM retail.order_items oi
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
GROUP BY c.category_name
ORDER BY revenue DESC;
```

### Products never sold (dead stock candidates)
```sql
SELECT 
    p.sku,
    p.product_name,
    c.category_name,
    p.base_price
FROM retail.products p
JOIN retail.categories c ON p.category_id = c.category_id
LEFT JOIN retail.order_items oi ON p.product_id = oi.product_id
WHERE oi.product_id IS NULL
ORDER BY c.category_name, p.product_name;
```

---

## 💰 Discount Analysis

### Discount impact by category
```sql
SELECT 
    c.category_name,
    COUNT(*) AS total_line_items,
    SUM(CASE WHEN oi.discount_percent > 0 THEN 1 ELSE 0 END) AS discounted_items,
    CAST(SUM(CASE WHEN oi.discount_percent > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(5,1)) AS discount_rate_pct,
    CAST(SUM(oi.discount_amount) AS DECIMAL(12,2)) AS total_discount_given,
    CAST(AVG(CASE WHEN oi.discount_percent > 0 THEN oi.discount_percent END) AS DECIMAL(5,1)) AS avg_discount_pct
FROM retail.order_items oi
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
GROUP BY c.category_name
ORDER BY total_discount_given DESC;
```

---

## 👥 Customer Analysis

### Customer distribution by store
```sql
SELECT 
    s.store_name,
    COUNT(*) AS customer_count,
    CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS DECIMAL(5,1)) AS pct_of_total
FROM retail.customers cu
JOIN retail.stores s ON cu.primary_store_id = s.store_id
GROUP BY s.store_name
ORDER BY customer_count DESC;
```

### Top 10 customers by lifetime spend
```sql
SELECT TOP 10
    cu.customer_id,
    cu.first_name + ' ' + cu.last_name AS customer_name,
    s.store_name AS primary_store,
    COUNT(DISTINCT o.order_id) AS total_orders,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS lifetime_spend,
    MIN(o.order_date) AS first_order,
    MAX(o.order_date) AS last_order
FROM retail.customers cu
JOIN retail.orders o ON cu.customer_id = o.customer_id
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.stores s ON cu.primary_store_id = s.store_id
GROUP BY cu.customer_id, cu.first_name, cu.last_name, s.store_name
ORDER BY lifetime_spend DESC;
```

### Customer cross-store shopping (buy at non-primary store)
```sql
SELECT 
    COUNT(DISTINCT o.customer_id) AS cross_shoppers,
    COUNT(DISTINCT o.order_id) AS cross_shop_orders,
    CAST(COUNT(DISTINCT o.order_id) * 100.0 / (SELECT COUNT(*) FROM retail.orders) AS DECIMAL(5,1)) AS pct_of_all_orders
FROM retail.orders o
JOIN retail.customers cu ON o.customer_id = cu.customer_id
WHERE o.store_id <> cu.primary_store_id;
```

---

## 📦 Inventory

### Low stock alert (below 10 units)
```sql
SELECT 
    s.store_name,
    p.sku,
    p.product_name,
    c.category_name,
    i.stock_level
FROM retail.inventory i
JOIN retail.stores s ON i.store_id = s.store_id
JOIN retail.products p ON i.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
WHERE i.stock_level < 10
ORDER BY i.stock_level ASC, s.store_name;
```

### Inventory value by store
```sql
SELECT 
    s.store_name,
    COUNT(DISTINCT i.product_id) AS products_stocked,
    SUM(i.stock_level) AS total_units,
    CAST(SUM(i.stock_level * p.cost) AS DECIMAL(12,2)) AS inventory_cost_value,
    CAST(SUM(i.stock_level * p.base_price) AS DECIMAL(12,2)) AS inventory_retail_value
FROM retail.inventory i
JOIN retail.stores s ON i.store_id = s.store_id
JOIN retail.products p ON i.product_id = p.product_id
GROUP BY s.store_name
ORDER BY inventory_retail_value DESC;
```

---

## 🔥 Advanced / Dashboard-Ready Queries

### Daily order count (last 30 days) — great for real-time CDC monitoring
```sql
SELECT 
    o.order_date,
    COUNT(DISTINCT o.order_id) AS orders,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
WHERE o.order_date >= DATEADD(DAY, -30, CAST(GETDATE() AS DATE))
GROUP BY o.order_date
ORDER BY o.order_date;
```

### Running total revenue by store (cumulative)
```sql
SELECT 
    s.store_name,
    o.order_date,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS daily_revenue,
    CAST(SUM(SUM(oi.total_amount)) OVER (PARTITION BY s.store_name ORDER BY o.order_date) AS DECIMAL(14,2)) AS cumulative_revenue
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.stores s ON o.store_id = s.store_id
WHERE o.order_date >= DATEADD(MONTH, -3, CAST(GETDATE() AS DATE))
GROUP BY s.store_name, o.order_date
ORDER BY s.store_name, o.order_date;
```

### Product type mix by store (pivot-ready)
```sql
SELECT 
    s.store_name,
    c.category_name,
    SUM(oi.quantity) AS qty_sold,
    CAST(SUM(oi.total_amount) AS DECIMAL(12,2)) AS revenue,
    CAST(SUM(oi.total_amount) * 100.0 / SUM(SUM(oi.total_amount)) OVER (PARTITION BY s.store_name) AS DECIMAL(5,1)) AS pct_of_store_revenue
FROM retail.order_items oi
JOIN retail.orders o ON oi.order_id = o.order_id
JOIN retail.stores s ON o.store_id = s.store_id
JOIN retail.products p ON oi.product_id = p.product_id
JOIN retail.categories c ON p.category_id = c.category_id
GROUP BY s.store_name, c.category_name
ORDER BY s.store_name, revenue DESC;
```

### Executive summary KPIs
```sql
SELECT 
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT o.customer_id) AS active_customers,
    CAST(SUM(oi.total_amount) AS DECIMAL(14,2)) AS total_revenue,
    CAST(SUM(oi.total_amount) / COUNT(DISTINCT o.order_id) AS DECIMAL(10,2)) AS avg_order_value,
    CAST(SUM(oi.discount_amount) AS DECIMAL(12,2)) AS total_discounts,
    CAST(SUM(oi.total_amount - (oi.quantity * p.cost)) AS DECIMAL(14,2)) AS gross_profit,
    MIN(o.order_date) AS data_from,
    MAX(o.order_date) AS data_to
FROM retail.orders o
JOIN retail.order_items oi ON o.order_id = oi.order_id
JOIN retail.products p ON oi.product_id = p.product_id;
```
