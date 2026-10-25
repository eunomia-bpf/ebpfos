"""Join audited stock/L1 measurements without reusing image-local bindings."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re

METRICS = ('compiled', 'admitted', 'closure_complete')
VERDICT_FIELDS = (*METRICS, 'own_body_verdict', 'dependency_status',
                  'verification', 'verifier_class', 'verifier_message',
                  'compiler_cause', 'compiler_stage', 'native_entry')


def configuration_delta(stock, l1):
    def values(path):
        result = {}
        for line in Path(path).read_text().splitlines():
            match = re.match(r'(CONFIG_\w+)=(.*)',line) or re.match(r'# (CONFIG_\w+) is (not set)',line)
            if match:result[match[1]]=match[2]
        return result
    before, after = values(stock), values(l1)
    return {name:dict(stock=before.get(name,'not set'),l1=after.get(name,'not set'))
            for name in sorted(before.keys()|after.keys())
            if before.get(name,'not set') != after.get(name,'not set')}


def read(directory, name):
    with gzip.open(Path(directory)/name, 'rt') as stream:
        return json.load(stream)


def rows(directory):
    result = {}
    with gzip.open(Path(directory)/'per-function.jsonl.gz', 'rt') as stream:
        for line in stream:
            row = json.loads(line);name = row['function']
            if name in result:
                raise ValueError('duplicate original function in comparison table')
            # Full compiler diagnostics and all subprogram evidence stay in
            # each arm's compressed table. The root join need not duplicate
            # those large records in memory or on disk.
            result[name] = {key:row.get(key) for key in VERDICT_FIELDS}
    return result


def compare(stock, l1):
    """Both arms use the same compiler, with fresh matching-image compilation."""
    identities = [read(path, 'identity.json.gz') for path in (stock, l1)]
    summaries = [read(path, 'summary.json.gz') for path in (stock, l1)]
    for path, summary in zip((stock, l1), summaries):
        # Existing audit completion protects the actual observed row/log join.
        read(path, 'whole-run-audit.json.gz')
        if summary['diagnostic']:
            raise ValueError('kernel comparison requires complete whole-image arms')
    old, new = identities
    if old.get('kernel_build') or not new.get('kernel_build'):
        raise ValueError('comparison requires canonical stock and explicit L1 arms')
    if old['compiler'] != new['compiler'] or old['lowering_stages'] != new['lowering_stages']:
        raise ValueError('kernel comparison must freeze compiler artifacts and passes')
    for name in ('linked-ir.bc', 'source_btf', 'p-source-table.tsv'):
        if old['input'][name] != new['input'][name]:
            raise ValueError('kernel comparison changed canonical source input: '+name)
    if old['measurement_protocol'] != new['measurement_protocol']:
        raise ValueError('kernel comparison changed load protocol')
    before, after = rows(stock), rows(l1)
    if before.keys() != after.keys():
        raise ValueError('kernel comparison changed original function coverage')
    counts = []
    for records, summary in zip((before, after), summaries):
        measured = {metric:sum(bool(row[metric]) for row in records.values()) for metric in METRICS}
        if any(measured[metric] != summary[metric] for metric in METRICS):
            raise ValueError('kernel comparison summary disagrees with measured rows')
        counts.append(measured)
    changes = {}
    for metric in METRICS:
        gained = sorted(name for name in before if not before[name][metric] and after[name][metric])
        lost = sorted(name for name in before if before[name][metric] and not after[name][metric])
        changes[metric] = dict(net=len(gained)-len(lost), gained=gained, lost=lost)
    joined = []
    for name in sorted(before):
        record = dict(function=name)
        for arm, source in [('stock',before[name]), ('l1',after[name])]:
            record[arm] = source
        joined.append(record)
    result = dict(scope='same canonical source and compiler; image-matched stock/L1 whole-image arms; no entry execution',
        stock=str(stock), l1=str(l1), denominator=len(before),
        stock_counts=counts[0], l1_counts=counts[1], changes=changes,
        stock_image=old['input']['image.bzImage'], l1_image=new['input']['image.bzImage'],
        stock_btf=old['input']['vmlinux.btf'], l1_btf=new['input']['vmlinux.btf'],
        configuration_delta=new.get('kernel_configuration_delta',{}),
        own_body_statuses={arm:dict(Counter(row['own_body_verdict'] for row in records.values()))
            for arm, records in [('stock',before), ('l1',after)]},
        attribution='image/BTF delta, including other L1 changes; not isolated typed-store-rule gain')
    return result, joined


def publish(stock, l1, runner):
    result, joined = compare(stock, l1)
    runner.packed(l1/'kernel-comparison.json.gz', json.dumps(result, sort_keys=True).encode())
    runner.packed(l1/'kernel-comparison-functions.jsonl.gz',
        ''.join(json.dumps(row,sort_keys=True)+'\n' for row in joined).encode())
    with gzip.open(l1/'STATUS.md.gz','rt') as stream:
        status = stream.read()
    def label(arm):
        return '/'.join(str(result[arm+'_counts'][metric]) for metric in METRICS)
    change = '/'.join(f'{result["changes"][metric]["net"]:+d}' for metric in METRICS)
    line = (f'Stock/L1 comparison (compiled/own-body admitted/closure-complete): '
            f'**{label("stock")} → {label("l1")}**, delta {change}. '
            'Frozen compiler; fresh image-matched bindings/bodies; limits unchanged. '
            'This is an image/BTF delta, including other L1 changes, not isolated rule attribution. '
            f'[Both-arm analysis/CSV](../../docs/history/wk-runs/{l1.name}.md); '
            'all named verdicts: `kernel-comparison-functions.jsonl.gz` alongside the raw logs.')
    # Replace the first-image/no-prior paragraph; keep normalized cause rows.
    paragraphs = status.split('\n\n')
    for n, paragraph in enumerate(paragraphs):
        if paragraph.startswith(('First full run on this IR/BTF/guest image;',
                                 'Delta from previous full run on the same IR/BTF/guest image:',
                                 'Compiler/image-context delta versus ')):
            paragraphs[n] = line
            break
    else:
        paragraphs.insert(2,line)
    status = '\n\n'.join(paragraphs)
    if len(status.splitlines()) > 40 or len(status.split()) > 800:
        raise ValueError('kernel comparison needs one-page report compaction')
    runner.packed(l1/'STATUS.md.gz',status.encode())
    runner.HERE.joinpath('STATUS.md').write_text(status)
    return result
