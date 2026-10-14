from pathlib import Path
import subprocess,tarfile,io,gzip,json,shutil
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nested-source-loops-20261014';R=ROOT/'results/u-nested-source-loops-20261014';S=B/'source';S.mkdir(exist_ok=True)
if (R/'compiler-source-before.tar.gz').exists():
 archive=gzip.decompress((R/'compiler-source-before.tar.gz').read_bytes())
else:
 head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();archive=subprocess.check_output(['git','archive',head,'tools/componentizer','tools/ownership'],cwd=ROOT);(R/'compiler-source-before.tar.gz').write_bytes(gzip.compress(archive));(R/'source-head.gz').write_bytes(gzip.compress(head.encode()))
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(S,filter='data')
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,cwd=ROOT,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
for arm in ['before','after']:
 if arm=='after':
  for n in ['finite_memory_loop_iterators.h']:
   frozen=R/(n+'.gz');(S/'tools/componentizer/idioms'/n).write_bytes(gzip.decompress(frozen.read_bytes()) if frozen.exists() else (ROOT/'tools/componentizer/idioms'/n).read_bytes())
 run('build-'+arm,['clang++-18','-std=c++17','-shared','-fPIC','-O2',S/'tools/componentizer/idioms/constant_loop_counts.cpp','-o',B/(arm+'.so'),*flags,'-Ikernel/tools/lib','-l:libbpf.so.1']);print(arm,'built',flush=True)
