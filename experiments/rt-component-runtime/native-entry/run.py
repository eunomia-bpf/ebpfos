#!/usr/bin/env python3
"""Compile selected original BusyBox entries and run a separate native KVM oracle."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,shutil,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,restore_compiler,retained_work_members,CANONICAL
MEMBERS=['inode_just_drop','pid_delete_dentry','shmem_file_open']
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);mode=p.add_mutually_exclusive_group();mode.add_argument('--lifecycle',action='store_true');mode.add_argument('--busybox-setup',action='store_true');mode.add_argument('--busybox-exec',action='store_true');mode.add_argument('--busybox-sched',action='store_true');mode.add_argument('--busybox-load',action='store_true');mode.add_argument('--busybox-bootstrap',action='store_true');mode.add_argument('--busybox-merge',action='store_true');mode.add_argument('--busybox-multi',action='store_true');mode.add_argument('--busybox-prepare',action='store_true');mode.add_argument('--busybox-allocator',action='store_true');mode.add_argument('--busybox-wait',action='store_true');mode.add_argument('--busybox-stepped',action='store_true');mode.add_argument('--busybox-recovery',action='store_true');mode.add_argument('--busybox-fault',action='store_true');mode.add_argument('--busybox-random',action='store_true');mode.add_argument('--busybox-sigabi',action='store_true');mode.add_argument('--busybox-tracefs',action='store_true');mode.add_argument('--busybox-tracefs-lifecycle',action='store_true');mode.add_argument('--busybox-timestamp',action='store_true');mode.add_argument('--busybox-owner',action='store_true');mode.add_argument('--busybox-anon-member',action='store_true');mode.add_argument('--busybox-pending',action='store_true');mode.add_argument('--busybox-pending-link',action='store_true');mode.add_argument('--busybox-pending-effects',action='store_true');mode.add_argument('--busybox-random-link',action='store_true');p.add_argument('--source-group',type=Path,default=None);p.add_argument('--context-tool',type=Path,default=None);p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/rt-native-entry-20261014-01/image-final');a=p.parse_args();out=a.out.resolve();out.mkdir();work=out/'work';work.mkdir()
 a.busybox_pending_effects=a.busybox_pending_effects or a.busybox_random_link
 a.busybox_pending_link=a.busybox_pending_link or a.busybox_pending_effects
 a.busybox_pending=a.busybox_pending or a.busybox_pending_link
 a.busybox_anon_member=a.busybox_anon_member or a.busybox_pending
 a.busybox_timestamp=a.busybox_timestamp or a.busybox_owner or a.busybox_anon_member
 a.busybox_tracefs_lifecycle=a.busybox_tracefs_lifecycle or a.busybox_timestamp
 a.busybox_tracefs=a.busybox_tracefs or a.busybox_tracefs_lifecycle
 a.busybox_sigabi=a.busybox_sigabi or a.busybox_tracefs
 a.busybox_fault=a.busybox_fault or a.busybox_random or a.busybox_sigabi
 a.busybox_stepped=a.busybox_stepped or a.busybox_recovery
 a.busybox_wait=a.busybox_wait or a.busybox_stepped or a.busybox_fault
 a.busybox_allocator=a.busybox_allocator or a.busybox_wait
 a.busybox_wheel=a.busybox_prepare
 a.busybox_multi=a.busybox_multi or a.busybox_wheel or a.busybox_allocator
 a.busybox_merge=a.busybox_merge or a.busybox_multi
 a.busybox_load=a.busybox_load or a.busybox_bootstrap or a.busybox_merge
 a.busybox_sched=a.busybox_sched or a.busybox_load
 a.busybox_exec=a.busybox_exec or a.busybox_sched
 a.busybox_setup=a.busybox_setup or a.busybox_exec
 members=(['d_op_flags','bprm_stack_limits','vm_stat_account'] if a.busybox_exec else ['d_op_flags','vm_stat_account']) if a.busybox_setup else MEMBERS
 if a.busybox_sched:members+=['avg_vruntime','vruntime_eligible']
 if a.busybox_load:members+=['__accumulate_pelt_segments']
 if a.busybox_merge:members+=['can_vma_merge_left','can_vma_merge_right']
 try:
  paths=[Path(__file__),HERE/'entries.c',HERE/'manager.h',HERE/'manager.c',HERE/'control.cpp',HERE/'entry_types.cpp',HERE.parent/'time_transport.h']+[ROOT/'runtime/link/compiled'/(n+s) for n in ['load','tracing','tracing_set'] for s in ['.h','.c']]
  if a.busybox_load:paths.append(HERE/'pelt_samples.h')
  if a.busybox_merge:paths.append(HERE/'merge_entries.c')
  if a.busybox_multi:paths += [HERE/'multi_control.h',HERE/'build_secondary.py']
  if a.busybox_wheel:paths += [HERE/'wheel_entries.c',HERE/'wheel_samples.h']
  if a.busybox_allocator:paths += [HERE/n for n in ['allocator_entries.c','allocator_samples.h','allocator_control.h','build_allocator.py']]
  if a.busybox_wait:paths += [HERE/n for n in ['wait_entries.c','wait_control.h','build_wait.py']]
  if a.busybox_fault:paths += [HERE/n for n in ['fault_entries.c','fault_cases.h','fault_control.h','build_fault.py']]
  if a.busybox_tracefs:paths += [HERE/n for n in ['tracefs_entries.c','tracefs_hold.c','tracefs_data.h','tracefs_control.h','build_tracefs.py']]
  if a.busybox_tracefs_lifecycle:paths.append(HERE/'tracefs_lifecycle.h')
  if a.busybox_anon_member:paths += [HERE/n for n in ['observe_member.cpp','anon_hold.c','anon_data.h','anon_control.h']]
  if a.busybox_random_link:paths += [HERE/n for n in ['random_link_control.h','random_link_entries.c','random_link_hold.c','random_link_data.h','random_samples.h','random_words.c','build_random.py','random-native.def']]
  if a.busybox_pending_effects:paths.append(HERE/'pending_effects_control.h')
  if a.busybox_pending_link:paths += [HERE/n for n in ['pending_link_control.h','pending_hold.c']]
  if a.busybox_pending:paths += [HERE/n for n in ['pending_entries.c','pending_data.h','pending_control.h','build_pending.py']]
  if a.busybox_owner:paths += [HERE/n for n in ['owner_entries.c','owner_data.h','owner_control.h','build_owner.py']]
  if a.busybox_timestamp:paths += [HERE/n for n in ['timestamp_entries.c','timestamp_hold.c','timestamp_data.h','timestamp_control.h','build_timestamp.py']]
  if a.busybox_sigabi:paths += [HERE/n for n in ['sigabi_entries.c','sigabi_hold.c','sigabi_data.h','sigabi_control.h','build_sigabi.py']]
  if a.busybox_random:paths += [HERE/n for n in ['random_entries.c','random_samples.h','random_words.c','random_control.h','build_random.py','random-native.def']]
  if a.busybox_stepped:paths.append(HERE/'stepped_control.h')
  if a.busybox_recovery:paths.append(HERE/'recovery_control.h')
  if a.busybox_prepare or a.busybox_random or a.busybox_owner or a.busybox_pending:paths += [ROOT/'runtime/link/compiled/program_batch.h',ROOT/'runtime/link/compiled/program_batch.c']
  for path in paths:packed(out/(path.name+'.gz'),path.read_bytes())
  old=ROOT/'results/rt-rseq-remove-20261014-02';record=restore_compiler(old,work/'compiler');rr=restore_compiler(old,work/'runtime-compiler',namespace='runtime-compiler')
  for name,data in [('compiler-record.json',record),('runtime-compiler-record.json',rr)]:packed(out/(name+'.gz'),json.dumps(data,indent=2).encode())
  for name,b in retained_work_members(ROOT/'results/rt-fileref-layout-20261014-03',('select-group','export-abi','version','imports','context','prepare.so','write-contract')).items():(work/name).write_bytes(b);(work/name).chmod(0o755)
  for name,b in retained_work_members(ROOT/'results/rt-busybox-rseq-entry-20261014-06',('imports',)).items():(work/name).write_bytes(b);(work/name).chmod(0o755)
  if a.context_tool:
   data=a.context_tool.read_bytes();(work/'context').write_bytes(data);(work/'context').chmod(0o755);packed(out/'context-tool.gz',data)
  if a.busybox_setup:
   saved=ROOT/'results/rt-busybox-setup-20261014-04'
   tool=retained_work_members(saved,('write-contract',))['write-contract']
   (work/'write-contract').write_bytes(tool);(work/'write-contract').chmod(0o755)
   for name in ['source.tar.gz','build.log.gz','build.json.gz']: (out/('fixture-tool-'+name)).write_bytes((saved/('fixture-tool-'+name)).read_bytes())
  if a.source_group:
   data=a.source_group.read_bytes();(work/'source.bc').write_bytes(gzip.decompress(data) if a.source_group.suffix=='.gz' else data)
  else:
   # Read the actual image's retained original native units in place. Their
   # configured layouts differ from canonical WK (e.g. CONFIG_EPOLL).
   originals=[Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/inode.o'),ROOT/'.build/p-native-count-bulk-20261014/objects/17/base.o',ROOT/'.build/p-native-unused-followup-20261014/objects/0/shmem.o',Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/open.o')]
   if a.busybox_setup:originals=[Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/dcache.o'),Path('/var/tmp/sc-native-inline-cr4-20261012/image/mm/mmap.o')]
   if a.busybox_exec:originals.insert(1,Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/exec.o'))
   if a.busybox_sched:originals += [Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/sched/fair.o')]*2
   if a.busybox_load:originals += [Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/sched/build_policy.o')]
   if a.busybox_merge:originals += [Path('/var/tmp/sc-native-inline-cr4-20261012/image/mm/vma.o')]*2
   names=members if a.busybox_setup else [*members,'generic_file_open']
   selected=[];units={}
   for name,obj in zip(names,originals):units.setdefault(obj,[]).append(name)
   # Extract roots sharing a source unit together: recursive extraction can
   # retain the same internal helper in both closures.
   for obj,roots in units.items():
    label=roots[0];target=work/(label+'.bc');command(out,['llvm-extract-18',*['--func='+name for name in roots],'--recursive',*(['--glob=runnable_avg_yN_inv'] if '__accumulate_pelt_segments' in roots else []),obj,'-o',target],'native-select-'+label);selected.append(target)
   command(out,['llvm-link-18',*selected,'-o',work/'native-selected.bc'],'native-source-link')
   (work/'members').write_text('\n'.join([*names,*(['is_mergeable_anon_vma'] if a.busybox_merge else [])])+'\n')
   command(out,[work/'select-group','--input',work/'native-selected.bc','--members',work/'members',*sum([['--entry',n] for n in members],[]),'--data-symbols',CANONICAL/'native-symbols.tsv','--out',work/'native-component.bc','--graph',work/'calls.tsv'],'native-component')
   if not a.busybox_setup:command(out,[work/'export-abi',work/'native-component.bc',work/'source.bc'],'native-source-abi')
   else:command(out,[work/'write-contract','--input',work/'native-component.bc','--out',work/'source.bc','--report',work/'native-writes.tsv','--btf',a.kernel_build/'vmlinux'],'native-source-abi')
   packed(out/'source-selection.json.gz',json.dumps(dict(functions=members,units=list(map(str,originals)),reason='same configured original bodies and layouts as execution image; canonical file differs by CONFIG_EPOLL'),indent=2).encode())
  packed(out/'source.bc.gz',(work/'source.bc').read_bytes())
  packed(out/'source.ll.gz',command(out,['llvm-dis-18',work/'source.bc','-o','-'],'source-ir'))
  command(out,[work/'write-contract','--input',work/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',a.kernel_build/'vmlinux','--header',work/'fs_types.h',*(['--type','mm_struct','--type','dentry_operations'] if a.busybox_setup else ['--type','inode','--type','file','--type','dentry']),*(['--type','linux_binprm'] if a.busybox_exec else []),*(['--type','cfs_rq'] if a.busybox_sched else [])],'types');packed(out/'fs_types.h.gz',(work/'fs_types.h').read_bytes())
  if a.busybox_merge:
   command(out,[work/'write-contract','--input',work/'source.bc','--out',work/'merge-audit.bc','--report',work/'merge-writes.tsv','--btf',a.kernel_build/'vmlinux','--header',work/'merge_types.h','--type','vma_merge_struct'],'merge-types');packed(out/'merge_types.h.gz',(work/'merge_types.h').read_bytes())
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
  feature=(['-DRT_LIFECYCLE'] if a.lifecycle else [])+(['-DRT_BUSYBOX_SETUP'] if a.busybox_setup else [])+(['-DRT_BUSYBOX_EXEC'] if a.busybox_exec else [])+(['-DRT_BUSYBOX_SCHED'] if a.busybox_sched else [])+(['-DRT_BUSYBOX_LOAD'] if a.busybox_load else [])+(['-DRT_BOOTSTRAP_TEST'] if a.busybox_bootstrap else [])+(['-DRT_BUSYBOX_MERGE'] if a.busybox_merge else [])+(['-DRT_MULTIPLE_COMPONENTS'] if a.busybox_multi else [])+(['-DRT_BUSYBOX_WHEEL','-DRT_PREPARE_TEST'] if a.busybox_wheel else [])+(['-DRT_BUSYBOX_ALLOCATOR'] if a.busybox_allocator else [])+(['-DRT_BUSYBOX_WAIT'] if a.busybox_wait else [])+(['-DRT_STEPPED_UPDATE'] if a.busybox_stepped else [])+(['-DRT_RECOVERY_STEPS'] if a.busybox_recovery else [])+(['-DRT_BUSYBOX_FAULT'] if a.busybox_fault else [])+(['-DRT_BUSYBOX_RANDOM'] if a.busybox_random else [])+(['-DRT_BUSYBOX_SIGABI'] if a.busybox_sigabi else [])+(['-DRT_BUSYBOX_TRACEFS'] if a.busybox_tracefs else [])+(['-DRT_TRACEFS_LIFECYCLE'] if a.busybox_tracefs_lifecycle else [])+(['-DRT_BUSYBOX_TIMESTAMP'] if a.busybox_timestamp else [])+(['-DRT_BUSYBOX_OWNER'] if a.busybox_owner else [])+(['-DRT_ANON_MEMBER'] if a.busybox_anon_member else [])+(['-DRT_BUSYBOX_PENDING'] if a.busybox_pending else [])+(['-DRT_PENDING_LINK'] if a.busybox_pending_link else [])+(['-DRT_PENDING_EFFECTS'] if a.busybox_pending_effects else [])+(['-DRT_RANDOM_LINK'] if a.busybox_random_link else [])
  common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-I',HERE,'-I',work,'-I',ROOT/'kernel/tools/include/uapi',*feature]
  def lower(name,current,runtime=False):
   for stage,plugins,passes in (rr if runtime else record)['lowering_stages']:
    target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/('runtime-compiler' if runtime else 'compiler')/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
   return current
  def emit(name,current):
   prepared=work/(name+'-prepared.bc');command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',prepared],name+'-prepare');command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',prepared,'-o',work/(name+'.o')],name+'-emit');packed(out/(name+'.o.gz'),(work/(name+'.o')).read_bytes());packed(out/(name+'.ll.gz'),command(out,['llvm-dis-18',prepared,'-o','-'],name+'-ir'))
  # Restore the measured tool rather than depend on another lane's live cache.
  field=retained_work_members(ROOT/'results/rt-native-entry-20261014-13',('field-tool',))['field-tool']
  (work/'field-tool').write_bytes(field);(work/'field-tool').chmod(0o755)
  if a.busybox_anon_member:
   flags=command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support'],'member-tool-flags').decode()
   command(out,['clang++-18',*shlex.split(flags),'-std=c++17','-O2',HERE/'observe_member.cpp','-o',work/'observe-member'],'member-tool-build')
   command(out,[work/'observe-member',work/'source.bc',work/'retained-member.bc','is_mergeable_anon_vma','--retain-only'],'member-retain')
  if a.busybox_anon_member:
   (work/'wait').mkdir()
   command(out,['llvm-extract-18','--func=pid_child_should_wake','--recursive','/var/tmp/sc-native-inline-cr4-20261012/image/kernel/exit.o','-o',work/'wait/hold-types.bc'],'member-hold-type-source')
   command(out,[work/'write-contract','--input',work/'wait/hold-types.bc','--out',work/'wait/hold-abi.bc','--report',work/'wait/hold-writes.tsv','--btf',a.kernel_build/'vmlinux','--header',work/'wait/wait_types.h','--type','wait_opts','--type','task_struct','--type','signal_struct'],'member-hold-types')
  for v in [1,2]:
   source=work/('retained-member.bc' if a.busybox_anon_member else 'source.bc')
   if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',work/'source2.bc'],'version2');source=work/'source2.bc'
   command(out,[work/'field-tool','--input',source,'--btf',a.kernel_build/'vmlinux','--table',work/f'scalar{v}.tsv','--report',work/f'sites{v}.tsv','--load-table',work/f'fields{v}.tsv'],f'fields{v}')
   packed(out/f'fields{v}.tsv.gz',(work/f'fields{v}.tsv').read_bytes())
   command(out,[*common,f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'entries.c','-o',work/f'entries{v}.bc'],f'entries{v}-source')
   command(out,[work/'imports',work/f'entries{v}.bc',work/f'bound{v}.bc',source],f'imports{v}')
   adapters=[work/f'bound{v}.bc']
   if a.busybox_merge:
    command(out,[*common,f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'merge_entries.c','-o',work/f'merge{v}.bc'],f'merge{v}-source')
    command(out,[work/'imports',work/f'merge{v}.bc',work/f'merge-bound{v}.bc',source],f'merge-imports{v}');adapters.append(work/f'merge-bound{v}.bc')
   if a.busybox_anon_member:
    command(out,[*common,'-I',work/'wait',f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'anon_hold.c','-o',work/f'anon-hold{v}.bc'],f'anon-hold{v}')
    adapters.append(work/f'anon-hold{v}.bc')
   command(out,['llvm-link-18',source,*adapters,'-o',work/f'linked{v}.bc'],f'link{v}')
   linked=work/f'linked{v}.bc'
   if a.busybox_anon_member:
    command(out,[work/'observe-member',linked,work/f'observed{v}.bc','is_mergeable_anon_vma','rt_anon_enter','rt_anon_exit','rt_left'],f'member-observe{v}')
    linked=work/f'observed{v}.bc'
   lowered=lower(f'closure{v}',linked)
   command(out,[work/'context',lowered,work/f'private{v}.bc','--scalar-computations','rt_zero_control',*(['rt_ops','rt_flags'] if a.busybox_setup else ['rt_drop','rt_delete','rt_open']),*(['rt_exec'] if a.busybox_exec else []),*(['rt_avg','rt_eligible'] if a.busybox_sched else []),*(['rt_pelt','rt_pelt_observe','rt_pelt_replay'] if a.busybox_load else []),*(['rt_left','rt_right'] if a.busybox_merge else []),*(['rt_anon_native_enter','rt_anon_native_exit'] if a.busybox_anon_member else [])],f'context{v}')
   command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',work/f'private{v}.bc','-o',work/f'context{v}.bc'],f'subprograms{v}');emit(f'component{v}',work/f'context{v}.bc')
  if a.busybox_multi:
   from build_secondary import build_secondary
   build_secondary(out,work,a.kernel_build,common[:-len(feature)],lower,emit,wheel=a.busybox_wheel)
  if a.busybox_allocator:
   from build_allocator import build_allocator
   build_allocator(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_wait:
   from build_wait import build_wait
   build_wait(out,work,a.kernel_build,common[:-len(feature)],lower,emit)
  if a.busybox_fault:
   from build_fault import build_fault
   build_fault(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_sigabi:
   from build_sigabi import build_sigabi
   build_sigabi(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_tracefs:
   from build_tracefs import build_tracefs
   build_tracefs(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_timestamp:
   from build_timestamp import build_timestamp
   build_timestamp(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_pending:
   from build_pending import build_pending
   build_pending(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit,link=a.busybox_pending_link)
  if a.busybox_random_link:
   from build_random import build_random
   build_random(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit,link=True)
  if a.busybox_random:
   from build_random import build_random
   build_random(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  if a.busybox_owner:
   from build_owner import build_owner
   build_owner(out,work,a.kernel_build,common[:-len(feature)],env,lower,emit)
  units=[]
  for name,path in [(n,ROOT/'runtime/link/compiled'/(n+'.c')) for n in ['load','tracing','tracing_set',*(['program_batch'] if a.busybox_prepare or a.busybox_random or a.busybox_owner or a.busybox_pending else [])]]+[('manager',HERE/'manager.c')]:
   command(out,[*common,'-emit-llvm','-c',path,'-o',work/(name+'.bc')],name+'-source');units.append(work/(name+'.bc'))
  command(out,['llvm-link-18',*units,'-o',work/'manager-input.bc'],'manager-link');emit('manager',lower('manager',work/'manager-input.bc',True))
  library=a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a';includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi',*feature]
  natives=[]
  for n in ['field_authority','field_authority_load']:
   path=ROOT/'tools/componentizer/idioms'/(n+'.c');command(out,['clang-18','-O2',*includes,'-c',path,'-o',work/(n+'.o')],n);natives.append(work/(n+'.o'));packed(out/(n+'.c.gz'),path.read_bytes())
  command(out,['clang++-18',*feature,'-O2','-Wall','-Wextra','-Werror','-static','-pthread',*includes,'-I',HERE,HERE/'control.cpp',*natives,library,'-lelf','-lz','-lzstd','-o',work/'control'],'control-build');packed(out/'control.gz',(work/'control').read_bytes())
  workload='''#!/bin/busybox sh
set -e
i=1
while [ "$i" -le 16 ]; do
 printf 'file %s\\n' "$i" > /tmp/rt-fs/input
 /bin/busybox cp /tmp/rt-fs/input /tmp/rt-fs/copy
 /bin/busybox cmp /tmp/rt-fs/input /tmp/rt-fs/copy
 /bin/busybox cat /tmp/rt-fs/copy
 /bin/busybox cat /proc/self/stat > /dev/null
 /bin/busybox rm /tmp/rt-fs/copy
 i=$((i+1))
done
'''
  if a.busybox_setup:workload=workload.replace(' /bin/busybox rm /tmp/rt-fs/copy', ' /bin/busybox mkdir /tmp/rt-fs/dir\n /bin/busybox ln -s input /tmp/rt-fs/link\n /bin/busybox test -L /tmp/rt-fs/link\n /bin/busybox test -d /tmp/rt-fs/dir\n /bin/busybox cmp /tmp/rt-fs/link /tmp/rt-fs/input\n /bin/busybox readlink /tmp/rt-fs/link\n /bin/busybox rm /tmp/rt-fs/link\n /bin/busybox rmdir /tmp/rt-fs/dir\n /bin/busybox rm /tmp/rt-fs/copy')
  (work/'workload').write_text(workload);packed(out/'workload.gz',workload.encode())
  if a.busybox_allocator:
   workload='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 4 ]; do\n mkdir -p /tmp/rt-alloc/work\n mount -t tmpfs none /tmp/rt-alloc/work\n printf "allocator %s\\n" "$i" > /tmp/rt-alloc/work/input\n cp /tmp/rt-alloc/work/input /tmp/rt-alloc/work/copy\n cmp /tmp/rt-alloc/work/input /tmp/rt-alloc/work/copy\n cat /tmp/rt-alloc/work/copy\n umount /tmp/rt-alloc/work\n rmdir /tmp/rt-alloc/work\n i=$((i+1))\ndone\n'
   (work/'allocator-workload').write_text(workload);packed(out/'allocator-workload.gz',workload.encode())
  entry_names=[*members,*(['inode_just_drop','pid_delete_dentry','shmem_file_open'] if a.busybox_multi else []),*(['pcpu_block_update'] if a.busybox_allocator else []),*(['pid_child_should_wake'] if a.busybox_wait else []),*(['fault_in_kernel_space'] if a.busybox_fault else []),*(['sigaction_compat_abi'] if a.busybox_sigabi else []),*(['tracefs_d_revalidate'] if a.busybox_tracefs else []),*(['set_normalized_timespec64'] if a.busybox_timestamp else []),*(['recalc_sigpending_tsk'] if a.busybox_pending else []),*(['randomize_page','get_random_u64'] if a.busybox_random_link else [])]
  command(out,['clang++-18','-O2',*includes,HERE/'entry_types.cpp',library,'-lelf','-lz','-lzstd','-o',work/'entry-types'],'entry-types-build')
  packed(out/'native-entry-types.csv.gz',command(out,[work/'entry-types',a.kernel_build/'vmlinux',*dict.fromkeys(entry_names)],'entry-types'))
  image=a.kernel_build/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source='execution-image retained original Linux units; selected originals: '+', '.join(members),scope='Exclusive typed native entries, compatible code-only graph; no layout migration or physical freeing'),indent=2).encode())
  transport_path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',transport_path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  if a.busybox_wait:
   workload='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox sh -c "sleep 0.01; exit 3" &\n chosen=$!\n /bin/busybox true &\n other=$!\n set +e\n wait "$chosen"\n status=$?\n set -e\n test "$status" -eq 3\n wait "$other"\n printf "wait %s\\n" "$i"\n i=$((i+1))\ndone\n'
   (work/'wait-workload').write_text(workload);packed(out/'wait-workload.gz',workload.encode())
  if a.busybox_tracefs:
   script='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox test -f /tmp/rt-trace/tracing_on\n /bin/busybox cat /tmp/rt-trace/tracing_on\n /bin/busybox test -d /tmp/rt-trace/events\n /bin/busybox test -d /tmp/rt-trace/events/sched\n /bin/busybox test -f /tmp/rt-trace/events/sched/sched_switch/enable\n printf "tracefs %s\\n" "$i"\n i=$((i+1))\ndone\n'
   if a.busybox_tracefs_lifecycle:script=script.replace(' printf \"tracefs', ' if /bin/busybox test -d /tmp/rt-trace/events/rt_runtime; then\n  /bin/busybox test -f /tmp/rt-trace/events/rt_runtime/lifetime/enable\n fi\n printf \"tracefs')
   (work/'tracefs-workload').write_text(script);packed(out/'tracefs-workload.gz',script.encode())
  if a.busybox_timestamp:
   script='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox touch /tmp/rt-time/timestamp-busybox\n /bin/busybox test -f /tmp/rt-time/timestamp-busybox\n printf "timestamp %s\\n" "$i"\n i=$((i+1))\ndone\n'
   (work/'timestamp-workload').write_text(script);packed(out/'timestamp-workload.gz',script.encode())
  if a.busybox_owner:
   script='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox stat -c \'%u:%g\' /tmp/rt-owner/tracing_on > /dev/null\n /bin/busybox test -r /tmp/rt-owner/tracing_on\n printf \'owner %s\\n\' "$i"\n i=$((i+1))\ndone\n'
   (work/'owner-workload').write_text(script);packed(out/'owner-workload.gz',script.encode())
  if a.busybox_pending:
   script='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox sh -c \'trap "exit 0" USR1; kill -USR1 $$; exit 7\'\n printf "pending %s\\n" "$i"\n i=$((i+1))\ndone\n'
   (work/'pending-workload').write_text(script);packed(out/'pending-workload.gz',script.encode())
  if a.busybox_random_link:
   script='#!/bin/busybox sh\nset -e\ni=0\nwhile [ "$i" -lt 16 ]; do\n /bin/busybox true\n printf "random %s\\n" "$i"\n i=$((i+1))\ndone\n'
   (work/'random-workload').write_text(script);packed(out/'random-workload.gz',script.encode())
  for mode in ['native','compiled']:
   files={n:work/n for n in ['control','manager.o','component1.o','component2.o','fields1.tsv','fields2.tsv','workload']}
   if a.busybox_multi:files.update({n:work/n for n in ['component3.o','component4.o','fields3.tsv','fields4.tsv']})
   if a.busybox_allocator:files.update({n:work/n for n in ['component5.o','component6.o','fields5.tsv','fields6.tsv','allocator-workload']})
   if a.busybox_wait:files.update({n:work/n for n in ['component7.o','component8.o','fields7.tsv','fields8.tsv','wait-workload']})
   if a.busybox_fault:files.update({n:work/n for n in ['component9.o','component10.o','fields9.tsv','fields10.tsv']})
   if a.busybox_tracefs:files.update({n:work/n for n in ['component13.o','component14.o','fields13.tsv','fields14.tsv','tracefs-workload']})
   if a.busybox_random_link:files.update({n:work/n for n in ['component19.o','component20.o','fields19.tsv','fields20.tsv','random-words.o','random-workload']})
   if a.busybox_pending:files.update({n:work/n for n in ['component17.o','component18.o','fields17.tsv','fields18.tsv','pending-workload']})
   if a.busybox_owner:files.update({n:work/n for n in ['component17.o','component18.o','fields17.tsv','fields18.tsv','owner-workload']})
   if a.busybox_timestamp:files.update({n:work/n for n in ['component15.o','component16.o','fields15.tsv','fields16.tsv','timestamp-workload']})
   if a.busybox_sigabi:files.update({n:work/n for n in ['component11.o','component12.o','fields11.tsv','fields12.tsv']})
   if a.busybox_random:files.update({n:work/n for n in ['component11.o','component12.o','fields11.tsv','fields12.tsv','random-words.o']})
   if a.busybox_random and mode=='compiled':
    oracle=work/'random-oracle.csv';oracle.write_bytes(gzip.decompress((out/'native/random-samples.csv.gz').read_bytes()));files['random-oracle.csv']=oracle
   if a.busybox_allocator and mode=='compiled':
    oracle=work/'allocator-oracle.csv';oracle.write_bytes(gzip.decompress((out/'native/allocator-samples.csv.gz').read_bytes()));files['allocator-oracle.csv']=oracle
   if a.busybox_load and mode=='compiled':
    oracle=work/'oracle-samples.csv';oracle.write_bytes(gzip.decompress((out/'native/pelt-samples.csv.gz').read_bytes()));files['oracle-samples.csv']=oracle
   if a.busybox_wheel and mode=='compiled':
    oracle=work/'wheel-oracle.csv';oracle.write_bytes(gzip.decompress((out/'native/wheel-samples.csv.gz').read_bytes()));files['wheel-oracle.csv']=oracle
   transport.guest(out,work,image,files,('/bin/busybox mkdir -p /dev/pts\n/bin/busybox mount -t devpts devpts /dev/pts\n' if a.busybox_wheel else '')+'/bin/busybox mkdir -p /tmp/rt-fs\n/bin/busybox mount -t tmpfs tmpfs /tmp/rt-fs\n/control '+mode+' > /output/control.stdout 2> /output/control.log\necho $? > /output/control.rc\n',mode)
   rc=gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip();assert rc==b'0',(mode,rc);print(mode+' KVM complete',flush=True)
  for i in range(8):assert gzip.decompress((out/'native'/f'busybox-{i}.stdout.gz').read_bytes())==gzip.decompress((out/'compiled'/f'busybox-{i}.stdout.gz').read_bytes())
  assert gzip.decompress((out/'native/cases.csv.gz').read_bytes())==gzip.decompress((out/'compiled/cases.csv.gz').read_bytes())
  with tarfile.open(out/'work.tar.gz','w:gz',compresslevel=6) as t:t.add(work,arcname='work')
  shutil.rmtree(work)
 except Exception:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
