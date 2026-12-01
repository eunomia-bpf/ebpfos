"""Summarise a tracefs window written by perf_guest.py (text on stdin with '-', or a gzip path): event counts, wakeup pairs, preemptions, on-CPU time by task name,
workqueue functions and run time, haproxy syscalls, lock events, stacks of haproxy wakeups."""
import collections,gzip,json,re,sys
LINE=re.compile(r'^\s*(.+)-(\d+)\s+\[(\d+)\]\s+\S+\s+([\d.]+):\s+(\w+):\s*(.*)$')
def norm(comm):return re.sub(r'\d+','N',comm.strip())
def main(path):
    counts=collections.Counter();wake=collections.Counter();cross=collections.Counter();switch=collections.Counter();preempt=collections.Counter()
    work=collections.Counter();sysc=collections.Counter();lock=collections.Counter();soft=collections.Counter();mm=collections.Counter()
    oncpu=collections.Counter();cur={};since={};wstart={};wdur=collections.Counter();stacks=collections.Counter();stack=None
    first=last=None
    stream=sys.stdin if path=='-' else gzip.open(path,'rt')
    for line in stream:
        if stack is not None and line.lstrip().startswith('=>'):
            stack.append(line.strip()[2:].strip().split('+')[0]);continue
        if stack is not None and 'kernel_stack' in line:continue
        if stack:
            stacks[' < '.join(stack[:8])]+=1
        stack=None
        m=LINE.match(line)
        if not m:continue
        comm,pid,cpu,ts,event,rest=m.groups();comm=norm(comm);ts=float(ts);c=int(cpu)
        first=ts if first is None else first;last=ts
        counts[event]+=1
        if event=='sched_wakeup':
            t=re.search(r'comm=(.+?) pid=\d+ prio=\d+ target_cpu=\s*(\d+)',rest)
            if t:
                wake[(comm,norm(t.group(1)))]+=1;cross['same_cpu' if int(t.group(2))==c else 'other_cpu']+=1
                if norm(t.group(1))=='haproxy':stack=[]
        elif event=='sched_switch':
            t=re.search(r'prev_comm=(.+?) prev_pid=\d+ prev_prio=\d+ prev_state=(\S+) ==> next_comm=(.+?) next_pid',rest)
            if t:
                if c in since:oncpu[cur[c]]+=ts-since[c]
                cur[c]=norm(t.group(3));since[c]=ts
                switch[(norm(t.group(1)),norm(t.group(3)))]+=1
                if t.group(2).startswith('R'):preempt[norm(t.group(1))]+=1
        elif event=='workqueue_execute_start':
            t=re.search(r'function (\S+)',rest);f=t.group(1) if t else rest;work[f]+=1;wstart[c]=(ts,f)
        elif event=='workqueue_execute_end':
            if c in wstart:
                t0,f=wstart.pop(c);wdur[f]+=ts-t0
        elif event=='sys_enter':
            t=re.search(r'NR (\d+)',rest);sysc[(comm,t.group(1) if t else rest)]+=1
        elif event=='contention_begin':
            lock[(comm,rest.split(' ')[-1])]+=1
        elif event.startswith('mmap_lock'):mm[(comm,event)]+=1
        elif event=='softirq_entry':
            t=re.search(r'vec=\d+ \[action=(\w+)\]',rest);soft[t.group(1) if t else rest]+=1
    top=lambda cn,n=25:[[list(k) if isinstance(k,tuple) else k,v] for k,v in cn.most_common(n)]
    print(json.dumps(dict(seconds=None if first is None else last-first,events=dict(counts),wakeups=top(wake),wakeup_cpu=dict(cross),switches=top(switch,12),
        preempted_by_comm=top(preempt),oncpu_seconds={k:round(v,4) for k,v in oncpu.most_common(12)},workqueue=top(work),
        workqueue_seconds={k:round(v,4) for k,v in wdur.items()},haproxy_syscalls=top(sysc),lock=top(lock),mmap_lock=top(mm),softirq=top(soft),
        haproxy_wakeup_stacks=top(stacks,12)),indent=1))
main(sys.argv[1])
