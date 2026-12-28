"""Statement intake at an accountant's office: may this client statement go into the books?

CLEAR   right client, right account, right months, every row proved, and the rows end at the closing balance
RETURN  the client sent something that cannot be used: wrong paper, wrong account, wrong months, or the end is missing
REVIEW  a person must look, because a row or a detail could not be proved, or Patram was unavailable
"""
from difflib import SequenceMatcher


def _close(a, b):
    return SequenceMatcher(None, a, b).ratio()


BACKUP = 'Patram was not available, so a backup reader read this statement once. Compare it with the original.'


def screen(result, request):
    """The decision and its reasons. A statement that the backup reader read is always for a person."""
    if not result.get('backup_reader'):
        return _screen(result, request)
    breaks = len(result['reconciliation']['row_errors'])
    reasons = [f'{breaks} balance{"" if breaks == 1 else "s"} did not add up.'] if breaks else []
    found = _screen(result, request)
    return {'outcome': 'REVIEW', 'reasons': [BACKUP] + reasons + (found['reasons'] if found['outcome'] != 'CLEAR' else [])}


def _screen(result, request):
    """result: extract_patram(...) output. request: holder, account_number, period_start, period_end (ISO dates)."""
    account, pages, rows = result['account'], result['pages'], result['transactions']
    plain = lambda v: ''.join(c for c in str(v or '').upper() if c.isalnum())
    back, look = [], []
    if not rows and not any(account.get(k) for k in ('account_number', 'opening_balance_paise', 'closing_balance_paise')):
        # Only when Patram looked for the details and said they are not there; no answer at all proves nothing.
        said = 'not found' in (pages[0].get('patram_reading', {}).get('header') or '').lower() if pages else False
        return {'outcome': 'RETURN', 'reasons': ['This is not a bank statement.']} if said else {'outcome': 'REVIEW', 'reasons': ['The pages could not be read.']}
    for key, name, limit in (('holder', 'Account holder', .8), ('account_number', 'Account number', .8)):
        found, wanted = plain(account.get(key)), plain(request[key])
        if not found:
            look.append(f'{name} could not be read.')
        elif found != wanted:
            # Nearly the same is more likely a misread than another client, so a person compares it.
            (look if _close(found, wanted) >= limit else back).append(f'{name} is {account[key]}, expected {request[key]}.')
    start, end = account.get('period_start'), account.get('period_end')
    if not start or not end:
        look.append('Statement period could not be read.')
    elif start > request['period_start'] or end < request['period_end']:
        back.append(f'Statement covers {start} to {end}, needed {request["period_start"]} to {request["period_end"]}.')
    for page in pages:
        for error in page['errors']:
            text = f'row {error["row"]}: {error["error"]}' if isinstance(error, dict) else error
            look.append(f'Page {page["page"]}, {text}.')
    closing = account.get('closing_balance_paise')
    if closing is None or account.get('opening_balance_paise') is None:
        look.append('Opening or closing balance could not be read.')
    elif not look and rows and rows[-1]['balance_paise'] != closing:
        back.append('Every row adds up, but the last one does not reach the closing balance. The end of the statement is missing.')
    return {'outcome': 'RETURN' if back else 'REVIEW' if look else 'CLEAR', 'reasons': back + look or ['Everything matches and every row is proved.']}
