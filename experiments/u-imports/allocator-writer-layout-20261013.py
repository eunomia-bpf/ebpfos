#!/usr/bin/env python3
"""Scoped writer analysis, real allocator callers, and separate Linux execution."""
import argparse
import csv
import gzip
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-allocator-publication'
R=ROOT/'results/u-allocator-publication-20261013'
BASE=ROOT/'.build/u-core-loop-progress'
P=BASE/'frozen-products'
K=ROOT/'.build/p-native-source-prototypes-20261013/image'
IDENTITY=json.load(gzip.open(BASE/'identity.json.gz','rt'))
CORES=['_find_next_bit','pcpu_next_md_free_region','find_next_clump8','pcpu_chunk_refresh_hint']

def run(label,argv,env=None):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,env=env)
 target=R/(label+'.log.gz');attempt=1
 while target.exists():
  target=R/(label+'.attempt'+str(attempt)+'.log.gz');attempt+=1
 target.write_bytes(gzip.compress((json.dumps(dict(argv=argv,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode()
 return p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace')

def fields(name,source,btf):
 for arm,tool in [('before',B/'before-field-tool'),('after',B/'field-tool-final')]:
  text=run(name+'-'+arm+'-fields',[tool,'--input',source,'--btf',btf,
   '--table',B/(name+'-'+arm+'.scalar'),'--load-table',B/(name+'-'+arm+'.fields'),
   '--report',B/(name+'-'+arm+'.sites'),'--pointer-table',B/(name+'-'+arm+'.writers'),
   '--nullability',B/(name+'-'+arm+'.facts')])
  print(name,arm,text,flush=True)

def prepare():
 t=ROOT/'tests/typed-kernel-memory'
 source=t/'returned_object_entry.c'
 run('fixture-source',['clang-18','-O1','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',source,'-o',B/'fixture-source.bc'])
 run('fixture-source-btf',['clang-18','-target','bpf','-O1','-g','-fno-builtin','-c',source,'-o',B/'fixture-source.o'])
 fields('fixture',B/'fixture-source.bc',B/'fixture-source.o')
 run('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 run('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'returned_object_execute.cpp',B/'native.o','-o',B/'native'])
 inc=['-I'+str(ROOT/'kernel'/x) for x in ['tools/lib','tools/include','tools/include/uapi']]
 run('fixture-bpf-executor',['clang++-18','-O2','-static',*inc,t/'returned_object_execute.cpp',
  '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_TYPE_BTF=str(K/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',
  EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',
  P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 current=B/'fixture-source.bc'
 for stage,plugins,passes in IDENTITY['lowering_stages']:
  out=B/('fixture-'+stage+'.bc')
  text=run('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(BASE/'loop-counts.so' if p=='loop-counts' else P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out],env)
  current=out
  print(stage,text[-600:],flush=True)
 run('fixture-bpf-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/'fixture.o'])
 for name in CORES:
  fields(name,BASE/name/'after-driver.bc',K/'vmlinux')
  # Writer recovery does not change the source loop lowering or these tables.
  assert (B/(name+'-before.fields')).read_bytes()==(B/(name+'-after.fields')).read_bytes()

def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path)
 obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj)
 return obj

def scope():
 g=module(ROOT/'experiments/u-imports/atomic-retry-20261011.py','writer_scope_guest')
 g.BUILD=B/'scope-guest';g.BUILD.mkdir(exist_ok=True);g.RAW=R;old=g.GuestProcess
 class Larger(old):
  def __init__(self,argv,**kw):
   argv=list(argv);argv[argv.index('-m')+1]='4096'
   target=R/'cores-and-real-callers-executed-command.json.gz';attempt=1
   while target.exists():
    target=R/('cores-and-real-callers-executed-command.attempt'+str(attempt)+'.json.gz');attempt+=1
   target.write_bytes(gzip.compress(json.dumps(dict(argv=argv)).encode()))
   super().__init__(argv,**kw)
 g.GuestProcess=Larger
 files=[(BASE/'loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  files.extend([(BASE/name/'after.o',name+'.o'),(B/(name+'-after.fields'),name+'.fields')])
  commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1')
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 output=g.guest('cores-and-real-callers',K/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in output.items():(R/('cores-and-real-callers-'+name)).write_bytes(data)

def execute(native):
 g=module(ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py','writer_execution_guest')
 g.BUILD=B;g.RAW=R;mode='native' if native else 'bpf'
 files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else K/'arch/x86/boot/bzImage'
 output=g.guest(mode+'-returned-object',image,files,
  ['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys',
   '/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 assert output['rc'].strip()==b'0',output

def analyze():
 rows=[]
 def table(path):return list(csv.DictReader(path.open(),delimiter='\t'))
 for name in ['pcpu_create_chunk','pcpu_alloc_first_chunk','fixture']:
  for arm in ['before','after']:
   prefix=B/(name+'-'+arm)
   writers=table(Path(str(prefix)+'.writers'));facts=table(Path(str(prefix)+'.facts'))
   rows.append(dict(kind='writer_count',case=name,arm=arm,verdict='diagnostic',count=len(writers)))
   rows.append(dict(kind='storage_count',case=name,arm=arm,verdict='diagnostic',count=len(table(Path(str(prefix)+'.fields')))))
   for fact in facts:
    rows.append(dict(kind='field',case=name,arm=arm,verdict='nullable',count=fact['writes'],
     field=fact['field'],offset=fact['offset'],unknown_writers=fact['unknown_writers'],
     candidate_nonnull=fact['candidate_nonnull'],effective_nullable=fact['effective_nullable']))
 for name in CORES:
  receipt=json.load(gzip.open(R/('cores-and-real-callers-'+name+'.json.gz'),'rt'))
  log=gzip.open(R/('cores-and-real-callers-'+name+'.verifier.gz'),'rt').read()
  processed=re.findall(r'processed (\d+) insns',log)
  assert processed and not receipt['verifier_log_full']
  reason=next((line for line in log.splitlines() if 'pointer arithmetic on' in line or 'infinite loop detected' in line),'')
  rows.append(dict(kind='scope',case=name,verdict='admit' if receipt['rc']==0 else 'reject',
   count=receipt['load_instructions'],processed=processed[-1],reason=reason))
 fixture_log=gzip.open(R/'bpf-returned-object-verifier.log.gz','rt').read()
 rows.append(dict(kind='fixture_load',case='returned-object',verdict='admit',
  processed=re.findall(r'processed (\d+) insns',fixture_log)[-1]))
 native=[line for line in gzip.open(R/'native-returned-object-records.gz','rt').read().splitlines() if line.startswith('RESULT,')]
 bpf=[line for line in gzip.open(R/'bpf-returned-object-records.gz','rt').read().splitlines() if line.startswith('RESULT,')]
 assert len(native)==len(bpf)==2048 and native==bpf
 for line in bpf:
  _,index,choose,value,result,prefix,left,pointer,marker,right=line.split(',')
  rows.append(dict(kind='execution_pair',case=index,verdict='match',choose=choose,value=value,
   result=result,prefix=prefix,left=left,pointer=pointer,marker=marker,right=right))
 controls=json.loads((B/'final-controls/summary.json').read_text())
 for record in controls:
  assert record['passed'];rows.append(dict(kind='host_control',case=record['case'],verdict='pass',count=record['writers']))
 output=ROOT/'experiments/u-imports/allocator-writer-layout-20261013.csv'
 columns=['kind','case','arm','verdict','count','field','offset','unknown_writers','candidate_nonnull',
  'effective_nullable','processed','reason','choose','value','result','prefix','left','pointer','marker','right']
 with output.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert output.stat().st_size<=1_000_000
 print('EXTRACT',len(rows),'bytes',output.stat().st_size)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','scope','native','bpf','analyze']);args=parser.parse_args()
 B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if args.action in ['native','bpf']:execute(args.action=='native')
 else:globals()[args.action]()
