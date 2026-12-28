"""Turn two Patram reads of a statement page into accept / review / abstain, one status per transaction row.

The description is read once and is not proved by either check.

accept   both reads give the same date, amount and balance, AND previous balance + credit - debit = balance
review   the row was read, but one of those two proofs is missing
abstain  a needed cell is missing or unreadable, so no value is offered
"""
import re
from ledgerlens.currency import amount_minor
from ledgerlens.extraction import _row_transaction

PAGE = ('date', 'description', 'debit', 'credit', 'balance')     # order of the cells in the first read
HALF = ('balance', 'credit', 'debit', 'date')                    # and in the second
CELL = re.compile(r'\d|unreadable', re.I)


def parse_rows(text, columns=PAGE, currency='INR'):
    """One line per row, cells separated by |. A line that is not a valid row is kept, with its reason."""
    rows = []
    for line in (text or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 2 or not CELL.search(line):
            continue
        row = {'raw': line.strip(), 'values': None, 'problem': None, 'balance': None, 'transaction': None}
        if len(cells) != len(columns):
            row['problem'] = f'expected {len(columns)} cells, got {len(cells)}'
        else:
            index = {name: i for i, name in enumerate(columns)}
            if 'description' not in index:
                index['description'] = len(cells)
                cells.append('not read')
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


def parse_amount(text, currency='INR'):
    try:
        return amount_minor((text or '').strip(), currency)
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
    # The lower half has no column headings, so Patram can put an amount on the wrong side there.
    # Only the balance can prove the side; the second read confirms the date, the amount and the balance.
    key = lambda v: (v[0], v[1] + v[2], v[3])
    second = {key(r['values']) for half in reading['halves'] for r in parse_rows(half, HALF, currency) if r['values']}
    result = []
    for row in parse_rows(reading['whole'], PAGE, currency):
        v = row['values']
        if v is None:
            row.update(status='abstain', agrees=False, balances=False, reason=row['problem'])
            # A failed payment changes nothing, so its printed balance still anchors the next row.
            previous_balance = row['balance']
        else:
            agrees = key(v) in second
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
