# CS562 Project

This project aims to build a query processing engine for Ad-Hoc OLAP queries. The query construct is based on an extended SQL syntax known as MF and EMF queries (i.e., Multi-Feature and Extended Multi-Feature queries).

# Problem
Ad-hoc OLAP queries (also known as multi-dimensional queries) expressed in standard SQL, even the simplest types, often lead to complex relational algebraic expressions with multiple joins, group-bys, and sub-queries. When faced with the challenges of processing such queries, traditional query optimizers do not consider the “big picture”. Rather, they try to optimize a series of joins and group-bys, leading to poor performance.

# A Solution
A SOLUTION: Provide a syntactic framework to allow succinct expression of ad-hoc OLAP queries by extending the group-by statement and adding the new clause, such that, and in turn, provide a simple, efficient and scalable algorithm to process the queries.

**Note:** Don't forget to copy .env.example to .env and update the values to match your environment.
