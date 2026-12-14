"""
NAME: Rachel Naomi Quedding
CWID: 20032203
PLEDGE: I pledge my honor that I have abided by the Stevens Honor System.

generator.py | generates and executes a standalone python program implementing algorithm 3.1
"""

import os
import sys
import subprocess

from parser import (
    PhiParseError,
    read_phi_file,
    prompt_phi_interactive,
    format_agg_key,
    translate_expr,
)

DEFAULT_OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_generated.py')


# return the initial mf_struct fields and starting values for an aggregate
def _init_fields_for_agg(agg_name, func):
    if func == 'count':
        return [(agg_name, '0')]
    if func == 'avg':
        return [(agg_name, 'None'), (f'{agg_name}__sum', '0'), (f'{agg_name}__cnt', '0')]
    return [(agg_name, 'None')]


# return the python lines that update one aggregate accumulator from the current row
def _agg_update_snippet(agg_name, func, col):
    val = f"row['{col}']"
    target = f"entry['{agg_name}']"
    if func == 'count':
        return [
            f"if {val} is not None:",
            f"    {target} += 1",
        ]
    if func == 'sum':
        return [
            f"if {val} is not None:",
            f"    {target} = {val} if {target} is None else {target} + {val}",
        ]
    if func == 'min':
        return [
            f"if {val} is not None and ({target} is None or {val} < {target}):",
            f"    {target} = {val}",
        ]
    if func == 'max':
        return [
            f"if {val} is not None and ({target} is None or {val} > {target}):",
            f"    {target} = {val}",
        ]
    # avg accumulates sum and count, finalized after scan completes
    return [
        f"if {val} is not None:",
        f"    entry['{agg_name}__sum'] += {val}",
        f"    entry['{agg_name}__cnt'] += 1",
    ]


