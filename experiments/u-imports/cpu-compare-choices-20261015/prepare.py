"""Replay both selected WK units; change only the assembly compiler rule."""
from pathlib import Path
import gzip,hashlib,json,os,shutil,subprocess
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-cpu-pointer-compare-20261015';R=ROOT/'results/u-cpu-pointer-compare-20261015'
WK=ROOT/'.build/wk-busybox-open-scope-20261015T003254Z';OLD=ROOT/'results/wk-busybox-open-scope-20261015T003254Z'
IMAGE=ROOT/'.build/p-native-binding-bulk-20261014/erased-pointers/image'
env=dict(os.environ,EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_NATIVE_INLINE_IR=str(IMAGE/'kernel/ebpfos/native_inline.o'))
def run(label,args,environment=None,required=True):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=environment or env,timeout=120)
 (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
 if required:p.check_returncode()
 return p
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 tools=B/'binaries';tools.mkdir(exist_ok=True)
 for p in list(WK.glob('*.so'))+[WK/n for n in ['driver','loader','field-tool']]:shutil.copy2(p,tools/p.name)
 rows=[];identity=[]
 for p in tools.iterdir():identity.append(dict(path=str(p.relative_to(ROOT)),sha256=digest(p)))
 for id,name in [(2718,'try_release_thread_stack_to_cache'),(2739,'dup_task_struct')]:
  environment=dict(env,EBPFOS_NATIVE_SET=str(WK/'native-subsets'/f'{id}.def'))
  for arm in ['before','after']:
   d=B/str(id)/arm;d.mkdir(parents=True,exist_ok=True)
   current=B/'roots'/f'{id}.bc';stopped=None
   for stage in ['native-boundary','idioms','assembly','memory-lowering','optimize','refine','types','assembly-requirements']:
    saved=json.loads(gzip.open(OLD/'compile'/str(id)/(stage+'.gz'),'rt').readline());args=[]
    for arg in saved['argv']:
     if arg.startswith('-load-pass-plugin='):
      plugin=Path(arg.split('=',1)[1]).name
      args.append('-load-pass-plugin='+str(B/'assembly-after.so'if arm=='after'and plugin=='assembly.so'else tools/plugin))
     elif arg.startswith(str(WK/'source-units')):
      args.append(str(d/(stage+'.bc'))if arg==saved['argv'][-1]else str(current))
     else:args.append(arg)
    p=run(f'{id}-{arm}-{stage}',args,environment,False)
    if p.returncode:stopped=stage;break
    current=d/(stage+'.bc')
    (R/f'{id}-{arm}-{stage}.bc.gz').write_bytes(gzip.compress(current.read_bytes()))
   row=dict(id=id,function=name,arm=arm,compiled=False,stage=stopped or 'assembly-requirements')
   if stopped is None:
    p=run(f'{id}-{arm}-driver',[tools/'driver','--input',current,'--entry',name,'--btf',env['EBPFOS_STATIC_CALL_BTF'],'--out',d/'driver.bc'],environment,False)
    if not p.returncode:
     p=run(f'{id}-{arm}-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'driver.bc','-o',d/'program.o'],environment,False)
     if not p.returncode:
      run(f'{id}-{arm}-fields',[tools/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/'scalar.tsv','--load-table',d/'fields.tsv','--report',d/'sites.tsv'])
      row.update(compiled=True,stage='compiled',object_sha256=digest(d/'program.o'),authority_sha256=digest(d/'fields.tsv'))
     else:row['stage']='codegen'
    else:row['stage']='driver'
   for p in d.glob('*.bc'):
    (R/f'{id}-{arm}-{p.name}.gz').write_bytes(gzip.compress(p.read_bytes()));p.unlink()
   rows.append(row);print(row,flush=True)
 (B/'objects.json').write_text(json.dumps(rows));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
 for p in [B/'assembly-after.so',IMAGE/'vmlinux',IMAGE/'arch/x86/boot/bzImage',B/'roots/2718.bc',B/'roots/2739.bc']:
  identity.append(dict(path=str(p.relative_to(ROOT)),sha256=digest(p)))
 (R/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
