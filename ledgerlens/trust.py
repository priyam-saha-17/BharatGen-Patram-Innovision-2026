"""Turn Patram's reads of a statement page into accept / review / abstain, one status per transaction row.

The description is read once and is not proved by either check.

accept   both reads give the same date, amount and balance, AND previous balance + credit - debit = balance
         If read one has the amount on the wrong side, it is moved only when a separate Dr/Cr question and the balance agree.
review   the row was read, but one of those two proofs is missing
abstain  a needed cell is missing or unreadable, so no value is offered
"""
import re
from ledgerlens.currency import amount_minor
from ledgerlens.extraction import _row_transaction, date_iso

PAGE = ('date', 'description', 'debit', 'credit', 'balance')     # order of the cells in the first read
DAY = re.compile(r'\d{4}[/-]\d{2}[/-]\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}')
SEPARATED = re.compile(r'(?:Rs\.?|₹|INR)?\s*(-?)(\d{1,3}(?:[., ]\d{2,3})*)[., ](\d{2})', re.I)
CELL = re.compile(r'\d|unreadable', re.I)


def tidy(cell):
    """On poor copies a comma can be read as a dot or a space: 1.04.999 07 is 104999.07. Other cells stay as they are."""
    m = SEPARATED.fullmatch(cell.strip())
    return f"{m[1]}{re.sub('[^0-9]', '', m[2])}.{m[3]}" if m else cell


def parse_rows(text, currency='INR'):
    """One line per row, cells separated by |. A line that is not a valid row is kept, with its reason."""
    rows = []
    for line in (text or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 2 or not CELL.search(line):
            continue
        row = {'raw': line.strip(), 'values': None, 'problem': None, 'balance': None, 'transaction': None}
        if len(cells) != len(PAGE):
            row['problem'] = f'expected {len(PAGE)} cells, got {len(cells)}'
        else:
            index = {name: i for i, name in enumerate(PAGE)}
            # On a statement with a Dr/Cr column Patram sometimes copies DR or CR and the amount next to it.
            side = next((c.upper() for c in cells[2:4] if c.upper() in ('DR', 'CR')), None)
            if side:
                amount = next((c for c in cells[2:4] if c.upper() not in ('DR', 'CR')), '')
                cells[2:4] = [amount, '-'] if side == 'DR' else ['-', amount]
            cells[2:5] = map(tidy, cells[2:5])
            try:
                row['balance'] = amount_minor(cells[index['balance']], currency)
            except ValueError:
                pass
            try:
                t = row['transaction'] = _row_transaction(cells, index, {'currency': currency})
                row['values'] = (t['date'], t['debit_paise'], t['credit_paise'], t['balance_paise'])
            except ValueError as e:
                row['problem'] = str(e)
        rows.append(row)
    return rows


def parse_second(text, currency='INR'):
    """(date, amount, balance) of every complete line in the second read."""
    found = set()
    for line in (text or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        amount = parse_amount(cells[1], currency) if len(cells) == 3 else None
        balance = parse_amount(cells[0], currency) if len(cells) == 3 else None
        day = DAY.search(cells[-1])
        if amount is not None and balance is not None and day:
            try:
                found.add((date_iso(day[0]), amount, balance))
            except ValueError:
                pass
    return found


def parse_sides(text, currency='INR'):
    """Balance -> DR or CR from the third question. A balance that was given both sides is left out."""
    sides = {}
    for line in (text or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 2 and cells[1].upper() in ('DR', 'CR'):
            sides.setdefault(parse_amount(cells[0], currency), set()).add(cells[1].upper())
    return {balance: side.pop() for balance, side in sides.items() if len(side) == 1 and balance is not None}


def parse_amount(text, currency='INR'):
    try:
        return amount_minor(tidy(text or '').strip(), currency)
    except ValueError:
        return None


def header(reading):
    """Printed account details as label/value pairs; details that Patram did not find are left out."""
    pairs = [line.split(':', 1) for line in (reading.get('header') or '').splitlines() if ':' in line]
    return {k.strip(' *-').lower(): v.strip(' *') for k, v in pairs if v.strip(' *') and 'not found' not in v.lower()}


def decide(reading, previous_balance=None, currency='INR'):
    """reading: {'whole': str, 'halves': [str, str], 'header': str | None}. Returns the rows and the last balance read."""
    if reading.get('header') is not None:
        previous_balance = parse_amount(header(reading).get('opening balance'), currency)
    # The second read leaves out the side of the amount: the lower half has no column headings to tell it from,
    # and only the balance can prove it.
    second = set().union(*(parse_second(half, currency) for half in reading['halves']))
    sides = parse_sides(reading.get('sides'), currency)
    result = []
    for row in parse_rows(reading['whole'], currency):
        v = row['first_read'] = row['values']
        if v and previous_balance is not None and previous_balance - v[1] + v[2] != v[3] == previous_balance + v[1] - v[2] \
                and sides.get(v[3]) == ('CR' if v[1] else 'DR'):
            # The first read put the amount on the wrong side: the third question and the balance both say so.
            v = row['values'] = (v[0], v[2], v[1], v[3])
            t = row['transaction']
            for a, b in (('debit_paise', 'credit_paise'), ('debit_minor', 'credit_minor')):
                t[a], t[b] = t[b], t[a]
        if v is None:
            row.update(status='abstain', agrees=False, balances=False, reason=row['problem'])
            # A failed payment changes nothing, so its printed balance still anchors the next row.
            previous_balance = row['balance']
        else:
            agrees = (v[0], v[1] + v[2], v[3]) in second
            balances = previous_balance is not None and previous_balance - v[1] + v[2] == v[3]
            why = []
            if not agrees:
                why.append('the second read did not give the same row')
            if previous_balance is None:
                why.append('no earlier balance to check against')
            elif not balances:
                why.append('previous balance and amount do not lead to this balance')
            row.update(status='accept' if agrees and balances else 'review', agrees=agrees, balances=balances,
                       reason='; '.join(why) or 'both reads agree and the balance adds up')
            previous_balance = v[3]
        result.append(row)
    return result, previous_balance


def whole_number(text):
    """Digits of the last amount in a receipt answer; receipts in CORD have no decimal places."""
    found = re.findall(r'\d[\d.,]*', text or '')
    return re.sub(r'\D', '', re.sub(r'[.,]00$', '', found[-1].rstrip('.,'))) if found else None


def decide_total(reading):
    value, line = whole_number(reading['total']), whole_number(reading['line'])
    if not value:
        return {'value': None, 'status': 'abstain'}
    return {'value': value, 'status': 'accept' if value == line else 'review'}
