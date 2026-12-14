SELECT p.prod,
       m1.s1 AS "1_sum_quant",
       m2.s2 AS "2_sum_quant",
       m3.s3 AS "3_sum_quant"
FROM (SELECT DISTINCT prod FROM sales) p
LEFT JOIN (SELECT prod, SUM(quant) AS s1 FROM sales WHERE month = 1 GROUP BY prod) m1
       ON p.prod = m1.prod
LEFT JOIN (SELECT prod, SUM(quant) AS s2 FROM sales WHERE month = 2 GROUP BY prod) m2
       ON p.prod = m2.prod
LEFT JOIN (SELECT prod, SUM(quant) AS s3 FROM sales WHERE month = 3 GROUP BY prod) m3
       ON p.prod = m3.prod;