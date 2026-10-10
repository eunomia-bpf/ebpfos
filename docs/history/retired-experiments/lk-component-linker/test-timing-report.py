#!/usr/bin/env python3
"""Ensure noisy timings remain visible and cannot select an invalid placement."""
import importlib.util
import json
from pathlib import Path
import tempfile

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


report, placement = load('timing-report'), load('placement')
raw = '''LK_CLOCKSOURCE phase=initial position=before source=kvm-clock
LK_TIME_RANGE phase=initial owner=caller target=member cpu=1 begin=0 end=3 capacity=3
LK_TIME_SAMPLE phase=initial owner=caller target=member cpu=1 index=0 elapsed_ns=100 control_ns=50
LK_TIME_SAMPLE phase=initial owner=caller target=member cpu=1 index=1 elapsed_ns=5000 control_ns=70
LK_TIME_SAMPLE phase=initial owner=caller target=member cpu=1 index=2 elapsed_ns=20 control_ns=50
LK_CLOCKSOURCE phase=initial position=after source=kvm-clock
LK_TIMED_WORKLOAD phase=initial commands=3 cpu=1 tracing=0 observers=0 output_equal=1 fallbacks=0 native_imports=0
LK_GUEST_RC=0
'''
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    console = root / 'console.log'
    console.write_text(raw)
    summary, samples = report.summarize(console)
    assert len(samples) == 3 and summary['stable_clock_recorded']
    assert summary['owners'][0]['negative_corrected_samples'] == 1
    assert summary['owners'][0]['corrected_ns']['min'] == -30
    assert summary['owners'][0]['corrected_ns']['max'] == 4930
    console.write_text(raw.replace('index=2 elapsed_ns=20', 'index=1 elapsed_ns=20'))
    try:
        report.summarize(console)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate raw sample accepted')
    console.write_text(raw.replace('position=after source=kvm-clock', 'position=after source=acpi_pm'))
    unstable, _ = report.summarize(console)
    assert not unstable['stable_clock_recorded']
    copy, dynamic = root / 'copy', root / 'dynamic'
    for path in (copy, dynamic):
        path.mkdir()
        (path / 'timing-summary.json').write_text(json.dumps(summary))
        (path / 'summary.json').write_text(json.dumps({'source_jit_copies': []}))
        (path / 'image.sha256').write_text('same-image image\n')
    changed = json.loads(json.dumps(summary))
    changed['owners'][0]['corrected_ns']['median'] += 1000
    (dynamic / 'timing-summary.json').write_text(json.dumps(changed))
    assert placement.compare(copy, dynamic, 'member')['placement'] == 'per_entry_copy'
    for invalid in ('clock', 'image'):
        (dynamic / 'timing-summary.json').write_text(json.dumps(unstable if invalid == 'clock' else changed))
        (dynamic / 'image.sha256').write_text('different-image image\n' if invalid == 'image' else 'same-image image\n')
        try:
            placement.compare(copy, dynamic, 'member')
        except ValueError:
            pass
        else:
            raise AssertionError(f'{invalid} mismatch selected a placement')
print('LK_TIMING_REPORT_HOST_PASS negative/outlier retention, duplicate sample refusal, clock/image comparison')
