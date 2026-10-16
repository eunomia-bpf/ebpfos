#!/usr/bin/env python3
"""Build the common cold controller, manager and removable entry observer."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def build(sites,sdk,libbpf,authority,authority_load,work,out,source=HERE,independent=False,process_views=False):
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    selection=json.loads(sites.read_bytes())
    capacity=len(selection if independent else selection['entries'])
    if not capacity:raise ValueError('empty link selection')
    defines=['-DRT_ENTRY_CAPACITY='+str(capacity)]
    if independent:defines.append('-DRT_INDEPENDENT_OBJECTS')
    if process_views:defines.append('-DRT_PROCESS_VIEWS')
    includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    def run(label,args):
        args=list(map(str,args));p=subprocess.run(args,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1600:])
    for name in ['function_entries']+([]if independent else['function_entries_observe']):
        run(name,['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*defines,
            *includes,'-I/usr/include/x86_64-linux-gnu','-c',source/(name+'.bpf.c'),'-o',work/(name+'.bpf.o')])
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    run('controller',['clang++-18','-static','-O2','-std=c++17',*defines,
        *includes,'-I/usr/lib/llvm-18/include',source/('ondemand_switch.cpp'if independent else'native_switch.cpp'),authority,authority_load,libbpf,
        *libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    return capacity

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['sites','sdk','libbpf','authority','authority-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source',type=Path,default=HERE)
    p.add_argument('--independent',action='store_true',help='consume an on-demand function manifest and link independently loaded objects')
    p.add_argument('--process-views',action='store_true',help='include cold per-process view publication in the on-demand manager')
    a=p.parse_args();values={name:(value.resolve()if isinstance(value,Path)else value) for name,value in vars(a).items()}
    print(json.dumps(dict(capacity=build(**values))),flush=True)

if __name__=='__main__':main()
