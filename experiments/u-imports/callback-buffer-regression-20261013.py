#!/usr/bin/env python3
"""Repair saved U callback regressions and retain the two BusyBox core checks."""
import argparse,csv,gzip,importlib.util,json,os,re,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'.build/u-callback-regression-kvm';R=ROOT/'results/u-callback-regression-kvm-20261013'
WK=ROOT/'.build/wk-whole-kernel/20261013T140427Z';BASE=ROOT/'.build/u-core-loop-progress'
K=ROOT/'.build/p-native-source-prototypes-20261013/image'
ID=json.load(gzip.open(ROOT/'results/wk-20261013T140427Z/identity.json.gz','rt'))
NAMES=['bpf_mprog_pos_after','bpf_mprog_pos_before','copy_map_value','swiotlb_init_io_tlb_pool','tnum_sbin','vgacon_adjust_height','vgacon_do_font_op']
CORES=['_find_next_bit','find_next_clump8','pcpu_next_md_free_region','pcpu_chunk_refresh_hint']

def run(label,argv,environment=False):
 argv=list(map(str,argv));env=dict(os.environ)
 if environment:
  for key in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']:env.pop(key,None)
  env.update(EBPFOS_TYPE_BTF=str(K/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',
   EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 p=subprocess.run(argv,capture_output=True,env=env);target=R/(label+'.log.gz');attempt=1
 while target.exists():target=R/(label+'.attempt'+str(attempt)+'.log.gz');attempt+=1
 target.write_bytes(gzip.compress((json.dumps(dict(argv=argv,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stderr.decode(errors='replace')

def lower(name,source,stages,products=WK):
 current=source
 for stage,plugins,passes in stages:
  output=B/(name+'-'+stage+'.bc')
  def plugin(p):
   if p=='loop-counts':return B/'loop-counts-final.so' if (B/'loop-counts-final.so').exists() else B/'loop-counts.so'
   if p=='types' and (B/'types-final.so').exists():return B/'types-final.so'
   return products/(p+'.so')
  run(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(plugin(p)) for p in plugins],'-passes='+passes,current,'-o',output],True)
  current=output
 return current

def prepare():
 rows={v['function']:v for v in map(json.loads,gzip.open(ROOT/'results/wk-20261013T140427Z/compilation-only.jsonl.gz','rt'))}
 for name in NAMES:
  source=B/(name+'-prefix.bc');source.write_bytes(gzip.decompress((ROOT/'results/wk-20261013T140427Z/tnum-debug-readback'/str(rows[name]['id'])/'memory-lowering.bc.gz').read_bytes()))
  current=lower(name+'-final',source,ID['lowering_stages'][4:])
  driver=B/(name+'-final-driver.bc');run(name+'-final-driver',[WK/'driver','--input',current,'--entry',name,'--btf',K/'vmlinux','--out',driver])
  run(name+'-final-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',B/(name+'-final.o')])
  run(name+'-final-fields',[WK/'field-tool','--input',driver,'--btf',K/'vmlinux','--table',B/(name+'-final.scalar'),'--load-table',B/(name+'-final.fields'),'--report',B/(name+'-final.sites')])
 old=json.load(gzip.open(BASE/'identity.json.gz','rt'))
 for name in CORES:
  current=lower(name+'-final',BASE/name/'memory-lowering.bc',old['lowering_stages'][4:],BASE/'frozen-products')
  driver=B/(name+'-final-driver.bc');run(name+'-final-driver',[BASE/'frozen-products/driver','--input',current,'--entry',name,'--btf',K/'vmlinux','--out',driver])
  run(name+'-final-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',B/(name+'-final.o')])
  run(name+'-final-fields',[WK/'field-tool','--input',driver,'--btf',K/'vmlinux','--table',B/(name+'-final.scalar'),'--load-table',B/(name+'-final.fields'),'--report',B/(name+'-final.sites')])

def fixture():
 t=ROOT/'tests/typed-kernel-memory'
 run('entry-source',['clang-18','-O1','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',t/'tnum_callback_entry.c','-o',B/'entry.bc'])
 run('source-link',['llvm-link-18',B/'tnum-original.bc',B/'entry.bc','-o',B/'fixture-source.bc'])
 run('native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 run('native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'tnum_callback_execute.cpp',B/'native.o','-o',B/'native'])
 inc=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 run('bpf-executor',['clang++-18','-O2','-static',*inc,t/'tnum_callback_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 current=lower('fixture',B/'fixture-source.bc',ID['lowering_stages']);run('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/'fixture.o'])
 for name,define in [('null','NULL_CALL'),('short','SHORT_CALL')]:
  entry=B/(name+'-entry.bc');run(name+'-source',['clang-18','-O1','-g','-fno-builtin','-fshort-wchar','-D'+define,'-emit-llvm','-c',t/'tnum_callback_entry.c','-o',entry])
  # The ordinary source pipeline also refuses literal NULL at its checked
  # call interface (the initial failed attempt is retained). These additional
  # controls join an invalid caller to the already described real callee so
  # L1's independent call check is exercised. They are never executed.
  linked=B/(name+'-described.bc');run(name+'-described-link',['llvm-link-18',B/'tnum_sbin-final-assembly-requirements.bc',entry,'-o',linked])
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',linked,'-o',B/(name+'.o')])

def helper(name):
 spec=importlib.util.spec_from_file_location(name,ROOT/'experiments/u-imports/atomic-retry-20261011.py');g=importlib.util.module_from_spec(spec);sys.modules[name]=g;spec.loader.exec_module(g)
 g.BUILD=B/'guests';g.BUILD.mkdir(exist_ok=True);g.RAW=R;return g

def scope():
 g=helper('callback_buffer_scope');files=[(WK/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in NAMES+CORES:
  files.extend([(B/(name+'-final.o'),name+'.o'),(B/(name+'-final.fields'),name+'.fields')]);commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.libbpf 2>&1')
 for name in ['null','short']:
  files.append((B/(name+'.o'),name+'.o'));commands.append('/loader /'+name+'.o /output/'+name+' > /output/'+name+'.libbpf 2>&1')
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 label='final-group-final'
 output=g.guest(label,K/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in output.items():(R/(label+'-'+name)).write_bytes(data)

def execute(native):
 g=helper('callback_buffer_execution');mode='native' if native else 'bpf';files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else K/'arch/x86/boot/bzImage'
 label=mode+'-tnum-final'
 attempt=1
 while (R/(label+'-records.gz')).exists():label=mode+'-tnum-final'+str(attempt);attempt+=1
 output=g.guest(label,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
 for name,data in output.items():(R/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 assert output['rc'].strip()==b'0',output['records'][-2000:]

def analyze():
 rows=[]
 for name in NAMES+CORES+['null','short']:
  receipt=json.load(gzip.open(R/('final-group-final-'+name+'.json.gz'),'rt'));log=gzip.open(R/('final-group-final-'+name+'.verifier.gz'),'rt').read()
  processed=re.findall(r'processed (\d+) insns',log)
  rows.append(dict(kind='scope',case=name,result='admit' if receipt['rc']==0 else receipt['stage']+'_reject',slots=receipt['load_instructions'],processed=processed[-1] if processed else '',rc=receipt['rc'],reason=' | '.join(line for line in log.splitlines() if any(z in line for z in ['invalid mem access','infinite loop detected','pointer arithmetic','Caller passes invalid','arg#0 is expected','invalid access to memory']))))
 native=[line for line in gzip.open(R/'native-tnum-final-records.gz','rt').read().splitlines() if line.startswith('RESULT,')]
 bpf=[line for line in gzip.open(R/'bpf-tnum-final-records.gz','rt').read().splitlines() if line.startswith('RESULT,')]
 assert len(native)==len(bpf)==2048 and native==bpf
 for line in bpf:
  _,index,size,value,mask,result,pad,prefix,left,right,data=line.split(',');rows.append(dict(kind='execution_pair',case=index,result='match',size=size,value=value,mask=mask,return_value=result,pad=pad,prefix=prefix,left=left,right=right,data=data))
 path=ROOT/'experiments/u-imports/callback-buffer-regression-20261013.csv'
 with path.open('w',newline='') as output:
  writer=csv.DictWriter(output,fieldnames=['kind','case','result','slots','processed','rc','reason','size','value','mask','return_value','pad','prefix','left','right','data'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert path.stat().st_size<1_000_000;print('EXTRACT',len(rows),path.stat().st_size)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','fixture','scope','native','bpf','analyze']);args=parser.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if args.action in ['native','bpf']:execute(args.action=='native')
 else:globals()[args.action]()
