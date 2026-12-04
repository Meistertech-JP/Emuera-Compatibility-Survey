"""Check each saved live-clock value against its own run's local civil-time interval."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re


CLOCK_TAGS = ('TIME1', 'TIME2', 'TIMES1', 'TIMES2', 'MS1', 'MS2', 'SEC1', 'SEC2')
FORM = {
    'TIME': (r'[0-9]{17}', '%Y%m%d%H%M%S%f', 1000),
    'TIMES': (r'[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}', '%Y/%m/%d %H:%M:%S', 1),
    'MS': (r'[0-9]+', None, 1000),
    'SEC': (r'[0-9]+', None, 1),
}


def quantity(value, units):
    delta = value.replace(tzinfo=None) - datetime.min
    return ((delta.days * 86400 + delta.seconds) * units
            + delta.microseconds * units // 1_000_000)


def checked_value(text, kind, window):
    pattern, date_format, units = FORM[kind]
    if not re.fullmatch(pattern, text):
        raise ValueError(f'Unexpected {kind} clock format')
    actual = quantity(datetime.strptime(text, date_format), units) if date_format else int(text)
    lo, hi = (quantity(datetime.fromisoformat(v), units) for v in window)
    if not lo <= actual <= hi:
        raise ValueError(f'{kind} outside its recorded local interval')
    return dict(value=text, units_per_second=units, lower=lo, upper=hi, measured=actual)


def compare_log(raw, route, window):
    text = raw.decode('utf-16').replace('\r\n', '\n')
    if route == 'CLOCKLIVE199':
        rows = re.findall(r'^(TIME[12]|TIMES[12]|MS[12]|SEC[12])=(.+)$', text, re.M)
        if len(rows) != 8 or set(dict(rows)) != set(CLOCK_TAGS) or 'CASE199_DONE' not in text.splitlines():
            raise ValueError('Missing clock fields or completion marker')
        values = {field: checked_value(v, field.rstrip('12'), window) for field, v in rows}
        contracts = {k: 'local-civil-time: ' + k.rstrip('12') for k in sorted(CLOCK_TAGS)}
    elif route == 'P37':
        a, = re.findall(r'^([0-9]{17}),0,0,0,0,0,0$', text, re.M)
        b, = re.findall(r'^([0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}),$', text, re.M)
        values = {'RESULT:0': checked_value(a, 'TIME', window),
                  'RESULTS:0': checked_value(b, 'TIMES', window)}
        contracts = {'RESULT:0': 'local-civil-time: TIME', 'RESULTS:0': 'local-civil-time: TIMES',
                     'RESULT:1..6': [0]*6, 'RESULTS:1': ''}
    else:
        raise ValueError('Unknown observation route')
    return values, contracts


def main():
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    total = 0
    for receipt in sorted(here.glob('*/*.json')):
        doc = json.loads(receipt.read_bytes())
        ref = doc['raw']
        path = (root / ref['path']).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Evidence reference escapes the Survey')
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != ref['sha256']:
            raise ValueError(f'Recorded log hash differs: {receipt.name}')
        texts, invariants = compare_log(raw, doc['route'], doc['local_start_and_end'])
        if (texts, invariants) != (doc['values_inside_window'], doc['contract']):
            raise ValueError(f'Record does not match raw observation: {receipt.name}')
        total += 1
    if total != 11:
        raise ValueError(f'Expected 11 saved result rows, read {total}')
    print(f'{total} independently bound live-clock receipts verified')


if __name__ == '__main__':
    main()
