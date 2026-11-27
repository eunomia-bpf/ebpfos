"""Read the retained receive diagnostic; never rerun its workload."""
import argparse,bisect,collections,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from runtime.measure.native_trace import trace_text,EVENT_LINE,DETAIL_FIELDS,trace_statistics
from tools.kvm_guest.rip_sampler import symbols_of
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();r=a.out;run=r/'run'
def read(n):return gzip.open(run/(n+'.gz'),'rt').read()
before=json.loads(read('profile-before.json'));after=json.loads(read('profile-after.json'));seconds=(after['monotonic_ns']-before['monotonic_ns'])/1e9
threads=[]
for one in before['tasks']:
 two=next(t for t in after['tasks']if t['tid']==one['tid']);x=one['stat'].rsplit(')',1)[1].split();y=two['stat'].rsplit(')',1)[1].split();row=dict(tid=one['tid'],comm=one['comm'].strip(),user_seconds=(int(y[11])-int(x[11]))/100,system_seconds=(int(y[12])-int(x[12]))/100)
 for k in ['voluntary_ctxt_switches','nonvoluntary_ctxt_switches']:
  get=lambda t:int(next(l.split(':')[1]for l in t['status'].splitlines()if l.startswith(k+':')))
  row[k]=get(two)-get(one)
 threads.append(row)
bounds={};events=collections.Counter();wakes=collections.Counter()
with trace_text(run/'redis.trace-parts.json.gz')as lines:
 for line in lines:
  m=EVENT_LINE.match(line)
  if not m:continue
  ts=int(m['seconds'])*10**9+int(m['fraction'].ljust(9,'0')[:9]);detail=m['detail'];e=m['event']
  if 'GET_START' in detail:bounds['start']=ts
  if 'GET_END' in detail:bounds['end']=ts
  if 'start'not in bounds or'end'in bounds:continue
  events[e]+=1;fields=dict(DETAIL_FIELDS.findall(detail))
  if e=='sched_wakeup':wakes[int(fields['pid'])]+=1
rips=json.loads(gzip.decompress((r/'profile-rips.json.gz').read_bytes()));kernel=collections.Counter();user=collections.Counter();unknown=0
kall=r/'profile-kallsyms';kall.write_text(read('profile-kallsyms'));starts,names=symbols_of(kallsyms=kall)
prepared=json.loads((r/'prepared.json').read_text());bins={k:prepared['files']['usr/local/bin/'+k]for k in ['redis-server','redis-benchmark']};maps={};symbols={}
for k,f in bins.items():
 maps[k]=[];text=read('redis-'+str(before['tasks'][0]['pid'])+'.maps')if k=='redis-server'else read('benchmark-maps')
 for line in text.splitlines():
  parts=line.split()
  if len(parts)>5 and 'x'in parts[1]and parts[-1].endswith('/'+k):
   lo,hi=[int(v,16)for v in parts[0].split('-')];maps[k].append((lo,hi,int(parts[2],16)))
 symbols[k]=symbols_of(vmlinux=f)
for ip in rips:
 if ip>=0xffff800000000000:
  i=bisect.bisect_right(starts,ip)-1;kernel[names[i]if i>=0 else'unknown']+=1;continue
 options=[]
 for k,ranges in maps.items():
  if any(lo<=ip<hi for lo,hi,_ in ranges):
   ss,nn=symbols[k];i=bisect.bisect_right(ss,ip)-1;options.append(k+':'+(nn[i]if i>=0 else'unknown'))
 if options:user[' | '.join(options)]+=1
 else:unknown+=1
summary=dict(window_seconds=seconds,thread_cpu=threads,trace_bounds=bounds,event_counts=dict(events),wakeups={str(k):v for k,v in wakes.items()},trace_stats=trace_statistics(run/'redis.trace-parts.json.gz'),samples=len(rips),kernel_samples=sum(kernel.values()),application_address_matches=sum(user.values()),unmatched_samples=unknown,kernel_symbols=kernel.most_common(),application_symbols=user.most_common(),limits=['RIP-only sampler has no PID join;overlapping application mappings remain ambiguous','CPU stat units USER_HZ100;thread schedstat unavailable','profiled GET only,not a paired gain or a repeated cohort','aggregate sample spacing/coverage is not an exact causal time decomposition'])
(r/'profile-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items()if k not in ['kernel_symbols','application_symbols']}));print('kernel top',kernel.most_common(20));print('application top',user.most_common(8))
