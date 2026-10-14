from pathlib import Path
import subprocess,gzip,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nested-source-loops-20261014';R=ROOT/'results/u-nested-source-loops-20261014';flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
for n in ['test_nested_loop_iterators','test_finite_memory_loop_iterators','test_sequential_loop_iterators','test_finite_read_calls','test_periodic_read_calls']:
 source=B/'source/tools/componentizer/idioms'/(n+'.cpp');frozen=R/(n+'.cpp.gz')
 if frozen.exists():source.write_bytes(gzip.decompress(frozen.read_bytes()))
 elif not source.exists():source.write_bytes((ROOT/'tools/componentizer/idioms'/(n+'.cpp')).read_bytes())
 a=['clang++-18','-O1','-I'+str(B/'source/tools/componentizer/idioms'),'-Ikernel/tools/lib',str(source),'-o',str(B/n),*flags,'-l:libbpf.so.1'];p=subprocess.run(a,capture_output=True);(R/(n+'-build.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();p=subprocess.run([str(B/n)],capture_output=True);(R/(n+'-controls.gz')).write_bytes(gzip.compress(p.stdout+p.stderr));print(n,p.returncode,p.stdout.decode()[-180:],p.stderr.decode()[-200:],flush=True);p.check_returncode()
