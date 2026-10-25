"""Extract completed-epoch closure, cache and link-gap tables from frozen data."""
from pathlib import Path
from collections import Counter
import csv, gzip, io, json, sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from runtime.measure.measurement import table
from checkpoint_delta import first_stop
from call_free_closure import complete_loaded
from report import owner


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def report(raw, out):
    data = read(raw / 'full-comparison-inputs.json.gz')
    after = data['after']
    old = set(read(raw / 'older-closure-snapshot.json.gz'))
    final = read(raw / 'terminal-closure-records.json.gz')
    current = {r['function'] for r in final if r['emitted_closure_complete']}
    table(out, 'full-closure-comparison', [dict(
        function=n, before_emitted_closure=int(n in old),
        after_emitted_closure=int(n in current),
        change='gained' if n not in old else 'retained' if n in current else 'lost')
        for n in sorted(old | current)])
    table(out, 'full-closure-delta', [dict(
        before_closures=len(old), after_closures=len(current),
        gained=len(current-old), lost=len(old-current), canonical_functions=len(after),
        new_compiler_calls=0, new_KVM_calls=0, new_links=0)])
    cache = read(raw / 'terminal-cache-metrics.json.gz')
    table(out, 'cache-operations', [dict(operation=k, count=v)
          for k, v in sorted(cache['operations'].items())])
    counts = Counter({'verdict_reused': cache['operations']['stock_load_reused'],
                      'compiled': sum(bool(r.get('compiled')) for r in after),
                      'verdict_fresh': cache['operations']['stock_load_executed']})
    table(out, 'cache-verdict-summary', [dict(metric=k, count=v,
        scope='actual per-function final epoch records; recompiled recipes and identical loaded-artifact verdicts remain distinct')
        for k, v in counts.items()])
    busybox = set(data['busybox'])
    causes = Counter(first_stop(r, 'complete') for r in after if r['function'] in busybox)
    causes.pop('', None)
    table(out, 'full-busybox-first-causes', [dict(cause=c, functions=n, owner=owner(c, []))
          for c, n in causes.most_common()])
    links = {r['function'] for r in csv.DictReader(io.StringIO(
        gzip.decompress((raw/'retained-link-union-for-gap.csv.gz').read_bytes()).decode()))}
    cuts = read(raw/'module-cut-snapshot.json.gz')
    counts, classes, functions = [], [], []
    for label, names in [('whole image', {r['function'] for r in after}),
                         ('kernel/sched', set(data['scheduler'])),
                         ('VFS fs/*.c', set(cuts['VFS fs/*.c'])), ('BusyBox', busybox)]:
        rows = [r for r in after if r['function'] in names]
        gap = [r for r in rows if r.get('compiled') and r['function'] not in links]
        compiled = {r['function'] for r in rows if r.get('compiled')}
        counts.append(dict(scope=label, functions=len(rows), compiled=len(compiled),
            own=sum(r.get('own_body_verdict')=='admitted' for r in rows),
            complete=sum(complete_loaded(r) for r in rows), compiled_not_linked=len(gap),
            complete_not_linked=sum(complete_loaded(r) for r in gap),
            retained_linked=len(links & names),
            linked_but_not_compiled_in_this_recipe=len((links & names)-compiled)))
        grouped = Counter()
        for r in gap:
            cause = first_stop(r, 'complete') or 'entry eligibility: complete object but no retained checked link'
            assigned = 'RT/P' if cause.startswith('entry eligibility:') else owner(cause, [])
            grouped[cause, assigned] += 1
            functions.append(dict(scope=label, function=r['function'], cause=cause, owner=assigned,
                own_body_verdict=r.get('own_body_verdict'), complete_load=int(complete_loaded(r)),
                instruction=r.get('load_verifier_instruction'),
                scope_note='name join of current body recipe and retained scoped entry union; not same-artifact link diagnosis'))
        classes.extend(dict(scope=label, cause=c, functions=n, owner=o)
                       for (c, o), n in grouped.most_common())
    table(out, 'current-link-gap-counts', counts)
    table(out, 'current-link-gap-classes', classes)
    table(out, 'current-compiled-not-linked', functions)


def main():
    if len(sys.argv)==3:
        raw, out = map(Path, sys.argv[1:])
    else:
        state=json.loads((ROOT/'.build/wk-whole-kernel/prefix-refresh-current.json').read_text())
        raw, out = Path(state['raw']), Path(state['out'])
    out.mkdir(parents=True, exist_ok=True)
    report(raw, out)


if __name__=='__main__':
    main()
