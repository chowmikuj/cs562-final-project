"""
NAME: Rachel Naomi Quedding
CWID: 20032203
PLEDGE: I pledge my honor that I have abided by the Stevens Honor System.

parser.py | reads, validates, and translates phi operator inputs into python expressions
"""

import re

# columns available in the sales table
SALES_COLS = {
    'cust': 'varchar',
    'prod': 'varchar',
    'day': 'integer',
    'month': 'integer',
    'year': 'integer',
    'state': 'char',
    'quant': 'integer',
    'date': 'date',
}

AGG_PATTERN = re.compile(r'^(?:(\d+)_)?(sum|count|avg|min|max)_([A-Za-z_]\w*)$', re.IGNORECASE)
WORD_PATTERN = re.compile(r"(?<![\w.])(?:(\d+)[._])?([A-Za-z_]\w*)")


class PhiParseError(Exception):
    pass


# split text on commas while ignoring commas inside quotes or parentheses
def split_outside_parens(text):
    items = []
    buf = []
    paren_depth = 0
    in_quotes = False

    for ch in text:
        if ch == "'":
            in_quotes = not in_quotes
        elif not in_quotes:
            if ch == '(':
                paren_depth += 1
            elif ch == ')':
                paren_depth -= 1
            elif ch == ',' and paren_depth == 0:
                items.append(''.join(buf).strip())
                buf = []
                continue
        buf.append(ch)

    items.append(''.join(buf).strip())
    return [x for x in items if x]


# match a section heading line to its corresponding phi dictionary key
def _match_section_header(line):
    clean = line.upper().replace(' ', '_')
    header_map = [
        ('S', 'SELECT_ATTRIBUTE'),
        ('n', 'NUMBER_OF_GROUPING_VARIABLES'),
        ('V', 'GROUPING_ATTRIBUTES'),
        ('F', 'F-VECT'),
        ('sigma', 'SELECT_CONDITION-VECT'),
        ('G', 'HAVING_CONDITION'),
        ('W', 'WHERE_CONDITION'),
    ]
    for key, prefix in header_map:
        if clean.startswith(prefix):
            return key
    return None


# parse phi operator arguments from raw text into a validated dictionary
def parse_phi_text(raw_text):
    # replace curly quotes if copied from pdf or word
    raw_text = raw_text.replace('\u2019', "'").replace('\u2018', "'")

    sections = {'S': [], 'n': [], 'V': [], 'F': [], 'sigma': [], 'G': [], 'W': []}
    active_key = None

    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        header = _match_section_header(line)
        if header:
            active_key = header
        elif active_key is None:
            raise PhiParseError(f"Unexpected line before first section header: '{line}'")
        else:
            sections[active_key].append(line)

    try:
        n = int(' '.join(sections['n']))
    except ValueError:
        raise PhiParseError("NUMBER OF GROUPING VARIABLES(n) must be an integer")

    # conditions can be one per line or comma-separated
    sigma_list = []
    for line in sections['sigma']:
        sigma_list.extend(split_outside_parens(line))

    having_str = ' '.join(sections['G']).strip()
    if having_str.upper() == 'NONE':
        having_str = ''

    where_str = ' '.join(sections['W']).strip()
    if where_str.upper() == 'NONE':
        where_str = ''

    phi = {
        'S': split_outside_parens(','.join(sections['S'])),
        'n': n,
        'V': split_outside_parens(','.join(sections['V'])),
        'F': split_outside_parens(','.join(sections['F'])),
        'sigma': sigma_list,
        'G': having_str,
        'W': where_str,
    }

    # basic validation checks
    if not phi['S']:
        raise PhiParseError("SELECT ATTRIBUTE(S) cannot be empty")
    if not phi['V']:
        raise PhiParseError("GROUPING ATTRIBUTES(V) cannot be empty")
    if phi['n'] < 0:
        raise PhiParseError("n cannot be negative")
    for col in phi['V']:
        if col not in SALES_COLS:
            raise PhiParseError(f"Grouping attribute '{col}' is not in sales table")
    if len(phi['sigma']) != phi['n']:
        raise PhiParseError(
            f"Expected {phi['n']} condition(s) in SELECT CONDITION-VECT, got {len(phi['sigma'])}"
        )

    return phi


# read and parse a phi specification file from disk
def read_phi_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return parse_phi_text(f.read())


