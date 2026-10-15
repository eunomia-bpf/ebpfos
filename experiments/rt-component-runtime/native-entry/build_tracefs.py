# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching image's original tracefs revalidation callback."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_tracefs(out,work,image,common,env,lower,emit):
 d=work/'tracefs';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/fs/tracefs/inode.o')
 command(out,['llvm-extract-18','--func=tracefs_d_revalidate','--recursive',original,'-o',d/'original.bc'],'tracefs-select');packed(out/'tracefs-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,[work/'write-contract','--input',d/'original.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'tracefs_types.h','--type','inode','--type','qstr','--type','dentry','--type','eventfs_inode'],'tracefs-source-abi')
 for name in ['source.bc','writes.tsv','tracefs_types.h']:packed(out/('tracefs-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'tracefs-version2');source=d/'source2.bc'
  n=v+12
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  for part in ['entries','hold']:
   command(out,[*common[:1],'-I',d,'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/('tracefs_'+part+'.c'),'-o',d/f'{part}{v}.bc'],f'tracefs-{part}{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'tracefs-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc',d/f'hold{v}.bc','-o',d/f'linked{v}.bc'],f'tracefs-link{v}')
  current=lower(f'tracefs{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_tracefs','rt_tracefs_observe'],f'tracefs-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'tracefs-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
