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


PUBLICATION_INTERVAL = 15 * 60


def commit_publication(paths):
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
    changed = subprocess.run(['git', 'diff', '--cached', '--quiet', '--', *paths], cwd=ROOT)
    if changed.returncode == 1:
        git('commit', '--only', '-m', 'WK: publish terminal input retention evidence', '--', *paths)
    elif changed.returncode != 0:
        raise RuntimeError('retention staged comparison failed')
    # A failed push can leave this exact phase committed locally. Retry that
    # push without manufacturing a second commit or discarding phase raw.
    git('push', 'origin', 'HEAD:main')
    for path in paths:
        assert subprocess.check_output(['git', 'show', 'origin/main:'+path], cwd=ROOT) == (ROOT/path).read_bytes()


def publish_phase(raw):
    """One analysis/extract and one commit cover every readback in the phase."""
    records = []
    for step in sorted((raw/'steps').iterdir()):
        selected = json.loads(gzip.decompress((step/'selection.json.gz').read_bytes()))
        outcome_path = step/'outcome.json.gz'
        if not outcome_path.exists():
            raise RuntimeError('unfinished retention readback: '+str(step))
        outcome = json.loads(gzip.decompress(outcome_path.read_bytes()))
        records.append((step, selected, outcome))
    unique = {p['path'] for _, selected, _ in records for p in selected['paths']}
    totals = {key: sum(outcome[key] for _, _, outcome in records)
              for key in ['linked', 'already_linked', 'missing_blob', 'invalid_blob',
                          'released_bytes', 'decoded_readbacks', 'kvm_calls']}
    totals.update(steps=len(records), unique_inputs=len(unique))
    output = io.StringIO(); writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['phase', 'metric', 'value', 'raw_source'])
    for key, value in totals.items(): writer.writerow(['total', key, value, 'steps/'])
    for step, selected, outcome in records:
        for key in ['terminal_rows', 'selected_paths', 'captured_allocated_bytes']:
            writer.writerow([step.name, key, selected[key], f'steps/{step.name}/selection.json.gz'])
        for key, value in outcome.items():
            writer.writerow([step.name, key, value, f'steps/{step.name}/outcome.json.gz'])
    csv_body = output.getvalue()
    if len(csv_body.encode()) > 1_000_000:
        raise RuntimeError('retention phase CSV exceeds 1 MB')
    meta = json.loads(gzip.decompress((raw/'phase.json.gz').read_bytes()))
    text = (f'# Batched terminal input retention for {Path(meta["run"]).name}\n\n'
            f'Raw: `results/{raw.name}/`. [CSV extract]({raw.name}.csv).\n\n'
            f'{len(records)} readbacks cover {len(unique)} distinct input paths. '
            f'Operation totals: {json.dumps(totals, sort_keys=True)}. '
            'Each step retains its selection, actual helper counter and decoded readback. '
            'Repeated attempts at unavailable blobs are included in operation totals. '
            'Captured-minus-retained allocation and shared-volume usage are separate snapshots; '
            'volume changes are not attributed solely to these operations.\n\n'
            'Closed compiler outputs share equal, validated compressed P9 blobs; their consumed '
            'paths and decoded bytes remain available throughout the phase under the live cache lease. '
            'The phase accumulates readbacks while the full batch continues, then publishes one commit, '
            'with retention publications at least 15 minutes apart. Unused phase raw is deleted only '
            'after its analysis and CSV are pushed and read back. Canonical IR/BTF/images remain in '
            'place. No compiler, KVM, verifier, admission or closure result is added by retention.\n')
    history = ROOT/'docs/history/wk-runs'; history.mkdir(parents=True, exist_ok=True)
    paths = []
    for suffix, body in [('md', text), ('csv', csv_body)]:
        path = history/(raw.name+'.'+suffix); path.write_text(body)
        paths.append(str(path.relative_to(ROOT)))
    commit_publication(paths)


def last_publication():
    """Persist cooldown across restarts, including the former publisher's commits."""
    result = subprocess.run(['git', 'log', '-1', '--format=%ct', '--',
                             'docs/history/wk-runs/wk-input-retention-*'],
                            cwd=ROOT, capture_output=True, text=True, check=True)
    marker = ROOT/'.build/wk-whole-kernel/retention-publication-time.json'
    completed = json.loads(marker.read_text())['completed_at'] if marker.exists() else 0
    return max(float(result.stdout.strip() or 0), completed)


class PhasePublisher:
    def __init__(self, run):
        self.run = run
        self.last = last_publication()
        pending = sorted((ROOT/'results').glob('wk-input-retention-phase-*'))
        self.pending = [p for p in pending if p.is_dir() and (p/'phase.json.gz').exists()]
        self.active = None
        for raw in self.pending:
            meta = json.loads(gzip.decompress((raw/'phase.json.gz').read_bytes()))
            if meta['run'] == str(run): self.active = raw

    def collect(self):
        selected = selection(self.run)
        if not selected['selected_paths']: return None
        if self.active is None:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            self.active = ROOT/'results'/('wk-input-retention-phase-'+stamp)
            self.active.mkdir(parents=True); (self.active/'steps').mkdir()
            packed(self.active/'phase.json.gz', dict(run=str(self.run)))
            self.pending.append(self.active)
        step = self.active/'steps'/f'{len(list((self.active/"steps").iterdir())):06d}'
        return share(self.run, step, selected)

    def flush(self, now=None):
        supplied_time = now is not None
        now = time.time() if now is None else now
        if not self.pending or now-self.last < PUBLICATION_INTERVAL: return False
        raw = self.pending[0]
        publish_phase(raw)  # Failure keeps all phase raw and prevents retirement.
        self.last = now if supplied_time else time.time()
        marker = ROOT/'.build/wk-whole-kernel/retention-publication-time.json'
        marker.parent.mkdir(parents=True, exist_ok=True)
        temporary = marker.with_suffix('.tmp')
        temporary.write_text(json.dumps(dict(completed_at=self.last)))
        temporary.replace(marker)
        shutil.rmtree(raw)
        self.pending.pop(0)
        if self.active == raw: self.active = None
        return True

def share(run, raw, selected=None):
    selected = selection(run) if selected is None else selected
    if not selected['selected_paths']:
        return None
    raw.mkdir()
    packed(raw/'selection.json.gz', selected)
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
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--controller-pid', type=int, required=True)
    args = parser.parse_args(); run = args.run.resolve()
    publisher = PhasePublisher(run)
    while True:
        active = Path('/proc', str(args.controller_pid)).exists() and not (run/'whole-run-audit.json.gz').exists()
        if active:
            disk = os.statvfs(ROOT)
            if 100*(disk.f_blocks-disk.f_bfree)/disk.f_blocks >= 84:
                outcome = publisher.collect()
                if outcome: print(json.dumps(outcome, sort_keys=True), flush=True)
        publisher.flush()
        if not active and not publisher.pending: break
        time.sleep(30)



if __name__ == '__main__':
    main()
