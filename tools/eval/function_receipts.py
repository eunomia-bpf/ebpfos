"""Observe TEST's existing function_check runs; add no test or product gate."""
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
from urllib.parse import quote
import time
import tempfile

import pytest

from tools.eval.function_table import ACTIVE, ROOT, git_state, refresh_after_receipt


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    if item.get_closest_marker('function_check') is None:
        yield
        return
    started = datetime.now(timezone.utc).isoformat()
    state = dict(producer='pytest:function_check', nodeid=item.nodeid, timestamp=started,
                 observations=[], phases=[], images=[])
    key = quote(item.nodeid, safe='[]_-')
    receipt = ROOT/'results/function-checks'/started.replace(':', '')/(key+'.json')
    journal = receipt.with_suffix('.jsonl')
    previous_journal = os.environ.get('EBPFOS_FUNCTION_EVENTS')
    try:
        journal.parent.mkdir(parents=True, exist_ok=True)
        os.environ['EBPFOS_FUNCTION_EVENTS'] = str(journal)
        state['event_journal'] = str(journal)
    except OSError:
        pass
    try:
        state['repository'] = git_state(ROOT)
    except Exception:
        state['repository'] = {}
    item._function_receipt = state
    token = ACTIVE.set(state)
    before = time.monotonic()
    try:
        yield
    finally:
        ACTIVE.reset(token)
        if previous_journal is None:
            os.environ.pop('EBPFOS_FUNCTION_EVENTS', None)
        else:
            os.environ['EBPFOS_FUNCTION_EVENTS'] = previous_journal
        try:
            finish(item, state, before)
        except Exception as error:
            # A broken report is diagnostic, not a new test failure condition.
            item.config.get_terminal_writer().line('function receipt reporting: '+str(error))


def finish(item, state, before):
    state['seconds'] = time.monotonic()-before
    state['repository_end'] = git_state(ROOT)
    phases = state['phases']
    failures = [phase for phase in phases if phase['outcome'] == 'failed']
    state['outcome'] = ('failed' if failures else 'skipped' if any(
        phase['outcome'] == 'skipped' for phase in phases) else
        'passed' if {phase['when'] for phase in phases} == {'setup', 'call', 'teardown'} else 'interrupted')
    state['first_failure'] = failures[0]['failure'] if failures else ''
    events = state['observations']
    journal = Path(state.get('event_journal', ''))
    if journal.is_file():
        for line in journal.read_text().splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    uses = sorted({event['input_use'] for event in events if 'input_use' in event})
    state['input_use'] = '+'.join(uses) if uses else 'unrecorded'
    state['images'] = [event for event in events if event['kind'] == 'guest']
    output = item.config.getoption('--guest-results', default=None)
    state['raw'] = str(output) if output else ''
    for image in state['images']:
        version = Path(image['raw'])/image['label']/'version.gz'
        if version.is_file():
            image['version'] = gzip.decompress(version.read_bytes()).decode(errors='replace').strip()
    key = quote(item.nodeid, safe='[]_-')
    receipt = ROOT/'results/function-checks'/state['timestamp'].replace(':', '')/(key+'.json')
    _atomic_path, _atomic_text = receipt, json.dumps(state, indent=2)+'\n'
    _atomic_path = Path(_atomic_path)
    _atomic_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
        _atomic_stream.write(_atomic_text)
    os.replace(_atomic_stream.name, _atomic_path)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    state = getattr(item, '_function_receipt', None)
    if state is not None:
        state['phases'].append(dict(when=report.when, outcome=report.outcome,
                                   seconds=report.duration,
                                   failure=str(report.longrepr) if report.failed else ''))


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_sessionfinish(session, exitstatus):
    yield  # JUnit and the other session writers finish before the one scan.
    # Workers retain their individual receipts. The controller aggregates
    # once after all workers finish, rather than scanning in every teardown.
    if not hasattr(getattr(session, 'config', None), 'workerinput'):
        refresh_after_receipt()
