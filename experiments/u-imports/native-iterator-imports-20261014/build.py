"""Rebuild the measured loop plugin with only the import-name change."""
from pathlib import Path
import gzip,json,subprocess,tarfile,io,shutil
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-current-loops-20261014';R=ROOT/'results/u-current-loops-20261014';S=B/'source'
original=ROOT/'.build/wk-busybox-open-scope-20261014T065004Z/sources/e88632190d0d0abf938c19e14786871c1eba9e2e'
if not S.exists():
 for n in ['tools/componentizer','tools/ownership']:shutil.copytree(original/n,S/n)
for n in ['native_import_names.h','idioms/finite_memory_loop_iterators.h','idioms/test_finite_memory_loop_iterators.cpp']:
 p=ROOT/'tools/componentizer'/n;(S/'tools/componentizer'/n).write_bytes(p.read_bytes());(R/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes()))
if not (R/'compiler-source-after.tar.gz').exists():
 stream=io.BytesIO()
 with tarfile.open(fileobj=stream,mode='w') as t:t.add(S/'tools/componentizer',arcname='tools/componentizer');t.add(S/'tools/ownership',arcname='tools/ownership')
 (R/'compiler-source-after.tar.gz').write_bytes(gzip.compress(stream.getvalue()))
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout
jobs=[('after.so','constant_loop_counts.cpp',True),('controls','test_finite_memory_loop_iterators.cpp',False)]
def one(x):
 name,unit,shared=x;run(name+'-build',['clang++-18','-O2',*flags,'-std=c++17','-I'+str(ROOT/'kernel/tools/lib'),*(['-shared','-fPIC','-Wl,-z,defs'] if shared else []),S/'tools/componentizer/idioms'/unit,'-l:libbpf.so.1','-o',B/name]);print(name,'built',flush=True)
with ThreadPoolExecutor(max_workers=2) as p:list(p.map(one,jobs))
print(run('controls',[B/'controls']).decode())
