"""Per-candidate live-apply table for item 21 (USECASE, 2026-11-25).

Reads each stage's own run directory and reports, for one candidate:
whether it applied live (and the cause when it did not), the rollback result,
the switch pause, and service integrity. Prints CSV so the numbers in the
analysis are a rendering of these files, not a transcription.

usage: report.py --tree T [--stage stage-12 ...]
"""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

STAGES = ['stage-01', 'stage-04', 'stage-08', 'stage-09', 'stage-10', 'stage-11',
          'stage-12', 'stage-13', 'stage-14', 'stage-16', 'stage-17', 'stage-18',
          'stage-19', 'stage-20']


def read(path, name):
    p = Path(path)/name
    if p.suffix == '.gz' or not p.exists():
        g = Path(path)/(name+'.gz')
        if g.exists():
            return gzip.open(g, 'rt').read()
        return None
    return p.read_text()


def one(tree, stage):
    out = tree/'raw/usecase-applications'/f'20261125-will-update-{stage}'
    row = dict(stage=stage, applied='', cause='', rollback='',
               services_ok='', linked='', restored='')
    if not (out/'switch-workload.json').is_file():
        row['applied'] = 'not run'
        return row
    pkg = json.loads((out/'switch-workload.json').read_text()).get('package')
    if not pkg:
        row['applied'] = 'no package'
        return row
    raw = out/'run'
    log = read(out, 'run-serial.log') or ''
    receipt = read(raw, 'publication.json')
    receipt = json.loads(receipt) if receipt else None
    if receipt:
        row['linked'] = receipt.get('linked_entries')
        row['restored'] = receipt.get('restored_entries')
        ok = (receipt.get('returncode') == 0 and
              receipt.get('linked_entries') == receipt.get('restored_entries'))
        row['applied'] = 'yes' if ok else 'partial'
        if not ok:
            row['cause'] = str(receipt.get('publication_error') or
                               receipt.get('restoration_error') or 'incomplete')[:120]
        row['rollback'] = ('entry count restored' if ok else 'incomplete')
    else:
        # The run export keeps the console, not the receipt, when the guest
        # never finishes. Recover the publication from the console itself so
        # the row reports what happened rather than "no receipt".
        linked = [l.split('\t')[1] for l in log.splitlines()
                  if l.startswith('linked\t') and len(l.split('\t')) > 1]
        restored = [l.split('\t')[1] for l in log.splitlines()
                    if l.startswith('restored\t') and len(l.split('\t')) > 1]
        row['linked'] = linked[-1].strip() if linked else ''
        row['restored'] = restored[-1].strip() if restored else ''
        row['applied'] = 'yes (console)' if linked else 'no publication'
        if restored:
            row['rollback'] = ('entry count restored' if restored[-1].strip() == row['linked']
                               else f"restored {restored[-1].strip()} of {row['linked']}")
        rc = read(raw, 'publication.rc')
        if rc:
            row['cause'] = f'publication.rc={rc.strip()}'
    # Rejections are a console fact whether or not the run produced a receipt:
    # a receipt counts what was linked, not what the verifier refused.
    rejected = [l.split('\t')[1].strip() for l in log.splitlines()
                if l.startswith('verified rejection')]
    row['rejected'] = ','.join(sorted(set(rejected)))[:160]
    services = {}
    for app in ('nginx', 'database', 'redis'):
        v = read(raw, app+'.worker-rc')
        services[app] = (v or '').strip()
    if any(services.values()):
        row['services_ok'] = all(v == '0' for v in services.values())
    for phase in ('before-publication', 'published', 'before-withdraw', 'after-withdraw'):
        v = read(raw, phase+'.integrity-rc')
        if v is not None:
            row[phase] = v.strip()
    row['finished'] = 'yes' if 'RT_COMPONENT_COMPLETE' in log else 'no'
    missing = [l.split("'")[1] for l in log.splitlines()
               if 'failed to find BTF for extern' in l]
    row['missing_externs'] = ','.join(sorted(set(missing)))[:160]
    tx = [l for l in log.splitlines() if 'actually processed' in l]
    row['pgbench_transactions'] = ''.join(c for c in tx[-1] if c.isdigit()) if tx else ''
    failed = [l for l in log.splitlines() if 'number of failed transactions' in l]
    row['pgbench_failed'] = failed[-1].split(':')[1].strip() if failed else ''
    return row


def control(log, operation):
    """The loader's own measurement of a switch: `control_ns<TAB>op<TAB>ns`."""
    for line in (log or '').splitlines():
        parts = line.split('\t')
        if len(parts) >= 3 and parts[0] == 'control_ns' and parts[1] == operation:
            return parts[2]
    return ''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--stage', action='append', default=[])
    args = parser.parse_args()
    stages = args.stage or STAGES
    rows = []
    for s in stages:
        r = one(args.tree, s)
        log = read(args.tree/'raw/usecase-applications'/f'20261125-will-update-{s}', 'run-serial.log')
        # The loader stamps `control_ns publish` per publication and
        # `control_ns detach` for the withdrawal; the last of each is the one
        # made with the workload running (`--scope-from-start`), the earlier
        # ones being boot-time passes.
        pauses = [l.split('\t')[2] for l in (log or '').splitlines()
                  if l.startswith('control_ns\tpublish\t')]
        pause = pauses[-1].strip() if pauses else ''
        r['publish_pause_ns'] = pause
        r['publish_pause_ms'] = f'{int(pause)/1e6:.3f}' if pause.isdigit() else ''
        detaches = [l.split('\t')[2] for l in (log or '').splitlines()
                    if l.startswith('control_ns\tdetach\t')]
        detach = detaches[-1].strip() if detaches else ''
        r['detach_pause_ns'] = detach
        r['detach_pause_ms'] = f'{int(detach)/1e6:.6f}' if detach.isdigit() else ''
        rows.append(r)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(sys.stdout, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow(r)


if __name__ == '__main__':
    main()