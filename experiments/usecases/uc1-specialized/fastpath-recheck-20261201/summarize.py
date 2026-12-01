"""Sweep, per-arm and per-pair tables of the fast-path recheck (2026-12-01): python3 summarize.py [raw directory]."""
import csv,json,statistics,sys
from pathlib import Path
RAW=Path(sys.argv[1] if len(sys.argv)>1 else '/workspaces/store/trees/edit-loop-native/raw/fastrecheck-20261201')
HERE=Path(__file__).resolve().parent
SERVICES=['apache','memcached','redis','haproxy']
CONDITIONS=[('cohort','service alone'),('peer','peer wrk, 32 connections'),('before','32 connections')]
def sweep_table():
 rows=[];print('## Native sweep (10 s windows, two ascending passes)\n')
 for service in SERVICES:
  path=RAW/('sweep-'+service)/'result.json'
  if not path.exists():continue
  data=json.loads(path.read_text()).get('sweep')
  if not data:continue
  print('### '+service+'\n\n|connections|req/s pass 0|req/s pass 1|mean p50 ms|mean p99 ms|client CPU s per window|guest idle fraction|errors|\n|---:|---:|---:|---:|---:|---:|---:|---:|')
  levels={}
  for row in data['rows']:levels.setdefault(row['connections'],[]).append(row)
  best=[]
  for level,items in sorted(levels.items()):
   mean=lambda key:statistics.mean(x[key]for x in items if x.get(key)is not None)
   cpu=statistics.mean(sum(x['client_cpu_seconds'].values())for x in items)
   idle=statistics.mean(x['guest_cpu_jiffies']['idle']/sum(x['guest_cpu_jiffies'].values())for x in items)
   errors=sum(len(x.get('errors',[]))+(1 if x['returncode']else 0)for x in items)
   rps=[x['service_rps']for x in items];best.append((level,statistics.mean(rps),errors))
   print('|%d|%s|%.3f|%.3f|%.1f|%.3f|%d|'%(level,'|'.join('%.2f'%v for v in rps),mean('service_p50_ms'),mean('service_p99_ms'),cpu,idle,errors))
   rows.append(dict(service=service,connections=level,rps_pass0=rps[0],rps_pass1=rps[-1],p50_ms=mean('service_p50_ms'),p99_ms=mean('service_p99_ms'),client_cpu_s=cpu,guest_idle_fraction=idle,errors=errors))
  top=max(b[1]for b in best);chosen=min(b[0]for b in best if b[1]>=0.95*top and b[2]==0)
  print('\nSaturating level (smallest with mean req/s at least 0.95 of the maximum %.2f and no errors): %d\n'%(top,chosen))
 if rows:
  with (HERE/'sweep.csv').open('w',newline='')as out:
   writer=csv.DictWriter(out,list(rows[0]));writer.writeheader();writer.writerows(rows)
def arm_row(service,condition,row):
 r=row.get('result')or{};c=row.get('contention')or{};j=r.get('guest_cpu_jiffies')or{};cpu=r.get('client_cpu_seconds')or{};failures=row.get('http_failures')or{}
 share=r.get('fast_path_share')
 if service=='redis'and row['arm']=='candidate'and r.get('kernel_get_replies')is not None:share=r['kernel_get_replies']/1000000
 return dict(service=service,condition=condition,pair=row['pair'],arm=row['arm'],connections=r.get('connections'),peer=r.get('peer'),
  rps=row.get('http_rps',row.get('get_rps')),p50_ms=row.get('http_p50_ms',row.get('get_p50_ms')),p99_ms=row.get('http_p99_ms',row.get('get_p99_ms')),
  errors=sum(failures.values())+(1 if(row.get('controller_rc')or'0').strip()!='0'else 0),
  client_cpu_s=sum(cpu.values())if cpu else None,guest_idle_fraction=j['idle']/sum(j.values())if j else None,
  host_load1_max=c.get('host_load1_max'),host_vcpu_wait_ms=c.get('host_vcpu_runqueue_wait_ms'),peer_rps=row.get('peer_http_rps'),fast_path_share=share)
def main():
 sweep_table();arms=[];pairs=[]
 for service in SERVICES:
  for prefix,label in CONDITIONS:
   path=RAW/(prefix+'-'+service)/'arms.json'
   if not path.exists():continue
   rows=[arm_row(service,prefix,row)for row in json.loads(path.read_text())];arms+=rows
   print('## %s, %s (%s)\n\n|pair|arm|req/s|p50 ms|p99 ms|errors|client CPU s|guest idle|load1 max|vCPU wait ms|peer req/s|fast share|\n|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'%(service,prefix,label))
   fmt=lambda v,f:'-'if v is None else f%v
   for row in rows:print('|%d|%s|%s|%s|%s|%d|%s|%s|%s|%s|%s|%s|'%(row['pair'],row['arm'],fmt(row['rps'],'%.2f'),fmt(row['p50_ms'],'%.3f'),fmt(row['p99_ms'],'%.3f'),row['errors'],fmt(row['client_cpu_s'],'%.1f'),fmt(row['guest_idle_fraction'],'%.3f'),fmt(row['host_load1_max'],'%.2f'),fmt(row['host_vcpu_wait_ms'],'%.0f'),fmt(row['peer_rps'],'%.2f'),fmt(row['fast_path_share'],'%.4f')))
   ratios=[]
   for pair in sorted({r['pair']for r in rows}):
    a={r['arm']:r for r in rows if r['pair']==pair}
    if len(a)==2 and a['control']['rps']and a['candidate']['rps']:ratios.append(a['candidate']['rps']/a['control']['rps']);pairs.append(dict(service=service,condition=prefix,pair=pair,control_rps=a['control']['rps'],candidate_rps=a['candidate']['rps'],ratio=ratios[-1]))
   print('\nCandidate/control per pair: %s; median %.3f\n'%(', '.join('%.3f'%x for x in ratios),statistics.median(ratios)if ratios else float('nan')))
 for name,rows in (('arms.csv',arms),('pairs.csv',pairs)):
  if rows:
   with (HERE/name).open('w',newline='')as out:
    writer=csv.DictWriter(out,list(rows[0]));writer.writeheader();writer.writerows(rows)
main()
