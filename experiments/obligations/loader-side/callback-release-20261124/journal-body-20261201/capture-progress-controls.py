"""Control completed-read journaling and operation-read priority with mocks."""
import csv
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from runtime.measure import host_contention


def main():
    results = []
    for interrupted in (False, True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); fixture = root/'guest'; fixture.mkdir()
            output = root/'capture'; calls = []
            def guest_path(value):
                p = Path(value)
                return fixture/p.relative_to('/') if p.is_absolute() and not p.is_relative_to(root) else p
            def run(command, **options):
                calls.append(command)
                if command[-2:] == ['prog','show']:
                    value = [dict(id=1,name='synthetic',map_ids=[7])]
                elif command[-2:] == ['map','show']:
                    value = [dict(id=7,type='array'),dict(id=9,type='operations'),dict(id=10,type='operations')]
                else:
                    value = []
                if command[2:4] == ['map','dump']:
                    assert (output/'live/operations/9.json').is_file()
                    assert (output/'live/operations/10.json').is_file()
                    with (output/'capture-index.csv').open() as stream:
                        completed = list(csv.DictReader(stream))
                    assert {r['file'] for r in completed} >= {'live/operations/9.json','live/operations/10.json'}
                    if interrupted:
                        raise RuntimeError('synthetic bulk-read interruption')
                return SimpleNamespace(stdout=json.dumps(value).encode(),stderr=b'',returncode=0)
            error = None
            with patch.object(host_contention,'Path',side_effect=guest_path), \
                    patch.object(host_contention.subprocess,'run',side_effect=run):
                try:
                    host_contention.guest_loader_capture(output,'live','fixture-bpftool')
                except RuntimeError as failure:
                    error = str(failure)
            assert bool(error) == interrupted
            with (output/'capture-index.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            assert len(rows) == len({r['file'] for r in rows})
            assert all(int(r['capture_pid']) == os.getpid() for r in rows)
            assert sum('/operations/' in r['file'] and r['rc']=='0' for r in rows) == 2
            assert (output/'live/links.end.json').exists() == (not interrupted)
            results.append(dict(synthetic=True, interrupted=interrupted, expected_error=error,
                operation_reads_completed_before_bulk=True, retained_index_records=len(rows),
                completed_index=rows, no_duplicate_index_rows=True, capture_pid_recorded=True))
    out = Path(__file__).resolve().parent/'operations-values-2544'
    out.mkdir(exist_ok=True)
    (out/'capture-progress-controls.json').write_text(json.dumps(dict(
        results=results, passed=True, actual_guest=False, external_commands_executed=False,
        scope='Synthetic exception control, not an OOM reproduction or runtime map-value observation'),indent=2)+'\n')
    print(json.dumps(dict(controls=len(results),passed=True)))


if __name__ == '__main__':
    main()
