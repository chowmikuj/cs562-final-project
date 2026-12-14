WITH products AS (
    SELECT DISTINCT prod
    FROM sales
),
jan_ny AS (
    SELECT prod, SUM(quant) AS sum_1
    FROM sales
    WHERE month = 1
      AND state = 'NY'
    GROUP BY prod
),
dec_ny AS (
    SELECT prod, SUM(quant) AS sum_2
    FROM sales
    WHERE month = 12
      AND state = 'NY'
    GROUP BY prod
)
SELECT 
    p.prod,
    j.sum_1 AS "1_sum_quant",
    d.sum_2 AS "2_sum_quant"
FROM products p
LEFT JOIN jan_ny j ON p.prod = j.prod
LEFT JOIN dec_ny d ON p.prod = d.prod;