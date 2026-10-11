#!/usr/bin/env python3
"""Focused original-area instruction families; WK owns whole-image admission."""
import csv,gzip,hashlib,importlib.util,io,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-percpu-area-effects'
RAW=ROOT/'results/u-percpu-area-effects-20261011'
PREFIX=ROOT/'experiments/u-imports/percpu-area-effects-20261011'
MODES=['source','source-logical','source-register','source-immediate','source-read']
def pack(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def write(name,rows,fields):
 with Path(str(PREFIX)+'-'+name+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 tag=sys.argv[1] if len(sys.argv)>1 else 'final'
 annotations=sum(bool(l.strip()) and not l.startswith('#') for l in
  (ROOT/'kernel/tools/bpf/resolve_btfids/field-obligations.tsv').read_text().splitlines())
 out=RAW/tag;out.mkdir(parents=True,exist_ok=False)
 spec=importlib.util.spec_from_file_location('area_effect_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=out
 image=ROOT/'.build/u-percpu-symbols/kernel/arch/x86/boot/bzImage'
 native=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
 selected=json.loads((BUILD/'selected.json').read_text());files=[(BUILD/'matrix','matrix'),(ROOT/'.build/u-gs-arithmetic/loader','loader')]
 sources=['tools/componentizer/idioms/'+n for n in ['percpu_area_types.h','percpu_symbol_types.h','percpu_selection.h','percpu_effects.h','percpu_store_footprint.h','field_write_table.cpp','koperation_bindings.cpp']]
 sources+=['kernel/kernel/ebpfos/'+n for n in ['percpu_arithmetic.c','percpu_stores.c','koperation_percpu_reads.h','koperation.c']]
 sources+=['kernel/tools/bpf/resolve_btfids/'+n for n in ['percpu_layout.c','percpu_layout.h','main.c','field-obligations.tsv']]
 sources+=['kernel/scripts/gen-btf.sh']
 sources+=['tests/typed-kernel-memory/'+n for n in ['percpu_arithmetic.cpp','percpu_store_source.c','percpu_store_execute.cpp']]
 sources.append(str(Path(__file__).relative_to(ROOT)))
 for p in sources:pack(out/'sources'/(p.replace('/','_')+'.gz'),(ROOT/p).read_bytes())
 for folder in [BUILD,BUILD/'tools',BUILD/'diagnostics',*BUILD.glob('compile-logs-*')]:
  for p in folder.iterdir():
   if p.is_file() and not p.is_symlink():pack(out/'artifacts'/folder.name/(p.name if p.name.endswith('.gz') else p.name+'.gz'),p.read_bytes())
 identities=[]
 for label,path in [('candidate_image',image),('candidate_vmlinux',ROOT/'.build/u-percpu-symbols/kernel/vmlinux'),('native_image',native),('matrix',BUILD/'matrix'),('loader',ROOT/'.build/u-gs-arithmetic/loader')]:
  identities.append(dict(label=label,path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()))
 write('identities',identities,['label','path','sha256']);pack(out/'identities.json.gz',json.dumps(identities,indent=2).encode())
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','cd /output','/matrix > matrix.txt 2>&1','echo $? > matrix.rc']
 for label in MODES:
  for suffix in ('.o','.fields','-bpf'):files.append((BUILD/(label+suffix),label+suffix))
  commands += ['/{}-bpf /{}.o /{}.fields > {}.csv 2> {}.stderr'.format(label,label,label,label,label),'echo $? > '+label+'.rc',
               '/bin/busybox cp source.verifier '+label+'.verifier',
               '/bin/busybox cp source.jit '+label+'.jit']
 for row in selected:
  if row['id'] in MODES or not row['object']:continue
  label=row['id']
  for suffix in ('.o','.fields'):files.append((BUILD/(label+suffix),label+suffix))
  commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > '+label+'.libbpf 2>&1')
 candidate=helper.guest('candidate-'+tag,image,'\n'.join(commands),files)
 for name,data in candidate.items():pack(out/'candidate'/(name+'.gz'),data)
 print(candidate.get('matrix.txt',b'').decode(),flush=True)
 verdicts=[]
 for name,admitted,error in re.findall(r'ARITH_CASE name=(\S+) admitted=(\d+) errno=(\d+)',candidate.get('matrix.txt',b'').decode()):
  log=candidate[name+'.verifier'].decode()
  message='; '.join(l for l in log.splitlines() if re.search(r'processed |required|missing|cannot|invalid|incompatible|prohibited|unbounded|not a|beyond|offset|outside',l) and not re.match(r'^\d+:',l))
  verdicts.append(dict(case=name,admitted=int(admitted),errno=int(error),message=message,raw=str(out.relative_to(ROOT))+'/candidate/'+name+'.verifier.gz'))
 write('verdicts',verdicts,['case','admitted','errno','message','raw'])
 for row in selected:
  if row['id'] in MODES:
   label=row['id'];log=candidate.get(label+'.verifier',b'').decode()
   row['verifier_rc']=int(candidate.get(label+'.rc',b'-1').strip())
   row['verifier_message']='; '.join(l for l in log.splitlines() if 'processed ' in l or 'invalid mem' in l or 'KOperation' in l)
   continue
  if row['id'] in MODES or not row['object']:continue
  result=json.loads(candidate[row['id']+'.json']);row['verifier_rc']=result['rc'];row['verifier_message']=str(result);print(row['function'],result,flush=True)
 write('selected',selected,['id','function','stage','diagnostic','object','verifier_rc','verifier_message'])
 failures=[]
 for label in MODES:
  if candidate.get(label+'.rc',b'').strip()!=b'0':
   print(label,candidate.get(label+'.stderr',b'').decode()[-5000:],flush=True);failures.append(label)
 if candidate.get('matrix.rc',b'').strip()!=b'0' or failures:raise RuntimeError('candidate failed: '+','.join(failures)+'; raw retained')
 commands=[];files=[]
 for label in MODES:
  files.append((BUILD/(label+'-native'),label+'-native'))
  commands += ['/'+label+'-native > /output/'+label+'.csv 2> /output/'+label+'.stderr','echo $? > /output/'+label+'.rc']
 oracle=helper.guest('native-'+tag,native,'\n'.join(commands),files)
 for name,data in oracle.items():pack(out/'native'/(name+'.gz'),data)
 differential=[]
 for label in MODES:
  left=list(csv.DictReader(io.StringIO(candidate[label+'.csv'].decode())));right=list(csv.DictReader(io.StringIO(oracle[label+'.csv'].decode())))
  differences=sum(x!=y for x,y in zip(left,right))
  if oracle[label+'.rc'].strip()!=b'0' or len(left)!=1024 or len(right)!=1024 or differences or any(int(r['errors']) for r in left+right):raise RuntimeError(label+' differential mismatch')
  differential.append(dict(family=label,records=len(left),differences=differences,annotations=annotations,raw=str(out.relative_to(ROOT))))
 write('differential',differential,['family','records','differences','annotations','raw'])
 print('AREA_EFFECTS_COMPLETE records=5120 differences=0 annotations='+str(annotations),flush=True)
if __name__=='__main__':main()
