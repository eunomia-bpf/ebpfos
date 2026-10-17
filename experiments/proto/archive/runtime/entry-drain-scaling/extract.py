#!/usr/bin/env python3
"""Extract protocol verdicts and descriptive timing statistics from retained KVM output."""
import argparse,csv,gzip,io,json,re,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
PHASES=('empty','close','idle_scan','busy_scan','drained_scan','reopen','complete','reserve','late_refused')
def decoded(path):return gzip.decompress(path.read_bytes()).decode()
def read(path):return list(csv.DictReader(io.StringIO(decoded(path))))
def write(name,rows):
 with (HERE/name).open('w') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def quantile(values,fraction):
 values=sorted(values);index=(len(values)-1)*fraction;lo=int(index);hi=min(lo+1,len(values)-1)
 return round(values[lo]+(values[hi]-values[lo])*(index-lo),3)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--attempt',type=Path,action='append',default=[]);a=p.parse_args();raw=a.raw
 native=read(raw/'native/cases.csv.gz');compiled=read(raw/'compiled/cases.csv.gz')
 assert native==compiled and len(native)==13635
 assert all(r['errors']=='0' for r in native)
 context=json.loads(decoded(raw/'context.json.gz'))
 summary=[];timings=[];samples_by_mode={}
 for mode in ('native','compiled'):
  verdict=read(raw/mode/'verdict.csv.gz');assert verdict==[dict(observations='13635',errors='0')]
  samples=read(raw/mode/'timings.csv.gz');assert len(samples)==13635
  indexed={}
  for r in samples:
   key=(int(r['copy']),int(r['entries']),int(r['held']),int(r['trial']))
   indexed.setdefault(key,{})[r['phase']]=int(r['elapsed_ns'])
  samples_by_mode[mode]=indexed
  groups=defaultdict(list)
  for (copy,n,held,trial),phases in indexed.items():
   final_scan='drained_scan' if held else 'idle_scan'
   phases['close_scan_reopen']=sum(phases[s] for s in ('close',final_scan,'reopen'))
   for phase,value in phases.items():
    if phase=='setup':continue
    clocks=3 if phase=='close_scan_reopen' else 1
    groups[(copy,n,held,phase)].append((value,value-clocks*phases['empty']))
  for (copy,n,held,phase),values in sorted(groups.items()):
   assert len(values)==101
   observed=[v[0] for v in values];adjusted=[v[1] for v in values]
   timings.append(dict(mode=mode,copy=copy,entries=n,inventory_records=n,held=held,phase=phase,samples=len(values),p25_ns=quantile(observed,.25),median_ns=statistics.median(observed),p75_ns=quantile(observed,.75),p95_ns=quantile(observed,.95),adjusted_median_ns=statistics.median(adjusted),raw=str(raw)))
  for n in (8,32,128):
   for held in (0,1):
    for phase in ('close','drained_scan' if held else 'idle_scan','reopen','close_scan_reopen'):
     selected=[r for r in timings if r['mode']==mode and r['entries']==n and r['held']==held and r['phase']==phase]
     medians=[r['median_ns'] for r in selected]
     summary.append(dict(mode=mode,entries=n,inventory_records=n,held=held,phase=phase,samples=303,median_of_load_medians_ns=statistics.median(medians),min_load_median_ns=min(medians),max_load_median_ns=max(medians),adjusted_median_of_load_medians_ns=statistics.median(r['adjusted_median_ns'] for r in selected),errors=0,raw=str(raw)))
 write('timings.csv',timings);write('measurements.csv',summary)
 admissions=read(raw/'compiled/admission.csv.gz');assert len(admissions)==3
 records=[]
 expected=('ebpfos_execution_begin_bound','ebpfos_execution_close','ebpfos_execution_reopen','ebpfos_execution_change','ebpfos_execution_snapshot','ebpfos_drain_begin','ebpfos_drain_consider','ebpfos_drain_finish')
 for r in admissions:
  assert r['load_rc']=='0'
  log=decoded(raw/'compiled'/('verifier-'+r['copy']+'.log.gz'))
  work=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log)
  assert work and work[2]=='1000000' and all("('"+name+"') is safe" in log for name in expected)
  records.append(dict(**r,processed=work[1],limit=work[2],total_states=work[3],peak_states=work[4],independently_verified_runtime_functions=len(expected),image_sha256=context['image_sha256'],raw=str(raw)))
 write('admission.csv',records)
 null=decoded(raw/'null/verifier-0.log.gz');assert 'expected to be non-NULL' in null
 assert decoded(raw/'null/control.rc.gz').strip()=='0'
 attempts=[]
 for attempt in [*a.attempt,raw]:
  build_fail=(attempt/'failure.log.gz').exists()
  verdict='build failed' if not (attempt/'native/control.rc.gz').exists() else 'native executed'
  diagnostic=''
  if (attempt/'compiled/admission.csv.gz').exists():
   admission=read(attempt/'compiled/admission.csv.gz')
   verdict+='; compiled '+('admitted' if admission[0]['load_rc']=='0' else 'rejected')
   log=decoded(attempt/'compiled/verifier-0.log.gz')
   if admission[0]['load_rc']=='-28':diagnostic='ENOSPC; retained verifier log bytes='+str(len(log.encode()))
   for line in log.splitlines():
    if 'Processed 1000001' in line or "invalid mem access 'mem_or_null'" in line:diagnostic=line
  attempts.append(dict(raw=str(attempt),outcome=verdict,completed=0 if build_fail else 1,diagnostic=diagnostic))
 write('attempts.csv',attempts)
 print('13,635 matching observations; three admitted copies; checked NULL call refused')
 print('Image '+context['image_sha256'])
 print('Compiled idle close / scan / reopen / total medians (ns):')
 for n in (8,32,128):print(n,[r['median_of_load_medians_ns'] for r in summary if r['mode']=='compiled' and r['entries']==n and not r['held']])
if __name__=='__main__':main()
