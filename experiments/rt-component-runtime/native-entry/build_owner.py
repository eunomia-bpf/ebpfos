# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching image's original tracefs inode ownership updater."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_owner(out,work,image,common,env,lower,emit):
 d=work/'owner';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/tracefs/inode.o')
 command(out,['llvm-extract-18','--func=set_tracefs_inode_owner','--recursive',original,'-o',d/'original.bc'],'owner-select');packed(out/'owner-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,[work/'write-contract','--input',d/'original.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'owner_types.h','--type','inode'],'owner-source-abi')
 for name in ['source.bc','writes.tsv','owner_types.h']:packed(out/('owner-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'owner-version2');source=d/'source2.bc'
  n=v+16
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  command(out,[*common[:1],'-I',d,*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'owner_entries.c','-o',d/f'entries{v}.bc'],f'owner-entries{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'owner-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc','-o',d/f'linked{v}.bc'],f'owner-link{v}')
  current=lower(f'owner{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_owner','rt_owner_observe'],f'owner-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'owner-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
