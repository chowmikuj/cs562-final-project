SELECT c.cust,
       ny.c1 AS "1_count_quant",
       nj.s2 AS "2_sum_quant",
       ct.m3 AS "3_max_quant"
FROM (SELECT DISTINCT cust FROM sales) c
LEFT JOIN (SELECT cust, COUNT(quant) AS c1 FROM sales WHERE state = 'NY' GROUP BY cust) ny
       ON c.cust = ny.cust
LEFT JOIN (SELECT cust, SUM(quant) AS s2 FROM sales WHERE state = 'NJ' GROUP BY cust) nj
       ON c.cust = nj.cust
LEFT JOIN (SELECT cust, MAX(quant) AS m3 FROM sales WHERE state = 'CT' GROUP BY cust) ct
       ON c.cust = ct.cust;