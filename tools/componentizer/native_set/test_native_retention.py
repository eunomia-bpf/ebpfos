"""Retained native entries keep erased C argument slots through LLVM IPO."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['plugin', 'inventory', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    (out/'fixture.h').write_text('''
typedef unsigned long word;
static __attribute__((noinline)) word fixture_unused(word unused, word value)
{ __asm__ volatile("" : : "r"(value) : "memory"); return value*17+3; }
static __attribute__((noinline)) signed char fixture_byte(word unused, word value)
{ __asm__ volatile("" : : "r"(value) : "memory"); return (signed char)value; }
''')
    (out/'fixture.c').write_text('#include "fixture.h"\nword bridge(word a, word b) { return fixture_unused(a,b)+(long)fixture_byte(a,b); }\n')
    (out/'native.def').write_text('''
NATIVE_FUNCTION(fixture_unused, fixture_unused, KF_DESTRUCTIVE)
NATIVE_FUNCTION(fixture_byte, fixture_byte, KF_DESTRUCTIVE)
''')
    environment = dict(os.environ, EBPFOS_NATIVE_SET=str(out/'native.def'),
                       EBPFOS_NATIVE_OWNERS=str(out/'before-inventory.log'))
    commands = []

    def run(label, argv):
        argv = list(map(str, argv)); p = subprocess.run(argv, env=environment, capture_output=True)
        (out/(label+'.log')).write_bytes(p.stdout+p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        p.check_returncode(); return p.stdout

    inventories = {}
    for mode in ['before', 'after']:
        run(mode+'-compile', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', out/'fixture.c',
             *(['-fpass-plugin='+str(args.plugin.resolve())] if mode=='after' else []),
             '-o', out/(mode+'.bc')])
        run(mode+'-ipo', ['opt-18', '-passes=default<O2>,verify', out/(mode+'.bc'), '-o', out/(mode+'-ipo.bc')])
        inventories[mode] = json.loads(run(mode+'-inventory', [args.inventory.resolve(), out/(mode+'-ipo.bc'), out/'native.def']))
    assert all(r['physical_arguments']==1 and r['status']=='non-C calling convention'
               for r in inventories['before']), inventories
    assert all(r['physical_arguments']==2 and r['status']=='source C registers'
               for r in inventories['after']), inventories
    # The same header in another C unit must not gain a second retained body.
    (out/'other.c').write_text('#include "fixture.h"\nword other_bridge(word a, word b) { return fixture_unused(a,b)+(long)fixture_byte(a,b); }\n')
    run('other-compile', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', out/'other.c',
        '-fpass-plugin='+str(args.plugin.resolve()), '-o', out/'other.bc'])
    other = json.loads(run('other-inventory', [args.inventory.resolve(), out/'other.bc', out/'native.def']))
    assert all(r['physical_arguments']==1 and r['status']=='non-C calling convention' for r in other), other
    (out/'driver.c').write_text('''
#include <stdio.h>
extern unsigned long bridge(unsigned long,unsigned long);
int main(void) { for(unsigned long i=0;i<4096;++i) printf("%lu\\n",bridge(i*33,i)); }
''')
    values = []
    for mode in ['before', 'after']:
        run(mode+'-link', ['clang-18', '-O2', out/(mode+'-ipo.bc'), out/'driver.c', '-o', out/mode])
        values.append(run(mode+'-run', [out/mode]))
    assert values[0]==values[1]
    (out/'summary.json').write_text(json.dumps(dict(inventories=inventories,
        other_unit=other, matching_host_results=len(values[0].splitlines()), KVM_executed=False), indent=2)+'\n')
    print('2 original entries retain C slots through IPO; 4096 host results match')
