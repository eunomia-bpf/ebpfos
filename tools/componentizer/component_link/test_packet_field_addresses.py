#!/usr/bin/env python3
"""One packet/native field-address ABI family, with real LLVM and ELF BTF."""
import argparse, gzip, json, re, subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'before', 'out', 'pahole']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); o = a.out.resolve(); o.mkdir(parents=True, exist_ok=True)

    def run(label, argv):
        argv = list(map(str, argv)); q = subprocess.run(argv, capture_output=True)
        (o / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=argv, rc=q.returncode, stdout=q.stdout.decode(),
            stderr=q.stderr.decode())).encode()))
        assert q.returncode == 0, (label, q.stderr.decode())
        return q.stdout.decode()

    shape = 'struct child {long stable;char flag;};struct object {long value;struct child child;long guard;};'
    native = shape + 'long root(struct object *o,long delta){return o->child.stable+delta;}int main(void){return 0;}\n'
    (o / 'native.c').write_text(native)
    run('native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
        '-fno-pie', '-no-pie', o/'native.c', '-o', o/'native'])
    run('btf', [a.pahole, '-J', o/'native'])
    cases = [
        ('field-read', 'return o->child.stable+delta;', True),
        ('volatile-read', 'return *(volatile long*)&o->child.stable+delta;', True),
        ('added-field', 'return o->child.added+delta;', False),
        ('escape', 'escape=o;return delta;', False),
        ('unknown-call', 'unknown(o);return delta;', False),
        ('moved-field', 'return o->child.stable+delta;', False),
        ('wrong-record', 'return o->child.stable+delta;', False),
    ]
    controls = []; (o/'members').write_text('root\n')
    for name, body, accepted in cases:
        changed = shape.replace('char flag;', 'char flag;char added;')
        if name == 'moved-field':
            changed = changed.replace('long value;struct child child;', 'struct child child;long value;')
        if name == 'wrong-record': changed = changed.replace('struct object', 'struct other')
        record = 'other' if name == 'wrong-record' else 'object'
        text = changed + f'''
struct frame {{unsigned long slot;}};
extern void unknown(struct {record}*);extern void *escape;
long logical(struct {record} *o,long delta){{return o->child.stable+delta;}}
long root(long delta,const struct frame *p){{struct {record} *o=(struct {record}*)p->slot;{body}}}
'''
        (o/(name+'.c')).write_text(text)
        run(name+'-compile', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
            '-emit-llvm', '-c', o/(name+'.c'), '-o', o/(name+'.bc')])
        ir = run(name+'-disassemble', ['llvm-dis-18', o/(name+'.bc'), '-o', '-'])
        definition = next(x for x in ir.splitlines() if x.startswith('define ') and '@logical(' in x)
        scope = re.search(r'!dbg !(\d+)', definition)[1]
        node = next(x for x in ir.splitlines() if x.startswith('!'+scope+' ='))
        signature = re.search(r'type: !(\d+)', node)[1]
        ir = '\n'.join(x.replace(' !dbg', ' "ebpfos.scalar-tail"="r1,;0:i64;" !dbg').replace(
            ' {', ' !ebpfos.source.value-abi !99999 {')
            if x.startswith('define ') and '@root(' in x else x for x in ir.splitlines())
        ir += '\n!99999 = !{!'+signature+'}\n'
        (o/(name+'.ll')).write_text(ir)
        run(name+'-assemble', ['llvm-as-18', o/(name+'.ll'), '-o', o/(name+'.bc')])
        original = (o/(name+'.bc')).read_bytes()
        for arm, tool in [('before', a.before), ('after', a.tool)]:
            output = o/(name+'-'+arm+'.bc'); report = o/(name+'-'+arm+'.json')
            run(name+'-'+arm, [tool.resolve(), o/(name+'.bc'), o/'native', o/'members', output, report])
            result = json.loads(report.read_text())[0]
            assert (result['status'] == 'registers_restored') == (accepted and arm == 'after'), result
            controls.append(dict(control=name, arm=arm, status=result['status']))
        assert (o/(name+'.bc')).read_bytes() == original
    # Independent native C and restored-IR x86 executables. These are ABI
    # comparisons, not evidence of eBPF replacement-root execution.
    driver = shape + '''extern long root(struct object*,long);
#include <stdio.h>
int main(void){unsigned n=0;for(long v=-64;v<=64;v++)for(long d=-16;d<=16;d++){
struct object o={.value=17,.child={v,3},.guard=0x1234};
if(root(&o,d)!=v+d||o.value!=17||o.child.stable!=v||o.child.flag!=3||o.guard!=0x1234)return 1;n++;}
printf("packet-field-family,%u,0-different\\n",n);return 0;}
'''
    (o/'driver.c').write_text(driver)
    run('native-object', ['clang-18', '-O2', '-Dmain=unused_main', '-c', o/'native.c', '-o', o/'native.o'])
    for arm, unit in [('native', o/'native.o'), ('restored', o/'field-read-after.bc')]:
        run(arm+'-link', ['clang-18', '-static', '-O2', unit, o/'driver.c', '-o', o/(arm+'-family')])
        assert run(arm+'-host', [o/(arm+'-family')]).strip() == 'packet-field-family,4257,0-different'
    (o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        controls=controls, host_pairs=4257, different=0)).encode()))
    print('packet field addresses:14 controls;4257 native/restored host ABI pairs match')


if __name__ == '__main__': main()
