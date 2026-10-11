#!/usr/bin/env python3
"""Recompile only WK's four new U registration losses; no full run."""
import csv,gzip,hashlib,importlib.util,io,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-registration-losses'
RAW=ROOT/'results/u-registration-losses-20261011'
PREFIX=ROOT/'experiments/u-imports/registration-losses-20261011'
WK=ROOT/'results/wk-20261011T081925Z'
KERNEL=ROOT/'.build/u-percpu-symbols/kernel'
def pack(name,data):
 p=RAW/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def run(label,argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True)
 pack('diagnostics/'+label,json.dumps(dict(argv=list(map(str,argv)),rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(label+':'+r.stderr.decode(errors='replace')[-2000:])
 return r.stdout
def write(label,rows):
 with Path(str(PREFIX)+'-'+label+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 RAW.mkdir(exist_ok=True)
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
 spec=importlib.util.spec_from_file_location('registration_wk',ROOT/'experiments/wk-whole-kernel/run.py')
 wk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=wk;spec.loader.exec_module(wk)
 wk.KERNEL_BUILD=KERNEL
 identity=json.loads(gzip.decompress((WK/'identity.json.gz').read_bytes()))
 wk.FROZEN_STAGES=identity['lowering_stages']
 rows=[];tools=BUILD/'tools';files=[(tools/'loader','loader')]
 for fields in csv.DictReader((BUILD/'selected/functions-0.tsv').open(),delimiter='\t'):
  label=fields['id'];name=fields['function'];source=BUILD/'selected'/(label+'.bc')
  prepared=BUILD/('prepared-'+label);work=BUILD/('compile-'+label);work.mkdir(exist_ok=True)
  run(label+'-prepare',[ROOT/'.build/u-percpu-symbols/units-tool','--input',source,'--out',prepared,'--prepare'])
  stage,diag,obj=wk.lower(tools,prepared/'linked.bc',work,RAW/'compile'/label)
  row=dict(function=name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),stage=stage,diagnostic=diag[-1200:],load_rc='',verifier_message='');rows.append(row)
  print(name,stage,diag[-800:],flush=True)
  if not obj:continue
  bc=BUILD/(label+'-driver.bc')
  run(label+'-driver',[tools/'driver','--input',work/'types.bc','--entry',name,'--btf',wk.CANONICAL/'vmlinux.btf','--out',bc])
  run(label+'-llc',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',bc,'-o',BUILD/(label+'.o')])
  run(label+'-fields',[tools/'field-tool','--input',bc,'--btf',KERNEL/'vmlinux','--table',BUILD/(label+'.table'),'--load-table',BUILD/(label+'.fields'),'--report',BUILD/(label+'.sites')])
  for suffix in ['.o','.fields']:
   p=BUILD/(label+suffix);files.append((p,p.name));pack('artifacts/'+p.name,p.read_bytes())
  for p in [source,bc,BUILD/(label+'.sites')]:pack('artifacts/'+p.name,p.read_bytes())
 write('selected',rows)
 spec=importlib.util.spec_from_file_location('registration_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
 commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
 for fields in csv.DictReader((BUILD/'selected/functions-0.tsv').open(),delimiter='\t'):
  i=fields['id']
  if (BUILD/(i+'.o')).exists():commands+='/loader /'+i+'.o /output/'+i+' /'+i+'.fields > /output/'+i+'.libbpf 2>&1\n'
 image=KERNEL/'arch/x86/boot/bzImage'
 result=h.guest('current',image,commands,files)
 for fields,row in zip(csv.DictReader((BUILD/'selected/functions-0.tsv').open(),delimiter='\t'),rows):
  i=fields['id']
  if i+'.json' not in result:continue
  measured=json.loads(result[i+'.json']);row['load_rc']=measured['rc']
  log=result[i+'.verifier'].decode()
  row['verifier_message']='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','safe for any','Validating ','invalid ','not registered','access ','Caller passes','R1 type=']))
  print(row['function'],measured,row['verifier_message'],flush=True)
 write('selected',rows)
 identities=[dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,KERNEL/'vmlinux',tools/'loader',tools/'driver',tools/'field-tool']]
 write('identities',identities)

 # Reuse the existing exact-width instruction family, resolved against this image.
 source=ROOT/'.build/u-locked-byte/store-source.bc'
 work=BUILD/'differential-compile';work.mkdir(exist_ok=True)
 stage,diag,obj=wk.lower(tools,source,work,RAW/'differential-compile')
 if not obj:raise RuntimeError('differential compile: '+diag)
 bc=BUILD/'locked-driver.bc';context=BUILD/'locked-context.bc'
 run('locked-driver',[ROOT/'.build/u-percpu-symbols/driver','--input',work/'types.bc','--entry','store_test','--btf',KERNEL/'vmlinux','--out',bc])
 run('locked-context',[ROOT/'.build/u-gs-field-updates/context-driver',bc,context])
 run('locked-llc',['llc-18','-mtriple=bpf','-mcpu=v3','-O2','-filetype=obj',context,'-o',BUILD/'locked.o'])
 run('locked-fields',[tools/'field-tool','--input',context,'--btf',KERNEL/'vmlinux','--table',BUILD/'locked.table','--load-table',BUILD/'locked.fields','--report',BUILD/'locked.sites'])
 candidate=h.guest('locked-candidate',image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/bpf /locked.o /locked.fields > /output/effects.csv 2> /output/effects.stderr\necho $? > /output/rc',[(ROOT/'.build/u-locked-byte/bpf','bpf'),(BUILD/'locked.o','locked.o'),(BUILD/'locked.fields','locked.fields')])
 native=h.guest('locked-native',wk.CANONICAL/'image.bzImage','/native > /output/effects.csv 2> /output/effects.stderr\necho $? > /output/rc',[(ROOT/'.build/u-locked-byte/native','native')])
 count=sum(1 for _ in csv.DictReader(io.StringIO(candidate.get('effects.csv',b'').decode())))
 same=candidate.get('effects.csv')==native.get('effects.csv')
 write('differential',[dict(rule='locked AND/OR8/16',records=count,identical=same,candidate_rc=candidate.get('rc',b'').decode().strip(),native_rc=native.get('rc',b'').decode().strip(),candidate_message=candidate.get('effects.stderr',b'').decode()[-1200:],raw=str(RAW.relative_to(ROOT)))])
 for p in [source,bc,context,BUILD/'locked.o',BUILD/'locked.fields',BUILD/'locked.sites',ROOT/'.build/u-locked-byte/bpf',ROOT/'.build/u-locked-byte/native']:
  pack('differential-artifacts/'+p.name,p.read_bytes())
 for label,outputs in [('locked-candidate',candidate),('locked-native',native)]:
  for name,data in outputs.items():pack(label+'/'+name,data)
 print('differential',count,same,candidate.get('rc'),native.get('rc'),flush=True)
 assert count==1024 and same and candidate.get('rc',b'').strip()==b'0' and native.get('rc',b'').strip()==b'0'
 pack('source.py',Path(__file__).read_bytes());pack('kernel-locked-bits.c',(ROOT/'kernel/kernel/ebpfos/locked_bits.c').read_bytes())
 assert len(rows)==4 and all(r['stage']=='compiled' for r in rows)
 assert all('not registered' not in r['verifier_message'] for r in rows)
if __name__=='__main__':main()
