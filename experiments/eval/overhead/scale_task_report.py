"""Ordinary syscall windows stay distinct from observed function-body spans."""
import collections
import csv
import statistics
from scale_report import rows, write


def syscall_windows(raw, out, offered, boots):
    eligible = {name for name,value in offered.items() if value['status'] == 'emitted'}
    windows = []
    inputs = {}
    pairs = collections.defaultdict(dict)
    for boot in boots:
        path = raw/boot['repeat']/boot['arm']
        current = rows(path/'syscall-windows.csv.gz')
        keys = set()
        for value in current:
            key = tuple(value[k] for k in ['window','function','fixture','batch'])
            if key in keys: raise ValueError('duplicate syscall window')
            keys.add(key)
            signature = tuple(value[k] for k in ['calls',*[f'arg{i}' for i in range(6)],'result','errno'])
            joined = boot['repeat'], *key
            if joined in inputs and inputs[joined] != signature:
                raise ValueError('syscall inputs or checked results differ between arms')
            inputs[joined] = signature
            count = int(value['calls'])
            begin, end = int(value['begin_ns']), int(value['end_ns'])
            empty = int(value['empty_end_ns'])-int(value['empty_begin_ns'])
            if int(value['errors']) or count <= 0 or end <= begin or empty < 0:
                raise ValueError('invalid syscall timing/check window')
            # Inactive fixtures are functional native controls only. Their
            # timing rows remain visible and cannot acquire a compiled price.
            active = value['function'] in eligible
            row = dict(boot,**value,eligible=int(active),duration_ns=end-begin,
                       ns_per_call=(end-begin)/count,empty_ns_per_iteration=empty/count)
            windows.append(row)
            if active:
                form, observation = boot['arm'].split('-')
                pairs[boot['repeat'],observation,*key][form] = row
        # A missing fixture in one arm must not silently shrink the join.
        reference = inputs.setdefault((boot['repeat'],'fixture_keys'),keys)
        if reference != keys: raise ValueError('syscall window inventory differs between arms')
        if boot['arm'] == 'compiled-observed':
            counters = collections.Counter()
            for value in rows(path/'sample-counts.csv.gz'):
                if value['job'] == 'taskcalls':
                    counters[value['window'],value['function']] += int(value['entries'])
            needed = collections.Counter()
            warmups = set()
            for value in current:
                if value['function'] not in eligible: continue
                key = value['window'],value['function']
                needed[key] += int(value['calls'])
                warmups.add((*key,value['fixture']))
            for window,name,fixture in warmups: needed[window,name] += 64
            for key,count in needed.items():
                if counters[key] < count:
                    raise ValueError('compiled entry observations do not cover requested calls: '+str(key))
    compared = []
    for (repeat,observation,window,name,fixture,batch), values in sorted(pairs.items()):
        if set(values) != {'native','compiled'}: raise ValueError('missing native/compiled syscall arm')
        native, compiled = values['native'], values['compiled']
        n,c = native['ns_per_call'],compiled['ns_per_call']
        compared.append(dict(repeat=repeat,observation=observation,window=window,function=name,
            fixture=fixture,batch=batch,calls=native['calls'],native_ns=n,compiled_ns=c,delta_ns=c-n,ratio=c/n,
            native_empty_ns=native['empty_ns_per_iteration'],compiled_empty_ns=compiled['empty_ns_per_iteration']))
    summaries = []
    groups = collections.defaultdict(list)
    for value in compared:
        groups[value['repeat'],value['observation'],value['function'],value['fixture'],value['calls']].append(value)
    for (repeat,observation,name,fixture,count), values in sorted(groups.items()):
        n = statistics.median(v['native_ns'] for v in values)
        c = statistics.median(v['compiled_ns'] for v in values)
        summaries.append(dict(repeat=repeat,observation=observation,function=name,fixture=fixture,calls_per_window=count,
            paired_windows=len(values),native_median_ns=n,compiled_median_ns=c,delta_ns=c-n,ratio=c/n,
            paired_delta_median_ns=statistics.median(v['delta_ns'] for v in values),
            native_min_ns=min(v['native_ns'] for v in values),native_max_ns=max(v['native_ns'] for v in values),
            compiled_min_ns=min(v['compiled_ns'] for v in values),compiled_max_ns=max(v['compiled_ns'] for v in values)))
    for prefix,values in [('scale-syscall-windows',windows),('scale-syscall-pairs',compared)]:
        for i in range(0,len(values),2000):
            write(out/(prefix+f'-{i//2000:02d}.csv'),values[i:i+2000],list(values[0]))
    write(out/'scale-syscall-costs.csv',summaries,list(summaries[0]))
    # Join the body samples to the client's actual fixture words. This omits
    # process-startup and other job calls that merely share the wrapper name.
    fixture_words = set()
    for value in windows:
        if value['eligible']:
            fixture_words.add((value['repeat'],value['window'],value['function'],
                *(str(int(value[f'arg{i}']) & ((1<<64)-1)) for i in range(5))))
    body = []
    for table in sorted(out.glob('scale-matched-classes-*.csv')):
        for value in csv.DictReader(table.read_text().splitlines()):
            key = value['repeat'],value['window'],value['function'],*(value[f'arg{i}'] for i in range(5))
            if value['job']=='taskcalls' and value['context_switched']=='0' and key in fixture_words:
                body.append(value)
    if body:
        write(out/'scale-syscall-fixture-body.csv',body,list(body[0]))
