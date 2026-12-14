"""
NAME: Rachel Naomi Quedding
CWID: 20032203
PLEDGE: I pledge my honor that I have abided by the Stevens Honor System.

sql.py | helper functions for running standard sql queries against postgresql
"""

import os
import psycopg2
import psycopg2.extras
import tabulate
from dotenv import load_dotenv


# load credentials from .env and open a dictcursor connection
def get_connection():
    load_dotenv(override=True)
    user = os.getenv('USER')
    password = os.getenv('PASSWORD')
    dbname = os.getenv('DBNAME')
    return psycopg2.connect(
        f"dbname={dbname} user={user} password={password}",
        cursor_factory=psycopg2.extras.DictCursor
    )


# execute a standard sql query and return all rows as tuples
def run_sql(sql_query):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql_query)
    rows = [tuple(r) for r in cur.fetchall()]
    conn.close()
    return rows


def query():
    """
    Used for testing standard queries in SQL.
    """
    load_dotenv()

    user = os.getenv('USER')
    password = os.getenv('PASSWORD')
    dbname = os.getenv('DBNAME')

    conn = psycopg2.connect("dbname="+dbname+" user="+user+" password="+password,
                            cursor_factory=psycopg2.extras.DictCursor)
    cur = conn.cursor()
    cur.execute("SELECT * FROM sales WHERE quant > 10")

    return tabulate.tabulate(cur.fetchall(),
                             headers="keys", tablefmt="psql")

def main():
    print(query())


if "__main__" == __name__:
    main()
