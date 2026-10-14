from pathlib import Path
import subprocess,tarfile,io,gzip,json
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014';S=B/'compiler-source'
B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(gzip.decompress((R/'compiler-source.tar.gz').read_bytes()))) as archive:archive.extractall(S,filter='data')
for name in ['tools/componentizer/btf_object_layout.h','tools/componentizer/idioms/field_write_table.cpp','tools/componentizer/plan/asm_lifter.h']:(S/name).write_bytes(gzip.decompress((R/(Path(name).name+'.gz')).read_bytes()))
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
def build(pair):
 name,unit,shared=pair;args=list(map(str,['clang++-18',*(['-shared','-fPIC'] if shared else []),'-O2',S/'tools/componentizer'/unit,*flags,'-std=c++17','-I'+str(ROOT/'kernel/tools/lib'),'-l:libbpf.so.1','-o',B/name]));p=subprocess.run(args,capture_output=True);(R/(name+'-build-final.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(build,[('field-tool','idioms/field_write_table.cpp',False),('types.so','btf_type_pass.cpp',True)]))
