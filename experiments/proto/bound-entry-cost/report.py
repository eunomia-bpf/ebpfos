#!/usr/bin/env python3
"""Extract retained KVM observations without rerunning them."""
import argparse,csv,gzip,io,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def quantile(xs,q):
 x=sorted(xs);p=(len(x)-1)*q;i=int(p);return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(p-i)
def write(name,rs):
 if not rs:return
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def groups(data,keys,value):
 d={}
 for r in data:d.setdefault(tuple(r[k] for k in keys),[]).append(value(r))
 return [dict(zip(keys,k),samples=len(v),p50=statistics.median(v),p95=quantile(v,.95),p99=quantile(v,.99)) for k,v in sorted(d.items())]
def page(start,length,word):
 mask=(1<<64)-1;aligned=((start+4095)&mask)&~4095
 if start&4095:length=(length+start-aligned)&mask
 if aligned>((~length)&mask):length=(~aligned)&mask
 pages=length>>12
 return aligned if not pages else (aligned+((word%pages)<<12))&mask
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 data=[];paired=[];programs=[];real=[];joined=[];clocks=[]
 for arm in ('native','compiled'):
  for r in rows(raw/arm/'samples.csv.gz'):data.append(dict(arm=arm,**r))
  for r in rows(raw/arm/'programs.csv.gz'):programs.append(dict(scope='activation',arm=arm,**r))
  for r in rows(raw/arm/'samples.csv.gz'):
   if arm!='compiled' or r['mode'] not in ('1','2','3','5'):continue
   ref='4' if r['mode']=='5' else '0'
   baseline=next(x for x in data if x['arm']==arm and x['copy']==r['copy'] and x['mode']==ref and x['repetitions']==r['repetitions'] and x['trial']==r['trial'])
   paired.append(dict(copy=r['copy'],mode=r['mode'],baseline=ref,repetitions=r['repetitions'],trial=r['trial'],delta_ns=(int(r['elapsed_ns'])-int(baseline['elapsed_ns']))/int(r['repetitions'])))
 write('activation.csv',groups(data,['arm','copy','mode','repetitions'],lambda r:int(r['elapsed_ns'])/int(r['repetitions'])))
 write('activation-differences.csv',groups(paired,['copy','mode','baseline','repetitions'],lambda r:r['delta_ns']))
 for arm in ('attribute','oracle'):
  if not (raw/arm/'real-source.csv.gz').exists():continue
  source=rows(raw/arm/'real-source.csv.gz');words=rows(raw/arm/'real-words.csv.gz')
  for r in source:
   elapsed=int(r['end'])-int(r['begin']);real.append(dict(arm=arm,**r,elapsed_ns=elapsed))
   if r['observer']=='1':
    matches=[w for w in words if w['clock']==r['clock'] and w['task']==r['task'] and int(r['begin'])<=int(w['time'])<=int(r['end'])]
    assert len(matches)==1,(arm,r,matches)
    expected=page(int(r['start']),int(r['range']),int(matches[0]['word']));assert expected==int(r['result'])
    joined.append(dict(arm=arm,clock=r['clock'],index=r['index'],task=r['task'],start=r['start'],range=r['range'],word=matches[0]['word'],result=r['result'],expected=expected))
  clocks.extend(dict(arm=arm,**r) for r in rows(raw/arm/'clocks.csv.gz'))
 write('real-entry.csv',groups(real,['arm','compiled','clock','observer'],lambda r:r['elapsed_ns']));write('source-matches.csv',joined);write('clocks.csv',clocks)
 sample=rows(raw/'attribute/samples.csv.gz');write('attribution.csv',groups(sample,['clock','observer','mode','copy','repetitions'],lambda r:int(r['elapsed_ns'])/int(r['repetitions'])))
 write('checks.csv',rows(raw/'compiled/checks.csv.gz'));write('switches.csv',rows(raw/'compiled/bindings.csv.gz'))
 # Separate schemas retain the actual admission identities.
 write('activation-admission.csv',[{k:v for k,v in r.items() if k not in ('scope','arm')} for r in programs if r['arm']=='compiled'])
 write('attribution-admission.csv',rows(raw/'attribute/programs.csv.gz'))
 attempts=[]
 for r in sorted((raw/'attempts').iterdir()):
  fail=r/'failure.log.gz';status='failed' if fail.exists() else 'complete' if r.name.endswith('build') or (raw/r.name/'control.rc.gz').exists() else 'interrupted_or_running'
  detail=gzip.decompress(fail.read_bytes()).decode().splitlines()[-1] if fail.exists() else ''
  attempts.append(dict(attempt=r.name,status=status,detail=detail))
 write('attempts.csv',attempts)
 historical=raw.parent/'rt-busybox-random-link-20261015-02';events=[];intervals=[]
 for arm in ('native','compiled'):
  log=gzip.decompress((historical/arm/'kernel.log.gz').read_bytes()).decode()
  for number,line in enumerate(log.splitlines()):
   if 'clocksource: Switched to clocksource' in line or 'Marking clocksource tsc unstable' in line:events.append(dict(arm=arm,line=number+1,event=line))
  source=rows(historical/arm/'random-link-samples.csv.gz');words=rows(historical/arm/'random-link-words.csv.gz')
  for r in source:
   matches=[w for w in words if w['task']==r['task'] and int(r['begin'])<=int(w['time'])<=int(r['end'])];assert len(matches)==1
   stamp=int(matches[0]['time']);intervals.append(dict(arm=arm,version=r['version'],index=r['index'],before_rng_return=stamp-int(r['begin']),after_rng_return=int(r['end'])-stamp,total=int(r['end'])-int(r['begin'])))
 write('historical-clocks.csv',events);write('historical-intervals.csv',intervals)
 print('extracted',len(data),'activation windows;',len(sample),'attribution windows;',len(real),'real-entry intervals;',len(joined),'RNG matches')
if __name__=='__main__':main()
