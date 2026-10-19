"""Retire the finished pipe diagnostic after its exact analysis/data push."""
from pathlib import Path
import gzip
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent))
from retire_eval_raw import pushed_extracts, helpers
from publication import locked, submit_locked
from runtime.measurement import table


def main():
    state_path = ROOT / '.build/wk-whole-kernel/pipe-refresh-current.json'
    state = json.loads(state_path.read_text())
    assert state['rc'] == 0
    if state.get('raw_retired'):
        return
    while True:
        try:
            checked = pushed_extracts(ROOT, HERE)
            break
        except AssertionError:
            print('Pipe diagnostic waits for exact pushed analysis/CSV', flush=True)
            time.sleep(30)
    records = [helpers.remove(Path(state[name]),
               'completed pipe diagnostic; exact analyses/key CSVs pushed; no active readers')
               for name in ['build', 'raw']]
    assert all(records)
    table(HERE, 'retirement', records)
    table(HERE, 'retirement-readback', [dict(
        pushed_analysis_and_CSVs=len(checked), new_compiler_calls=0,
        new_KVM_calls=0, raw_replay_now_available=0, canonical_assets_removed=0)])
    receipt = ROOT / '.build/wk-whole-kernel' / ('retired-' + Path(state['raw']).name + '.json.gz')
    receipt.write_bytes(gzip.compress(json.dumps(dict(records=records,
                         pushed_tables=sorted(checked))).encode(), mtime=0))
    with locked(ROOT) as phase:
        analysis = HERE / 'analysis.md'
        analysis.write_text(analysis.read_text() +
            f'\nAfter exact origin/main readback of all {len(checked)} analyses/key CSVs, '
            '[retirement](retirement.csv) removes the finished build, load objects, '
            'intermediate units and raw outputs. Committed per-function/subprogram '
            'tables and the actual first-stop extracts remain. Earlier raw replay '
            'is historical and is now unavailable; canonical inputs and the two '
            'full corpora remain. [Readback](retirement-readback.csv).\n')
        submit_locked(ROOT, phase, [analysis, HERE/'retirement.csv',
                      HERE/'retirement-readback.csv', Path(__file__)],
            note='WK removed pushed finished pipe build/raw, including load objects '
                 'and intermediate units: ' + str(sum(r['allocated_regular_file_path_bytes']
                 for r in records)) + ' allocated file-path bytes. Exact recursive '
                 'analysis/CSV push readback; canonical/two full corpora untouched.')
    state.update(raw_retired=True, phase='pipe diagnostic published; raw/scratch retired; receipt queued')
    state_path.write_text(json.dumps(state))
    print(json.dumps(records), flush=True)


if __name__ == '__main__':
    main()
