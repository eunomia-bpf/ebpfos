#!/usr/bin/env python3
"""Build the C++ adapter generator and the compiled C publication manager."""
import argparse,gzip,json,os,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import command,restore_compiler

def main():
 p=argparse.ArgumentParser();p.add_argument('--batch',action='store_true');p.add_argument('--cohort',type=Path);p.add_argument('--kernel-headers',type=Path,default=ROOT/'kernel');p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--libbpf',type=Path,required=True);p.add_argument('--tool-source',type=Path,default=ROOT/'tools/componentizer/component_link/live_entry.cpp');p.add_argument('--tool-only',action='store_true');p.add_argument('--compiler-run',type=Path);p.add_argument('--btf',type=Path);p.add_argument('--elf-plugin',type=Path);p.add_argument('--features',type=Path);p.add_argument('--asm-table',type=Path);a=p.parse_args()
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 includes=['-I',a.kernel_headers/'tools/lib','-I',a.kernel_headers/'tools/include','-I',a.kernel_headers/'tools/include/uapi','-I',w]
 if a.batch:
  if a.cohort is None:p.error('--cohort is required for a batch owner')
  rows=json.loads(gzip.decompress(a.cohort.read_bytes()));members=sum(',entry_verified,0,' in r.get('result_csv','') for r in rows)
  if not members:p.error('the cohort has no fresh entry admissions')
  limits=w/'live_limits.h';text=limits.read_text();text='\n'.join(line for line in text.splitlines() if not line.startswith('#define EBPFOS_LIVE_MEMBER_CAPACITY '))+'\n';limits.write_text(text+f'#define EBPFOS_LIVE_MEMBER_CAPACITY {members}\n')
 if a.tool_only:
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','passes','ipo'],text=True))
  command(out,['clang++-18',*flags,'-std=c++17','-O2',*includes,a.tool_source.resolve(),a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'live-entry'],'live-entry-build');return
 for name in ['compiler_run','btf','elf_plugin','features','asm_table']:
  if getattr(a,name) is None:p.error('--'+name.replace('_','-')+' is required for the runtime build')
 saved=out/'runtime-compiler-record.json.gz'
 if (w/'runtime-compiler').exists():record=json.loads(gzip.decompress(saved.read_bytes()))
 else:
  record=restore_compiler(a.compiler_run,w/'runtime-compiler',namespace='runtime-compiler');saved.write_bytes(gzip.compress(json.dumps(record).encode()))
 units=[]
 for path in [ROOT/'runtime/link/compiled'/(n+'.c') for n in ['load','tracing','program_batch','native_function']]+[HERE/('batch_manager.c' if a.batch else 'manager.c')]:
  unit=w/(path.stem+'.bc');command(out,['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-include',w/'live_limits.h',*includes,'-emit-llvm','-c',path,'-o',unit],path.stem+'-source');units.append(unit)
 command(out,['llvm-link-18',*units,'-o',w/'manager-input.bc'],'manager-link');current=w/'manager-input.bc'
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()),EBPFOS_STATIC_CALL_BTF=str(a.btf.resolve()),EBPFOS_ASM_FILES_FEATURES=str(a.features.resolve()),P_X86_TABLE=str(a.asm_table.resolve()))
 for stage,plugins,passes in record['lowering_stages']:
  target=w/('manager-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(w/'runtime-compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],'manager-'+stage,env=env);current=target
 command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.elf_plugin.resolve()),'-passes=ebpfos-component-elf,verify',current,'-o',w/'manager-final.bc'],'manager-prepare')
 command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'manager-final.bc','-o',w/'manager.o'],'manager-emit')
 for name in ['field_authority','field_authority_load']:
  command(out,['clang-18','-O2',*includes,'-c',ROOT/'tools/componentizer/idioms'/(name+'.c'),'-o',w/(name+'.o')],name+'-build')
 command(out,['clang++-18','-std=c++17','-O2','-static',*includes,HERE/('batch.cpp' if a.batch else 'control.cpp'),w/'field_authority.o',w/'field_authority_load.o',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/('batch' if a.batch else 'control')],'batch-control-build' if a.batch else 'control-build')
 print('generic manager and controller built',flush=True)
if __name__=='__main__':main()
