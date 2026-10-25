#!/usr/bin/env python3
"""Compare the scoped compiler repair and read shared named-runtime receipts."""
import argparse,csv,gzip,io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import write
from runtime.link.batch_report import report as batch_report,diag

def read(path):return json.loads(gzip.decompress(path.read_bytes()))

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 arms={arm:{r['function']:r for r in read(raw/arm/'verified.json.gz')}for arm in ['before','after']}
 prepared={arm:{r['function']:r for r in read(raw/arm/'prepared.json.gz')}for arm in arms}
 assert arms['before'].keys()==arms['after'].keys()
 comparison=[];totals=[]
 for name,before in sorted(arms['before'].items()):
  after=arms['after'][name];assert before['source_sha256']==after['source_sha256']
  row=dict(id=before['id'],function=name,module=before.get('module',''),source_sha256=before['source_sha256'],object_equal=(before['elf_sha256']==after['elf_sha256'])if before['ready']and after['ready']else'')
  for arm,r in [('before',before),('after',after)]:
   v=r.get('verdict',{});e=prepared[arm].get(name,{})
   reason=e.get('reason','');details=e.get('diagnostic',{}).get('refused',[])
   if details:reason=';'.join(dict.fromkeys(x.get('status','')for x in details[0].get('dependencies',[])))or details[0]['status']
   row.update({arm+'_compiled':int(r['ready']),arm+'_admitted':int(bool(v.get('admitted')and v.get('load_verification')=='admitted')),arm+'_own':v.get('own_body_verdict',''),arm+'_entry':e.get('status','not_offered'),arm+'_reason':reason or v.get('diagnostic','')or v.get('verifier_message','')or r.get('diagnostic',''),arm+'_object':r.get('elf_sha256','')})
  comparison.append(row)
 write(out/'functions.csv',comparison)
 for arm,rows in arms.items():
  values=list(rows.values());entries=list(prepared[arm].values())
  totals.append(dict(arm=arm,selected=len(values),compiled=sum(r['ready']for r in values),admitted=sum(bool(r.get('verdict',{}).get('admitted')and r['verdict'].get('load_verification')=='admitted')for r in values),incomplete=sum(r.get('verdict',{}).get('own_body_verdict')=='measurement_incomplete'for r in values),emitted=sum(r['status']=='emitted'for r in entries)))
 write(out/'stages.csv',totals)
 assert all(r['after_admitted']>=r['before_admitted']for r in comparison)
 changed=[r for r in comparison if r['object_equal']is False];assert [r['function']for r in changed]==['hid_parser_reserved']
 write(out/'changed.csv',changed)
 assert all(r['after_entry']=='emitted'for r in comparison if r['before_entry']=='emitted')
 selection=[]
 for name,r in sorted(arms['after'].items()):
  v=r['verdict'];item=dict(id=r['id'],function=name,module=r.get('module',''))
  if name not in prepared['after']:
   message=v.get('diagnostic','')or v.get('load_verifier_message','')or v.get('verifier_message','')or r.get('diagnostic','')
   item.update(stage=r['stage']if not r['ready']else'admission',reason=message,
               category=('compiler:'+r['stage'])if not r['ready']else'admission:'+diag.classify(message))
  selection.append(item)
 manifest=out/'selection.json.gz';manifest.write_bytes(gzip.compress(json.dumps(selection).encode()))
 try:result=batch_report(manifest,raw/'after/prepared.json.gz',raw/'runtime',out,raw/'runtime-baseline.json.gz')
 finally:manifest.unlink()
 checks=[]
 for arm in ['native','compiled']:
  run=raw/'runtime'/arm
  phases=list(csv.DictReader(io.StringIO(gzip.decompress((run/'workload-status.csv.gz').read_bytes()).decode())))
  for phase in phases:
   text=gzip.decompress((run/('workload-'+phase['phase']+'.log.gz')).read_bytes()).decode()
   values=list(csv.reader(line for line in text.splitlines()if line.count(',')==3));assert len(values)==536 and all(row[3]=='1'for row in values)
   checks.append(dict(arm=arm,phase=phase['phase'],checks=len(values),failures=0))
 write(out/'workload.csv',checks)
 control=read(raw/'host-final.json.gz');summary=json.loads(control['stdout']);source_control=read(raw/'source-controls.json.gz')
 write(out/'controls.csv',[dict(suite='address_value_arguments',rc=control['rc'],positive=summary['positive_cases'],negative=summary['excluded_cases'],scope='host only'),dict(suite='source_pipeline',rc=source_control['rc'],positive='',negative='',scope='three host tests; actual partial KVM records retained')])
 print(json.dumps(dict(stages=totals,changed=len(changed),**result)))

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.raw,a.out)
if __name__=='__main__':main()
