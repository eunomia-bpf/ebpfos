# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching image's original signal compatibility hook."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_sigabi(out,work,image,common,env,lower,emit):
 d=work/'sigabi';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/signal.o')
 command(out,['llvm-extract-18','--func=sigaction_compat_abi','--recursive',original,'-o',d/'original.bc'],'sigabi-select');packed(out/'sigabi-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,[work/'write-contract','--input',d/'original.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'sigabi_types.h','--type','k_sigaction'],'sigabi-source-abi')
 for name in ['source.bc','writes.tsv','sigabi_types.h']:packed(out/('sigabi-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'sigabi-version2');source=d/'source2.bc'
  n=v+10
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  for part in ['entries','hold']:
   command(out,[*common[:1],'-I',d,'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/('sigabi_'+part+'.c'),'-o',d/f'{part}{v}.bc'],f'sigabi-{part}{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'sigabi-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc',d/f'hold{v}.bc','-o',d/f'linked{v}.bc'],f'sigabi-link{v}')
  current=lower(f'sigabi{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_sigabi','rt_sigabi_observe'],f'sigabi-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'sigabi-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
