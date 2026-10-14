# SPDX-License-Identifier: GPL-2.0-only
"""Orchestrate the preceding filesystem component through the same C++ tools."""
import gzip
from pathlib import Path
from run_minmax import ROOT,command,packed
HERE=Path(__file__).resolve().parent

def build_secondary(out,work,image,common,lower,emit,wheel=False):
 directory=work/'secondary';directory.mkdir()
 saved=ROOT/'results/rt-native-entry-lifecycle-20261014-02/source.bc.gz'
 source=directory/'source.bc';source.write_bytes(gzip.decompress(saved.read_bytes()))
 if wheel:
  original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/kernel/time/timer.o')
  command(out,['llvm-extract-18','--func=calc_wheel_index','--recursive',original,'-o',directory/'wheel.bc'],'wheel-select')
  command(out,['llvm-link-18',source,directory/'wheel.bc','-o',directory/'combined.bc'],'secondary-source-link')
  command(out,[work/'write-contract','--input',directory/'combined.bc','--out',directory/'combined-abi.bc','--report',directory/'combined-writes.tsv','--btf',image/'vmlinux'],'secondary-source-abi');source=directory/'combined-abi.bc'
 packed(out/'secondary-source.bc.gz',source.read_bytes())
 command(out,[work/'write-contract','--input',source,'--out',directory/'audit.bc','--report',directory/'writes.tsv','--btf',image/'vmlinux','--header',directory/'fs_types.h','--type','inode','--type','file','--type','dentry'],'secondary-types')
 packed(out/'secondary-fs_types.h.gz',(directory/'fs_types.h').read_bytes())
 for version in [1,2]:
  current=source
  if version==2:
   current=directory/'source2.bc';command(out,['opt-18','-passes=default<O3>,verify',source,'-o',current],'secondary-version2')
  number=version+2
  command(out,[work/'field-tool','--input',current,'--btf',image/'vmlinux','--table',directory/f'scalar{version}.tsv','--report',directory/f'sites{version}.tsv','--load-table',work/f'fields{number}.tsv'],f'fields{number}')
  packed(out/f'fields{number}.tsv.gz',(work/f'fields{number}.tsv').read_bytes())
  # The component's own header precedes the other component's header directory.
  command(out,[*common[:1],'-I',directory,*common[1:],'-DRT_SECONDARY_OBSERVE',f'-DRT_VERSION={version}','-emit-llvm','-c',HERE/'entries.c','-o',directory/f'entries{version}.bc'],f'secondary-entries{version}')
  command(out,[work/'imports',directory/f'entries{version}.bc',directory/f'bound{version}.bc',current],f'secondary-imports{version}')
  adapters=[directory/f'bound{version}.bc']
  if wheel:
   command(out,[*common,'-emit-llvm','-c',HERE/'wheel_entries.c','-o',directory/f'wheel{version}.bc'],f'wheel-entries{version}')
   command(out,[work/'imports',directory/f'wheel{version}.bc',directory/f'wheel-bound{version}.bc',current],f'wheel-imports{version}');adapters.append(directory/f'wheel-bound{version}.bc')
  command(out,['llvm-link-18',current,*adapters,'-o',directory/f'linked{version}.bc'],f'secondary-link{version}')
  lowered=lower(f'secondary{version}',directory/f'linked{version}.bc')
  command(out,[work/'context',lowered,directory/f'private{version}.bc','--scalar-computations','rt_drop','rt_delete','rt_open','rt_zero_control',*(['rt_wheel','rt_wheel_observe','rt_wheel_replay'] if wheel else [])],f'secondary-context{version}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',directory/f'private{version}.bc','-o',directory/f'context{version}.bc'],f'secondary-subprograms{version}')
  emit(f'component{number}',directory/f'context{version}.bc')
