# SPDX-License-Identifier: GPL-2.0-only
"""Compile the original process-wait predicate with the retained compiler."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent

def build_wait(out,work,image,common,lower,emit):
 d=work/'wait';d.mkdir(exist_ok=True)
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/exit.o')
 command(out,['llvm-extract-18','--func=pid_child_should_wake','--recursive',original,'-o',d/'original.bc'],'wait-select')
 packed(out/'wait-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,[work/'write-contract','--input',d/'original.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'wait_types.h','--type','wait_opts','--type','task_struct','--type','signal_struct'],'wait-source-abi')
 for name in ['source.bc','writes.tsv','wait_types.h']:packed(out/('wait-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'wait-version2');source=d/'source2.bc'
  n=v+6
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  command(out,[*common[:1],'-I',d,*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'wait_entries.c','-o',d/f'entries{v}.bc'],f'wait-entries{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'wait-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc','-o',d/f'linked{v}.bc'],f'wait-link{v}')
  current=lower(f'wait{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_wait'],f'wait-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'wait-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
