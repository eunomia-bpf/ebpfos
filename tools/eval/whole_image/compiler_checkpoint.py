"""Publish joined compiler outcomes before load preparation, without new tools."""
from collections import Counter
import gzip
import json
from pathlib import Path

from report import (comparison_inputs, enrich_compiler_failures, owner,
                    previous_gradients, previous_reports)
from reachability import Reachability
from run import packed, packed_rows


def record(run, original_names, inventory, rows, metrics):
    # Prepared IDs include generated bodies; source names define the original
    # denominator. Copies keep checkpoint diagnosis out of live load state.
    saved = [dict(row) for row in rows.values()]
    by_name = {row['function']: row for row in saved}
    expected = {row['function'] for row in inventory}
    enrich_compiler_failures(run, saved)
    originals = [by_name[name] for name in sorted(original_names & by_name.keys())]
    compiled = {row['function'] for row in originals if row['compiled']}
    identity = json.loads(gzip.decompress((run/'identity.json.gz').read_bytes()))
    previous = previous_reports(run.parent, run.name, comparison_inputs(identity))
    baseline, delta = None, None
    if previous:
        baseline = run.parent/Path(previous[-1]['raw']).name
        before = previous_gradients(baseline, original_names & by_name.keys())['compiled']
        delta = dict(net=len(compiled)-len(before), gained=sorted(compiled-before),
                     lost=sorted(before-compiled),scope='observed current originals only')
    causes = Counter(row['compiler_cause'] for row in originals
                     if not row['compiled'] and not row.get('native_entry'))
    reach = Reachability({row['function']: row for row in inventory})
    blocked = Counter()
    missing_roots = 0;unknown_roots=0
    for name in compiled:
        members, external, _ = reach(name)
        missing = {callee for callee in members if callee in by_name and not by_name[callee]['compiled']}
        unknown = members-by_name.keys()
        missing_roots += bool(missing);unknown_roots += bool(unknown)
        blocked.update(missing | unknown | external)
    return dict(scope='available host compilation observations only; KVM admission and closure pending',
        original_denominator=len(original_names), inventory=len(inventory),observed_rows=len(saved),
        unobserved_originals=len(original_names-by_name.keys()),unobserved_inventory=len(expected-by_name.keys()),
        unmatched_observed_names=sorted(by_name.keys()-expected),repeated_observed_names=len(saved)-len(by_name),
        compiled_originals=len(compiled), compiled_total=sum(row['compiled'] for row in saved),
        compiled_auxiliary=sum(row['compiled'] for row in saved if row['function'] not in original_names),
        native_entries=sorted({row['native_entry'] for row in saved if row.get('native_entry')}),
        auxiliary_total=sum(row['function'] not in original_names for row in saved),
        baseline=str(baseline) if baseline else None, delta=delta,
        cache_elapsed_seconds=metrics['elapsed_seconds'], operations=metrics['operations'],
        compiler_failure_causes=[dict(cause=cause, functions=count, owner=owner(cause, []))
            for cause, count in sorted(causes.items(), key=lambda item: (-item[1], item[0]))],
        source_roots_with_uncompiled_callees=missing_roots,source_roots_with_unobserved_callees=unknown_roots,
        blocking_callees=[dict(callee=callee, functions=count,
            state='not compiled' if callee in by_name else 'unobserved body or unavailable binding')
            for callee, count in sorted(blocked.items(), key=lambda item: (-item[1], item[0]))]), saved


def publish_checkpoint(run, original_names, inventory, rows, metrics):
    run = Path(run)
    if (run/'summary.json.gz').exists():
        return
    data, saved = record(run, original_names, inventory, rows, metrics)
    fields = ('id', 'function', 'compiled', 'compiler_stage', 'compiler_message',
              'compiler_cause', 'compiler_diagnostic', 'input_ir', 'instructions')
    packed_rows(run/'compilation-only.jsonl.gz',
        ({field: row.get(field) for field in fields} for row in sorted(saved, key=lambda row: row['id'])))
    packed(run/'compiler-checkpoint.json.gz', json.dumps(data, sort_keys=True).encode())
    from evidence import publish
    try:
        pushed = publish(run.parent, [run])
    except RuntimeError as error:
        packed(run/'compiler-checkpoint-publication-failure.json.gz',
               json.dumps(dict(error=str(error), raw_retained=True)).encode())
        print(f'compiler checkpoint publication failed; continuing loads with raw retained: {error}', flush=True)
        return False
    print(f'compiler checkpoint {"published" if pushed else "queued"}: '
          f'{data["compiled_originals"]}/{len(original_names)} originals; KVM pending', flush=True)
    return pushed
