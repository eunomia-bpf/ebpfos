"""Observe TEST's existing function_check runs; add no test or product gate."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import time

import pytest

from tools.eval.function_table import ACTIVE, ROOT, atomic, git_state, refresh_after_receipt


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    if item.get_closest_marker('function_check') is None:
        yield
        return
    started = datetime.now(timezone.utc).isoformat()
    state = dict(producer='pytest:function_check', nodeid=item.nodeid, timestamp=started,
                 observations=[], phases=[], images=[])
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
        try:
            finish(item, state, before)
            refresh_after_receipt()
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
        'passed' if any(phase['when'] == 'call' for phase in phases) else 'interrupted')
    state['first_failure'] = failures[0]['failure'] if failures else ''
    events = state['observations']
    uses = sorted({event['input_use'] for event in events if 'input_use' in event})
    state['input_use'] = '+'.join(uses) if uses else 'unrecorded'
    state['images'] = [event for event in events if event['kind'] == 'guest']
    output = item.config.getoption('--guest-results', default=None)
    state['raw'] = str(output) if output else ''
    for image in state['images']:
        version = Path(image['raw'])/image['label']/'version.gz'
        if version.is_file():
            image['version'] = gzip.decompress(version.read_bytes()).decode(errors='replace').strip()
    key = hashlib.sha256(item.nodeid.encode()).hexdigest()[:16]
    receipt = ROOT/'results/function-checks'/state['timestamp'].replace(':', '')/(key+'.json')
    atomic(receipt, json.dumps(state, indent=2)+'\n')


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    state = getattr(item, '_function_receipt', None)
    if state is not None:
        state['phases'].append(dict(when=report.when, outcome=report.outcome,
                                   seconds=report.duration,
                                   failure=str(report.longrepr) if report.failed else ''))
