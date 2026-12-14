WITH products AS (
    SELECT DISTINCT product
    FROM sales
    WHERE year = '2016'
      AND month IN (1, 2, 3)
),
x AS (
    SELECT product, SUM(quantity) AS qty
    FROM sales
    WHERE year = '2016' AND month = 1
    GROUP BY product
),
y AS (
    SELECT product, SUM(quantity) AS qty
    FROM sales
    WHERE year = '2016' AND month = 2
    GROUP BY product
),
z AS (
    SELECT product, SUM(quantity) AS qty
    FROM sales
    WHERE year = '2016' AND month = 3
    GROUP BY product
)
SELECT 
    p.product,
    x.qty AS month_1_quantity,
    y.qty AS month_2_quantity,
    z.qty AS month_3_quantity
FROM products p
LEFT JOIN x ON p.product = x.product
LEFT JOIN y ON p.product = y.product
LEFT JOIN z ON p.product = z.product;