# SPDX-License-Identifier: GPL-2.0-only
"""Compile the retained original address classifier, without new operations."""
from pathlib import Path
import shutil
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_fault(out,work,image,common,env,lower,emit):
 d=work/'fault';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/arch/x86/mm/fault.o')
 command(out,['llvm-extract-18','--func=fault_in_kernel_space','--recursive',original,'-o',d/'original.bc'],'fault-select')
 packed(out/'fault-original.bc.gz',(d/'original.bc').read_bytes())
 command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/'original.bc','-o',d/'lifted.bc'],'fault-source-lift',env=env)
 command(out,[work/'write-contract','--input',d/'lifted.bc','--out',d/'source.bc','--report',d/'writes.tsv','--btf',image/'vmlinux'],'fault-source-abi')
 # The classifier takes a scalar, so its unit has no unique source task type.
 # Diagnostic hold code uses the header already derived for this image's
 # actual wait entry, including its complete task/signal BTF correspondence.
 shutil.copyfile(work/'wait/wait_types.h',d/'fault_types.h')
 for name in ['source.bc','writes.tsv','fault_types.h']:packed(out/('fault-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'fault-version2');source=d/'source2.bc'
  n=v+8
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  command(out,[*common[:1],'-I',d,*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'fault_entries.c','-o',d/f'entries{v}.bc'],f'fault-entries{v}')
  # Both translation units start with the same C ABI, including zeroext on
  # bool. Retarget both through the existing pass before checked linking.
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/assembly.so'),'-passes=p-x86-lower,verify',d/f'entries{v}.bc','-o',d/f'entries-bpf{v}.bc'],f'fault-entry-target{v}',env=env)
  command(out,[work/'imports',d/f'entries-bpf{v}.bc',d/f'bound{v}.bc',source],f'fault-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc','-o',d/f'linked{v}.bc'],f'fault-link{v}')
  current=lower(f'fault{v}',d/f'linked{v}.bc')
  command(out,[work/'context',current,d/f'private{v}.bc','--scalar-computations','rt_fault','rt_fault_observe'],f'fault-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'fault-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
