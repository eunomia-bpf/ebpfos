"""The correctness runner must not pass a run whose arms did not both produce.

An arm that panics leaves no return code, and an arm a case never reached has
none either. Comparing two missing return codes makes an incomplete pair agree
trivially - the whole run then reports every case identical and exits 0 with
nothing measured (KOPS, 2026-11-14). These cases pin that down without booting
a guest.

Run: python3 -m pytest tests/ltp-arm-pairing/test_pairing.py
"""
import importlib.util
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[2] / 'experiments' / 'correctness' / 'ltp' / 'run.py'
KSELFTEST = RUNNER.parents[1] / 'kselftest' / 'run.py'


def runner(path=None):
    path = path or RUNNER
    spec = importlib.util.spec_from_file_location('ltp_run', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rows_for(collected, incomplete=None, names=('a',), arms=('native', 'aot'), path=None):
    """The comparison block of main(), lifted into a function by replaying its
    own statements against given arm results."""
    module = runner(path)
    text = (path or RUNNER).read_text()
    start = text.index('    both = {\'native\', \'aot\'} <= set(collected)')
    end = text.index('    if incomplete:\n        (out / \'incomplete.json\')')
    body = '\n'.join(line[4:] for line in text[start:end].splitlines())
    scope = dict(collected=collected, names=names, arms=list(arms))
    exec(compile(body, str(RUNNER), 'exec'), scope)
    return scope['rows'], scope['differences'], scope['unpaired'], module


def test_both_incomplete_is_not_agreement():
    """Both guests died: every rc is empty, and nothing may be called same."""
    collected = {'native': {'a': ('', [])}, 'aot': {'a': ('', [])}}
    rows, differences, unpaired, _ = rows_for(collected)
    assert rows[0]['compared'] is False, rows[0]
    assert rows[0]['same'] is False, rows[0]
    assert rows[0]['native_rc'] == 'absent' and rows[0]['aot_rc'] == 'absent', rows[0]
    assert not differences, differences
    assert len(unpaired) == 1 and unpaired[0]['missing'] == 'native+aot', unpaired


def test_one_incomplete_is_unpaired_not_different():
    """Native produced, aot did not: partial evidence kept, pair not compared."""
    collected = {'native': {'a': ('0', ['TPASS a'])}, 'aot': {'a': ('', [])}}
    rows, differences, unpaired, _ = rows_for(collected)
    assert rows[0]['native_rc'] == '0', rows[0]
    assert rows[0]['aot_rc'] == 'absent', rows[0]
    assert rows[0]['compared'] is False and rows[0]['same'] is False, rows[0]
    assert not differences, differences
    assert unpaired[0]['missing'] == 'aot', unpaired


def test_both_produced_and_equal_is_agreement():
    collected = {'native': {'a': ('0', ['TPASS a', 'TPASS b'])},
                 'aot': {'a': ('0', ['TPASS b', 'TPASS a'])}}
    rows, differences, unpaired, _ = rows_for(collected)
    assert rows[0]['compared'] is True and rows[0]['same'] is True, rows[0]
    assert not differences and not unpaired


def test_both_produced_and_differing_is_a_difference():
    collected = {'native': {'a': ('0', ['TPASS a'])}, 'aot': {'a': ('1', ['TFAIL a'])}}
    rows, differences, unpaired, _ = rows_for(collected)
    assert rows[0]['same'] is False and not unpaired
    assert differences and differences[0]['only_aot'] == 'TFAIL a', differences


# The kselftest runner compares the same way and carried the same defect.

def kst_rows_for(collected, names=('t',)):
    text = KSELFTEST.read_text()
    start = text.index('    rows, differences, unpaired = [], [], []')
    end = text.index("    for name, table in (('results.csv', rows)")
    body = '\n'.join(line[4:] for line in text[start:end].splitlines())
    scope = dict(collected=collected, names=names)
    exec(compile(body, str(KSELFTEST), 'exec'), scope)
    return scope['rows'], scope['differences'], scope['unpaired']


def test_kselftest_both_incomplete_is_not_agreement():
    collected = {'native': {'t': ('', [])}, 'aot': {'t': ('', [])}}
    rows, differences, unpaired = kst_rows_for(collected)
    assert rows[0]['compared'] is False and rows[0]['same'] is False, rows[0]
    assert not differences and unpaired[0]['missing'] == 'native+aot', unpaired


def test_kselftest_one_incomplete_is_unpaired():
    collected = {'native': {'t': ('0', ['ok'])}, 'aot': {'t': ('', [])}}
    rows, differences, unpaired = kst_rows_for(collected)
    assert rows[0]['native_rc'] == '0' and rows[0]['aot_rc'] == 'absent', rows[0]
    assert rows[0]['compared'] is False, rows[0]
    assert not differences and unpaired[0]['missing'] == 'aot', unpaired
