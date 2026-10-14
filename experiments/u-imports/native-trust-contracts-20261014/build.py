from pathlib import Path
import subprocess,gzip,json,hashlib,tarfile,io
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014';S=B/'source';P=ROOT/'.build/u-busybox-loop-group/compiler'
archive=gzip.decompress((R/'compiler-source-before.tar.gz').read_bytes())
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(S,filter='data')
identity=json.load(gzip.open(ROOT/'results/wk-busybox-open-scope-20261014/identity.json.gz','rt'));flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
units={'kop-bindings':'idioms/koperation_bindings.cpp','assembly':'plan/x86_ir_pass.cpp','loop-counts':'idioms/constant_loop_counts.cpp','abi':'abi_debug_pass.cpp'}
def one(pair):
 n,p=pair;args=['clang++-18','-std=c++17','-shared','-fPIC','-O2',S/'tools/componentizer'/p,'-o',B/(n+'.so'),*flags,'-I'+str(ROOT/'kernel/tools/lib'),'-l:libbpf.so.1'];args=list(map(str,args));r=subprocess.run(args,capture_output=True);(R/('build-'+n+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();print(n,'built',flush=True)
for arm in ['before','after']:
 if arm=='after':
  (S/'tools/componentizer/btf_type_pass.cpp').write_bytes(gzip.decompress((R/'btf_type_pass.cpp.after.gz').read_bytes()))
  (S/'tools/componentizer/native_set/forwarded_trusted_arguments.h').write_bytes(gzip.decompress((R/'forwarded_trusted_arguments.h.gz').read_bytes()))
 args=list(map(str,['clang++-18','-std=c++17','-shared','-fPIC','-O2',S/'tools/componentizer/btf_type_pass.cpp','-o',B/(arm+'.so'),*flags,'-I'+str(ROOT/'kernel/tools/lib'),'-l:libbpf.so.1']))
 result=subprocess.run(args,capture_output=True);(R/('build-'+arm+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(one,units.items()))
needed={n+'.so' for _,plugins,_ in identity['lowering_stages'] for n in plugins}
for n,h in identity['compiler'].items():
 if n in needed and n not in {x+'.so' for x in units} and n!='types.so':
  p=P/n;assert hashlib.sha256(p.read_bytes()).hexdigest()==h,n
  d=B/n
  if not d.exists():d.symlink_to(p)
