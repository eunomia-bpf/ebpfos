#!/usr/bin/env python3
"""Build the common cold controller, manager and removable entry observer."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def build(sites,sdk,libbpf,authority,authority_load,work,out,source=HERE):
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    capacity=len(json.loads(sites.read_bytes())['entries'])
    includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    def run(label,args):
        args=list(map(str,args));p=subprocess.run(args,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1600:])
    for name in ['function_entries','function_entries_observe']:
        run(name,['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-DRT_ENTRY_CAPACITY='+str(capacity),
            *includes,'-I/usr/include/x86_64-linux-gnu','-c',source/(name+'.bpf.c'),'-o',work/(name+'.bpf.o')])
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    run('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY='+str(capacity),
        *includes,'-I/usr/lib/llvm-18/include',source/'native_switch.cpp',authority,authority_load,libbpf,
        *libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    return capacity

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['sites','sdk','libbpf','authority','authority-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source',type=Path,default=HERE)
    a=p.parse_args();values={name:value.resolve() for name,value in vars(a).items()}
    print(json.dumps(dict(capacity=build(**values))),flush=True)

if __name__=='__main__':main()
