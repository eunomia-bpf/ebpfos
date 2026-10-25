"""Build the generic named-interface measurement client."""
import gzip,json,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]/'link/host'

def build_measurement(work,out,source=HERE):
    """Build the generic workload/timing client; it owns no linker/runtime."""
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    args=list(map(str,['clang++-18','-static','-O2','-std=c++17','-I/usr/lib/llvm-18/include',source/'function_measure.cpp',*libraries,'-lz','-lzstd','-o',work/'function-measure']))
    p=subprocess.run(args,capture_output=True)
    (out/'measurement-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
    if p.returncode:raise RuntimeError('measurement client: '+p.stderr.decode(errors='replace')[-2000:])
    return work/'function-measure'

def build_count_observer(work,out,sdk,source=None,*,generated_headers=None):
    """Build the common removable aggregate/PID observer against a retained SDK."""
    source=source or Path(__file__).resolve().parents[2]/'experiments/rt-live'
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    includes=['-I'+str(sdk/d)for d in ['include/uapi','tools/include','tools/lib']]
    # Source SDKs need not contain libbpf's generated helper declarations.
    # Accept their actual retained build directory rather than changing SDKs.
    if generated_headers is not None:includes.insert(0,'-I'+str(generated_headers))
    args=list(map(str,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*includes,'-I/usr/include/x86_64-linux-gnu','-c',source/'entry_counts.bpf.c','-o',work/'observer.o']))
    p=subprocess.run(args,capture_output=True)
    (out/'count-observer-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
    if p.returncode:raise RuntimeError('count observer: '+p.stderr.decode(errors='replace')[-2000:])
    return work/'observer.o'
