"""Manual operation/version observations for the high-frequency switch experiment.

Reads retained trace/JSONL only. Unknown scope, incomplete operations, lost
events and absent pause probes stay explicit. No admission or publication.
"""
import argparse
from bisect import bisect_left,bisect_right
from collections import Counter, defaultdict, deque
import csv
import gzip
import heapq
import json
from pathlib import Path
import re
import statistics


def stamp(value):
    seconds, _, fraction = value.partition('.')
    return int(seconds)*1_000_000_000+int((fraction+'000000000')[:9])


def trace_records(lines):
    for number,line in enumerate(lines,1):
        if 'LOST' in line.upper() and 'EVENT' in line.upper():
            yield dict(kind='loss',line=number,raw=line.rstrip(),time_ns=0)
            continue
        match = re.search(r'-(\d+)\s+\[(\d+)\].*?\s(\d+\.\d+):\s+(.*)',line)
        if not match:
            continue
        pid,cpu,clock,message = match.groups()
        base = dict(time_ns=stamp(clock),pid=int(pid),cpu=int(cpu),line=number)
        yield from trace_message(base,message)


def trace_message(base,message):
    if 'M10V1 ' in message:
        fields = dict(re.findall(r'(\w+)=([^\s]+)',message.split('M10V1 ',1)[1]))
        kind = fields.pop('event',None)
        if not kind:
            yield dict(base,kind='unparsed',raw=message)
            return
        for key in ('pid','tgid','version','cycle','selection','rc'):
            if key in fields:
                fields[key] = int(fields[key],0)
        yield dict(base,**{'kind':kind},**fields)
    elif 'sched_process_fork:' in message:
        fields = dict(re.findall(r'(?:^|\s)(pid|child_pid)=(\d+)',message))
        if 'pid' in fields and 'child_pid' in fields:
            yield dict(base,kind='fork',parent=int(fields['pid']),child=int(fields['child_pid']))
    elif 'sched_process_exit:' in message:
        yield dict(base,kind='task_exit')
    else:
        event = next((name for name in ('workqueue_queue_work','workqueue_execute_start','workqueue_execute_end') if name+':' in message),None)
        if event:
            # Queue events print "work struct=ID"; stock execute events
            # print "work struct ID:" on the same frozen kernel.
            work = re.search(r'\bwork(?: struct)?(?:[=:]|\s+)([0-9a-fA-Fx]+)(?=\s|:|$)',message)
            if work:
                yield dict(base,kind={'workqueue_queue_work':'work_queue','workqueue_execute_start':'work_start','workqueue_execute_end':'work_end'}[event],work=work[1],raw_message=message)
        else:
            timer=re.search(r'hrtimer_(start|expire_entry|expire_exit|cancel):.*?hrtimer[=:]([0-9a-fA-Fx]+)',message)
            if timer:
                yield dict(base,kind={'start':'work_queue','expire_entry':'work_start','expire_exit':'work_end','cancel':'work_cancel'}[timer[1]],
                           work='hrtimer:'+timer[2],replace_pending=timer[1]=='start')

