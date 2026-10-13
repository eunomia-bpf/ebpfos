#!/usr/bin/env python3
"""Scoped source-object rule, ACPI execution and six priority controls."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'.build/u-prefix-locals';RAW=ROOT/'results/u-prefix-locals-20261013'
KERNEL=ROOT/'.build/u-image-nonnull/image';PRODUCTS=ROOT/'.build/u-private-loop-progress/products-after'
def command(label,args,required=True,env=None):
 r=subprocess.run(list(map(str,args)),capture_output=True,env=env)
 (RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
 if required:r.check_returncode()
 return r

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def prepare():
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
 for label,source,target in [('tool','tools/componentizer/whole_kernel/returning_steps.cpp','returning-steps'),('fixture','tests/typed-kernel-memory/prefix_local_fixture.cpp','fixture')]:
  command(label+'-build',['clang++-18','-O2',*flags,'-std=c++17',ROOT/source,'-o',BUILD/target])
 prior=ROOT/'results/proto-acpi-argument-20261013-02'
 for name,target in [('0.bc.gz','transport.bc'),('native.o.gz','native.o')]: (BUILD/target).write_bytes(gzip.decompress((prior/name).read_bytes()))
 command('source',[BUILD/'fixture',BUILD/'transport.bc','source',BUILD/'source-logic.bc'])
 command('reader',['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/prefix_local_reader.c','-o',BUILD/'reader.bc'])
 command('reader-link',['llvm-link-18',BUILD/'source-logic.bc',BUILD/'reader.bc','-o',BUILD/'source.bc'])
 r=command('before',[ROOT/'.build/u-relative-cursors/returning-steps','--input',BUILD/'source.bc','--function','acpi_argument_source','--quantum',16,'--out',BUILD/'before.bc'],False)
 assert r.returncode and b'escaping_local_storage' in r.stderr
 command('after',[BUILD/'returning-steps','--input',BUILD/'source.bc','--function','acpi_argument_source','--quantum',16,'--out',BUILD/'after.bc'])
 for kind in ['step','group']:
  command(kind+'-entry',[BUILD/'fixture',BUILD/'after.bc','step-entry' if kind=='step' else 'entry',BUILD/(kind+'-entry.bc')])
  command(kind+'-extract',['llvm-extract-18','--recursive','--func=acpi_argument_entry','--glob=storage','--glob=acpi_argument_license',BUILD/(kind+'-entry.bc'),'-o',BUILD/(kind+'.bc')])
  command(kind+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',BUILD/(kind+'.bc'),'-o',BUILD/(kind+'.o')])
 executor=ROOT/'tests/typed-kernel-memory/prefix_local_execute.cpp';base=ROOT/'.build/u-core-cpu/kernel-source/tools'
 for kind in ['native','bpf']:
  args=['clang++-18','-O2','-static',executor,BUILD/'native.o','-o',BUILD/kind]
  args+=['-DNATIVE'] if kind=='native' else ['-I',base/'lib','-I',base/'include','-I',base/'include/uapi',base/'lib/bpf/libbpf.a','-lelf','-lz','-lzstd']
  command(kind+'-executor',args)
 for path in ['tools/componentizer/idioms/prefix_local_storage.h','tools/componentizer/idioms/returning_loop_steps.h','tools/componentizer/whole_kernel/returning_steps.cpp','tests/typed-kernel-memory/prefix_local_execute.cpp','tests/typed-kernel-memory/prefix_local_fixture.cpp','tests/typed-kernel-memory/prefix_local_reader.c']:
  (RAW/(Path(path).name+'.gz')).write_bytes(gzip.compress((ROOT/path).read_bytes()))
 command('versions',['clang++-18','--version'])

def guest(label,image,files,commands):
 helper=module('prefix_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
 out=helper.guest(label,image,'\n'.join(commands),files)
 for name,data in out.items():(RAW/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 return out

def differential(kind):
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if kind=='native' else KERNEL/'arch/x86/boot/bzImage'
 files=[(BUILD/kind,'executor')];commands=[]
 if kind=='bpf':
  commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
  for arm in ['step','group']:
   files.append((BUILD/(arm+'.o'),arm+'.o'));commands.extend([f'/executor /{arm}.o > /output/{arm}-execute.log 2>&1',f'echo $? > /output/{arm}-rc',f'/bin/busybox mv /output/verifier.log /output/{arm}-verifier.log'])
 else:commands=['/executor /unused > /output/execute.log 2>&1','echo $? > /output/rc']
 out=guest('prefix-'+kind,image,files,commands)
 for arm in ['step','group'] if kind=='bpf' else ['']:
  prefix=arm+'-' if arm else '';print(kind,arm,out[prefix+'rc'],out[prefix+'execute.log'][-150:],flush=True);assert out[prefix+'rc'].strip()==b'0'

def controls():
 for script,label in [('test_prefix_locals.py','prefix-host'),('test_returning_steps.py','loop-host'),('test_relative_cursors.py','cursor-host'),('test_returning_calls.py','call-host'),('test_resume_null_checks.py','null-host')]:
  r=command(label,['python3',ROOT/'tools/componentizer/whole_kernel'/script,'--tool',BUILD/'returning-steps','--out',BUILD/label]);print(label,r.stdout.decode()[-350:],flush=True)
 env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
 files=[(ROOT/'.build/u-log-quiet/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for label,root,child in [('find','find_next_clump8','_find_next_bit'),('pcpu','pcpu_chunk_refresh_hint','pcpu_next_md_free_region')]:
  out=BUILD/('core-'+label);out.mkdir(exist_ok=True)
  print(command(label+'-cut',[BUILD/'returning-steps','--input',ROOT/'.build/u-returning-calls'/label/'types.bc','--function',root,'--callee',child,'--quantum',16,'--out',out/'steps.bc']).stdout.decode(),flush=True)
  for name in [child+'.step',root+'.step',root+'.group']:
   target=out/name;target.mkdir(exist_ok=True);key=label+'-'+name
   command(key+'-extract',['llvm-extract-18','--recursive','--func='+name,out/'steps.bc','-o',target/'unit.bc'])
   command(key+'-driver',[PRODUCTS/'driver','--input',target/'unit.bc','--entry',name,'--btf',KERNEL/'vmlinux','--out',target/'driver.bc'],env=env)
   command(key+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target/'driver.bc','-o',target/'driver.o'])
   command(key+'-fields',[PRODUCTS/'field-tool','--input',target/'driver.bc','--btf',KERNEL/'vmlinux','--table',target/'scalar','--load-table',target/'fields','--report',target/'sites'],env=env)
   files.extend([(target/'driver.o',key+'.o'),(target/'fields',key+'.fields')]);commands.append(f'/loader /{key}.o /output/{key} /{key}.fields > /output/{key}-load.log 2>&1')
 out=guest('prefix-core',KERNEL/'arch/x86/boot/bzImage',files,commands)
 for name,data in out.items():
  if name.endswith('.json'):print(name,data.decode(),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','native','bpf','controls']);a=p.parse_args();BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
 {'prepare':prepare,'controls':controls}.get(a.phase,lambda:differential(a.phase))()
