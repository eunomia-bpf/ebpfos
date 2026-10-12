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
    if len(saved) != len(inventory) or set(by_name) != expected or not original_names <= expected:
        raise ValueError('compiler checkpoint requires every prepared terminal row')
    enrich_compiler_failures(run, saved)
    originals = [by_name[name] for name in sorted(original_names)]
    compiled = {row['function'] for row in originals if row['compiled']}
    identity = json.loads(gzip.decompress((run/'identity.json.gz').read_bytes()))
    previous = previous_reports(run.parent, run.name, comparison_inputs(identity))
    baseline, delta = None, None
    if previous:
        baseline = run.parent/Path(previous[-1]['raw']).name
        before = previous_gradients(baseline, original_names)['compiled']
        delta = dict(net=len(compiled)-len(before), gained=sorted(compiled-before),
                     lost=sorted(before-compiled))
    causes = Counter(row['compiler_cause'] for row in originals
                     if not row['compiled'] and not row.get('native_entry'))
    reach = Reachability({row['function']: row for row in inventory})
    blocked = Counter()
    missing_roots = 0
    for name in compiled:
        members, external, _ = reach(name)
        missing = {callee for callee in members if not by_name[callee]['compiled']}
        missing_roots += bool(missing)
        blocked.update(missing | external)
    return dict(scope='completed host compilation only; KVM admission and closure pending',
        original_denominator=len(original_names), inventory=len(saved),
        compiled_originals=len(compiled), compiled_total=sum(row['compiled'] for row in saved),
        compiled_auxiliary=sum(row['compiled'] for row in saved if row['function'] not in original_names),
        native_entries=sorted({row['native_entry'] for row in saved if row.get('native_entry')}),
        auxiliary_total=len(saved)-len(original_names),
        baseline=str(baseline) if baseline else None, delta=delta,
        cache_elapsed_seconds=metrics['elapsed_seconds'], operations=metrics['operations'],
        compiler_failure_causes=[dict(cause=cause, functions=count, owner=owner(cause, []))
            for cause, count in sorted(causes.items(), key=lambda item: (-item[1], item[0]))],
        source_roots_with_uncompiled_callees=missing_roots,
        blocking_callees=[dict(callee=callee, functions=count,
            state='not compiled' if callee in by_name else 'unavailable body or binding')
            for callee, count in sorted(blocked.items(), key=lambda item: (-item[1], item[0]))]), saved


def publish_checkpoint(run, original_names, inventory, rows, metrics):
    run = Path(run)
    if (run/'summary.json.gz').exists():
        return
    data, saved = record(run, original_names, inventory, rows, metrics)
    fields = ('id', 'function', 'compiled', 'compiler_stage', 'compiler_message',
              'compiler_cause', 'compiler_diagnostic', 'input_ir_hash', 'instructions')
    packed_rows(run/'compilation-only.jsonl.gz',
        ({field: row.get(field) for field in fields} for row in sorted(saved, key=lambda row: row['id'])))
    packed(run/'compiler-checkpoint.py.gz', Path(__file__).read_bytes())
    packed(run/'compiler-checkpoint.json.gz', json.dumps(data, sort_keys=True).encode())
    from evidence import publish
    try:
        publish(run.parent, [run])
    except RuntimeError as error:
        # A git publication failure must retain evidence without throwing
        # away the joined compiler phase or stopping unrelated KVM work.
        packed(run/'compiler-checkpoint-publication-failure.json.gz',
               json.dumps(dict(error=str(error), raw_retained=True)).encode())
        print(f'compiler checkpoint publication failed; continuing loads with raw retained: {error}', flush=True)
        return False
    print(f'compiler checkpoint published: {data["compiled_originals"]}/{len(original_names)} originals; KVM pending', flush=True)
    # Every compiler worker and compiled-call rewrite has joined. The pushed
    # table now covers these immutable inputs; the live cache lease protects
    # their existing blobs during subsequent load preparation.
    from cache_input_links import link_inputs
    links=link_inputs(run)
    if any(links.values()):
        data['cache_input_links']=links
        packed(run/'compiler-checkpoint.json.gz',json.dumps(data,sort_keys=True).encode())
        packed(run/'cache-input-links.py.gz',Path(__file__).with_name('cache_input_links.py').read_bytes())
        import importlib
        importlib.reload(importlib.import_module('evidence'))
        try:publish(run.parent,[run])
        except RuntimeError as error:
            print(f'cache-input link extract publication failed; outcome retained: {error}',flush=True)
        print(f'published compiler inputs reuse CAS: {links}',flush=True)
    return True
