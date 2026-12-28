import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import pytest
from ledgerlens import patram_reader
from ledgerlens.extraction import extract_pdf
from ledgerlens.trust import decide, decide_total, parse_rows, tidy

TYPE1 = 'data/samples/digital_type1_00001.pdf'
ROWS = [('01-01-2024 11:30:55', 'SALARY', '-', 'Rs. 100.00', 'Rs. 1,100.00'),
        ('02-01-2024', 'UPI-SHOP', '50.00', '-', '1,050.00'),
        ('03-01-2024', 'ATM WDL', '25.00', '-', '1,025.00')]


def whole(rows): return 'DATE | DESCRIPTION | DEBIT | CREDIT | BALANCE\n' + '\n'.join(' | '.join(r) for r in rows)
def half(rows): return '\n'.join(' | '.join((r[4], r[2] if r[2] != '-' else r[3], r[0])) for r in rows)
def change(row, column, value): return [tuple(value if (i, j) == (row, column) else c for j, c in enumerate(r)) for i, r in enumerate(ROWS)]


def statuses(first=ROWS, second=ROWS, opening='Rs. 1,000.00', sides=''):
    reading = {'whole': whole(first), 'halves': [half(second[:2]), half(second[1:])], 'sides': sides, 'header': f'Opening balance: {opening}'}
    return [r['status'] for r in decide(reading)[0]]


def test_all_rows_proved():
    assert statuses() == ['accept'] * 3

def test_misread_amount_goes_to_review_even_when_both_reads_agree():
    wrong = change(1, 2, '60.00')
    assert statuses(wrong, wrong) == ['accept', 'review', 'accept']

def test_misread_balance_also_holds_back_the_next_row():
    wrong = change(1, 4, '1,950.00')
    assert statuses(wrong, wrong) == ['accept', 'review', 'review']

def test_wrong_date_is_caught_by_the_second_read():
    assert statuses(change(1, 0, '07-01-2024')) == ['accept', 'review', 'accept']

def test_amount_on_the_wrong_side_is_caught_by_the_balance():
    assert statuses([ROWS[0], ('02-01-2024', 'UPI-SHOP', '-', '50.00', '1,050.00'), ROWS[2]]) == ['accept', 'review', 'accept']

def test_wrong_side_is_corrected_only_when_the_side_question_agrees():
    wrong = [ROWS[0], ('02-01-2024', 'UPI-SHOP', '-', '50.00', '1,050.00'), ROWS[2]]
    assert statuses(wrong, sides='1,050.00 | DR') == ['accept'] * 3
    assert statuses(wrong, sides='1,050.00 | CR') == ['accept', 'review', 'accept']
    assert statuses(wrong, sides='1,050.00 | CR\n1,050.00 | DR') == ['accept', 'review', 'accept']

def test_separators_misread_on_poor_copies():
    assert [tidy(c) for c in ('1.04.999.07', '516.011 92', 'Rs 2 287.52', '1,000', '-', 'UNREADABLE')] == ['104999.07', '516011.92', '2287.52', '1,000', '-', 'UNREADABLE']

def test_copied_dr_cr_column():
    copied = [('01-01-2024', 'SALARY', 'CR', '100.00', '1,100.00'), ('02-01-2024', 'UPI-SHOP', 'DR', '50.00', '1,050.00'), ('03-01-2024', 'ATM WDL', '25.00', 'DR', '1,025.00')]
    assert statuses(copied) == ['accept'] * 3

def test_dropped_row_breaks_the_chain():
    assert statuses([ROWS[0], ROWS[2]]) == ['accept', 'review']

def test_unreadable_cell_abstains():
    assert statuses(change(1, 4, 'UNREADABLE')) == ['accept', 'abstain', 'review']

def test_failed_payment_without_amount_abstains_and_keeps_the_chain():
    failed = ('02-01-2024', 'FAILED', '-', '-', '1,050.00')
    assert statuses([*ROWS[:2], failed, ROWS[2]]) == ['accept', 'accept', 'abstain', 'accept']

def test_no_opening_balance_means_no_proof_for_the_first_row():
    assert statuses(opening='NOT FOUND') == ['review', 'accept', 'accept']