def distribution(values):
    values = sorted(values)
    if not values:
        return dict(count=0,status='open',reason='no observations')
    # Nearest-rank quantiles retain an actual measured duration.
    def rank(percent):
        return values[max(0,(len(values)*percent+99)//100-1)]
    return dict(count=len(values),status='observed',min_ns=values[0],median_ns=statistics.median(values),
                p95_ns=rank(95),p99_ns=rank(99),max_ns=values[-1])


def assess(records, *, streamed=False):
    if streamed:
        records=enumerate(records)
        window=False
    else:
        records = sorted(enumerate(records),key=lambda pair:(pair[1].get('time_ns',0),pair[0]))
        window=not any(event['kind']=='window_begin' for _,event in records)
    scopes, stacks, active, queued = {},defaultdict(list),{},defaultdict(deque)
    operations, works, switches, probes, gaps = [],[],[],[],[]
    pending_switch = {}
    counts = Counter()
    for _,event in records:
        kind,now,pid = event['kind'],event.get('time_ns',0),event.get('pid')
        if kind in ('loss','unparsed'):
            counts[kind]+=1
            continue
        if kind=='window_begin':
            window=True
        elif kind=='window_end':
            window=False
        elif kind=='scope':
            scopes[pid]=event['scope']
        elif kind=='fork':
            scopes[event['child']]=scopes.get(event['parent'],'unknown')
        elif kind=='task_exit':
            if stacks.get(pid):
                gaps.append(dict(reason='task exited with unfinished operation',pid=pid,count=len(stacks[pid])))
                stacks.pop(pid,None)
            scopes.pop(pid,None)
        elif kind in ('outer_enter','inner_enter','outer_exit'):
            if not window and (kind=='outer_enter' or not stacks[pid]):continue
            scope=scopes.get(pid,'unknown')
            if kind!='outer_exit':
                counts['entry_events']+=1
                counts['other_scope_entries']+=scope=='peer'
                counts['unknown_scope_entries']+=scope=='unknown'
            if kind=='outer_enter':
                stacks[pid].append(dict(pid=pid,task=event.get('task'),object=event.get('object'),
                    scope=scope,start_ns=now,versions=[event['version']],inner_entries=0))
            elif not stacks[pid]:
                counts['orphan_'+kind]+=1
            else:
                operation=stacks[pid][-1]
                if (event.get('task'),event.get('object')) != (operation['task'],operation['object']):
                    counts['identity_mismatch']+=1
                    gaps.append(dict(reason='task/object does not match active operation',event=event))
                    continue
                operation['versions'].append(event['version'])
                if kind=='inner_enter':
                    operation['inner_entries']+=1
                else:
                    stacks[pid].pop()
                    operation.update(end_ns=now,mixed=len(set(operation['versions']))>1)
                    operations.append(operation)
        elif kind=='transition_begin':
            key=(event['cycle'],event.get('selection'))
            if key in pending_switch:
                gaps.append(dict(reason='duplicate transition begin',event=event))
            pending_switch[key]=event
        elif kind=='transition_end':
            key=(event['cycle'],event.get('selection'))
            begin=pending_switch.pop(key,None)
            if begin is None:
                counts['orphan_transition_end']+=1
            else:
                switches.append(dict(cycle=event['cycle'],selection=event.get('selection'),
                    start_ns=begin['time_ns'],end_ns=now,duration_ns=now-begin['time_ns'],rc=event['rc']))
        elif kind=='work_queue':
            owner=stacks[pid][-1] if stacks[pid] else None
            if not window and owner is None:continue
            if event.get('replace_pending'):
                counts['replaced_pending_work']+=len(queued[event['work']]);queued[event['work']].clear()
            queued[event['work']].append(dict(work=event['work'],queue_ns=now,origin_pid=pid,
                origin_scope=scopes.get(pid,'unknown'),operation_start_ns=owner['start_ns'] if owner else None,
                origin_version=owner['versions'][0] if owner else None,
                queue_trace_part=event.get('trace_part'),queue_line=event.get('line'),
                queue_message=event.get('raw_message')))
        elif kind=='work_cancel':
            counts['cancelled_selected_work']+=sum(item.get('origin_scope')=='selected' for item in queued[event['work']])
            queued[event['work']].clear()
        elif kind=='work_start':
            if not window and not queued[event['work']]:continue
            if event['work'] in active:
                gaps.append(dict(reason='overlapping work executions at same address',event=event))
            item=queued[event['work']].popleft() if queued[event['work']] else dict(work=event['work'],queue_ns=None)
            active[event['work']]=dict(item,start_ns=now,worker_pid=pid,
                start_trace_part=event.get('trace_part'),start_line=event.get('line'))
        elif kind=='work_end':
            if not window and event['work'] not in active:continue
            item=active.pop(event['work'],None)
            if item is None:
                counts['orphan_work_end']+=1
            else:
                if item.get('origin_scope')=='selected':
                    works.append(dict(item,end_ns=now))
        elif kind=='probe':
            probes.append(event)
    unfinished=sum(len(rows) for rows in stacks.values())
    counts['unfinished_operations']=unfinished
    counts['unfinished_transitions']=len(pending_switch)
    counts['unfinished_work']=len(active)+sum(len(rows) for rows in queued.values())
    counts['unfinished_selected_work']=sum(item.get('origin_scope')=='selected' for item in active.values())+sum(
        item.get('origin_scope')=='selected' for rows in queued.values() for item in rows)
    paired=[op for op in operations if op['scope']=='selected' and op['inner_entries']]
    counts['closed_operations']=len(operations)
    counts['paired_selected_operations']=len(paired)
    counts['mixed_selected_operations']=sum(op['mixed'] for op in paired)
    counts['closed_without_inner']=sum(not op['inner_entries'] for op in operations)
    good=[row for row in switches if row['rc']==0]
    good.sort(key=lambda row:row['start_ns'])
    serial=all(good[i-1]['end_ns']<=good[i]['start_ns'] for i in range(1,len(good)))
    starts=[s['start_ns'] for s in good];ends=[s['end_ns'] for s in good]
    def crossing(start,end):
        if not serial:return [s for s in good if start<s['start_ns'] and end>s['end_ns']]
        return good[bisect_right(starts,start):bisect_left(ends,end)]
    counts['transitions']=len(switches)
    counts['successful_transitions']=len(good)
    counts['failed_transitions']=len(switches)-len(good)
    counts['operations_spanning_transition']=sum(bool(crossing(op['start_ns'],op['end_ns'])) for op in paired)
    crossed=[dict(work,crossed_cycles=[s['cycle'] for s in crossing(work['queue_ns'],work['end_ns'])])
             for work in works if work.get('queue_ns') is not None and work.get('origin_scope')=='selected']
    counts['deferred_completed_after_switch']=sum(bool(work['crossed_cycles']) for work in crossed)
    counts['operation_owned_deferred_after_switch']=sum(bool(work['crossed_cycles']) and work.get('operation_start_ns') is not None for work in crossed)
    counts['completed_origin_work']=len(crossed)
    for scope in ('selected','peer'):
        samples=sorted((p for p in probes if p.get('scope')==scope),key=lambda p:p['start_ns'])
        probe_starts=[p['start_ns'] for p in samples];probe_ends=[p['end_ns'] for p in samples]
        ordered=probe_ends==sorted(probe_ends)
        for switch in switches:
            candidates=(samples[bisect_right(probe_ends,switch['start_ns']):bisect_left(probe_starts,switch['end_ns'])]
                        if ordered else [p for p in samples if p['start_ns']<switch['end_ns'] and p['end_ns']>switch['start_ns']])
            overlap=[p['end_ns']-p['start_ns'] for p in candidates]
            switch[scope+'_probe_gap_ns']=max(overlap) if overlap else None
    coverage=[]
    coverage.extend(row['reason'] for row in gaps)
    if not serial:coverage.append('policy transition intervals overlap')
    for key in ('loss','unparsed','unknown_scope_entries','unfinished_operations','unfinished_transitions','unfinished_selected_work','identity_mismatch','orphan_outer_exit'):
        if counts[key]:coverage.append(key+':'+str(counts[key]))
    if not paired:coverage.append('no closed selected operation reached both functions')
    if not good:coverage.append('no successful transition record')
    if not counts['operations_spanning_transition']:coverage.append('no paired operation demonstrably spanned a complete transition interval')
    if not counts['deferred_completed_after_switch']:coverage.append('no operation-owned work completion demonstrably crossed a complete transition interval')
    pauses={selection:distribution([s['duration_ns'] for s in good if s['selection']==selection]) for selection in (1,2)}
    probes_out={scope:distribution([s[scope+'_probe_gap_ns'] for s in good if s[scope+'_probe_gap_ns'] is not None]) for scope in ('selected','peer')}
    return dict(report_only=True,counts=dict(counts),coverage='open' if coverage else 'observed',open_reasons=coverage,
        control_latency=pauses,overlapping_probe_completion_gap=probes_out,
        quiescent_pause=dict(status='open',reason='policy syscall duration and probe gaps do not measure an all-CPU quiescent interval'),
        deferred_version_inheritance=dict(status='open',reason='work completion timing alone does not record the callback composition decision'),
        operations=operations,work_completions=crossed,switches=switches,gaps=gaps,
        unfinished_work_rows=[dict(item,state='running')for item in active.values()]+[
            dict(item,state='queued')for rows in queued.values()for item in rows],
        boundary='finite instrumented observations; zero observed mixtures requires its denominator and retained capture-loss record')


def read_records(paths):
    from runtime.measure.native_trace import events,trace_text
    for path in paths:
        if path.name.endswith('.trace-parts.json.gz'):
            for row in events(path):
                base=dict(time_ns=row['monotonic_ns'],pid=row['pid'],cpu=row['cpu'],line=row['line'],trace_part=row['trace_part'])
                yield from trace_message(base,row['event']+': '+row['detail'])
            continue
        opener=trace_text if path.suffix=='.gz' else lambda p:open(p,'rt')
        with opener(path) as stream:
            if '.jsonl' in path.name:
                yield from (json.loads(line) for line in stream if line.strip())
            else:
                yield from trace_records(stream)


def loss_state(observations,expected_cpus):
    required=('overrun','commit overrun','dropped events')
    complete=(set(row.get('cpu') for row in observations)==set(range(expected_cpus)) and
              all(all(key in row for key in required) for row in observations))
    lost=sum(row.get(key,0) for row in observations for key in required)
    return dict(status='observed' if complete and not lost else 'open',complete_cpus=complete,
        lost_counter_sum=lost,observations=observations,
        reason='complete zero-loss per-CPU snapshots' if complete and not lost else 'per-CPU loss counters are missing or nonzero')


def trace_loss(paths,expected_cpus):
    observations=[]
    for source in paths:
        files=sorted([*source.rglob('stats'),*source.rglob('stats.gz')]) if source.is_dir() else [source]
        for path in files:
            cpu=re.search(r'cpu(\d+)',str(path))
            with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open())as stream:
                content=stream.read()
            fields={key:int(value) for key,value in re.findall(r'^(overrun|commit overrun|dropped events):\s*(\d+)',content,re.M)}
            observations.append(dict(fields,cpu=int(cpu[1]) if cpu else None,file=str(path)))
    return loss_state(observations,expected_cpus)


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--input',type=Path,action='append',required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--trace-stats',type=Path,action='append',default=[])
    parser.add_argument('--expected-cpus',type=int,default=4)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(report_only=True,inputs=[str(p) for p in args.input],build=False,guest=False)))
        return
    streamed=any(path.name.endswith('.trace-parts.json.gz')for path in args.input)
    if streamed:
        # CPU parts are decoded in parallel by the shared trace reader. Small
        # probe inputs are ordered independently; no full trace is materialized.
        streams=[read_records([path]) if path.name.endswith('.trace-parts.json.gz')else
                 iter(sorted(read_records([path]),key=lambda row:row.get('time_ns',0)))for path in args.input]
        result=assess(heapq.merge(*streams,key=lambda row:row.get('time_ns',0)),streamed=True)
        result['window_policy']='explicit controller window for streamed per-CPU capture'
    else:
        result=assess(read_records(args.input))
    result['capture_loss']=trace_loss(args.trace_stats,args.expected_cpus)
    if result['capture_loss']['status']=='open':
        result['coverage']='open';result['open_reasons'].append(result['capture_loss']['reason'])
    args.out.mkdir(parents=True,exist_ok=True)
    for name in ('operations','work_completions','switches','gaps','unfinished_work_rows'):
        with (args.out/(name+'.jsonl')).open('w') as stream:
            for row in result.pop(name):stream.write(json.dumps(row)+'\n')
    (args.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    with (args.out/'counts.csv').open('w',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['metric','count']);writer.writerows(sorted(result['counts'].items()))
    print(json.dumps(result))


if __name__=='__main__':main()
