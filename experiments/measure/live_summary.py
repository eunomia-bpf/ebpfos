"""The live-replaceable number from the per-batch receipts of live_transaction.py.

A definition counts when the loader's receipt shows every copy of it published through the
mechanism of the arm and restored (tools.eval.measure.publication_outcome), in a batch whose
workload output matched the Native oracle. A batch whose guest did not finish proves nothing
for its definitions: they stay unknown, and are counted apart.

usage: python3 experiments/measure/live_summary.py LIVE_RAW_DIR [LATER_RAW_DIR ...] OUT.csv

Later raw dirs replace whole batches of the first. A number with no run behind it is blank, never 0.
"""
import collections
import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.eval.measure import publication_outcome  # noqa: E402


def read(path):
    return gzip.decompress(path.read_bytes())


def folders(live, arm, extras):
    """Leaf transaction folders of an arm. A folder that was halved after a failure is replaced by
    its halves (name + '-a' / '-b'); a later raw dir replaces whole batches of an earlier one."""
    found = {path.name: path for path in sorted((live/arm).glob('batch-*')) if path.is_dir()}
    for extra in extras:
        later = {path.name: path for path in sorted((extra/arm).glob('batch-*')) if path.is_dir()}
        replaced = {name.split('-c')[0] for name in later}
        found = {name: path for name, path in found.items() if name.split('-c')[0] not in replaced}
        found.update(later)
    return [found[name] for name in sorted(found) if not any(other.startswith(name+'-') for other in found)]


def executions(function):
    """Runs of the function's published programs during the workload; None when not counted."""
    counts = [copy['load'].get('executions') for copy in function['copies'] if 'load' in copy]
    counts = [count for count in counts if count is not None]
    return sum(counts) if counts else None


def main():
    live, out = Path(sys.argv[1]), Path(sys.argv[-1])
    extras = [Path(path) for path in sys.argv[2:-1]]
    oracle = next(read(path/'run/during.txt.gz') for path in sorted((live/'native').glob('batch-*'))
                  if (path/'run/during.txt.gz').is_file())
    native_tests = {}
    for path in sorted((live/'native').glob('batch-*')):
        if (path/'run/kselftest.txt.gz').is_file():
            native_tests = dict(line.rsplit(' ', 1) for line in read(path/'run/kselftest.txt.gz').decode().splitlines())
    rows = []
    for arm in ('runtime', 'aot'):
        counts, causes, missing, mismatched = collections.Counter(), collections.Counter(), [], []
        tests_differ = collections.Counter()
        for folder in folders(live, arm, extras):
            receipt = folder/'run/transaction.json.gz'
            if not receipt.is_file():
                missing.append(folder.name)
                continue
            try:
                data = json.loads(read(receipt))
            except ValueError:
                missing.append(folder.name+'(unreadable)')
                continue
            names = [function['function'] for function in data['functions']]
            plan = folder.parent/('work-'+folder.name)/'image.tsv'
            if len(names) != len(set(names)) or (plan.is_file() and not
                    {line.split('\t')[2] for line in plan.read_text().splitlines() if line} <= set(names)):
                missing.append(folder.name+'(receipt repeats or drops functions)')
                continue
            if not (folder/'run/during.txt.gz').is_file() or oracle not in read(folder/'run/during.txt.gz'):
                mismatched.append(folder.name)
                continue
            if data['returncode']:
                missing.append(folder.name)
                continue
            if native_tests and (folder/'run/kselftest.txt.gz').is_file():
                tests = dict(line.rsplit(' ', 1) for line in read(folder/'run/kselftest.txt.gz').decode().splitlines())
                tests_differ['differ'] += sum(tests.get(name) != code for name, code in native_tests.items())
                tests_differ['compared'] += len(native_tests)
            for function in data['functions']:
                published, outcome = publication_outcome(function)
                counts['definitions'] += 1
                counts['live_replaceable'] += outcome['value'] == 1
                counts['tier_'+function['tier']] += 1
                runs = executions(function)
                if runs is not None:
                    counts['executions_measured'] += 1
                    counts['executed_while_published'] += outcome['value'] == 1 and runs > 0
                if outcome['value'] != 1:
                    causes[outcome['cause'] or 'unreached'] += 1
        measured = bool(counts['executions_measured'])
        rows.append(dict(arm=arm, definitions=counts['definitions'] or '',
                         published_and_restored=counts['live_replaceable'] if counts['definitions'] else '',
                         executed_while_published=counts['executed_while_published'] if measured else '',
                         executions_measured=counts['executions_measured'] if measured else '',
                         tier_verified=counts['tier_verified'], tier_trusted=counts['tier_trusted'],
                         tier_native=counts['tier_native'], batches_without_result=' '.join(missing),
                         batches_output_mismatch=' '.join(mismatched),
                         kselftest_differing=('%d of %d' % (tests_differ['differ'], tests_differ['compared'])) if tests_differ else '',
                         top_causes='; '.join('%s=%d' % item for item in causes.most_common(6))))
    with out.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(out.read_text())


if __name__ == '__main__':
    main()
