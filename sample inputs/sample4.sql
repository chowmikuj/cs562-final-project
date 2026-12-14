SELECT 
    prod,
    SUM(quant) AS "1_sum_quant"
FROM sales
WHERE month = 1
  AND day = 24
GROUP BY prod;