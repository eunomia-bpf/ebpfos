#!/usr/bin/env python3
"""Extract the small entry plan and KVM rollback measurements."""
import argparse,csv,gzip,json,statistics
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True)
 def write(name,rows,fields):
  with (a.out/(name+'.csv')).open('w',newline='') as stream:
   writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
 def read(name):return list(csv.DictReader(gzip.open(a.run/name,'rt')))
 for mode in ['native','compiled']:
  for kind in ['checks','candidates']:
   rows=read(mode+'/'+kind+'.csv.gz');write(mode+'-'+kind,rows,list(rows[0]))
  serial=gzip.decompress((a.run/(mode+'-serial.log.gz')).read_bytes()).replace(b'\r',b'')
  rows=[]
  for channel in ['tty','printk']:
   for i in range(128):
    count=serial.count(('RT8250 '+channel+f' {i:03d}\n').encode());assert count==1
    rows.append(dict(channel=channel,sequence=i,deliveries=count))
  write(mode+'-console',rows,['channel','sequence','deliveries'])
 plan=[json.loads(line) for line in gzip.open(a.run/'entry-plan.jsonl.gz','rt')]
 entries=[r for r in plan if r['kind']=='entry'];edges=[r for r in plan if r['kind']!='entry']
 write('entries',entries,['function','origin','holder','slot','byte_offset','btf_function','btf_prototype','arguments','result','replacement_result_supported'])
 write('holders-and-open-calls',edges,['kind','caller','source','destination','operand'])
 names={r['function'] for r in csv.DictReader(open(Path(__file__).resolve().parents[2]/'wk-module-cut/members.csv')) if r['module']=='drivers/tty/serial/8250'}
 verdicts={r['function']:r for r in map(json.loads,gzip.open(a.run/'wk-verdicts.jsonl.gz','rt')) if r['function'] in names}
 assert len(verdicts)==129
 write('wk-functions',[verdicts[n] for n in sorted(verdicts)],['function','compiled','admitted','own_body_verdict','verification','instructions','compiler_stage','compiler_message'])
 summary=[]
 for mode in ['native','compiled']:
  history=read(mode+'/candidates.csv.gz');checks=read(mode+'/checks.csv.gz')
  failures=[r for r in history if r['failure']!='0' and r['count']=='0' and r['operation']=='0']
  assert len(failures)==1
  summary.append(dict(mode=mode,checks=len(checks),failed_checks=sum(r['pass']!='1' for r in checks),maximum_owned=max(int(r['count']) for r in history),rollback_prefix=128,refusal_and_cleanup_ns=failures[0]['nanoseconds'],switches=0,replaced_source_functions=0,console_records=256))
 write('summary',summary,list(summary[0]));assert sum(p.stat().st_size for p in a.out.glob('*.csv'))<=1000000
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
