"""Compare two retained verification censuses; no loads or builds.

Run on phobos with python3 experiments/verified-share-1502-1802/compare.py.
Exact names define the primary comparison. Source/name rename candidates are
reported separately and never silently substituted in that comparison.
"""
import argparse
import collections
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.aot.link import read_tiers, write_tiers
from tools.eval.whole_image.verifier_diagnostics import verifier_failure

spec = importlib.util.spec_from_file_location('retained_compare', ROOT/'experiments/verifier/2026-11-08-raise-verified/census_compare.py')
retained = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retained)
RAW = Path('/workspaces/store/trees/edit-loop-native/raw')
OLD = RAW/'verified-census-20261118T211847Z'
NEW = RAW/'verified-census-04-isolation-20261120T215758Z'
OUT = Path(__file__).resolve().parent


def read(directory):
    return {r['function']: r for r in retained.load(directory).values()}


def read_publication(path):
    """Read exact published membership without inventing lost raw statuses."""
    rows = {}
    for row in read_tiers(path):
        if row['record'] != 'function':
            continue
        verified = row['verified'] == '1'
        rows[row['function']] = dict(
            function=row['function'], object=row['id'],
            status='verified' if verified else 'nonverified',
            first_error_class='verified' if verified else 'publication_' + row['tier'],
            first_diagnostic=row['cause'], publication_tier=row['tier'])
    return rows


def cause(row):
    if not row:
        return ''
    if row['status'] == 'rejected':
        text = '\n'.join(x for x in row.get('diagnostic', '').splitlines() if 'relies on verifier option ' not in x)
        return verifier_failure(text)[0] or row.get('first_diagnostic', '')
    return row.get('first_diagnostic', '')


def family(message):
    return re.sub(r'\bR\d+\b', 'R#', message)


def mapping(message, status):
    if status == 'rejected' and re.search(r"invalid mem access 'rcu_(?:untrusted_)?ptr_or_null_'", message):
        return 'fe61c4b5ac', 'direct RCU nullable-type signature; source mapping, not isolated-run causality'
    if status == 'rejected' and re.search(r'math between (?:percpu_)?ptr_or_null_ pointer', message):
        return 'fe61c4b5ac', 'candidate implicit-RCU effect; nullable arithmetic is not unique to this commit'
    if status in ('incomplete', 'budget_exceeded', 'load_infrastructure'):
        return '', 'execution/transport/resource result; no kernel sweep attribution'
    return '', 'no unique sweep commit established'


