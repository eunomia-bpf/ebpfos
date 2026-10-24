#!/usr/bin/env python3
"""Audit opaque declarations against real inlined C definitions and storage."""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, expected=0):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=command, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        assert q.returncode == expected, (label, q.stderr.decode())
        assert b'ignoring invalid debug info' not in q.stderr, label
        return q.stdout.decode()

    schema = 'struct payload {unsigned long first,second,guard;};\n'
    body = 'p->second+=x;return p->second^p->guard;'
    (out / 'native.c').write_text(schema + 'long root(struct payload *p,long x){' + body +
                                  '}\nint main(void){return 0;}\n')
    (out / 'public.c').write_text('struct payload;extern long worker(struct payload*,long);\n'
                                 'long root(struct payload *p,long x){return worker(p,x);}\n')
    (out / 'worker.c').write_text(schema + '__attribute__((always_inline)) '
                                 'long worker(struct payload *p,long x){' + body + '}\n')
    run('native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                   '-fno-pie', '-no-pie', out / 'native.c', '-o', out / 'native'])
    run('btf', ['pahole', '-J', out / 'native'])
    for name in ['public', 'worker']:
        run(name, ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types', '-emit-llvm',
                   '-c', out / (name + '.c'), '-o', out / (name + '.bc')])
    run('link', ['llvm-link-18', out / 'public.bc', out / 'worker.bc', '-o', out / 'linked.bc'])
    run('inline', ['opt-18', '-passes=always-inline,verify', out / 'linked.bc', '-o', out / 'inlined.bc'])
    run('extract', ['llvm-extract-18', '--func=root', '--recursive', out / 'inlined.bc', '-o', out / 'source.bc'])
    text = run('dis', ['llvm-dis-18', out / 'source.bc', '-o', '-'])
    root = next(x for x in text.splitlines() if x.startswith('define ') and '@root(' in x)
    scope = re.search(r'!dbg !(\d+)', root)[1]
    node = next(x for x in text.splitlines() if x.startswith('!' + scope + ' ='))
    signature = re.search(r'type: !(\d+)', node)[1]
    sig = next(x for x in text.splitlines() if x.startswith('!' + signature + ' ='))
    types = re.search(r'types: !(\d+)', sig)[1]
    type_ids = re.findall(r'!(\d+)', next(x for x in text.splitlines() if x.startswith('!' + types + ' =')))[1:]
    pointer = next(x for x in text.splitlines() if x.startswith('!' + type_ids[1] + ' ='))
    pointee = re.search(r'baseType: !(\d+)', pointer)[1]
    assert 'DIFlagFwdDecl' in next(x for x in text.splitlines() if x.startswith('!' + pointee + ' ='))
    assert 'inlinedAt:' in text and 'call i64 @worker' not in text
    (out / 'members').write_text('root\n')

    def change_complete(source):
        return '\n'.join(x.replace('name: "payload"', 'name: "different"')
                         if 'DICompositeType' in x and 'name: "payload"' in x and
                         'DIFlagFwdDecl' not in x else x for x in source.splitlines()) + '\n'

    def replace_gep(m):
        return 'getelementptr inbounds i8, ptr ' + m[1] + ', i64 ' + str(int(m[2]) * 8)

    byte = re.sub(r'getelementptr inbounds %struct\.payload, ptr ([^,]+), i64 0, i32 ([12])',
                  replace_gep, text)
    wrong_leaf = '\n'.join(x.replace('DW_ATE_unsigned', 'DW_ATE_signed')
                            if 'DIBasicType(name: "unsigned long"' in x else x
                            for x in text.splitlines()) + '\n'
    no_witness = '\n'.join(x for x in text.splitlines() if
                            'call void @llvm.dbg.value' not in x) + '\n'
    worker = next(x for x in text.splitlines() if 'DISubprogram(name: "worker"' in x)
    worker_signature = re.search(r'type: !(\d+)', worker)[1]
    inferred = no_witness.replace(node, node.replace('type: !' + signature,
                                                    'type: !' + worker_signature))
    inferred = inferred.replace(root, root.replace(' {', ' !ebpfos.source.value-abi !99999 {'))
    inferred += '\n!99999 = !{!' + signature + '}\n'
    pointer_load = re.sub(r'(?m)^(\s*)(%\w+) = load i64, ptr (%\w+)(.*)$',
                         r'\1%loaded.pointer = load ptr, ptr \3\4\n\1\2 = ptrtoint ptr %loaded.pointer to i64',
                         text, count=1)
    root_pointer = re.search(r'@root\(ptr[^%,]*(%\w+)', root)[1]
    escaped = re.sub(r'(?m)^(\s*)ret i64 ',
                     r'\1call void @consume(ptr ' + root_pointer + r')\n\1ret i64 ', text)
    escaped += '\ndeclare void @consume(ptr)\n'
    cases = {
        'inlined-definition': (text, True),
        'no-value-witness': (no_witness, False),
        'inferred-current-type-only': (inferred, False),
        'wrong-source-name': (change_complete(text), False),
        'wrong-source-member': (text.replace('name: "second"', 'name: "different"'), False),
        'wrong-source-sign': (wrong_leaf, False),
        'wrong-physical-name': (text.replace('%struct.payload', '%struct.different'), False),
        'wrong-physical-field': (text.replace('type { i64, i64, i64 }', 'type { i64, i32, i64 }'), False),
        'byte-offset-only': (byte, False),
        'loaded-pointer': (pointer_load, False),
        'unknown-forward': (escaped, False),
    }
    for label, (source, accepted) in cases.items():
        if label != 'inlined-definition':
            assert source != text, label
        (out / (label + '.ll')).write_text(source)
        bc = out / (label + '.bc')
        run(label + '-assemble', ['llvm-as-18', out / (label + '.ll'), '-o', bc])
        run(label + '-verify', ['opt-18', '-passes=verify', bc, '-disable-output'])
        original = hashlib.sha256(bc.read_bytes()).hexdigest()
        for arm, tool in [('before', a.before), ('after', a.after)]:
            ok = accepted and arm == 'after'
            report = out / (label + '-' + arm + '.json')
            run(label + '-' + arm, [tool.resolve(), bc, out / 'native', out / 'members', report], 0 if ok else 6)
            row = json.loads(report.read_text())
            assert row['compatible'] == int(ok), (label, arm, row)
            if ok:
                assert row['functions'][0]['used_field_layout_formals'] == 1
            assert hashlib.sha256(bc.read_bytes()).hexdigest() == original

    (out / 'driver.c').write_text('#include <stdio.h>\n' + schema + '''
extern long root(struct payload*,long);
int main(void){for(unsigned long i=0;i<4096;++i){
struct payload p={i*0x9e3779b97f4a7c15UL,~i,i^0x123456789abcdefUL};
long x=(long)(i*0x123456789abcdefUL);unsigned long r=root(&p,x);
printf("%016lx,%016lx,%016lx,%016lx\\n",r,p.first,p.second,p.guard);}return 0;}
''')
    run('oracle-object', ['clang-18', '-O2', '-Dmain=unused_main', '-c', out / 'native.c', '-o', out / 'native.o'])
    for arm, source in [('native', out / 'native.o'), ('inlined', out / 'inlined-definition.bc')]:
        run(arm + '-host', ['clang-18', '-O2', source, out / 'driver.c', '-o', out / (arm + '-host')])
    native = run('native-run', [out / 'native-host'])
    assert len(native.splitlines()) == 4096
    assert native == run('inlined-run', [out / 'inlined-host'])
    result = dict(controls=len(cases) * 2, host_pairs=4096, differences=0,
                  input_bitcode_unchanged=True, KVM=False)
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
