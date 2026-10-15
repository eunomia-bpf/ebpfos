# SPDX-License-Identifier: GPL-2.0-only
"""Compile the matching image's original timestamp normalization function."""
from pathlib import Path
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_timestamp(out,work,image,common,env,lower,emit):
 d=work/'timestamp';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/time/time.o')
 command(out,['llvm-extract-18','--func=set_normalized_timespec64','--recursive',original,'-o',d/'original.bc'],'timestamp-select');packed(out/'timestamp-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/'original.bc','-o',d/'lifted.bc'],'timestamp-source-lift',env=env)
 command(out,[work/'write-contract','--input',d/'lifted.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux','--header',d/'timestamp_types.h','--type','timespec64'],'timestamp-source-abi')
 for name in ['source.bc','writes.tsv','timestamp_types.h']:packed(out/('timestamp-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'timestamp-version2');source=d/'source2.bc'
  n=v+14
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  for part in ['entries','hold']:
   command(out,[*common[:1],'-I',d,'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/('timestamp_'+part+'.c'),'-o',d/f'{part}{v}.bc'],f'timestamp-{part}{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/f'entries{v}.bc','-o',d/f'entries-bpf{v}.bc'],f'timestamp-entry-target{v}',env=env)
  command(out,[work/'imports',d/f'entries-bpf{v}.bc',d/f'bound{v}.bc',source],f'timestamp-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc',d/f'hold{v}.bc','-o',d/f'linked{v}.bc'],f'timestamp-link{v}')
  current=lower(f'timestamp{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_timestamp','rt_timestamp_observe'],f'timestamp-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'timestamp-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
