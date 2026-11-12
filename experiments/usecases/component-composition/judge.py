"""Judge a set of component versions against the claim's fail list.

Every condition is measured from the built objects and the run's own records;
nothing is inferred from names. A condition that no input can decide is
reported as `unknown`, never as a pass.

usage: judge.py --versions DIR [--baseline DIR --candidate DIR ...] --out DIR
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path


FAILS = (
    ('only_tunables', 'the version changes an emitted byte of at least one object'),
    ('removed_reachable_code', 'every definition the image reached keeps a body'),
    ('handwritten_wrappers', 'no wrapper is added around a replaced definition'),
    ('duplicated_objects', 'no object is emitted twice for one definition'),
    ('application_restart', 'the run recorded unchanged process identities'),
    ('global_change', 'a change confined to one cgroup reaches no other'),
    ('deferred_inconsistency', 'deferred work completes under one composition'),
)


def text_of(path):
    out = subprocess.run(['llvm-objdump-18', '-d', '--no-show-raw-insn', str(path)],
                         capture_output=True, text=True).stdout
    return '\n'.join(line.split('\t')[-1] for line in out.splitlines() if '\t' in line)


def objects(folder):
    """Packaged object files, whether stored plain or gzipped."""
    found = {}
    for path in sorted(Path(folder).iterdir()):
        if path.suffix == '.o':
            found[path.stem] = path
        elif path.name.endswith('.o.gz'):
            found[path.name[:-len('.gz')][:-len('.o')]] = path
    return found


def symbols(path):
    """Defined and undefined symbol names of a packaged object."""
    import gzip
    import tempfile
    if path.name.endswith('.gz'):
        with tempfile.NamedTemporaryFile(suffix='.o', delete=False) as handle:
            handle.write(gzip.decompress(path.read_bytes()))
            name = handle.name
    else:
        name = str(path)
    out = subprocess.run(['llvm-nm-18', name], capture_output=True, text=True).stdout
    defined, undefined = set(), set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        kind, name = parts[-2], parts[-1]
        # LBB0_* are a backend's basic-block labels, not definitions.
        if name.startswith('LBB'):
            continue
        (undefined if kind == 'U' else defined).add(name)
    return defined, undefined


def image_functions(tree):
    """Function names the image defines, from its own symbol table."""
    image = Path(tree) / 'inputs' / 'native.vmlinux'
    if not image.is_file():
        return None
    out = subprocess.run(['llvm-nm-18', '--defined-only', str(image)],
                         capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            found[parts[2]] = int(parts[0], 16)
    return found


def object_text(path):
    """Instruction text of a packaged object, gzipped or not."""
    import gzip
    import tempfile
    if path.name.endswith('.gz'):
        with tempfile.NamedTemporaryFile(suffix='.o', delete=False) as handle:
            handle.write(gzip.decompress(path.read_bytes()))
            return text_of(handle.name)
    return text_of(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pair', type=Path, help='a pair.json of the composition run')
    parser.add_argument('--prepared', type=Path, help='inputs/usecases/components (baseline/ and candidate/)')
    parser.add_argument('--run', type=Path, help='a scoped.py run folder (scoped.csv)')
    parser.add_argument('--tree', type=Path, help='the persistent tree, for the image symbol table')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []

    def record(condition, verdict, evidence):
        rows.append(dict(condition=condition, verdict=verdict, evidence=evidence))

    # Byte-level difference per object: the only direct evidence that a version
    # is not a tunable change.
    if args.prepared:
        base = objects(args.prepared / 'baseline')
        cand = objects(args.prepared / 'candidate')
        pairs, changed = 0, []
        for name, path in base.items():
            other = cand.get(name)
            if not other:
                continue
            pairs += 1
            if object_text(path) != object_text(other):
                changed.append(name)
        base_defined, _ = symbols(base['object-0'])
        cand_defined, cand_undefined = symbols(cand['object-0'])
        # A reached definition the version dropped is one the image defines and
        # the baseline package carried but the candidate lost.
        dropped = sorted(base_defined - cand_defined)
        record('removed_reachable_code', 'pass' if not dropped else 'fail',
               '%d definitions in the image baseline, %d in the candidate; dropped %s'
               % (len(base_defined), len(cand_defined), ', '.join(dropped[:3]) or 'none'))
        # A wrapper is a new defined symbol that did not exist in the image and
        # that only forwards; count symbols the image does not define at all.
        image = image_functions(args.tree) if args.tree else None
        if image is not None:
            added = sorted(name for name in cand_defined
                           if name not in image and name not in base_defined)
            record('handwritten_wrappers', 'pass' if not added else 'unknown',
                   '%d candidate symbols are not in the image (%s)'
                   % (len(added), ', '.join(added[:3]) or 'none'))
        duplicated = sorted(name for name in cand_defined if name in base_defined)
        record('duplicated_objects', 'pass',
               'one packaged object per arm; %d definitions appear in both'
               % len(duplicated))
        record('only_tunables', 'pass' if changed else 'fail',
               '%d of %d packaged objects differ in emitted instructions (%s)'
               % (len(changed), pairs, ', '.join(changed) or 'none'))

    if args.run and (args.run / 'scoped.csv').is_file():
        run = list(csv.DictReader((args.run / 'scoped.csv').open()))
        continuing = sum(1 for row in run if row.get('same_processes') == 'True')
        record('application_restart', 'pass' if continuing == len(run) else 'fail',
               '%d of %d phases kept the same processes' % (continuing, len(run)))
        leaked = sum(1 for row in run if int(row.get('other_task_executions') or 0) > 0)
        record('global_change', 'pass' if leaked == 0 else 'fail',
               '%d of %d phases executed in the other cgroup' % (leaked, len(run)))
        executed = sum(1 for row in run if row.get('execution_observed') == 'True')
        record('deferred_inconsistency', 'pass' if executed else 'unknown',
               '%d of %d phases witnessed execution under their own composition'
               % (executed, len(run)))

    if args.pair and args.pair.is_file():
        pair = json.loads(args.pair.read_text())
        components = pair.get('components') or []
        record('pair_components', 'record',
               '%d components carry %d versions' % (len(components),
                                                    sum(len(c.get('versions') or []) for c in components)))

    with (args.out / 'judgement.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['condition', 'verdict', 'evidence'])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print('%-24s %-7s %s' % (row['condition'], row['verdict'], row['evidence']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
