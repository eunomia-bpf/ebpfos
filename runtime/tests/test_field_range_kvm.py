"""Check field reads and distinguish member bounds from declaration metadata."""
import errno
from pathlib import Path

import pytest

from runtime.tests.fixtures.safety_policy import (
    build_driver, check_readonly_execution, load_objects, profile_inputs,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_field_range_rule(request, tmp_path):
    image, output, build = profile_inputs(request, 'field-range')
    driver, includes = build_driver(tmp_path, build)
    files = {'driver': driver}
    names = [f'case-{i}' for i in range(14)]
    for case, name in enumerate(names):
        obj = tmp_path / f'{name}.o'
        build(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}',
               *includes, '-c', ROOT / 'runtime/measure/field_range.bpf.c', '-o', obj])
        files[obj.name] = obj

    # field:umax describes reads. It no longer rejects writes to private objects.
    # The safe member boundary and both policies' helper checks still apply.
    refusals = {
        'safe': {1: 'access outside verified object', 4: 'access beyond the end of member limit',
                 6: 'R1 type=ptr_ expected='},
        'livepatch': {1: 'invalid variable offset', 6: 'R1 type=ptr_ expected='},
    }
    profiles = load_objects(tmp_path, image, output, files, names, 'loads', component=False)
    for policy, records in profiles.items():
        for case, name in enumerate(names):
            row, log = records[name]
            detail = (policy, row, log[-800:])
            if reason := refusals[policy].get(case):
                assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                assert reason in log, detail
            else:
                assert row['loaded'] == '1' and row['error'] == '0', detail

    # Only the original five positive controls may run, regardless of load verdict.
    results = {'case-0': 7, 'case-7': 7, 'case-8': range(8), 'case-11': 0, 'case-13': 7}
    check_readonly_execution(tmp_path, output, image, files, results)
