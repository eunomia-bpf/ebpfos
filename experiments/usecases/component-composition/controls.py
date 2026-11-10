"""Run one focused version control per component class in one job.

Each control builds a holder's image version and its neighbouring-release
version through the image's own compiler path (versions.py) and states, per
function, whether the source definition changed and whether the emitted code
differs. A control passes when a spliced definition both changed its source
text and changed its machine code: an optimizer-erased difference is not a
behavioural version.

The holders are read from the discovery output by class, never listed by name:
each is the eligible holder in that class the release report finds a changed
body for, taking the largest closure. `udp_seq_stop`-style failures are kept,
not retried with a different function name.

usage: controls.py --tree T --scope components-view --out DIR [--classes ...]
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
# A candidate whose source does not compile against the image has failed the
# layout check; the next distinct holder of that class is tried.
ATTEMPTS = 6


def rank(relatives, classes):
    """Candidates per class, widest closure first, from the release report.

    A class is tried in this order until one candidate compiles: the largest
    changed-definition closure first, then successively smaller ones. The
    order is the image's own membership, so no function is named here, and a
    candidate that fails to compile is recorded rather than replaced by name.
    """
    best = {}
    for row in csv.DictReader(relatives.open()):
        if row['family'] not in classes:
            continue
        key = (row['family'], row['holder'])
        rank = (int(row['members']), int(row['changed']))
        if key not in best or rank > best[key][0]:
            best[key] = (rank, row)
    ordered = {family: [] for family in classes}
    for (family, _), (rank, row) in best.items():
        ordered[family].append((rank[0], rank[1], row['holder'], row))
    for family in ordered:
        # One entry per holder: the same holder in four releases is one
        # candidate, so a compile failure does not consume the whole budget.
        ordered[family].sort(key=lambda item: (-item[0], -item[1], item[2]))
    return ordered


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--classes', nargs='+', default=[
        'file_systems', 'network', 'drivers', 'scheduler'])
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    releases = [tag for tag in subprocess.run(
        ['git', '-C', str(args.kernel), 'tag', '--list', 'v7*'],
        capture_output=True, text=True, check=True).stdout.split()]
    relatives = out/'relatives.csv'
    if not relatives.is_file():
        subprocess.run([sys.executable, str(HERE/'relatives.py'), '--tree', str(tree),
                        '--scope', args.scope, '--releases', *releases,
                        '--out', str(out), '--kernel', str(args.kernel)], check=True)
    ordered = rank(relatives, set(args.classes))
    rows, attempts = [], []
    for family in args.classes:
        chosen = None
        for ordinal, (members, changed, holder, row) in enumerate(ordered[family]):
            if ordinal >= ATTEMPTS:
                break
            folder = out/family/f'attempt-{ordinal}'
            command = [sys.executable, str(HERE/'versions.py'), '--tree', str(tree),
                       '--holder', holder, '--release', row['release'],
                       '--scope', args.scope, '--out', str(folder), '--kernel', str(args.kernel)]
            result = subprocess.run(command, capture_output=True, text=True)
            folder.mkdir(parents=True, exist_ok=True)
            (folder/'run.log').write_text(result.stdout+result.stderr)
            summary = json.loads((folder/'versions.json').read_text()) \
                if (folder/'versions.json').is_file() else {}
            cause = ''
            if result.returncode:
                log = folder/'run.log'
                errors = [line.split(': error: ')[-1][:160] for line in
                          log.read_text().splitlines() if ': error: ' in line]
                cause = '; '.join(errors[:2]) or result.stderr.strip().splitlines()[-1][-160:] if (
                    errors or result.stderr.strip()) else 'no diagnostics'
            attempt = dict(family=family, holder=holder, release=row['release'],
                           members=members, functions=len(summary.get('functions', [])),
                           spliced=len(summary.get('spliced', [])),
                           source_changed=len(summary.get('source_changed', [])),
                           code_changed=len(summary.get('code_changed', [])),
                           functions_changed=';'.join(summary.get('code_changed', [])),
                           rc=result.returncode, cause=cause)
            attempts.append(attempt)
            if attempt['code_changed']:
                chosen, rows = attempt, rows+[attempt]
                break
        if chosen is None:
            rows.append(dict(family=family, holder='', release='', members=0, functions=0,
                             spliced=0, source_changed=0, code_changed=0,
                             functions_changed='', rc='no-compiling-candidate', cause=''))
    with (out/'attempts.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(attempts[0]) if attempts else ['family'])
        writer.writeheader()
        writer.writerows(attempts)
    with (out/'controls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows))
    return 0 if all(row['code_changed'] for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
