"""Summarise a tracefs window written by perf_guest.py: event counts by task name, wakeup pairs, preemptions, workqueue functions, haproxy syscalls, lock events."""
import collections,gzip,json,re,sys
LINE=re.compile(r'^\s*(.+)-(\d+)\s+\[(\d+)\]\s+\S+\s+([\d.]+):\s+(\w+):\s*(.*)$')
def norm(comm):return re.sub(r'\d+','N',comm.strip())
def main(path):
    counts=collections.Counter();wake=collections.Counter();cross=collections.Counter();switch=collections.Counter();preempt=collections.Counter()
    work=collections.Counter();sysc=collections.Counter();lock=collections.Counter();soft=collections.Counter();irq=collections.Counter();mm=collections.Counter()
    first=last=None
    for line in gzip.open(path,'rt'):
        m=LINE.match(line)
        if not m:continue
        comm,pid,cpu,ts,event,rest=m.groups();comm=norm(comm);ts=float(ts)
        first=ts if first is None else first;last=ts
        counts[event]+=1
        if event=='sched_wakeup':
            t=re.search(r'comm=(.+?) pid=\d+ prio=\d+ target_cpu=(\d+)',rest)
            if t:
                wake[(comm,norm(t.group(1)))]+=1;cross['same_cpu' if t.group(2).lstrip('0') in(cpu.lstrip('0'),'') or int(t.group(2))==int(cpu) else 'other_cpu']+=1
        elif event=='sched_switch':
            t=re.search(r'prev_comm=(.+?) prev_pid=\d+ prev_prio=\d+ prev_state=(\S+) ==> next_comm=(.+?) next_pid',rest)
            if t:
                switch[(norm(t.group(1)),norm(t.group(3)))]+=1
                if t.group(2).startswith('R'):preempt[norm(t.group(1))]+=1
        elif event=='workqueue_execute_start':
            t=re.search(r'function (\S+)',rest);work[t.group(1) if t else rest]+=1
        elif event=='sys_enter':
            t=re.search(r'NR (\d+)',rest);sysc[(comm,t.group(1) if t else rest)]+=1
        elif event in('contention_begin','contention_end'):
            lock[(comm,event,rest.split(' ')[-1] if event=='contention_begin' else '')]+=1
        elif event.startswith('mmap_lock'):mm[(comm,event)]+=1
        elif event=='softirq_entry':
            t=re.search(r'vec=\d+ \[action=(\w+)\]',rest);soft[t.group(1) if t else rest]+=1
        elif event=='irq_handler_entry':
            t=re.search(r'name=(\S+)',rest);irq[t.group(1) if t else rest]+=1
    top=lambda c,n=25:[[list(k) if isinstance(k,tuple) else k,v] for k,v in c.most_common(n)]
    print(json.dumps(dict(seconds=None if first is None else last-first,events=dict(counts),wakeups=top(wake),wakeup_cpu=dict(cross),switches=top(switch),
        preempted_by_comm=top(preempt),workqueue=top(work),haproxy_syscalls=top(sysc),lock=top(lock),mmap_lock=top(mm),softirq=top(soft),irq=top(irq)),indent=1))
main(sys.argv[1])
