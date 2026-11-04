#!/usr/bin/env python3
"""One command: compile a existing witnessed pure-body cohort, run separate KVM arms, and report."""
import argparse,csv,gzip,importlib.util,json,os,shlex,sys,tarfile,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent))
from compiler_inputs import freeze_compiler
ACTIVE=None
def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z')
 p.add_argument('--jobs',type=int,default=4);p.add_argument('--work-root',type=Path,help='external regenerable scratch; compressed results remain under --out');p.add_argument('--source-ir',type=Path);p.add_argument('--late-bind',action='store_true',help='reconcile independent provider imports after lowering the caller ABI')
 p.add_argument('--image',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'))
 p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--selected-run',type=Path,help='reuse retained derived selected units after a batch-assembly failure')
 p.add_argument('--fixture-tools',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16',help='retained verified runtime fixture tools')
 p.add_argument('--functions',type=Path,default=HERE/'functions.txt');p.add_argument('--signal-inputs',action='store_true')
 p.add_argument('--pure-void',action='store_true');p.add_argument('--tnum-inputs',action='store_true');p.add_argument('--owned-writes',action='store_true');p.add_argument('--owned-sparse-writes',action='store_true');p.add_argument('--owned-memory',action='store_true');p.add_argument('--owned-sparse',action='store_true');p.add_argument('--report-dir',type=Path)
 p.add_argument('--assembly-btf',type=Path,help='BTF for the executing image KOperations; borrowed in place')
 p.add_argument('--owned-tables',action='store_true',help='bounded writable objects with immutable integer-array source tables');p.add_argument('--owned-map',action='store_true',help='read-only scalar fields in fixture-owned data up to16KiB, retaining initialized source integer globals');p.add_argument('--outer-clock',action='store_true',help='omit per-request timer reads in the measurement caller only');p.add_argument('--compile-only',action='store_true',help='retain compiled fixtures without launching the timing controller')
 p.add_argument('--sched-graph',action='store_true',help='bounded private cfs_rq/current-entity graph supplied through selected source IR')
 p.add_argument('--name-to-int',action='store_true',help='complete private qstr and32 immutable16-byte name objects')
 p.add_argument('--anon-merge',action='store_true',help='private complete VMA/merge objects,circular lists and opaque anonymous-mapping identities')
 p.add_argument('--vm-stat',action='store_true',help='complete private1216-byte mm accounting object; four counters, finite flags/pages and scalar readback')
 p.add_argument('--inode-flags',action='store_true',help='complete private inode and empty operation table; mode/automount fields and i_opflags readback')
 p.add_argument('--nofault-addrs',action='store_true',help='32 non-dereferenced address values and32 sizes;zero boot CPU data,source alternative retained');p.add_argument('--child-wait',action='store_true',help='complete private wait options,tasks,signal,PIDs;all valid PID types and both eligibility flags');p.add_argument('--pid-dentry',action='store_true',help='complete private dentries,proc inodes,PIDs;empty/nonempty PID task lists,never live procfs')
 p.add_argument('--dentry-ops',action='store_true',help='NULL or complete immutable empty dentry_operations;callbacks excluded')
 p.add_argument('--chacha',action='store_true',help='complete private64-byte ChaCha state and valid0/8/12/20 round classes')
 p.add_argument('--normalized-time',action='store_true',help='timespec64 output, bounded signed seconds/nanoseconds, original private stack and empty assembly retained')
 p.add_argument('--short-counts',action='store_true',help='price 0/4/16/64-call windows with 4096 replays after larger-window refusals')
 p.add_argument('--scale-counts',action='store_true',help='price 0/1024/4096/16384-call windows with 16 replays; default protocol unchanged')
 p.add_argument('--compiled-unit-bodies',action='store_true',help='apply the standard compiled-unit linker to each lowered source body before binding its caller')
 p.add_argument('--compose-ir',action='store_true',help='compose the prototype-bound body and caller before final BPF emission, preserving noinline global functions')
 a=p.parse_args();
 if a.scale_counts and a.short_counts:p.error('choose one measurement window')
 a.owned_writes=a.owned_writes or a.owned_tables or a.owned_sparse_writes or a.normalized_time
 a.owned_sparse=a.owned_sparse or a.owned_map or a.owned_sparse_writes
 a.owned_memory=a.owned_memory or a.owned_writes or a.owned_sparse;owned_flag='--normalized-time'if a.normalized_time else '--owned-sparse-writes'if a.owned_sparse_writes else '--owned-tables'if a.owned_tables else '--owned-writes'if a.owned_writes else '--owned-map'if a.owned_map else '--owned-sparse'if a.owned_sparse else '--owned-memory';out=a.out.resolve();out.mkdir();ACTIVE=out;work=out/'work'
 if a.work_root:
  a.work_root.mkdir(parents=True,exist_ok=True);backing=Path(mkdtemp(prefix=out.parent.name+'-'+out.name+'-',dir=a.work_root.resolve()));work.symlink_to(backing,target_is_directory=True)
 else:work.mkdir()
 a.compiler,identity,census=freeze_compiler(a.compiler,work,include_linker=a.compiled_unit_bodies);stages=identity['lowering_stages']
 image_btf=a.assembly_btf or (CANONICAL/'vmlinux.btf' if a.image.resolve()==(CANONICAL/'image.bzImage').resolve() else a.image.parents[3]/'vmlinux')
 packed(out/'context.json.gz',json.dumps(dict(census=str(census),compiler=str(a.compiler),compiler_identity=identity,fixture_tools=str(a.fixture_tools.resolve()),image=str(a.image),assembly_btf=str(image_btf),fixture='pure-void'if a.pure_void else 'owned-writes'if a.owned_writes else 'owned-readonly'if a.owned_memory else 'signal-classification'if a.signal_inputs else 'pure',owned_protocol='bounded-integer-writes-v1'if a.owned_writes else 'bounded-integer-v2'if a.owned_memory else None,scope=('279-name frozen U witnessed scope; fixed scalar writes to owned buffers; return and all output-byte hashes compared; hashing and preparation included'if a.owned_writes else '279-name frozen U witnessed scope; owned bounded read-only input bytes'if a.owned_memory else '279-name frozen U witnessed scope; memory-none scalar results only, NULL pointer words where unused')+'; full source pipeline; ordinary bounded measurement loop; inclusive direct calls, no native-entry bindings'),indent=2).encode())
 if a.owned_tables:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='owned-writes-constant-tables',owned_protocol='bounded-integer-writes-immutable-tables-v1',scope='owned input/output buffers and original immutable scalar tables; named recipes use bounded flag/mode/resolve combinations or standard/custom baud rates; return/output-byte hashes compared, finite differential evidence; full source passes');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.owned_sparse:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='owned-sparse-readonly',owned_protocol='shared-sparse-integer-v1',scope='279-name frozen U witnessed scope; aliasable read-only arguments share an owned stack object up to 448 bytes; only statically read bytes initialized, with zero and nonzero words; recipe included in call price; unchanged source instructions and compiler passes; ordinary BPF calls, no native-entry bindings');packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 if a.owned_map:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='owned-map-readonly',owned_protocol='shared-map-scalar-v1',scope='fixed scalar reads from aliasable fixture-owned data up to16KiB; initialize only statically read bytes; retain original initialized integer source globals at their canonical initializer; no external state, volatile/atomic or pointer-valued loads, stores or external calls; full compiler pipeline, no native kernel bindings');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.tnum_inputs:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='tnum-step',scope='279-name witnessed tnum_step; valid disjoint value/mask words and four bound classes; exact memory-none BSR assembly accepted only in this optional fixture, source receives full compiler pipeline; no opcode or verifier changes');packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 if a.owned_sparse_writes:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='owned-sparse-writes',owned_protocol='bounded-sparse-writes-v1',scope='279-name witnessed scope; zero-initialized complete owned objects up to448bytes, bounded scalar inputs, exact written-byte hashes plus return; bprm_stack_limits uses varied argc/envc,stack-top and resource limits, covering success/error inputs; original source and compiler passes unchanged; recipe,loop,hashing,test API included');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.sched_graph:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='sched-owned-graph',owned_protocol='cfs-rq-current-v1',scope='unchanged vruntime_eligible on a complete private typed cfs_rq with nullable private current sched_entity; finite signed-key, positive-weight and shift classes; preparation, loop and test API included; no native task context, source/pass/verifier changes');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.name_to_int:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='name-to-int',owned_protocol='complete-qstr-names-v1',scope='unchanged name_to_int; complete16-byte qstr and32 immutable terminated16-byte name objects; valid decimal,leading-zero,invalid-byte,embedded-NUL and conservative integer-limit cases; preparation,loop,API included');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.anon_merge:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='anon-merge',owned_protocol='private-vma-list-v1',scope='unchanged is_mergeable_anon_vma; complete136-byte merge/four192-byte VMA objects,circular generic list nodes and two88-byte anonymous-mapping identity objects; identities never dereferenced, no live mm/lifecycle claim;4096 finite seed classes; preparation,loop,API included');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.vm_stat:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='vm-stat',owned_protocol='complete-mm-counters-v1',scope='unchanged vm_stat_account; complete1216-byte source mm layout, finite page deltas/flags, four counter readbacks; quiescent private accounting object, no live process context; preparation,loop,readback,API included');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.inode_flags:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='inode-flags',owned_protocol='complete-inode-empty-ops-v1',scope='unchanged d_flags_for_inode; complete private typed inode and empty immutable inode_operations table; non-NULL timing input, regular/directory/special modes, absent/present nofollow cache and automount flag; return and both i_opflags bytes observed; no non-NULL callbacks or real filesystem context; preparation,loop,readback,API included');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.normalized_time:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='normalized-time',owned_protocol='timespec64-bounded-signed-v1',scope='unmodified set_normalized_timespec64; complete16-byte typed output and fixed local stack, original empty assembly retained; signed seconds[-4096,4095] and16 nanosecond boundary classes[-3000000001,3000000001]; every output byte hashed; recipe,loop,hashing,test API included; no source/pass/verifier change');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.dentry_ops:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='empty-dentry-operations',owned_protocol='complete-empty-dentry-ops-v1',scope='unchanged d_op_flags with NULL or complete immutable empty dentry_operations;no non-NULL callbacks,invocation or live filesystem context;recipe,loop,test API included;source/pass/verifier unchanged');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.chacha:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='chacha-private-state',owned_protocol='chacha-private64-valid-rounds-v1',scope='unchanged chacha_permute on private64-byte state;0/8/12/20 rounds;all16 output words hashed;recipe,loop,hashing,test API included;no live crypto lifecycle,source/pass/verifier change');packed(out/'context.json.gz',json.dumps(context).encode())
 if a.compiled_unit_bodies:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context['compiled_unit_bodies']=True;context['scope']+='; standard compiled-unit leaf linking before caller binding';packed(out/'context.json.gz',json.dumps(context).encode())
 if a.compose_ir:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context['compose_ir']=True;context['scope']+='; compose prototype-bound prepared IR without optimization before final BPF emission';packed(out/'context.json.gz',json.dumps(context).encode())
 for name in ('driver.cpp','control.cpp','run.py','report.py','filter.cpp','owned_memory.h','sched_graph.h','inode_flags.h','vm_stat.h','anon_merge.h','name_to_int.h','chacha.h','dentry_ops.h','proc_dentry.h','child_wait.h','nofault_addrs.h','license.cpp'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 if a.short_counts:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(max_count=64,replays=4096);packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 if a.outer_clock:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context['measurement']='outer-only';packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 if a.scale_counts:
  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(max_count=16384,replays=16);packed(out/'context.json.gz',json.dumps(context,indent=2).encode())
 packed(out/'functions.txt.gz',a.functions.read_bytes())
 for name,data in retained_work_members(a.fixture_tools,{'prepare.so','elf-link','export_abi','context_object','compiled_imports'}).items():(work/name).write_bytes(data);(work/name).chmod(0o755)
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],'llvm-flags').decode())
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'driver.cpp','-o',work/'driver'],'build-driver')
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'filter.cpp','-o',work/'filter'],'build-filter')
 if a.compose_ir:command(out,['clang++-18','-target','bpf','-fshort-wchar','-emit-llvm','-c',HERE/'license.cpp','-o',work/'fixture-license.bc'],'fixture-license')
 if a.source_ir:(work/'source.bc').write_bytes(gzip.decompress(a.source_ir.read_bytes()))
 else:
  names=','.join(a.functions.read_text().split())
  if a.selected_run:
   (work/'selected').mkdir()
   with tarfile.open(a.selected_run/'work.tar.gz','r:gz')as archive:
    for member in archive:
     if member.name.startswith('work/selected/') and member.name.endswith(('.bc','.tsv')):(work/'selected'/Path(member.name).name).write_bytes(archive.extractfile(member).read())
  else:command(out,[a.compiler/'units','--input',CANONICAL/'linked-ir.bc','--out',work/'selected','--select-function='+names],'select')
  with (work/'selected/functions-0.tsv').open()as stream:ids={row['function']:row['id']for row in csv.DictReader(stream,delimiter='\t')}
  (work/'filter-input.tsv').write_text(''.join(ids.get(name,'missing')+'\t'+name+'\n'for name in names.split(',')))
  (work/'filtered').mkdir();command(out,[work/'filter',work/'filter-input.tsv',work/'selected',work/'filtered',*([owned_flag]if a.owned_memory else ['--pure-void']if a.pure_void else ['--tnum-inputs']if a.tnum_inputs else [])],'filter-fixtures')
  if a.owned_memory:packed(out/'owned-inputs.csv.gz',(work/'filtered/owned-inputs.csv').read_bytes())
  packed(out/'eligibility.csv.gz',(work/'filtered/eligibility.csv').read_bytes())
  command(out,['llvm-link-18',*sorted((work/'filtered').glob('*.bc')),'-o',work/'selected.bc'],'source-link')
  command(out,[work/'export_abi',work/'selected.bc',work/'source.bc'],'source-abi')
 packed(out/'source.bc.gz',(work/'source.bc').read_bytes());drivers=work/'drivers';drivers.mkdir()
 command(out,[work/'driver',work/'source.bc',a.functions,drivers,*([owned_flag]if a.owned_memory else ['--pure-void']if a.pure_void else ['--signal-inputs']if a.signal_inputs else ['--tnum-inputs']if a.tnum_inputs else ['--sched-graph']if a.sched_graph else ['--inode-flags']if a.inode_flags else ['--vm-stat']if a.vm_stat else ['--anon-merge']if a.anon_merge else ['--name-to-int']if a.name_to_int else ['--chacha']if a.chacha else ['--dentry-ops']if a.dentry_ops else ['--pid-dentry']if a.pid_dentry else ['--child-wait']if a.child_wait else ['--nofault-addrs']if a.nofault_addrs else []),*(['--scale-counts']if a.scale_counts else ['--short-counts']if a.short_counts else []),*(['--outer-clock']if a.outer_clock else [])],'generate-drivers')
 with (drivers/'manifest.csv').open()as stream:rows=list(csv.DictReader(stream))
 if(out/'eligibility.csv.gz').exists():
  with gzip.open(out/'eligibility.csv.gz','rt')as stream:eligibility={row['function']:row['reason']for row in csv.DictReader(stream)}
  for row in rows:
   if eligibility[row['function']]:row.update(status='harness_stop',reason=eligibility[row['function']])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for name in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY'):env.pop(name,None)
 def compile(row):
  if row['status']!='ready':return row
  directory=work/row['id'];directory.mkdir()
  try:
   for part in ('body','caller'):
    directory=work/row['id']/part;directory.mkdir();current=drivers/(row['id']+('-body.bc' if part=='body' else '.bc'))
    command(directory,[work/'context_object',current,directory/'context.bc',row['entry'],row['function'],'wk_cost_license'],'context');current=directory/'context.bc'
    if part=='caller':
     target_caller=directory/'target-caller.bc';command(directory,[work/'filter','--target-like',work/row['id']/'body/prepared.bc',current,target_caller],'caller-target');current=target_caller
     if not a.late_bind:
      bound_caller=directory/'bound-caller.bc';command(directory,[work/'compiled_imports',current,bound_caller,work/row['id']/'body/prepared.bc'],'bind-prototype');current=bound_caller
    for stage,plugins,passes in stages:
     # The measurement loop stays an ordinary bounded BPF loop. Linux bodies
     # receive the full compiler pipeline, including callback outlining.
     if part=='caller':passes=passes.replace(',ebpfos-bounded-loop-callbacks','')
     stage_env=dict(env,EBPFOS_TYPE_BTF=str(image_btf)) if 'ebpfos-koperation-bindings' in passes else env
     target=directory/(stage+'.bc');command(directory,['opt-18',*['-load-pass-plugin='+str(a.compiler/(name+'.so'))for name in plugins],'-passes='+passes,current,'-o',target],stage,env=stage_env);current=target
    if part=='caller'and a.late_bind:
     bound_caller=directory/'bound-caller.bc';command(directory,[work/'compiled_imports',current,bound_caller,work/row['id']/'body/prepared.bc'],'bind-lowered-prototype');current=bound_caller
    # Loop outlining can copy a driver's program section onto its helpers.
    # Normalize ordinary subprogram sections after all new helpers exist.
    normalized=directory/'sections.bc';command(directory,[work/'context_object',current,normalized,row['entry'],row['function'],'wk_cost_license'],'helper-sections')
    target=directory/'prepared.bc';command(directory,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',normalized,'-o',target],'prepare')
    if part=='body'and a.compiled_unit_bodies:
     members=directory/'members';members.write_text(row['function']+'\n');units=directory/'units.tsv';units.write_text('function\tunit\n'+row['function']+'\tprepared.bc\n');linked=directory/'linked.bc'
     command(directory,[a.compiler/'linker','--compiled-units','--units',units,'--members',members,'--entry',row['function'],'--out',linked,'--graph',directory/'linked-graph.tsv'],'compiled-unit-link')
     normalized=directory/'linked-sections.bc';command(directory,[work/'context_object',linked,normalized,row['entry'],row['function'],'wk_cost_license'],'linked-sections')
     command(directory,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',normalized,'-o',target],'linked-prepare')
    command(directory,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',work/(row['id']+'-'+part+'.o')],'emit')
    packed(out/(row['id']+'-'+part+'.o.gz'),(work/(row['id']+'-'+part+'.o')).read_bytes())
   if a.compose_ir:
    joined=directory/'joined.bc';command(directory,['llvm-link-18',work/row['id']/'body/prepared.bc',work/row['id']/'caller/prepared.bc',work/'fixture-license.bc','-o',joined],'compose-prepared-ir')
    command(directory,['opt-18','-passes=verify',joined,'-disable-output'],'verify-composed-ir')
    command(directory,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',joined,'-o',work/(row['id']+'.o')],'emit-composed-ir')
   else:command(directory,[work/'elf-link',work/(row['id']+'.o'),work/(row['id']+'-body.o'),work/(row['id']+'-caller.o')],'link-independent')
   packed(out/(row['id']+'.o.gz'),(work/(row['id']+'.o')).read_bytes());row['reason']=''
  except RuntimeError as error:row.update(status='compiler_failure',reason=str(error).replace('\n',' ')[:1500])
  return row
 with ThreadPoolExecutor(max_workers=a.jobs)as pool:rows=list(pool.map(compile,rows))
 with (work/'manifest.csv').open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=['id','function','entry','status','reason'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 packed(out/'manifest.csv.gz',(work/'manifest.csv').read_bytes())
 if not any(row['status']=='ready'for row in rows):raise RuntimeError('no executable fixtures; see retained harness and compiler outcomes')
 command(out,['clang-18','-O2','-c',drivers/'native.bc','-o',work/'native.o'],'native-caller')
 command(out,['clang-18','-O2','-c',drivers/'native-source.bc','-o',work/'native-source.o'],'native-source')
 native_relocations=command(out,['llvm-readelf-18','--relocs',work/('native-source.o' if (work/'native-source.o').exists() else 'native.o')],'native-relocations')
 if b'__fentry__' in native_relocations:raise RuntimeError('native oracle still contains profiling entry calls')
 packed(out/'native-no-fentry.json.gz',json.dumps(dict(fentry_relocations=0,scope='removed inherited native fentry-call attribute; source IR instructions unchanged')).encode())
 if a.compile_only:return
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',work/'native.o',work/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'],'control')
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_scalar_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for repeat in (1,2):
  for mode in ('native','compiled'):
   label=f'{mode}-{repeat}';files={'control':work/'control','manifest.csv':work/'manifest.csv'}
   if mode=='compiled':files.update({row['id']+'.o':work/(row['id']+'.o')for row in rows if row['status']=='ready'})
   transport.guest(out,work,a.image,files,f'/control {mode}'+(' owned-writes'if a.owned_writes else ' owned-sparse'if a.owned_sparse else '')+(' --scale-counts'if a.scale_counts else ' --short-counts'if a.short_counts else '')+' > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed')
   print(label+' complete',flush=True)
 # Import by path: the census and this study both have a report.py.
 spec=importlib.util.spec_from_file_location('wk_scalar_report',HERE/'report.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report);report.report(out,a.prior_run,report_dir=a.report_dir)
if __name__=='__main__':
 started=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0]else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    for entry in(ACTIVE/'work').iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