# translate all phi clauses and assemble the complete standalone python program
def build_program(phi):
    n = phi['n']
    V = phi['V']

    # collect all aggregates from f-vect plus any implicitly used in sigma/having/select
    all_aggs = {format_agg_key(a, n) for a in phi['F']}

    where_py = translate_expr(phi['W'], 'where', V, n)[0] if phi['W'] else None

    sigma_py = []
    for idx, cond in enumerate(phi['sigma'], start=1):
        code, refs = translate_expr(cond, 'sigma', V, n, gv_idx=idx)
        sigma_py.append(code)
        all_aggs |= refs

    having_py = None
    if phi['G']:
        having_py, refs = translate_expr(phi['G'], 'output', V, n)
        all_aggs |= refs

    select_py = []
    for item in phi['S']:
        code, refs = translate_expr(item, 'output', V, n)
        select_py.append(code)
        all_aggs |= refs

    # bucket aggregates by grouping variable index (0 = group itself)
    gv_aggs = {i: [] for i in range(n + 1)}
    for agg_name in sorted(all_aggs):
        gv_str, func, col = agg_name.split('_', 2)
        gv_aggs[int(gv_str)].append((agg_name, func, col))

    key_expr = f"(row['{V[0]}'],)" if len(V) == 1 else "(" + ", ".join(f"row['{c}']" for c in V) + ")"

    # build the scan 0 .. n loop body injected into the starter template's query()
    body_lines = [
        "    # mf_struct keyed by grouping attribute tuple",
        "    mf_struct = {}",
        "",
        "    # scan 0: discover groups and compute base group (gv 0) aggregates",
        "    for row in rows:",
    ]

    if where_py:
        body_lines.extend([
            f"        if not safe_eval(lambda: bool({where_py}), False):",
            "            continue",
        ])

    body_lines.extend([
        f"        key = {key_expr}",
        "        entry = mf_struct.get(key)",
        "        if entry is None:",
        "            entry = {",
    ])
    for col in V:
        body_lines.append(f"                '{col}': row['{col}'],")
    for gv_idx in range(n + 1):
        for agg_name, func, _ in gv_aggs[gv_idx]:
            for field, init_val in _init_fields_for_agg(agg_name, func):
                body_lines.append(f"                '{field}': {init_val},")
    body_lines.extend([
        "            }",
        "            mf_struct[key] = entry",
    ])

    for agg_name, func, col in gv_aggs[0]:
        for snippet_line in _agg_update_snippet(agg_name, func, col):
            body_lines.append("        " + snippet_line)

    avg_0 = [name for name, func, _ in gv_aggs[0] if func == 'avg']
    if avg_0:
        body_lines.append("    for entry in mf_struct.values():")
        for name in avg_0:
            body_lines.append(
                f"        entry['{name}'] = (entry['{name}__sum'] / entry['{name}__cnt'] "
                f"if entry['{name}__cnt'] else None)"
            )

    # scans 1 .. n for each grouping variable
    for idx in range(1, n + 1):
        cond_code = sigma_py[idx - 1]
        body_lines.extend([
            "",
            f"    # scan {idx}: update aggregates for grouping variable {idx}",
            "    for row in rows:",
        ])
        if where_py:
            body_lines.extend([
                f"        if not safe_eval(lambda: bool({where_py}), False):",
                "            continue",
            ])
        body_lines.extend([
            f"        entry = mf_struct.get({key_expr})",
            f"        if entry is not None and safe_eval(lambda: bool({cond_code}), False):",
        ])
        gv_updates = []
        for agg_name, func, col in gv_aggs[idx]:
            gv_updates.extend(_agg_update_snippet(agg_name, func, col))
        if gv_updates:
            for snippet_line in gv_updates:
                body_lines.append("            " + snippet_line)
        else:
            body_lines.append("            pass")

        avg_i = [name for name, func, _ in gv_aggs[idx] if func == 'avg']
        if avg_i:
            body_lines.append("    for entry in mf_struct.values():")
            for name in avg_i:
                body_lines.append(
                    f"        entry['{name}'] = (entry['{name}__sum'] / entry['{name}__cnt'] "
                    f"if entry['{name}__cnt'] else None)"
                )

    # filter by having and populate _global with projected row dicts for tabulate
    body_lines.extend([
        "",
        "    # filter by having and populate _global output rows",
        "    for key in sorted(mf_struct, key=lambda k: tuple((v is None, v) for v in k)):",
        "        entry = mf_struct[key]",
    ])
    if having_py:
        body_lines.extend([
            f"        if not safe_eval(lambda: bool({having_py}), False):",
            "            continue",
        ])
    body_lines.append("        _global.append({")
    for header, code in zip(phi['S'], select_py):
        body_lines.append(f"            '{header}': safe_eval(lambda: {code}),")
    body_lines.append("        })")

    body = "\n".join(body_lines)
    sigma_summary = ' ; '.join(phi['sigma']) or 'none'
    triple_q = '"""'

    tmp = f"""{triple_q}

_generated.py | generated by generator.py
{triple_q}

import os
import psycopg2
import psycopg2.extras
import tabulate
from dotenv import load_dotenv

# DO NOT EDIT THIS FILE, IT IS GENERATED BY generator.py
#
# phi operator arguments:
#   select (s) : {', '.join(phi['S'])}
#   n          : {n}
#   group (v)  : {', '.join(V)}
#   f-vect (f) : {', '.join(phi['F'])}
#   sigma      : {sigma_summary}
#   having (g) : {phi['G'] or 'none'}
#   where (w)  : {phi['W'] or 'none'}


# convert non-null date objects to string for comparisons
def str_val(v):
    return None if v is None else str(v)


# safely evaluate a condition or select expression when values are none
def safe_eval(fn, default=None):
    try:
        return fn()
    except (TypeError, ZeroDivisionError):
        return default


# execute algorithm 3.1 in n + 1 scans over the sales table
def compute_rows():
    load_dotenv()

    user = os.getenv('USER')
    password = os.getenv('PASSWORD')
    dbname = os.getenv('DBNAME')

    conn = psycopg2.connect("dbname="+dbname+" user="+user+" password="+password,
                            cursor_factory=psycopg2.extras.DictCursor)
    cur = conn.cursor()
    cur.execute("SELECT * FROM sales")
    rows = cur.fetchall()
    conn.close()

    _global = []
{body}

    return {phi['S']!r}, _global


def query():
    headers, _global = compute_rows()
    return tabulate.tabulate(_global,
                        headers="keys", tablefmt="psql")


def main():
    print(query())


if "__main__" == __name__:
    main()
"""
    return tmp


# parse phi arguments, generate the query script, and run it
def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    try:
        phi = read_phi_file(argv[0]) if argv else prompt_phi_interactive()
        code = build_program(phi)
    except PhiParseError as err:
        print(f"[QPE] Query Error: {err}")
        return 1

    out_path = argv[1] if len(argv) > 1 else DEFAULT_OUT_FILE
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(code)
    print(f"[QPE] Generated program written to {out_path}")

    return subprocess.run([sys.executable, out_path]).returncode


if "__main__" == __name__:
    sys.exit(main())
