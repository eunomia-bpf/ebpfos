"""Short canonical census headline; counts and cause examples live in CSV."""
import csv
import io
import os
from pathlib import Path


def evaluation_caption():
    root = Path(__file__).resolve().parents[2]
    source = root/'experiments/eval/CURRENT.csv'
    if not source.is_file():
        return ''
    with source.open() as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        return ''
    row = rows[0]
    link = os.path.relpath(root/row['analysis'], root/'experiments/wk-whole-kernel')
    return row['caption'] + f' [Evaluation/CSV]({link}). '


def running_in_place():
    source = Path(__file__).resolve().parents[2]/'experiments/eval/CURRENT.csv'
    if source.is_file():
        with source.open() as stream:
            row = next(csv.DictReader(stream), {})
        count = row.get('source_functions_running_in_place')
        if count:
            return (f'Whole image: at least {count}/20,965 source functions demonstrated '
                    f'running in place in WK trials ({row["execution_trust"]}); '
                    'the whole-image eBPF execution census remains unmeasured. ')
    return 'Whole-image batch: 0/20,965 functions demonstrated running in place by this batch. '


def table(summary):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['scope', 'metric', 'value', 'owner', 'examples', 'source'])
    for metric in ('measured', 'compiled', 'admitted', 'closure_complete'):
        writer.writerow(['current census', metric, summary[metric], '', '', summary['raw']])
    for cluster in summary['clusters'][:20]:
        writer.writerow(['first cause', cluster['cause'], cluster['functions'],
                         cluster['owner'], '; '.join(cluster['examples'][:3]), summary['raw']])
    return output.getvalue()


def page(summary, identity, limit=False):
    run = Path(summary['raw']).name
    # Admission is not evidence that a function has run at its linked entry.
    # This batch loads bodies but does not execute them in place.
    text = running_in_place()
    if limit:
        text += f'Diagnostic only: {summary["measured"]}/20,965 measured; full census pending. '
    text += (f'Whole image: {summary["compiled"]}/20,965 compiled, '
             f'{summary["admitted"]}/20,965 own-body admitted, '
             f'{summary["closure_complete"]}/20,965 closure-complete. ')
    changes = summary.get('gradient_delta')
    if changes:
        text += 'Delta versus ' + Path(summary['previous']).name + ': ' + '; '.join(
            f'{name} {change["net"]:+d} ({change["gained"]} gained/{change["lost"]} lost)'
            for name, change in changes.items()) + '. '
    text += ('Canonical custom Linux 2d3e88d9f retains a source subprogram cap of 2,048 '
             'versus upstream256; upstream-stock admission remains unmeasured. '
             'Closure requires every callee admitted; open calls block it. All-eBPF boot/BusyBox untested. '
             f'[Counts/top20 causes, owners/examples](STATUS.csv); '
             f'[run analysis/CSV](../../docs/history/wk-runs/{run}.md). '
             f'Raw `{summary["raw"]}/per-function.jsonl.gz`.\n')
    return text + '\n' + evaluation_caption().rstrip() + '\n'
