"""Publish and share closed compiler inputs while a frozen full run continues."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from cache_input_links import link_inputs, terminal_rows

ROOT = Path(__file__).resolve().parents[2]


def packed(path, data):
    path.write_bytes(gzip.compress(json.dumps(data, sort_keys=True).encode(), mtime=0))


def selection(run):
    records = []; ids = []
    for row in terminal_rows(run):
        paths = []
        for folder, suffix in [('units', '.bc.gz'), ('objects', '.o.gz')]:
            path = run/folder/(str(row['id'])+suffix)
            if path.is_symlink():
                continue
            stat = path.stat()
            paths.append(dict(path=str(path), size=stat.st_size, mtime_ns=stat.st_mtime_ns,
                              allocated_bytes=stat.st_blocks*512))
        if paths:
            ids.append(row['id']); records.extend(paths)
    return dict(run=str(run), ids=ids, paths=records, terminal_rows=len(ids),
                selected_paths=len(records), captured_allocated_bytes=sum(p['allocated_bytes'] for p in records))


def publish(raw, selected, outcome=None):
    history = ROOT/'docs/history/wk-runs'
    history.mkdir(parents=True, exist_ok=True)
    output = io.StringIO(); writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['scope', 'metric', 'value', 'raw_source'])
    for name in ['run', 'terminal_rows', 'selected_paths', 'captured_allocated_bytes']:
        writer.writerow(['immutable selection', name, selected[name], 'selection.json.gz'])
    for name, value in (outcome or {}).items():
        writer.writerow(['sharing outcome', name, value, 'outcome.json.gz'])
    text = (f'# Terminal input sharing for {Path(selected["run"]).name}\n\n'
            f'Raw: `results/{raw.name}/`. [CSV extract]({raw.name}.csv).\n\n'
            f'{selected["terminal_rows"]} completed emitted rows provide {selected["selected_paths"]} '
            f'closed inputs, with {selected["captured_allocated_bytes"]} captured allocated bytes. '
            'The terminal-row publication boundary precedes selection; unfinished inputs remain separate. '
            'Only the selected inputs may share equal existing compressed P9 blobs after this inventory is pushed. '
            'Canonical IR/BTF/images remain in place; the full controller and its live cache lease continue.\n\n')
    if outcome:
        text += ('Sharing outcome: '+json.dumps(outcome, sort_keys=True)+'. '
                 'Every linked input passes decoded content-address readback. The saved helper allocation counter '
                 'and captured-minus-retained snapshot are separate observations; shared-volume change is not '
                 'attributed solely to this operation.\n\n')
    else:
        text += 'Sharing is pending; retain all raw until the outcome is published.\n\n'
    text += ('This storage operation adds no compiler, KVM or verifier call and claims no admission or closure gain. '
             'After the outcome analysis and CSV are pushed, unused retention readbacks retire; consumed input paths remain.\n')
    paths = []
    for suffix, body in [('md', text), ('csv', output.getvalue())]:
        path = history/(raw.name+'.'+suffix); path.write_text(body)
        paths.append(str(path.relative_to(ROOT)))
    def git(*args):
        for attempt in range(3):
            while (ROOT/'.git/index.lock').exists():
                time.sleep(1)
            result = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout
            if 'index.lock' not in result.stderr and 'cannot lock ref' not in result.stderr:
                break
            time.sleep(1)
        raise RuntimeError('retention publication failed: '+result.stdout+result.stderr)
    git('add', '--', *paths)
    git('diff', '--cached', '--check', '--', *paths)
    git('commit', '--only', '-m', 'WK: publish terminal input retention evidence', '--', *paths)
    git('push', 'origin', 'HEAD:main')
    for path in paths:
        assert subprocess.check_output(['git', 'show', 'origin/main:'+path], cwd=ROOT) == (ROOT/path).read_bytes()


def share(run, raw):
    selected = selection(run)
    if not selected['selected_paths']:
        return None
    raw.mkdir()
    packed(raw/'selection.json.gz', selected)
    publish(raw, selected)
    current = {row['id'] for row in terminal_rows(run)}
    assert set(selected['ids']) <= current
    for record in selected['paths']:
        path = Path(record['path'])
        if path.is_symlink():  # The joined full-run checkpoint may have shared it.
            continue
        stat = path.stat()
        assert (stat.st_size, stat.st_mtime_ns) == (record['size'], record['mtime_ns'])
    outcome = link_inputs(run, selected['ids'])
    # Preserve actual counters even if a subsequent readback or publication fails.
    packed(raw/'operation.json.gz', outcome)
    verified = 0
    for record in selected['paths']:
        path = Path(record['path'])
        if path.is_symlink():
            blob = path.resolve()
            assert hashlib.sha256(gzip.decompress(blob.read_bytes())).hexdigest() == blob.name[:-3]
            verified += 1
    disk = os.statvfs(ROOT)
    outcome.update(decoded_readbacks=verified, captured_minus_retained_bytes=
                   selected['captured_allocated_bytes']-sum(Path(p['path']).lstat().st_blocks*512 for p in selected['paths']),
                   disk_percent=100*(disk.f_blocks-disk.f_bfree)/disk.f_blocks, kvm_calls=0)
    packed(raw/'outcome.json.gz', outcome)
    publish(raw, selected, outcome)
    shutil.rmtree(raw)
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--controller-pid', type=int, required=True)
    args = parser.parse_args(); run = args.run.resolve()
    while Path('/proc', str(args.controller_pid)).exists() and not (run/'whole-run-audit.json.gz').exists():
        disk = os.statvfs(ROOT)
        if 100*(disk.f_blocks-disk.f_bfree)/disk.f_blocks >= 84:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            outcome = share(run, ROOT/'results'/('wk-input-retention-'+stamp))
            if outcome:
                print(json.dumps(outcome, sort_keys=True), flush=True)
        time.sleep(30)


if __name__ == '__main__':
    main()
