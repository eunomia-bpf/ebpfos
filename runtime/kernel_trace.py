"""Pair stock graph event timestamps; never mix local graph durations into mono."""
from pathlib import Path
import bisect,csv,gzip,io,re
FUNCTIONS={'stop_machine','multi_cpu_stop','smp_text_poke_batch_finish'}
def text(path):return gzip.decompress(Path(path).read_bytes()).decode()
def rows(path):return list(csv.DictReader(io.StringIO(text(path))))

def graph_spans(events,symbols):
    """Pair actual entry/return records by task and depth, including migration."""
    by_address={}
    for line in symbols.splitlines():
        fields=line.split()
        if len(fields)>=3:by_address.setdefault(int(fields[0],16),set()).add(fields[2])
    addresses=sorted(by_address);opened={};spans=[]
    for event in sorted(events,key=lambda r:int(r['event_ns'])):
        ip=int(event['function_ip']);index=bisect.bisect_right(addresses,ip)-1
        names=by_address[addresses[index]] if index>=0 else set()
        allowed=names&FUNCTIONS
        if len(allowed)!=1:raise ValueError('unexpected graph function address: '+str(ip))
        function=next(iter(allowed));pid=int(event['pid']);depth=int(event['depth']);cpu=int(event['cpu']);stamp=int(event['event_ns']);key=(pid,depth)
        if event['event']=='entry':
            if key in opened:raise ValueError('unreturned nested graph frame')
            opened[key]=(stamp,cpu,function);continue
        if event['event']!='return':raise ValueError('unknown graph event')
        if key not in opened:raise ValueError('graph return lacks entry')
        begin,start_cpu,original=opened.pop(key)
        if function!=original or stamp<begin:raise ValueError('graph endpoint mismatch')
        spans.append(dict(function=function,pid=pid,depth=depth,start_cpu=start_cpu,end_cpu=cpu,
                          begin_ns=begin,end_ns=stamp,elapsed_ns=stamp-begin,clock='CLOCK_MONOTONIC',
                          scope='raw mono event endpoints;includes tracing overhead and descheduling'))
    if opened:raise ValueError('unreturned graph frames')
    return sorted(spans,key=lambda r:(r['begin_ns'],r['pid']))

def report_switch_trace(boot,events,cpus=4):
    boot=Path(boot)
    if '[mono]' not in text(boot/'trace-clock.gz'):raise ValueError('trace clock is not monotonic')
    if text(boot/'trace-tracer.gz').strip()!='function_graph':raise ValueError('not a function-graph trace')
    for cpu in range(cpus):
        data=dict(line.split(':',1) for line in text(boot/f'trace-stats-cpu{cpu}.gz').splitlines())
        for field in ['overrun','commit overrun','dropped events']:
            if int(data[field]):raise ValueError('lost graph records: '+str(cpu)+' '+field)
    commands=rows(boot/'command-times.csv.gz')
    for row in commands:
        if row['clock']!='CLOCK_MONOTONIC':raise ValueError('mixed API/trace clocks')
        if row['errno']!='0' or row['partial']!='0' or row['recovery_pending']!='0':raise ValueError('failed switch command')
    spans=graph_spans(events,text(boot/'trace-kallsyms.gz'));matched=[]
    for span in spans:
        offers=[c for c in commands if int(c['begin_ns'])<=span['begin_ns'] and span['end_ns']<=int(c['end_ns'])]
        if len(offers)>1:raise ValueError('ambiguous command association')
        matched.append(dict(span,command=offers[0]['command'] if offers else'',operation=offers[0]['operation'] if offers else'outside command'))
    groups=[]
    for parent in [r for r in matched if r['function']=='stop_machine' and r['command']!='']:
        children=[r for r in matched if r['function']=='multi_cpu_stop' and parent['begin_ns']<=r['begin_ns'] and r['end_ns']<=parent['end_ns']]
        if len(children)!=cpus or {r['start_cpu'] for r in children}!=set(range(cpus)):raise ValueError('stop-machine lacks one complete stopper per CPU')
        if any(r['start_cpu']!=r['end_cpu'] for r in children):raise ValueError('stopper migrated')
        begin=max(r['begin_ns'] for r in children);end=min(r['end_ns'] for r in children)
        groups.append(dict(command=parent['command'],operation=parent['operation'],stop_machine_ns=parent['elapsed_ns'],
                           stopper_cpus=cpus,common_begin_ns=begin,common_end_ns=end,
                           common_stopper_residence_ns=max(0,end-begin),clock='CLOCK_MONOTONIC',
                           scope='observed common CPU-stopper residence;not an uninstrumented IRQ-off interval or whole patch pause'))
    if not groups:raise ValueError('no command-associated stop-machine interval')
    return matched,groups,commands
