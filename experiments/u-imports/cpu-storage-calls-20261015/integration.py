"""Exercise the normal final compiler pass, before WK appends its load caller."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import ROOT,B,R,OLD,env,run
import gzip,hashlib,json,subprocess,tarfile
source=ROOT/'tools/componentizer/component_link/subprograms.cpp';(B/'source'/source.relative_to(ROOT)).write_bytes(source.read_bytes())
header=ROOT/'tools/componentizer/native_set/cpu_storage_calls.h';(B/'source'/header.relative_to(ROOT)).write_bytes(header.read_bytes())
previous=json.load(gzip.open(R/'integration.json.gz','rt'))if(R/'integration.json.gz').exists()else []
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
run('plugin-build',['clang++-18','-O0',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include','-shared','-fPIC','-Wl,-z,defs','-L'+str(B/'libbpf'),'-Wl,-rpath,'+str(B/'libbpf'),B/'source/tools/componentizer/whole_kernel/subprograms.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',B/'subprograms.so'])
with tarfile.open(OLD/'final-derived-artifacts.tar.gz')as archive:(B/'driver').write_bytes(archive.extractfile('driver').read())
(B/'driver').chmod(0o755)
rows=json.loads((B/'objects.json').read_text());checks=[]
for row in rows:
 if row['arm']!='after':continue
 id=str(row['id']);d=B/id
 (d/'types.bc').write_bytes(gzip.decompress((OLD/(id+'-after-types.bc.gz')).read_bytes()))
 run(id+'-product',['opt-18','-load-pass-plugin='+str(B/'subprograms.so'),'-passes=ebpfos-component-subprograms,verify',d/'types.bc','-o',d/'product.bc'])
 run(id+'-driver',[B/'driver','--input',d/'product.bc','--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/'driver.bc'])
 run(id+'-product-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'driver.bc','-o',d/'product.o'])
 for name in ['after','product']:
  run(id+'-'+name+'-text',['llvm-objcopy-18','--dump-section','.text='+str(d/(name+'.text')),d/(name+'.o')])
 equal=(d/'product.text').read_bytes()==(d/'after.text').read_bytes()
 checks.append(dict(id=int(id),function=row['function'],text_equal=equal,product_sha256=hashlib.sha256((d/'product.o').read_bytes()).hexdigest(),adapter_sha256=row['object_sha256']))
 assert equal,(id,'real pipeline differs from adapter')
 if previous:assert checks[-1]['product_sha256']==next(x['product_sha256']for x in previous if x['id']==int(id))
 for name in ['types.bc','product.bc','driver.bc']:
  p=d/name;(R/(id+'-'+name+'.gz')).write_bytes(gzip.compress(p.read_bytes()));p.unlink()
 print(id,'pipeline text equal',flush=True)
(R/'integration.json.gz').write_bytes(gzip.compress(json.dumps(checks).encode()))
