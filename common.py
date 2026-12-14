# common.py
# small pieces shared by every module, table schema and error type

# column names of the sales table, used to tell columns apart from aggregates
SALES_SCHEMA = {
    'cust': 'varchar', 'prod': 'varchar', 'day': 'integer', 'month': 'integer',
    'year': 'integer', 'state': 'char', 'quant': 'integer', 'date': 'date',
}


# raised for bad input so main can print a short message instead of a traceback
class QueryError(Exception):
    pass