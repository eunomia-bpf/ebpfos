#!/usr/bin/env python3
"""One real scalar scheduler body, checked and locally optimized, in KVM."""
import argparse,gzip,hashlib,importlib.util,json,shlex,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from cache import Cache
from hub_sources import snapshot
import run as wk
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','native','compiled'],required=True);a=p.parse_args()
raw=a.out.resolve();work=raw/'work';work.mkdir(parents=True,exist_ok=True)
identity=json.load(gzip.open(BASE/'identity.json.gz','rt'));image=Path(identity['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
(work/'native.def').write_bytes(gzip.decompress((BASE/'preparation-native.def.gz').read_bytes()))
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(work/'native.def'))
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data,sort_keys=True).encode(),mtime=0))
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env)
 pack(raw/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 r.check_returncode();return r.stdout
if a.stage=='build':
 assert '#define CONFIG_RETHUNK ' not in (image/'include/generated/autoconf.h').read_text()
 frozen=snapshot(ROOT,identity['git'],store=work/'sources').root
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 includes=['-I'+str(frozen),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','irreader','bitwriter','linker','object'],text=True))
 command('array-build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',*includes,HERE / '../archive/typed-memory/sched-explicit-checks/shape.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'array.so'])
 command('shape-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'shape.cpp','-o',work/'shape'])
 cache=Cache(ROOT/'results/wk-cache',raw)
 for name in ['driver','linker']:
  blob=cache.read_blob(identity['compiler'][name]);assert hashlib.sha256(blob).hexdigest()==identity['compiler'][name];(work/name).write_bytes(blob);(work/name).chmod(0o755)
 source_row=next(json.loads(line) for line in gzip.open(BASE/'per-function.jsonl.gz','rt') if json.loads(line)['function']=='__accumulate_pelt_segments')
 original=cache.read_blob(source_row['input_ir_hash']);assert hashlib.sha256(original).hexdigest()==source_row['input_ir_hash'];(work/'native-input.bc').write_bytes(original);pack(raw/'native-input.bc.gz',original);cache.close()
 with zipfile.ZipFile(BASE/'module-sources.zip') as archive:before=gzip.decompress(archive.read('units/4039.bc.gz'))
 (work/'before.bc').write_bytes(before);pack(raw/'before.bc.gz',before)
 command('array',['opt-18','-load-pass-plugin='+str(work/'array.so'),'-passes=proto-array-checks,verify',work/'before.bc','-o',work/'checked-unit.bc'])
 variants={'proof':None,'checked':None,'cvp':'function(correlated-propagation),verify','local':'function(correlated-propagation,instcombine,simplifycfg),verify'}
 (work/'members').write_text('__accumulate_pelt_segments\n')
 for label,pipeline in variants.items():
  source=work/('before.bc' if label=='proof' else 'checked-unit.bc')
  if pipeline:
   target=work/(label+'-unit.bc');command(label+'-opt',['opt-18','-passes='+pipeline,source,'-o',target]);source=target
  (work/'units.tsv').write_text('function\tunit\n__accumulate_pelt_segments\t'+str(source)+'\n')
  command(label+'-link',[work/'linker','--compiled-units','--units',work/'units.tsv','--members',work/'members','--entry','__accumulate_pelt_segments','--out',work/(label+'-linked.bc'),'--graph',work/(label+'-graph.tsv')])
  command(label+'-driver',[work/'driver','--input',work/(label+'-linked.bc'),'--entry','__accumulate_pelt_segments','--btf',wk.CANONICAL/'vmlinux.btf','--out',work/(label+'-driver.bc')])
 command('roots',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-fshort-wchar','-ffreestanding','-emit-llvm','-c',HERE/'roots.c','-o',work/'roots.bc'])
 for label in variants:
  command(label+'-roots',[work/'shape','roots',work/(label+'-driver.bc'),work/'roots.bc',work/(label+'-roots.bc')])
  command(label+'-dce',['opt-18','-passes=globaldce,verify',work/(label+'-roots.bc'),'-o',work/(label+'.bc')])
  command(label+'-code',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',work/(label+'.bc'),'-o',work/(label+'.o')])
  pack(raw/(label+'.bc.gz'),(work/(label+'.bc')).read_bytes());pack(raw/(label+'.o.gz'),(work/(label+'.o')).read_bytes())
  command(label+'-disassembly',['llvm-objdump-18','-dr',work/(label+'.o')])
 native=command('native-adapter',[work/'shape','native',work/'native-input.bc','-',work/'native.bc']).decode();values=list(map(int,native.strip().split()[1:]));assert len(values)==32
 # Read only the native table's 128 bytes. Do not copy image/BTF/IR files.
 symbols=command('native-symbols',['llvm-nm-18','-S',image/'vmlinux']).decode();matches=[line.split() for line in symbols.splitlines() if line.split() and line.split()[-1]=='runnable_avg_yN_inv'];assert len(matches)==1
 address,size=int(matches[0][0],16),int(matches[0][1],16);assert size==128
 with (image/'vmlinux').open('rb') as stream:
  header=stream.read(64);assert header[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',header,32)[0];step,count=struct.unpack_from('<HH',header,54)
  table=None
  for n in range(count):
   stream.seek(offset+n*step);kind,flags,fileoff,vaddr,paddr,filesz,memsz,align=struct.unpack('<IIQQQQQQ',stream.read(56))
   if kind==1 and vaddr<=address and address+128<=vaddr+filesz:stream.seek(fileoff+address-vaddr);table=stream.read(128);break
 assert table==struct.pack('<32I',*values),'native source table must equal actual kernel table'
 pack(raw/'table-check.json.gz',dict(values=values,native_symbol=address,bytes=128,sha256=hashlib.sha256(table).hexdigest()))
 command('native-code',['llc-18','-mtriple=x86_64-linux-gnu','-mattr=-sse,-sse2,-mmx','-filetype=obj',work/'native.bc','-o',work/'native.o'])
 command('native-disassembly',['llvm-objdump-18','-dr',work/'native.o'])
 command('control-build',['clang++-18','-O2','-static',*includes,HERE/'control.cpp',work/'native.o',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'control'])
 pack(raw/'identity.json.gz',dict(frozen=identity,original_source_input=source_row['input_ir_hash'],variants=variants,prototype_sources={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in HERE.iterdir() if f.suffix in ['.cpp','.c','.h','.py']}))
 print('build complete',flush=True)
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 files={'control':work/'control'}|{label+'.o':work/(label+'.o') for label in ['proof','checked','cvp','local']}
 transport.guest(work/'guests',raw/'kvm',image/'arch/x86/boot/bzImage',files,'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+a.stage+' > /output/control.log 2>&1\necho $? > /output/control.rc\n',a.stage)
 assert gzip.decompress((raw/'kvm'/a.stage/'control.rc.gz').read_bytes()).strip()==b'0','retain the actual refusal'
 print(a.stage,'KVM complete',flush=True)
