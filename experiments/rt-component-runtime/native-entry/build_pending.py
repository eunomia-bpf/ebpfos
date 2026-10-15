# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching image's original signal pending-state writer."""
from pathlib import Path
import shlex,tarfile
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_pending(out,work,image,common,env,lower,emit,link=False):
 if link:common=[*common,"-DRT_PENDING_LINK"]
 d=work/'pending';d.mkdir()
 flags=command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support','irreader','bitwriter'],'pending-contract-flags').decode()
 root=HERE.parents[2];tool=root/'tools/componentizer/idioms/write_contract.cpp'
 command(out,['clang++-18',*shlex.split(flags),'-std=c++17','-O2','-MMD','-MF',d/'contract.d','-I',root/'kernel/tools/lib','-I',root/'kernel/tools/include',tool,image/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',d/'write-contract'],'pending-contract-build')
 packed(out/'pending-write-contract.cpp.gz',tool.read_bytes())
 dependencies=shlex.split((d/'contract.d').read_text().replace('\\\n',' ').split(':',1)[1])
 with tarfile.open(out/'pending-contract-source.tar.gz','w:gz') as archive:
  for path in sorted(set(Path(n).resolve() for n in dependencies)):
   if path.is_relative_to(root):archive.add(path,arcname=str(path.relative_to(root)))
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/signal.o')
 command(out,['llvm-extract-18','--func=recalc_sigpending_tsk','--recursive',original,'-o',d/'original.bc'],'pending-select');packed(out/'pending-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/kop-bindings.so'),'-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',d/'original.bc','-o',d/'lifted.bc'],'pending-source-lift',env=env)
 command(out,[d/'write-contract','--input',d/'lifted.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'pending_types.h','--type','task_struct','--type','signal_struct'],'pending-source-abi')
 for name in ['source.bc','writes.tsv','pending_types.h']:packed(out/('pending-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'pending-version2');source=d/'source2.bc'
  n=v+16
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  for part in (['entries','hold'] if '-DRT_PENDING_LINK' in common else ['entries']):
   command(out,[*common[:1],'-I',d,'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/('pending_'+part+'.c'),'-o',d/f'{part}{v}.bc'],f'pending-{part}{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/f'entries{v}.bc','-o',d/f'entries-bpf{v}.bc'],f'pending-entry-target{v}',env=env)
  command(out,[work/'imports',d/f'entries-bpf{v}.bc',d/f'bound{v}.bc',source],f'pending-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc',*([d/f'hold{v}.bc'] if '-DRT_PENDING_LINK' in common else []),'-o',d/f'linked{v}.bc'],f'pending-link{v}')
  current=lower(f'pending{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_pending','rt_pending_private','rt_pending_observe'],f'pending-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'pending-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
