"""The live-replaceable number from the per-batch receipts of live_transaction.py.

A definition counts when the loader's receipt shows every copy of it published through the
mechanism of the arm and restored (tools.eval.measure.publication_outcome), in a batch whose
workload output matched the Native oracle. A batch whose guest did not finish proves nothing
for its definitions: they stay unknown, and are counted apart.

usage: python3 experiments/measure/live_summary.py LIVE_RAW_DIR OUT.csv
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


def main():
    live, out = Path(sys.argv[1]), Path(sys.argv[2])
    oracle = next(read(path/'run/during.txt.gz') for path in sorted((live/'native').glob('batch-*'))
                  if (path/'run/during.txt.gz').is_file())
    rows = []
    for arm in ('runtime', 'aot'):
        counts, causes, missing, mismatched = collections.Counter(), collections.Counter(), [], []
        for folder in sorted((live/arm).glob('batch-*')):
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
                continue
            if data['returncode']:
                missing.append(folder.name)
                continue
            for function in data['functions']:
                published, outcome = publication_outcome(function)
                counts['definitions'] += 1
                counts['live_replaceable'] += outcome['value'] == 1
                counts['tier_'+function['tier']] += 1
                if outcome['value'] != 1:
                    causes[outcome['cause'] or 'unreached'] += 1
        rows.append(dict(arm=arm, definitions=counts['definitions'], live_replaceable=counts['live_replaceable'],
                         tier_verified=counts['tier_verified'], tier_trusted=counts['tier_trusted'],
                         tier_native=counts['tier_native'], batches_without_receipt=' '.join(missing),
                         batches_output_mismatch=' '.join(mismatched),
                         top_causes='; '.join('%s=%d' % item for item in causes.most_common(6))))
    with out.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(out.read_text())


if __name__ == '__main__':
    main()
