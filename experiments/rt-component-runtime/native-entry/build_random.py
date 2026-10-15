# SPDX-License-Identifier: GPL-2.0-only
"""Compile original address randomization with the declared native RNG import."""
from pathlib import Path
import io,shlex,shutil,tarfile
from run_minmax import command,packed
HERE=Path(__file__).resolve().parent
def build_random(out,work,image,common,env,lower,emit,link=False):
 d=work/'random';d.mkdir()
 original=Path('/var/tmp/sc-native-inline-cr4-20261012/image/mm/util.o')
 # Build the product linker from a complete committed include snapshot,
 # overlaying only the current section-placement repair.
 root=HERE.parents[2];archive=command(out,['git','archive','--format=tar.gz','HEAD','tools/componentizer','tools/ownership'],'random-context-source')
 (out/'random-context-source.tar.gz').write_bytes(archive);snapshot=d/'context-source';snapshot.mkdir()
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as stream:stream.extractall(snapshot,filter='data')
 patch=root/'tools/componentizer/component_link/context_object.cpp';shutil.copyfile(patch,snapshot/'tools/componentizer/component_link/context_object.cpp');packed(out/'context_object.cpp.gz',patch.read_bytes())
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','support'],'random-context-flags').decode())
 command(out,['clang++-18',*flags,'-std=c++17','-O2',snapshot/'tools/componentizer/component_link/context_object.cpp','-o',d/'context'],'random-context-build')
 command(out,['llvm-extract-18','--func=randomize_page','--recursive',original,'-o',d/'original.bc'],'random-select')
 packed(out/'random-original.bc.gz',(d/'original.bc').read_bytes())
 native_env=dict(env,EBPFOS_NATIVE_SET=str(HERE/'random-native.def'))
 command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/types.so'),'-passes=ebpfos-native-set,verify',d/'original.bc','-o',d/'native.bc'],'random-native-import',env=native_env)
 # The closed-source fixture ABI utility deliberately refuses external bodies.
 # The existing export tool retains this stage's checked .ksyms declaration;
 # source-derived field extraction and the L1 kfunc prototype check still run.
 command(out,[work/'export-abi',d/'native.bc',d/'source.bc'],'random-source-abi')
 for name in ['source.bc']:packed(out/('random-'+name+'.gz'),(d/name).read_bytes())
 for v in [1,2]:
  source=d/'source.bc'
  if v==2:command(out,['opt-18','-passes=default<O3>,verify',source,'-o',d/'source2.bc'],'random-version2');source=d/'source2.bc'
  n=v+(18 if link else 10)
  command(out,[work/'field-tool','--input',source,'--btf',image/'vmlinux','--table',d/f'scalar{v}.tsv','--report',d/f'sites{v}.tsv','--load-table',work/f'fields{n}.tsv'],f'fields{n}');packed(out/f'fields{n}.tsv.gz',(work/f'fields{n}.tsv').read_bytes())
  command(out,[*common[:1],'-I',d,'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/('random_link_entries.c' if link else 'random_entries.c'),'-o',d/f'entries{v}.bc'],f'random-entries{v}')
  if link:command(out,[*common[:1],'-I',work/'wait',*common[1:],f'-DRT_VERSION={v}','-emit-llvm','-c',HERE/'random_link_hold.c','-o',d/f'hold{v}.bc'],f'random-hold{v}')
  command(out,[work/'imports',d/f'entries{v}.bc',d/f'bound{v}.bc',source],f'random-imports{v}')
  command(out,['llvm-link-18',source,d/f'bound{v}.bc',*([d/f'hold{v}.bc'] if link else []),'-o',d/f'linked{v}.bc'],f'random-link{v}')
  current=lower(f'random{v}',d/f'linked{v}.bc')
  command(out,[d/'context',current,d/f'private{v}.bc','--scalar-computations',*(['rt_random_link','rt_random_link_before','rt_random_link_observe'] if link else ['rt_random','rt_random_private','rt_random_before','rt_random_after'])],f'random-context{v}')
  command(out,['opt-18','-load-pass-plugin='+str(work/'compiler/subprograms.so'),'-passes=globaldce,ebpfos-component-subprograms,verify',d/f'private{v}.bc','-o',d/f'context{v}.bc'],f'random-subprograms{v}');emit(f'component{n}',d/f'context{v}.bc')
 command(out,[*common,'-emit-llvm','-c',HERE/'random_words.c','-o',d/'words.bc'],'random-words-source')
 emit('random-words',lower('random-words',d/'words.bc'))
