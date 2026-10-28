"""One archive family: preserve same-counter initcalls before IR aggregation."""

import argparse,os,subprocess

from pathlib import Path

def run(label,argv,**kw):
    p=subprocess.run(list(map(str,argv)),capture_output=True,**kw)
    (w/(label+'.log')).write_bytes(p.stdout+p.stderr);p.check_returncode();return p.stdout


def main():
    global a, aggregate, env, level, original, p, script, source, unit, w
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--kernel',type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    for unit,level in [('rootfs','rootfs'),('device','6')]:
        source='''static int function(void){return 0;}
static void * const __initcall__kmod_UNIT__7_10_functionLEVEL
 __attribute__((used,section(".initcallLEVEL.init..kmod_UNIT__7_10_function")))=function;
'''.replace('UNIT',unit).replace('LEVEL',level)
        (w/(unit+'.c')).write_text(source)
        run('compile-'+unit,['clang-18','-O2','-flto','-c',w/(unit+'.c'),'-o',w/(unit+'.o')])
    run('original-archive',['llvm-ar-18','cDPrST',w/'original.a',w/'rootfs.o',w/'device.o'])
    run('merge',['llvm-link-18',w/'rootfs.o',w/'device.o','-o',w/'merged.bc'])
    run('aggregate-archive',['llvm-ar-18','cDPrST',w/'aggregate.a',w/'merged.bc'])
    env={**os.environ,'NM':'llvm-nm-18','objtree':str(w),'PARALLELISM':'1'}
    script=a.kernel.resolve()/'scripts/generate_initcall_order.pl'
    original=run('original-order',['perl',script,'original.a'],env=env,cwd=w).decode()
    aggregate=run('aggregate-order',['perl',script,'aggregate.a'],env=env,cwd=w).decode()
    assert original.count('*(.initcall')==2 and aggregate.count('*(.initcall')==1
    assert '.initcallrootfs.init..kmod_rootfs__7_10_function' in original
    assert '.initcall6.init..kmod_device__7_10_function' in original
    print('two original initcalls retained; aggregate input reproduces one-counter collision')
