#!/usr/bin/env python3
"""Build the common cold controller, manager and removable entry observer."""
import argparse,gzip,json,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent


def entry_capacity(sites,independent):
    payload=sites.read_bytes()
    selection=json.loads(gzip.decompress(payload)if sites.suffix=='.gz'else payload)
    # The controller consumes ready names, not refused rows or repeated
    # snapshots of a resident. Size both protocol endpoints from that set.
    capacity=(len({row['function']for row in selection if row.get('status')=='emitted'})
              if independent else len(selection['entries']))
    if not capacity:
        # A nonempty refused catalog still needs the command service to report
        # each refusal and preserve an empty rollback journal. One transport
        # slot does not create an emitted entry or grant load permission.
        if independent and selection:return 1
        raise ValueError('empty link selection')
    return capacity

def sdk_includes(sdk,work,run):
    """Share the frozen SDK setup across managers and removable observers."""
    includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    # A frozen kernel source archive does not contain generated libbpf headers.
    # Build against its own UAPI without writing into a shared SDK checkout.
    if not (sdk/'tools/lib/bpf/bpf_helper_defs.h').is_file():
        generated=work/'sdk-headers';generated.mkdir(exist_ok=True)
        (generated/'bpf_helper_defs.h').write_bytes(run('bpf-helper-definitions',[
            sys.executable,sdk/'scripts/bpf_doc.py','--header',
            '--filename',sdk/'include/uapi/linux/bpf.h']))
        includes.insert(0,'-I'+str(generated))
    return includes


def build(sites,sdk,libbpf,authority,authority_load,work,out,source=HERE,independent=False,process_views=False,measure_task_select=False,measure_function_switch=False):
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    capacity=entry_capacity(sites,independent)
    defines=['-DRT_ENTRY_CAPACITY='+str(capacity),'-DRT_TASK_EXPORTS=32']
    if independent:defines.append('-DRT_INDEPENDENT_OBJECTS')
    if process_views:defines.append('-DRT_PROCESS_VIEWS')
    if measure_task_select:defines.append('-DRT_MEASURE_TASK_SELECT')
    if measure_function_switch:defines.append('-DRT_MEASURE_FUNCTION_SWITCH')
    def run(label,args):
        args=list(map(str,args));p=subprocess.run(args,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1600:])
        return p.stdout
    includes=sdk_includes(sdk,work,run)
    for name in ['function_entries']+(['task_views']if independent else['function_entries_observe']):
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
    p.add_argument('--measure-task-select',action='store_true',help='observe the cold kernel selection span and clock control; adds no ordinary-call instrumentation')
    p.add_argument('--measure-function-switch',action='store_true',help='observe the cold entry-switch kfunc span and clock control; adds no ordinary-call instrumentation')
    a=p.parse_args();values={name:(value.resolve()if isinstance(value,Path)else value) for name,value in vars(a).items()}
    print(json.dumps(dict(capacity=build(**values))),flush=True)

if __name__=='__main__':main()
