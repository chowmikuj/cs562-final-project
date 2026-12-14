# templates.py
# the fixed text that starts and ends every generated program
# nothing here depends on the query

STATIC_HEAD = """import os
import psycopg2
import psycopg2.extras
import tabulate
from dotenv import load_dotenv


# stands in for sql null inside conditions. math or a comparison with it gives
# null again, and null counts as false, like sql's "unknown"
class SqlNull:
    def __bool__(self):
        return False

    def __repr__(self):
        return 'NULL'

    def null_result(self, other=None):
        return self

    __lt__ = null_result
    __le__ = null_result
    __gt__ = null_result
    __ge__ = null_result
    __eq__ = null_result
    __ne__ = null_result
    __add__ = null_result
    __radd__ = null_result
    __sub__ = null_result
    __rsub__ = null_result
    __mul__ = null_result
    __rmul__ = null_result
    __truediv__ = null_result
    __rtruediv__ = null_result
    __neg__ = null_result


SQL_NULL = SqlNull()


# python none (a missing value) becomes sql null so conditions do not crash
def nv(value):
    if value is None:
        return SQL_NULL
    return value


# same as nv, but real values become text so dates compare with 'yyyy-mm-dd'
def nv_text(value):
    if value is None:
        return SQL_NULL
    return str(value)


# evaluates a select item; null or divide by zero shows up as none
def safe(compute_value):
    try:
        result = compute_value()
    except (TypeError, ZeroDivisionError):
        return None
    if isinstance(result, SqlNull):
        return None
    return result


# the .env file wins over os variables such as user, so everyone's settings are used
def connect():
    load_dotenv(override=True)
    return psycopg2.connect(dbname=os.getenv('DBNAME'), user=os.getenv('USER'),
                            password=os.getenv('PASSWORD'))


# one full scan of the sales table; a named cursor streams rows instead of
# loading the whole table into memory
def scan_sales(conn, scan_number):
    cur = conn.cursor(name='scan_%d' % scan_number, cursor_factory=psycopg2.extras.DictCursor)
    cur.itersize = 5000
    cur.execute('SELECT * FROM sales')
    for row in cur:
        yield row
    cur.close()

"""

STATIC_TAIL = """# runs the query and formats it; tabulate puts text on the left and numbers on the right
def query():
    headers, rows = compute()
    return tabulate.tabulate(rows, headers=headers, tablefmt='psql')


def main():
    print(query())


if '__main__' == __name__:
    main()"""