# prompt the user interactively for each phi operand and parse the combined input
def prompt_phi_interactive():
    print("\n" + "=" * 55)
    print("  CS562 MF Query Processor!")
    print("=" * 55)
    s_in = input("SELECT ATTRIBUTE(S) [comma-separated]: ").strip()
    n_in = input("NUMBER OF GROUPING VARIABLES (n): ").strip()
    v_in = input("GROUPING ATTRIBUTES (V) [comma-separated]: ").strip()
    f_in = input("F-VECT [comma-separated, e.g. 1_sum_quant]: ").strip()

    try:
        n_val = int(n_in)
    except ValueError:
        raise PhiParseError("n must be an integer")

    sigma_lines = []
    for i in range(1, n_val + 1):
        sigma_lines.append(input(f"SELECT CONDITION for GV {i}: ").strip())

    g_in = input("HAVING CONDITION (G) [leave blank if none]: ").strip()
    w_in = input("WHERE CONDITION (W) [leave blank if none]: ").strip()

    combined = "\n".join([
        "SELECT ATTRIBUTE(S):", s_in,
        "NUMBER OF GROUPING VARIABLES(n):", n_in,
        "GROUPING ATTRIBUTES(V):", v_in,
        "F-VECT([F]):", f_in,
        "SELECT CONDITION-VECT([sigma]):", *sigma_lines,
        "HAVING_CONDITION(G):", g_in,
        "WHERE_CONDITION(W):", w_in,
    ])
    return parse_phi_text(combined)


# normalize an aggregate token to '<gv_index>_<func>_<col>' (0 = group itself)
def format_agg_key(agg_str, n):
    m = AGG_PATTERN.match(agg_str.strip())
    if not m:
        raise PhiParseError(f"Invalid aggregate format: '{agg_str}'")
    gv_idx = int(m.group(1) or 0)
    func = m.group(2).lower()
    col = m.group(3).lower()

    if gv_idx > n:
        raise PhiParseError(f"'{agg_str}' references grouping variable {gv_idx}, but n={n}")
    if col not in SALES_COLS:
        raise PhiParseError(f"Unknown column '{col}' in aggregate '{agg_str}'")
    return f"{gv_idx}_{func}_{col}"


# generate python lookup code for a column on the current row
def _col_lookup_expr(col):
    if col == 'date':
        return "str_val(row['date'])"
    return f"row['{col}']"


# translate a sql-style condition or select expression into python code referencing row/entry
def translate_expr(expr_text, context, V, n, gv_idx=None):
    used_aggs = set()

    def replace_word(match):
        prefix, word = match.group(1), match.group(2)

        if prefix is None and word.lower() in ('and', 'or', 'not'):
            return word.lower()

        # where clause only sees current table row
        if context == 'where':
            if prefix is None and word in SALES_COLS:
                return _col_lookup_expr(word)
            raise PhiParseError(f"Unknown column '{match.group(0)}' in WHERE clause")

        # prefixed column like 1.state or 1_month inside sigma
        if prefix is not None and word in SALES_COLS:
            if context == 'sigma' and int(prefix) == gv_idx:
                return _col_lookup_expr(word)
            raise PhiParseError(
                f"'{match.group(0)}' can only be used inside grouping variable {prefix}'s condition"
            )

        # aggregate expression like avg_quant or 1_sum_quant
        cand_agg = word if prefix is None else f"{prefix}_{word}"
        if AGG_PATTERN.match(cand_agg):
            norm_name = format_agg_key(cand_agg, n)
            agg_gv = int(norm_name.split('_')[0])
            # mf constraint: can only depend on group (0) or earlier grouping variables
            if context == 'sigma' and agg_gv != 0 and agg_gv >= gv_idx:
                raise PhiParseError(
                    f"Condition for GV {gv_idx} cannot reference '{match.group(0)}' (not computed yet)"
                )
            used_aggs.add(norm_name)
            return f"entry['{norm_name}']"

        # unprefixed grouping attribute in select / having (or illegal in mf sigma)
        if prefix is None and word in V:
            if context == 'sigma':
                raise PhiParseError(
                    f"GV {gv_idx} condition references grouping attribute '{word}' (EMF not supported)"
                )
            return f"entry['{word}']"

        hint_gv = gv_idx or 1
        raise PhiParseError(
            f"Unrecognized identifier '{match.group(0)}' (did you mean '{hint_gv}.{word}'?)"
        )

    # split around single-quoted string literals so we don't rewrite inside strings
    chunks = re.split(r"('(?:[^']|'')*')", expr_text)
    out_chunks = []
    for idx, chunk in enumerate(chunks):
        if idx % 2 == 1:
            out_chunks.append(chunk)
        else:
            chunk = chunk.replace('<>', '!=')
            chunk = re.sub(r'(?<![<>!=])=(?!=)', '==', chunk)
            chunk = WORD_PATTERN.sub(replace_word, chunk)
            out_chunks.append(chunk)

    return ''.join(out_chunks), used_aggs