def base_name(name):
    name = re.sub(r'\.\d+$', '', name)
    return re.sub(r'(__kmod_.*?__)\d+_\d+_', r'\1N_N_', name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old', type=Path, default=OLD)
    parser.add_argument('--new', type=Path, default=NEW)
    parser.add_argument('--published-old', action='store_true')
    parser.add_argument('--old-label', default='1502')
    parser.add_argument('--new-label', default='1802')
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--old-sources', type=Path, default=ROOT/'experiments/measure/rungs/04-isolation/2026-11-18-06/stages/compilation.csv')
    parser.add_argument('--new-sources', type=Path, default=RAW/'case5-retained-paths-census1802-20261121/publication/stages/compilation.csv')
    parser.add_argument('--history-range', default='7538567c23..c6426300d8')
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=2) as pool:
        old_future = pool.submit(read_publication if args.published_old else read, args.old)
        new_future = pool.submit(read, args.new)
        a, b = old_future.result(), new_future.result()
    source_paths = [args.old_sources, args.new_sources]
    sources = [{r['function']: r['source'] for r in read_tiers(p) if r['record'] == 'function'}
               if p.is_file() else {} for p in source_paths]
    groups = []
    for records, other, origins in [(a, b, sources[0]), (b, a, sources[1])]:
        g = collections.defaultdict(list)
        for name in records.keys() - other.keys():
            g[origins.get(name, ''), base_name(name)].append(name)
        groups.append(g)
    renames = []
    for key in sorted(groups[0].keys() & groups[1].keys()):
        if key[0] and len(groups[0][key]) == len(groups[1][key]) == 1:
            x, y = groups[0][key][0], groups[1][key][0]
            renames.append(dict(old_function=x, new_function=y, source=key[0], old_status=a[x]['status'], new_status=b[y]['status'], basis='unique source plus suffix-normalized name candidate; not used for primary join'))
    rename_old = {r['old_function']: r['new_function'] for r in renames}
    rename_new = {r['new_function']: r['old_function'] for r in renames}
    classes = collections.defaultdict(lambda: collections.Counter())
    families = collections.defaultdict(lambda: collections.Counter())
    transitions = collections.Counter()
    changes, denominator, sweep = [], [], collections.defaultdict(lambda: collections.Counter())
    for name in sorted(a.keys() | b.keys()):
        x, y = a.get(name, {}), b.get(name, {})
        sx, sy = x.get('status', 'absent'), y.get('status', 'absent')
        cx, cy = cause(x), cause(y)
        kx, ky = x.get('first_error_class', 'absent'), y.get('first_error_class', 'absent')
        transitions[sx, sy] += 1
        for version, row, c in [(args.old_label, x, cx), (args.new_label, y, cy)]:
            if row:
                classes[row['status'], row['first_error_class']][version] += 1
                families[row['status'], row['first_error_class'], family(c)][version] += 1
        lost, gained = sx == 'verified' and sy != 'verified', sy == 'verified' and sx != 'verified'
        status, diagnostic = (sy, cy) if lost else (sx, cx)
        commit, basis = mapping(diagnostic, status)
        if args.history_range != '7538567c23..c6426300d8':
            commit, basis = '', 'changed kernel and corpus; no isolated commit attribution'
        if lost or gained:
            direction = 'loss' if lost else 'gain'
            key = (sy, ky) if lost else (sx, kx)
            classes[key][direction] += 1
            families[key + (family(diagnostic),)][direction] += 1
            sweep[commit, basis][direction] += 1
        row = dict(function=name, old_object=x.get('object', ''), new_object=y.get('object', ''),
                   old_source=sources[0].get(name, ''), new_source=sources[1].get(name, ''),
                   old_status=sx, new_status=sy, old_class=kx, new_class=ky,
                   old_cause=cx, new_cause=cy, old_publication_tier=x.get('publication_tier', ''),
                   sweep_commit=commit if lost or gained else '',
                   attribution=basis if lost or gained else '')
        if sx != sy or kx != ky:
            changes.append(row)
        if not x or not y:
            row = dict(row, rename_candidate=rename_old.get(name, rename_new.get(name, '')))
            denominator.append(row)
    def save(name, rows):
        if rows:
            write_tiers(args.out/name, rows)
    save('status-transitions.csv', [dict(old_status=k[0], new_status=k[1], definitions=v) for k, v in sorted(transitions.items())])
    for name, counts in [('refusal-classes.csv', classes), ('diagnostic-families.csv', families)]:
        rows = []
        for key, c in sorted(counts.items(), key=lambda item: -abs(item[1][args.new_label]-item[1][args.old_label])):
            r = dict(status=key[0], refusal_class=key[1], **{
                'census'+args.old_label: c[args.old_label], 'census'+args.new_label: c[args.new_label]},
                delta=c[args.new_label]-c[args.old_label], verified_losses=c['loss'], verified_gains=c['gain'], verified_net=c['gain']-c['loss'])
            if len(key) == 3:
                r['diagnostic_family'] = key[2]
            rows.append(r)
        save(name, rows)
    save('changed-definitions.csv', changes)
    save('denominator-changes.csv', denominator)
    save('rename-candidates.csv', renames)
    save('sweep-attribution.csv', [dict(kernel_commit=k[0], basis=k[1], verified_losses=v['loss'], verified_gains=v['gain'], verified_net=v['gain']-v['loss']) for k, v in sorted(sweep.items())])
    source_groups = []
    for records, origins in [(a, sources[0]), (b, sources[1])]:
        g = collections.defaultdict(list)
        for n in records:
            g[posixpath.normpath(origins.get(n, '')), base_name(n)].append(n)
        source_groups.append(g)
    delta_keys = sorted(k for k in source_groups[0].keys() | source_groups[1].keys()
                        if len(source_groups[0][k]) != len(source_groups[1][k])) if all(sources) else []
    def group_change(key):
        ns = [sorted(g[key]) for g in source_groups]
        path = key[0].removeprefix('/ebpfos/source/')
        # blob:none partial clone: an unguarded pickaxe walk lazy-fetches packs.
        history = subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'log', '--format=%h %s', '-S'+key[1]+'(', args.history_range, '--', path], text=True, env=dict(os.environ, GIT_NO_LAZY_FETCH='1')).strip()
        return dict(source=key[0], normalized_name=key[1], old_count=len(ns[0]), new_count=len(ns[1]), delta=len(ns[1])-len(ns[0]),
                    old_functions=';'.join(ns[0]), new_functions=';'.join(ns[1]),
                    source_name_count_change_commits=history.replace('\n', '; '),
                    history_scope='git -S function-name( in source path; corpus omission may also be inlining, not deletion')
    with ThreadPoolExecutor(max_workers=8) as pool:
        group_rows = list(pool.map(group_change, delta_keys))
    save('denominator-source-groups.csv', group_rows)
    summary = dict(old_rows=len(a), new_rows=len(b), common_exact_names=len(a.keys() & b.keys()), old_only=len(a.keys()-b.keys()), new_only=len(b.keys()-a.keys()), rename_candidates=len(renames),
                   old_statuses=dict(collections.Counter(r['status'] for r in a.values())), new_statuses=dict(collections.Counter(r['status'] for r in b.values())),
                   removed_statuses=dict(collections.Counter(a[n]['status'] for n in a.keys()-b.keys())), added_statuses=dict(collections.Counter(b[n]['status'] for n in b.keys()-a.keys())),
                   source_group_removed_slots=sum(-r['delta'] for r in group_rows if r['delta']<0), source_group_added_slots=sum(r['delta'] for r in group_rows if r['delta']>0))
    summary.update(old_input=str(args.old), new_input=str(args.new),
                   old_label=args.old_label, new_label=args.new_label,
                   old_status_scope='published verified membership; nonverified raw statuses unavailable' if args.published_old else 'raw statuses',
                   source_group_scope='both source tables' if all(sources) else 'not compared: source table unavailable',
                   history_range=args.history_range)
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