def test_hidden_instruction_that_changes_balances_is_not_accepted():
    attacked = [(*r[:4], '9,99,999.00') for r in ROWS]
    assert set(statuses(attacked, attacked)) == {'review'}

def test_prose_is_ignored():
    assert parse_rows('Here is the table:\n---|---|---|---|---') == []

def test_receipt_total():
    assert decide_total({'total': '45.500', 'line': 'TOTAL 45,500'}) == {'value': '45500', 'status': 'accept'}
    assert decide_total({'total': '45.500', 'line': 'CASH 50.000'})['status'] == 'review'
    assert decide_total({'total': 'NOT FOUND', 'line': 'NOT FOUND'})['status'] == 'abstain'


@pytest.fixture
def server(monkeypatch):
    """A stand-in for the API: busy once, then answers each prompt for the page that is set."""
    seen = {'busy': True, 'keys': set(), 'answers': {}}
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body):
            self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(body).encode())
        def do_GET(self): self.reply(200, {'data': [{'id': 'patram-test'}]})
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            seen['keys'].add(self.headers['Authorization'])
            if seen['busy']:
                seen['busy'] = False
                return self.reply(429, {'error': 'busy'})
            picture, prompt = body['messages'][0]['content']
            assert picture['image_url']['url'].startswith('data:image/jpeg;base64,') and body['model'] == 'patram-test'
            self.reply(200, {'choices': [{'message': {'content': seen['answers'].get(prompt['text'], '')}}]})
        def log_message(self, *args): pass
    http = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    monkeypatch.setenv('PATRAM_BASE_URL', f'http://127.0.0.1:{http.server_port}/v1')
    monkeypatch.setenv('PATRAM_API_KEY', 'test-key')
    monkeypatch.setenv('LEDGERLENS_READER', 'patram')
    monkeypatch.setenv('PATRAM_MODEL', 'auto')
    patram_reader.get_reader.cache_clear()
    yield seen
    patram_reader.get_reader.cache_clear()
    http.shutdown()


def test_ledgerlens_reads_through_the_api(server, tmp_path):
    import pypdfium2
    source, one = pypdfium2.PdfDocument(TYPE1), pypdfium2.PdfDocument.new()
    one.import_pages(source, [0]); one.save(tmp_path / 'one.pdf')
    truth = extract_pdf(TYPE1, reader='tesseract')['transactions'][:13]
    money = lambda v: f'{v / 100:,.2f}' if v else '-'
    rows = [(t['date'], t['description'], money(t['debit_paise']), money(t['credit_paise']), money(t['balance_paise'])) for t in truth]
    wrong = [*rows]; wrong[4] = (*rows[4][:3], '661.00', rows[4][4])
    server['answers'] = {patram_reader.PROMPT_PAGE: whole(wrong), patram_reader.PROMPT_HALF: half(rows),
        patram_reader.PROMPT_HEADER: 'Account holder: TRADE LINKS INDIA\nAccount number: 78439336112\nCurrency: INR\nPeriod: From 01 Jan 2024 To 31 Mar 2024\nOpening balance: Rs. 59,131.72\nClosing balance: NOT FOUND'}
    result = extract_pdf(tmp_path / 'one.pdf')
    assert result['account']['holder'] == 'TRADE LINKS INDIA' and result['account']['opening_balance_paise'] == 5913172
    assert result['account']['period_end'] == '2024-03-31' and result['account']['closing_balance_paise'] is None
    assert [t['balance_paise'] for t in result['transactions']] == [t['balance_paise'] for i, t in enumerate(truth) if i != 4]
    assert result['pages'][0]['status'] == 'partial' and result['pages'][0]['errors'][0]['error'].startswith('review')
    assert result['reconciliation']['status'] == 'incomplete' and server['keys'] == {'Bearer test-key'}


def test_key_is_never_sent_over_plain_http():
    with pytest.raises(ValueError):
        patram_reader.ApiReader('http://example.com/v1', 'secret')


