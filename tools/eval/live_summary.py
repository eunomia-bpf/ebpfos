"""The live-replaceable number from the per-batch receipts of live_transaction.py.

A definition counts when the loader's receipt shows every copy of it published through the
mechanism of the arm and restored (tools.eval.measure.publication_outcome).
Workload mismatches remain observations. A batch whose guest did not finish proves nothing
for its definitions: they stay unknown, and are counted apart.

usage: python3 -m tools.eval.live_summary LIVE_RAW_DIR [LATER_RAW_DIR ...] OUT.csv
       python3 -m tools.eval.live_summary --timeline LIVE_RAW_DIR CUTOFF_UTC OUT.csv

Later raw dirs replace whole batches of the first. A number with no run behind it is blank, never 0.
"""
import collections
import csv
import gzip
import json
import sys
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.eval.measure import publication_outcome  # noqa: E402
from tools.aot.link import write_tiers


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


def sampled_programs(folder):
    """Names (15 characters, as the kernel keeps them) of the published programs a sample of
    the guest's instruction pointer fell in, and how many samples in all."""
    import bisect
    import re
    rips, kallsyms = folder/'rips.txt.gz', folder/'run/kallsyms.gz'
    if not rips.is_file() or not kallsyms.is_file():
        return None, 0
    rows = []
    for line in read(kallsyms).decode(errors='replace').splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1] in 'tTwWiI' and int(fields[0], 16):
            rows.append((int(fields[0], 16), fields[2]))
    rows.sort()
    starts = [row[0] for row in rows]
    names, total = set(), 0
    for text in read(rips).decode().split():
        total += 1
        index = bisect.bisect_right(starts, int(text, 16)) - 1
        match = re.match(r'bpf_prog_[0-9a-f]{16}_(.*)', rows[index][1]) if index >= 0 else None
        if match:
            names.add(match.group(1))
    return names, total


def batch_timeline(live, cutoff, out):
    """Record batch file-time bounds and checkout history, without execution claims."""
    boundary = datetime.fromisoformat(cutoff.replace('Z', '+00:00')).timestamp()
    history = subprocess.check_output(['git', 'log', '--no-merges', '--format=%ct%x09%H',
        '--since='+cutoff, '--', 'tools/aot', 'tools/componentizer', 'runtime',
        'tools/eval', 'tools/jobs'], cwd=ROOT, text=True)
    changes = sorted((int(line.split('\t')[0]), line.split('\t')[1])
                     for line in history.splitlines())
    rows = []
    for command in sorted(Path(live).glob('*/*/run-command.json.gz')):
        folder = command.parent
        started = command.stat().st_mtime_ns
        serial = folder/'run-serial.log.gz'
        ended = serial.stat().st_mtime_ns if serial.is_file() else None
        window = ('command_recorded_after_cutoff' if started/1e9 >= boundary else
                  'completed_before_cutoff' if ended is not None and ended/1e9 < boundary else
                  'spans_cutoff_or_unfinished')
        prior = [commit for timestamp, commit in changes if timestamp <= started/1e9]
        rows.append(dict(arm=folder.parent.name, batch=folder.name, window=window,
            command_recorded_utc=datetime.fromtimestamp(started/1e9, timezone.utc).isoformat(),
            command_mtime_ns=started,
            serial_recorded_utc=datetime.fromtimestamp(ended/1e9, timezone.utc).isoformat() if ended else '',
            serial_mtime_ns=ended or '', last_change_by_command_time=prior[-1] if prior else '',
            loaded_commit='unrecorded', raw=str(folder),
            scope='command capture precedes guest admission; file times and checkout history do not identify loaded code'))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_tiers(out, rows)


def main():
    if sys.argv[1:2] == ['--timeline']:
        batch_timeline(sys.argv[2], sys.argv[3], sys.argv[4])
        return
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
            if not (folder/'run/during.txt.gz').is_file() or oracle not in read(folder/'run/during.txt.gz'):
                mismatched.append(folder.name)
            # A batch's own returncode is not a gate: the loader records each
            # target's verdict and carries on past an object that fails to load
            # (USECASE 33111e3a39), so the definitions it names are counted.
            if native_tests and (folder/'run/kselftest.txt.gz').is_file():
                tests = dict(line.rsplit(' ', 1) for line in read(folder/'run/kselftest.txt.gz').decode().splitlines())
                tests_differ['differ'] += sum(tests.get(name) != code for name, code in native_tests.items())
                tests_differ['compared'] += len(native_tests)
            witnessed, samples = sampled_programs(folder)
            counts['samples'] += samples
            shared = collections.Counter(function['function'][:15] for function in data['functions'])
            for function in data['functions']:
                published, outcome = publication_outcome(function)
                counts['definitions'] += 1
                counts['live_replaceable'] += outcome['value'] == 1
                counts['tier_'+function['tier']] += 1
                if witnessed is not None and outcome['value'] == 1:
                    counts['executions_measured'] += 1
                    prefix = function['function'][:15]
                    if prefix in witnessed:
                        counts['executed_ambiguous' if shared[prefix] > 1 else 'executed_while_published'] += 1
                if outcome['value'] != 1:
                    causes[outcome['cause'] or 'unreached'] += 1
        measured = bool(counts['executions_measured'])
        rows.append(dict(arm=arm, definitions=counts['definitions'] or '',
                         published_and_restored=counts['live_replaceable'] if counts['definitions'] else '',
                         executed_while_published=counts['executed_while_published'] if measured else '',
                         witnessed_functions_checked=counts['executions_measured'] if measured else '',
                         executed_name_shared=counts['executed_ambiguous'] if measured else '',
                         instruction_pointer_samples=counts['samples'] if measured else '',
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
