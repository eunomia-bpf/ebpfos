# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching original allocator leaf with existing compiler tools."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent

def build_allocator(out,work,image,common,env,lower,emit):
 d=work/'allocator';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/mm/percpu.o')
 command(out,['llvm-extract-18','--func=pcpu_block_update','--recursive',original,'-o',d/'original.bc'],'allocator-select')
 packed(out/'allocator-original.bc.gz',(d/'original.bc').read_bytes())
 # The existing MC lifter handles the original scalar TZCNT instructions.
 # Run it before the closed-source ABI/type tool, which refuses unlifted code.
 command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/'original.bc','-o',d/'lifted.bc'],'allocator-source-lift',env=env)
 command(out,[work/'write-contract','--input',d/'lifted.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'allocator_types.h','--type','pcpu_block_md'],'allocator-source-abi')
 packed(out/'allocator-source.bc.gz',(d/'source.bc').read_bytes());packed(out/'allocator_types.h.gz',(d/'allocator_types.h').read_bytes());packed(out/'allocator-writes.tsv.gz',(d/'writes.tsv').read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'allocator-version2');source=d/'source2.bc'
  n=v+4
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  command(out,[*common[:1],'-I',d,*common[1:],'-target','bpf','-mcpu=v3',f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'allocator_entries.c','-o',d/f'entries{v}.bc'],f'allocator-entries{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'allocator-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc','-o',d/f'linked{v}.bc'],f'allocator-link{v}')
  current=lower(f'allocator{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_allocator','rt_allocator_before','rt_allocator_after','rt_allocator_replay'],f'allocator-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'allocator-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
