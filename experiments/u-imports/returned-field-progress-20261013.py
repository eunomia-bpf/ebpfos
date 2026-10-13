#!/usr/bin/env python3
"""Selected constructor summaries and unchanged core bodies; no image batch."""
import argparse,csv,gzip,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-returned-field-progress'
R=ROOT/'results/u-returned-field-progress-20261013'
OLD=ROOT/'.build/u-allocator-publication'
CORE=ROOT/'.build/u-callback-regression-kvm'
IMAGE=ROOT/'.build/p-native-source-prototypes-20261013/image'
CORES=['_find_next_bit','find_next_clump8','pcpu_next_md_free_region','pcpu_chunk_refresh_hint']

def run(label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
 path=R/(label+'.log.gz')
 assert not path.exists(),path
 path.write_bytes(gzip.compress((json.dumps(dict(argv=argv,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()

def read(path):return list(csv.DictReader(path.open(),delimiter='\t'))

def prepare():
 sources={'pcpu_create_chunk':(OLD/'selected/11690.bc',IMAGE/'vmlinux'),
  'pcpu_alloc_first_chunk':(OLD/'selected/11723.bc',IMAGE/'vmlinux'),
  'fixture':(OLD/'fixture-source.bc',OLD/'fixture-source.o')}
 sources.update({name:(CORE/(name+'-final-driver.bc'),IMAGE/'vmlinux') for name in CORES})
 receipts=[]
 for name,(source,btf) in sources.items():
  digest=hashlib.sha256(source.read_bytes()).hexdigest()
  for arm,tool in [('before',OLD/'field-tool-final'),('after',B/'field-tool')]:
   args=[tool,'--input',source,'--btf',btf,'--table',B/(name+'-'+arm+'.scalar'),
    '--load-table',B/(name+'-'+arm+'.fields'),'--report',B/(name+'-'+arm+'.sites'),
    '--pointer-table',B/(name+'-'+arm+'.writers'),'--nullability',B/(name+'-'+arm+'.facts'),
    '--postconditions',B/(name+'-'+arm+'.postconditions')]
   run(name+'-'+arm,args)
  assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
  for kind in ['scalar','fields','sites','writers','facts']:
   assert (B/(name+'-before.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
  if name in CORES:
   assert (B/(name+'-after.fields')).read_bytes()==(CORE/(name+'-final.fields')).read_bytes(),name
  receipts.append(dict(name=name,source=str(source),sha256=digest,
   before=read(B/(name+'-before.postconditions')),after=read(B/(name+'-after.postconditions'))))
 (R/'selected-summaries.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()))
 print(json.dumps({r['name']:{'before':len(r['before']),'after':len(r['after'])} for r in receipts}))

def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec)
 sys.modules[name]=obj;spec.loader.exec_module(obj);return obj

def scope():
 g=module(ROOT/'experiments/u-imports/atomic-retry-20261011.py','returned_field_scope')
 g.BUILD=B/'scope-guest';g.BUILD.mkdir(exist_ok=True);g.RAW=R
 files=[(ROOT/'.build/u-core-loop-progress/loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  files.extend([(CORE/(name+'-final.o'),name+'.o'),(B/(name+'-after.fields'),name+'.fields')])
  commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1')
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 output=g.guest('core-and-real-callers',IMAGE/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in output.items():(R/('core-and-real-callers-'+name)).write_bytes(data)

def execute(native):
 g=module(ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py','returned_field_execute')
 g.BUILD=B;g.RAW=R;mode='native' if native else 'bpf'
 files=[(OLD/mode,'execute')]
 if not native:files.append((OLD/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else IMAGE/'arch/x86/boot/bzImage'
 output=g.guest(mode+'-returned-field',image,files,
  ['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys',
   '/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 assert output['rc'].strip()==b'0',output

def analyze():
 import re
 rows=[]
 summaries=json.load(gzip.open(R/'selected-summaries.json.gz','rt'))
 for summary in summaries:
  for arm in ['before','after']:
   for row in summary[arm]:
    rows.append(dict(kind='postcondition',case=summary['name'],arm=arm,
     field=row['field'],object=row['object'],normal_returns=row['normal_returns'],
     return_value=row['return_value'],nonzero=row['nonzero_address'],read_promotion=row['read_promotion']))
 for line in (B/'controls.csv').read_text().splitlines():
  if line.startswith('COMPLETED'):continue
  name,passed,value,returns,nonzero=line.split(',');assert passed=='1',line
  rows.append(dict(kind='host_control',case=name,verdict='pass',return_value=value,normal_returns=returns,nonzero=nonzero))
 legacy=json.loads((B/'existing-postconditions/summary.json').read_text())
 writers=json.loads((B/'writer-controls/summary.json').read_text())
 calls=(B/'existing-call-controls.csv').read_text().splitlines()
 assert calls[-1]=='cases=55 failures=0 read_promotions=0'
 assert all(s.endswith(',1') for s in calls[:-1])
 for name,count in [('existing-postconditions',legacy['cases']),('existing-writer-controls',len(writers)),('existing-call-controls',len(calls)-1)]:
  rows.append(dict(kind='host_suite',case=name,verdict='pass',count=count))
 for name in CORES:
  receipt=json.load(gzip.open(R/('core-and-real-callers-'+name+'.json.gz'),'rt'))
  log=gzip.open(R/('core-and-real-callers-'+name+'.verifier.gz'),'rt').read()
  assert not receipt['verifier_log_full']
  reason=next((s for s in log.splitlines() if 'pointer arithmetic on' in s or 'infinite loop detected' in s),'')
  rows.append(dict(kind='scope',case=name,verdict='admit' if receipt['rc']==0 else 'reject',
   processed=re.findall(r'processed (\d+) insns',log)[-1],reason=reason))
 native=[s for s in gzip.open(R/'native-returned-field-records.gz','rt').read().splitlines() if s.startswith('RESULT,')]
 bpf=[s for s in gzip.open(R/'bpf-returned-field-records.gz','rt').read().splitlines() if s.startswith('RESULT,')]
 assert len(native)==len(bpf)==2048 and native==bpf
 for line in bpf:
  _,index,choose,value,result,prefix,left,pointer,marker,right=line.split(',')
  rows.append(dict(kind='execution_pair',case=index,verdict='match',choose=choose,value=value,result=result,
   prefix=prefix,left=left,pointer=pointer,marker=marker,right=right))
 columns=['kind','case','arm','field','object','normal_returns','return_value','nonzero','read_promotion',
  'verdict','count','processed','reason','choose','value','result','prefix','left','pointer','marker','right']
 target=ROOT/'experiments/u-imports/returned-field-progress-20261013.csv'
 with target.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert target.stat().st_size<1_000_000
 print('EXTRACT',len(rows),target.stat().st_size)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','scope','native','bpf','analyze']);a=p.parse_args()
 B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action in ['native','bpf']:execute(a.action=='native')
 else:globals()[a.action]()
