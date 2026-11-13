"""Find two different implementations of one component in each class.

Step 3 needs the same component to run as two different implementations in one
boot, for several components at once. For each class, the image's own
definition is one version; the others come from the release report — each
release that alters the holder's own definitions is a candidate, and it counts
only if `versions.py` compiles it against the image's headers and its emitted
code differs.

Releases are deduplicated by definition text, so two releases carrying the
same body are one version, not two. Nothing is chosen by function name: the
holder comes from the report's ranking and the versions are what the compiler
and the backend accepted.

usage: pair.py --tree T --out DIR [--families file_systems,network,...]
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


def definition_text(tree, kernel, holder, release, scope):
    """The holder's own definition text in one release, for deduplication.

    `release` None means the image itself, which carries patches its release
    tag does not (`memory_open`'s error path, `zero_fops.open`); reading the
    tag there would treat the image's own body as one of the release's.
    """
    from alternate import release_text, scan
    sources = {line['function']: line['file'].replace('/ebpfos/source/', '')
               for line in csv.DictReader((tree/'inputs'/scope/'function-sources.csv').open())}
    catalog = tree/'inputs'/scope/'components.csv'
    # Discovery streams this file in place: header first, then one row per
    # component. A sweep that reads it while another lane's discovery is
    # writing sees a short file, so say that instead of failing obscurely.
    row = next((row for row in csv.DictReader(catalog.open()) if row['id'] == holder), None)
    if row is None:
        raise SystemExit(f'{holder} is not in {catalog}; a discovery run is '
                         f'probably writing it. Re-run once {catalog} is complete.')
    names = json.loads(row['holder_functions'])
    texts = {}
    for path in sorted({sources[name] for name in names if name in sources}):
        if release is None and (tree/'kernel'/path).is_file():
            source = (tree/'kernel'/path).read_text()
        else:
            source = release_text(kernel, release, path)
        spans = scan(source)
        for name in names:
            if sources.get(name) != path:
                continue
            mine = [span for span in spans if span[0] == name]
            texts[name] = ' '.join(source[start:end].strip() for _, start, end in mine)
    return json.dumps(sorted(texts.items()))


def ranked(relatives, family):
    """One entry per holder of this class, widest closure first."""
    order, seen = [], set()
    for row in csv.DictReader(relatives.open()):
        if row['family'] != family or row['holder'] in seen:
            continue
        seen.add(row['holder'])
        order.append(dict(holder=row['holder'], members=int(row['members'])))
    return order


def releases_for(relatives, holder):
    return sorted({row['release'] for row in csv.DictReader(relatives.open())
                   if row['holder'] == holder})


def build_holder(tree, out, relatives, holder, family, args, rows, folder):
    """The requested number of accepted bodies for one holder."""
    # None is the image itself, whose source carries project patches; the
    # release tag would report the image's own body as another version.
    seen_texts = {definition_text(tree, args.kernel, holder, None, args.scope)}
    built = []
    for release in releases_for(relatives, holder):
        if len(built) + 1 >= args.want:
            break
        text = definition_text(tree, args.kernel, holder, release, args.scope)
        if text in seen_texts or text in {row['text'] for row in built}:
            rows.append(dict(family=family, holder=holder, release=release,
                             outcome='same-text', functions='', cause=''))
            continue
        seen_texts.add(text)
        work = folder/release
        command = [sys.executable, str(HERE/'versions.py'), '--tree', str(tree),
                   '--holder', holder, '--release', release,
                   '--scope', args.scope, '--out', str(work), '--kernel', str(args.kernel)]
        result = subprocess.run(command, capture_output=True, text=True)
        work.mkdir(parents=True, exist_ok=True)
        (work/'run.log').write_text(result.stdout+result.stderr)
        packaged = (work/'versions.json').is_file()
        summary = json.loads((work/'versions.json').read_text()) if packaged else {}
        changed = summary.get('code_changed', [])
        errors = [line.split(': error: ')[-1][:120] for line in
                  (work/'run.log').read_text().splitlines() if ': error: ' in line]
        rows.append(dict(family=family, holder=holder, release=release,
                         outcome=('built' if changed else
                                  'compiled-without-change' if packaged else 'refused'),
                         functions=';'.join(changed), cause='; '.join(errors[:2])))
        # One line per candidate: each is a compile of a whole release's
        # definition through the image's own path, so a family build takes
        # minutes and used to print nothing at all until the end (2026-11-13).
        print('%s %s: %s%s' % (holder, release,
                                'built' if changed else
                                'compiled-without-change' if packaged else 'refused',
                                (' ' + ','.join(changed)) if changed else ''),
              flush=True)
        if changed:
            built.append(dict(release=release, functions=changed,
                              candidate=str(work/'candidate')))
    if len(built) + 1 < args.want:
        return None
    # The image's own body is the first version: what both sides run outside
    # their publications.
    return dict(family=family, holder=holder,
                versions=[dict(release='image', functions=[],
                               candidate=built[0]['candidate'].replace(
                                   '/candidate', '/baseline'))] +
                         [dict(release=row['release'], functions=row['functions'],
                               candidate=row['candidate']) for row in built])


def family_pair(tree, out, relatives, family, args, rows):
    """One holder of this class with the requested number of versions."""
    for ordinal, item in enumerate(ranked(relatives, family)[:args.max_holders]):
        pair = build_holder(tree, out, relatives, item['holder'], family, args, rows,
                            out/'built'/family/f'holder-{ordinal}')
        if pair:
            return pair
    return None


def holder_pair(tree, out, relatives, holder, family, args, rows):
    """The named holder, whose releases the report already listed."""
    # A holder id carries a colon ('function:pipe_poll'), which make reads as
    # a target separator; the directory keeps the colon out of the build.
    return build_holder(tree, out, relatives, holder, family, args, rows,
                        out/'built'/family/holder.replace(':', '-'))


def reach_without_hooked(tree, args, selected, rows):
    """Drop reached methods an already-hooked struct_ops table binds.

    The claim is replacement *below* existing hooks, so a method whose table
    the kernel already registers for BPF is not evidence: upstream can
    replace that implementation through struct_ops (`register_bpf_struct_ops`
    names the type in the image's own source). The registered set comes from
    `hooked.py`; the image's catalog says which methods each table holder
    binds (`operations:<name>`, one entry per method in the table), and only
    those methods are excluded, not the table's whole private closure.
    """
    import gzip
    if args.hooked:
        registered = set(json.loads(Path(args.hooked).read_text())['types'])
    else:
        # The registered set is read from the image's own source
        # (`register_bpf_struct_ops(...)`), so no caller has to supply it.
        from alternate import kernel_clone
        from hooked import hooked_types
        registered = set(hooked_types(kernel_clone(args.kernel)))
    catalog = json.load(gzip.open(tree/'inputs'/'components'/'catalog.json.gz', 'rt'))
    bound = {}
    for component in catalog['components']:
        types = {table.get('type') for table in component.get('operations_tables') or []
                 if table.get('type')} & registered
        for name in component.get('entry_points') or [] if types else ():
            bound.setdefault(name, set()).update(types)
    kept = []
    for holder, family in selected:
        blocked = sorted(bound.get(holder.split(':', 1)[1], set()))
        if blocked:
            rows.append(dict(family=family or '', holder=holder, release='',
                             outcome='already-hooked', functions='',
                             cause=';'.join(blocked)))
            continue
        kept.append((holder, family))
    return kept


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--want', type=int, default=2)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--families', default='file_systems')
    parser.add_argument('--holders', nargs='+',
                        help='explicit holders, e.g. from the reachable set')
    parser.add_argument('--reach', type=Path,
                        help='reach.csv: only holders the application reached')
    parser.add_argument('--hooked', type=Path,
                        help='hooked.json: table types the image registers for struct_ops. '
                             'A reached holder whose own table is one of them is excluded, '
                             'because upstream can replace that implementation already')
    parser.add_argument('--image-release', default='v7.1.8',
                        help='used only for a file the tree does not carry')
    parser.add_argument('--max-holders', type=int, default=6)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    relatives = out/'relatives.csv'
    if not relatives.is_file():
        # Every release tag the kernel clone carries, not one series: a path
        # function may be unchanged across 7.x and differ from 6.12. A queued
        # job's snapshot has no kernel git, so the shared resolver finds one.
        from alternate import kernel_clone
        tags = sorted(subprocess.run(['git', '-C', str(kernel_clone(args.kernel)),
                                      'tag', '--list'],
                                     capture_output=True, text=True, check=True).stdout.split())
        command = [sys.executable, str(HERE/'relatives.py'), '--tree', str(tree),
                   '--scope', args.scope, '--releases', *tags,
                   '--out', str(out), '--kernel', str(args.kernel)]
        if args.reach:
            command += ['--reach', str(args.reach)]
        subprocess.run(command, check=True)
    rows, components = [], []
    if args.holders:
        # Named holders, each looked up in the release report, which supplies
        # the releases that alter its own definitions.
        selected = [(holder, None) for holder in args.holders]
    elif args.reach:
        # Every holder the application reached, in the report's own order.
        # The workload and the image choose the sweep; no name list does.
        selected = [(row['holder'], row['family']) for row in csv.DictReader(open(args.reach))
                    if int(row['reached_entries'] or 0) > 0]
        # The exclusion always applies: a method an already-hooked table
        # binds is not evidence of replacement below a hook.
        selected = reach_without_hooked(tree, args, selected, rows)
    else:
        selected = []
        for family in [name for name in args.families.split(',') if name]:
            pair = family_pair(tree, out, relatives, family, args, rows)
            if pair:
                components.append(pair)
    for holder, family in selected:
        held = [row for row in csv.DictReader(relatives.open())
                if row['holder'] == holder]
        if not held:
            rows.append(dict(family=family or '', holder=holder, release='',
                             outcome='no-release-difference', functions='', cause=''))
            continue
        pair = holder_pair(tree, out, relatives, holder, family or held[0]['family'], args, rows)
        if pair:
            components.append(pair)
    with (out/'attempts.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ['family'])
        writer.writeheader()
        writer.writerows(rows)
    result = dict(family=[pair['family'] for pair in components], scope=args.scope,
                  want=args.want, components=components)
    (out/'pair.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps(dict(found=[dict(family=pair['family'], holder=pair['holder'],
                                      versions=[version['release'] for version in pair['versions']])
                                 for pair in components], wanted=args.families)))
    return 0 if components else 1


if __name__ == '__main__':
    raise SystemExit(main())
