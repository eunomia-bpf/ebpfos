#!/usr/bin/env python3
"""Join named timing coverage without pooling different observation protocols."""
import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--primary', type=Path, required=True)
    p.add_argument('--supplement', type=Path, required=True)
    p.add_argument('--controls', type=Path)
    p.add_argument('--task', type=Path)
    p.add_argument('--arrivals', type=Path)
    p.add_argument('--additional', action='append', default=[], metavar='LABEL=DIRECTORY',
                   help='another observation protocol, with separate price columns')
    p.add_argument('--suspended', type=Path, help='separate suspended-functions.csv; never pooled into body prices')
    p.add_argument('--scope', type=Path, default=HERE/'scale-scope.csv')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    tables = [{r['function']:r for r in read(path/'scale-functions.csv')} for path in [a.primary,a.supplement]]
    controls = {r['function']:r for r in read(a.controls/'scale-functions.csv')} if a.controls else {}
    tasks = {r['function']:r for r in read(a.task/'scale-functions.csv')} if a.task else {}
    arrivals = {r['function']:r for r in read(a.arrivals/'scale-functions.csv')} if a.arrivals else {}
    extra = {}
    for value in a.additional:
        label, directory = value.split('=', 1)
        extra[label] = {r['function']:r for r in read(Path(directory)/'scale-functions.csv')}
    suspended = read(a.suspended) if a.suspended else []
    scope = read(a.scope)
    values = []
    for original in scope:
        name = original['function']; first, second = (t.get(name,{}) for t in tables)
        control = controls.get(name,{})
        task = tasks.get(name,{})
        arrival = arrivals.get(name,{})
        waiting = [r for r in suspended if r['function'] == name]
        observations = [first,second,control,task,arrival,*(table.get(name,{}) for table in extra.values())]
        matched = any(int(r.get('matched_classes',0)) > 0 for r in observations)
        sampled = any(int(r.get('compiled_retained',0)) > 0 for r in observations)
        active = any(r.get('active') == '1' for r in observations)
        status = ('common sampled input classes' if matched else 'common sampled classes only across suspension' if waiting else
                  'sampled inputs do not match' if sampled else
                  'active but no completed call sample' if active else 'not active in these runs')
        values.append(dict(function=name,module=original['module'],status=status,
            active=int(active),compiled_sampled=int(sampled),input_matched=int(matched),
            primary_classes=first.get('matched_classes',''),supplement_classes=second.get('matched_classes',''),
            primary_native_ns=first.get('native_class_median_ns',''),primary_compiled_ns=first.get('compiled_class_median_ns',''),
            supplement_native_ns=second.get('native_class_median_ns',''),supplement_compiled_ns=second.get('compiled_class_median_ns',''),
            controls_classes=control.get('matched_classes',''),controls_native_ns=control.get('native_class_median_ns',''),
            controls_compiled_ns=control.get('compiled_class_median_ns',''),
            task_classes=task.get('matched_classes',''),task_native_ns=task.get('native_class_median_ns',''),
            task_compiled_ns=task.get('compiled_class_median_ns',''),
            arrivals_classes=arrival.get('matched_classes',''),arrivals_native_ns=arrival.get('native_class_median_ns',''),
            arrivals_compiled_ns=arrival.get('compiled_class_median_ns','')))
        for label,table in extra.items():
            row = table.get(name,{})
            values[-1].update({label+'_classes':row.get('matched_classes',''),
                label+'_native_ns':row.get('native_class_median_ns',''),
                label+'_compiled_ns':row.get('compiled_class_median_ns','')})
        if a.suspended:
            values[-1].update(suspended_protocols=';'.join(sorted({r['protocol'] for r in waiting})),
                suspended_matched_classes=sum(int(r['matched_suspended_classes']) for r in waiting))
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'scale-coverage.csv').open('w') as stream:
        writer=csv.DictWriter(stream,list(values[0]),lineterminator='\n');writer.writeheader();writer.writerows(values)
    summary=dict(requested=len(values),active=sum(r['active']for r in values),
                 compiled_sampled=sum(r['compiled_sampled']for r in values),input_matched=sum(r['input_matched']for r in values))
    if a.suspended:
        summary['suspended_only_matched'] = sum(not r['input_matched'] and bool(r['suspended_matched_classes']) for r in values)
        summary['any_matched_span'] = summary['input_matched']+summary['suspended_only_matched']
    with (a.out/'scale-coverage-summary.csv').open('w') as stream:
        writer=csv.DictWriter(stream,list(summary),lineterminator='\n');writer.writeheader();writer.writerow(summary)
    print(summary)


if __name__=='__main__':main()