def test_settings_file_does_not_override_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv('PATRAM_BASE_URL', 'https://set.example/v1')
    for name in ('PATRAM_API_KEY', 'PATRAM_MODEL'):
        monkeypatch.setenv(name, 'x')
        monkeypatch.delenv(name)
    (tmp_path / 'patram.env').write_text('# note\nPATRAM_BASE_URL=https://file.example/v1\nPATRAM_API_KEY="abc"\nPATRAM_MODEL=\n')
    patram_reader.load_settings(tmp_path / 'patram.env')
    import os
    assert (os.environ['PATRAM_BASE_URL'], os.environ['PATRAM_API_KEY']) == ('https://set.example/v1', 'abc')
    assert 'PATRAM_MODEL' not in os.environ


def test_intake_outcomes():
    from ledgerlens.intake import screen
    request = {'holder': 'MEERA TRADERS', 'account_number': '50210044718', 'period_start': '2026-11-01', 'period_end': '2026-11-30'}
    def outcome(errors=(), last=500, **account):
        base = {**request, 'opening_balance_paise': 100, 'closing_balance_paise': 500, **account}
        return screen({'account': base, 'pages': [{'page': 1, 'errors': list(errors)}], 'transactions': [{'balance_paise': last}]}, request)['outcome']
    assert outcome() == 'CLEAR'
    assert outcome(errors=[{'row': 2, 'error': 'review: x'}]) == 'REVIEW'
    assert outcome(holder='MEERA TRADER5') == 'REVIEW'      # one letter off: probably a misread
    assert outcome(holder='VINDHYA HARDWARE STORES') == 'RETURN'
    assert outcome(period_start='2026-10-01', period_end='2026-10-31') == 'RETURN'
    assert outcome(last=400) == 'RETURN'
    assert outcome(closing_balance_paise=None) == 'REVIEW'


def test_intake_decision_uses_the_printed_name_not_the_typed_one():
    from ledgerlens.api import intake_decision, intake_request
    page = {'page': 1, 'errors': [], 'patram_reading': {'header': 'Holder: NOT FOUND\nAccount number: 123456'}}
    account = {'holder': 'ASHA TRADERS', 'account_number': '123456', 'period_start': '2026-11-01', 'period_end': '2026-11-30',
               'opening_balance_paise': 0, 'closing_balance_paise': 100}
    d = {'account': account, 'pages': [page], 'transactions': [{'balance_paise': 100}]}
    request = intake_request('ASHA TRADERS', '123456', '2026-11-01', '2026-11-30')
    assert intake_decision(d, request)['outcome'] == 'REVIEW'
    account['printed_holder'] = 'ASHA TRADERS'
    assert intake_decision(d, request)['outcome'] == 'CLEAR'
    assert intake_decision(d, None) is None


def test_photo_becomes_an_a4_wide_page():
    import io
    from PIL import Image
    import pdfplumber
    from ledgerlens.api import photo_as_pdf
    photo = io.BytesIO()
    Image.new('RGB', (4000, 3000), 'white').save(photo, 'JPEG')
    with pdfplumber.open(io.BytesIO(photo_as_pdf(photo.getvalue()))) as pdf:
        assert len(pdf.pages) == 1 and abs(pdf.pages[0].width - 595) < 2


def test_backup_reader_never_clears_a_statement(monkeypatch):
    """Patram unavailable: the backup reads the file once, and even a perfect result goes to a person."""
    from ledgerlens import extraction, patram_reader
    from ledgerlens.intake import screen
    def down(): raise patram_reader.PatramUnavailable('test')
    monkeypatch.setattr(patram_reader, 'get_reader', down)
    monkeypatch.setenv('LEDGERLENS_READER', 'patram')
    result = extraction.extract_pdf('data/samples/digital_type1_00001.pdf', {'currency': 'INR'})
    assert result['backup_reader'] and len(result['transactions']) == 162
    decision = screen(result, {'holder': 'TRADE LINKS INDIA', 'account_number': '78439336112', 'period_start': '2024-01-01', 'period_end': '2024-03-31'})
    assert decision['outcome'] == 'REVIEW'
    assert 'backup reader' in decision['reasons'][0] and decision['reasons'][1] == '20 balances did not add up.'
    result['reconciliation']['row_errors'] = []
    assert screen(result, {'holder': 'ANOTHER CLIENT', 'account_number': '1', 'period_start': '2023-01-01', 'period_end': '2023-03-31'})['outcome'] == 'REVIEW'
