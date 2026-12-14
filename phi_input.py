# phi_input.py
# reads the phi operands (s, n, v, f, sigma, g) and an optional where line,
# either from a text file or from the keyboard, and checks them

from common import SALES_SCHEMA, QueryError

# heading text in the input file -> key in the phi dictionary
HEADINGS = [
    ('S',     'SELECT_ATTRIBUTE'),
    ('n',     'NUMBER_OF_GROUPING_VARIABLES'),
    ('V',     'GROUPING_ATTRIBUTES'),
    ('F',     'F-VECT'),
    ('sigma', 'SELECT_CONDITION-VECT'),
    ('G',     'HAVING_CONDITION'),
    ('W',     'WHERE_CONDITION'),      # extra, optional
]


# split text on separators, but not inside quotes or parentheses,
# so a value like 'a,b' is not cut in half
def split_top_level(text, separators):
    parts = []
    current = []
    depth = 0
    in_quote = False
    for ch in text:
        if ch == "'":
            in_quote = not in_quote
        elif not in_quote:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
            elif ch in separators and depth == 0:
                parts.append(''.join(current).strip())
                current = []
                continue
        current.append(ch)
    parts.append(''.join(current).strip())
    return [p for p in parts if p]


# tells whether a line is a section heading, and which operand it starts
def heading_key(line):
    normalized = line.upper().replace(' ', '_')
    for key, prefix in HEADINGS:
        if normalized.startswith(prefix):
            return key
    return None


# turns the text of an input file into the phi dictionary
def parse_phi_text(text):
    # pdfs and word turn quotes curly, which would break the conditions later
    text = text.replace('\u2019', "'").replace('\u2018', "'")

    # collect the lines under each heading
    sections = {key: [] for key, _ in HEADINGS}
    current = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        key = heading_key(line)
        if key:
            current = key
        elif current is None:
            raise QueryError("Text found before the first heading: '%s'" % line)
        else:
            sections[current].append(line)

    try:
        n = int(' '.join(sections['n']))
    except ValueError:
        raise QueryError("NUMBER OF GROUPING VARIABLES(n) must be an integer")

    # one condition per grouping variable; a file may use lines, commas or semicolons
    sigma = []
    for line in sections['sigma']:
        sigma += split_top_level(line, ',;')

    phi = {
        'S': split_top_level(','.join(sections['S']), ','),
        'n': n,
        'V': split_top_level(','.join(sections['V']), ','),
        'F': split_top_level(','.join(sections['F']), ','),
        'sigma': sigma,
        'G': ' '.join(sections['G']).strip(),
        'W': ' '.join(sections['W']).strip(),
    }
    validate_phi(phi)
    return phi


# catches simple mistakes now, so the generated program never has to fail later
def validate_phi(phi):
    if not phi['S']:
        raise QueryError("SELECT ATTRIBUTE(S) is empty")
    if not phi['V']:
        raise QueryError("GROUPING ATTRIBUTES(V) is empty")
    if phi['n'] < 0:
        raise QueryError("n cannot be negative")
    for attr in phi['V']:
        if attr not in SALES_SCHEMA:
            raise QueryError("Grouping attribute '%s' is not a column of sales" % attr)
    if len(phi['sigma']) != phi['n']:
        raise QueryError("Expected %d condition(s) in SELECT CONDITION-VECT (one per "
                         "grouping variable) but found %d" % (phi['n'], len(phi['sigma'])))


def read_phi_file(path):
    with open(path, encoding='utf-8') as handle:
        return parse_phi_text(handle.read())


# asks for each operand, then builds the same text a file would contain,
# so the file parser is the only parser we need
def read_phi_interactive():
    print("Enter the phi operands (leave HAVING / WHERE empty if not needed).")
    lines = ['SELECT ATTRIBUTE(S):', input("S (comma-separated): "),
             'NUMBER OF GROUPING VARIABLES(n):']
    n_text = input("n (number of grouping variables): ")
    lines.append(n_text)
    lines += ['GROUPING ATTRIBUTES(V):', input("V (comma-separated): "),
              'F-VECT([F]):', input("F-VECT (comma-separated, e.g. 1_sum_quant): "),
              'SELECT CONDITION-VECT([sigma]):']
    try:
        count = int(n_text)
    except ValueError:
        raise QueryError("n must be an integer")
    for i in range(1, count + 1):
        lines.append(input("Condition for grouping variable %d: " % i))
    lines += ['HAVING_CONDITION(G):', input("HAVING condition: "),
              'WHERE_CONDITION(W):', input("WHERE condition on sales: ")]
    return parse_phi_text('\n'.join(lines))
