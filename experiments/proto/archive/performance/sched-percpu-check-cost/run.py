#!/usr/bin/env python3
"""Price checked selection versus a verifier-checked caller bound."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from hub_sources import snapshot
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
out=a.out.resolve();work=out/'work';work.mkdir(parents=True,exist_ok=True)
identity=json.load(gzip.open(BASE/'identity.json.gz','rt'));image=Path(identity['kernel_build'])
env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'),PX2_PERCPU_CHECK_MODE='payload')
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env)
 (out/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
frozen=snapshot(ROOT,identity['git'],store=work/'sources').root
sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
inc=['-I'+str(frozen),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter','transformutils','linker','passes','analysis','object'],text=True))
command('pass-build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',*inc,HERE / '../archive/typed-memory/sched-percpu-array-checks/check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'check.so'])
command('fixture-build',['clang++-18','-O2',*flags,'-std=c++17',*inc,HERE/'fixture.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'fixture'])
with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/4110.bc.gz'))
(out/'source.bc.gz').write_bytes(gzip.compress(source));(work/'source.bc').write_bytes(source)
for name in ['workers','roots']:
 command(name+'-compile',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-emit-llvm','-c',HERE/(name+'.c'),'-o',work/(name+'.bc')])
command('instruction',[work/'fixture','--instruction',work/'workers.bc',work/'source.bc',work/'instruction.bc'])
shape=command('check',['opt-18','-load-pass-plugin='+str(work/'check.so'),'-passes=proto-percpu-array-check,verify',work/'instruction.bc','-o',work/'checked.bc'])
assert json.loads(shape)['checks']==3
command('bound',[work/'fixture','--bound',work/'checked.bc',work/'roots.bc',work/'cost.bc'])
command('verify',['opt-18','-passes=verify',work/'cost.bc','-disable-output'])
command('emit',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',work/'cost.bc','-o',work/'cost.o'])
from cache import Cache
cache=Cache(ROOT/'results/wk-cache',out);blob=cache.read_blob(identity['compiler']['field-tool']);cache.close()
assert hashlib.sha256(blob).hexdigest()==identity['compiler']['field-tool'];(work/'field-tool').write_bytes(blob);(work/'field-tool').chmod(0o755)
command('field-tool',[work/'field-tool','--input',work/'cost.bc','--btf',image/'vmlinux','--table',work/'scalar.tsv','--report',work/'sites.tsv','--load-table',work/'fields.tsv'])
objects=[]
for name in ['field_authority','field_authority_load']:
 target=work/(name+'.o');command(name,['clang-18','-O2','-std=c11',*inc,'-c',frozen/'tools/componentizer/idioms'/(name+'.c'),'-o',target]);objects.append(target)
command('control-build',['clang++-18','-static','-O2',*inc,HERE/'control.cpp',*objects,sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'control'])
for name in ['cost.bc','cost.o','fields.tsv','scalar.tsv','sites.tsv']:(out/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes()))
(out/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(frozen=identity,source_id=4110,image=str(image),check_sha256=hashlib.sha256((HERE / '../archive/typed-memory/sched-percpu-array-checks/check.cpp').read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256((HERE/'fixture.cpp').read_bytes()).hexdigest())).encode()))
spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
transport.guest(work/'guest',out/'kvm',image/'arch/x86/boot/bzImage',{'control':work/'control','cost.o':work/'cost.o','fields.tsv':work/'fields.tsv'},'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.log 2>&1\necho $? > /output/control.rc\n','cost')
assert gzip.decompress((out/'kvm/cost/control.rc.gz').read_bytes()).strip()==b'0','cost refused; preserve raw'
print('per-CPU check cost complete')
