"""Extract the complete current ownership group; no new admission experiment."""
from pathlib import Path
import csv
import gzip
import json

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-ownership-callers-20261014'
HERE = Path(__file__).resolve().parent
records = [json.loads(line) for line in gzip.open(RAW / 'source-callers-final.jsonl.gz', 'rt')]
assert len(records) == 2
source, report = records
assert '[ null, %9 ]' in source['source_caller']
assert '%17 = and i1 %16, %15' in source['source_caller']
assert report['inferred'] == 1224 and report['rounds'] == 12
selection = list(csv.DictReader((HERE.parent / 'boundary-nullability-20261014/wk-current.csv').open()))
selection = {row['function'] for row in selection if row['in_current_ownership_group'] == 'True'}
assert len(selection) == 19 and {row['function'] for row in report['functions']} == selection
storage = {'flush_thread', 'unshare_fd', 'irq_exit_rcu', 'invoke_rcu_core',
           'mlock_drain_local', 'perf_event_task_tick'}
callback = {'____fput', 'delayed_put_pid'}
assert 'cases=152 ' in gzip.open(RAW / 'argument-controls.log.gz', 'rt').read()
with (HERE / 'data.csv').open('w', newline='') as output:
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(['function', 'source_pointer_kind', 'formal', 'call_set_reason',
                     'ordinary_call_sites', 'sites_without_source_nonnull_proof',
                     'nonnull_argument_candidate', 'newly_admitted'])
    for row in report['functions']:
        kind = 'stored_or_cpu_pointer' if row['function'] in storage else (
            'callback_container' if row['function'] in callback else 'formal_argument')
        for argument in row['arguments'] or [{}]:
            calls = argument.get('calls', [])
            writer.writerow([row['function'], kind, argument.get('index', ''),
                             argument.get('reason', 'no_pointer_formal'), len(calls),
                             sum(not call['nonnull'] for call in calls),
                             argument.get('inferred', False), 0])
assert (HERE / 'data.csv').stat().st_size < 1_000_000
print('OWNERSHIP_CALLERS roots=19 formal=11 storage=6 callback=2 new_admissions=0 controls=152')
