#!/usr/bin/env python3
"""Audit opaque native pointer forwarding without changing code or contracts."""
import argparse
import gzip
import json
import re
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, expected=0):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        (out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=result.returncode, stdout=result.stdout.decode(),
            stderr=result.stderr.decode())).encode()))
        assert result.returncode == expected, (label, result.stderr.decode())
        return result.stdout.decode()

    native = '''struct hidden {long value,guard;};struct other {long value,guard;};
int consume(struct hidden *h){return h?h->value:0;}
int consume_other(struct other *h){return h?h->value:0;}
int root(struct hidden *h){return consume(h);}
int main(void){return 0;}
'''
    (out / 'native.c').write_text(native)
    run('native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                   '-fno-pie', '-no-pie', out / 'native.c', '-o', out / 'native'])
    run('btf', ['pahole', '-J', out / 'native'])
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
    from test_abi_frame_types import btf_types
    types = btf_types(out / 'native')
    functions = {v['name']: (k, v['target']) for k, v in types.items() if v['kind'] == 12}
    (out / 'members').write_text('root\n')
    cases = [
        ('direct', 'return consume(h);', True),
        ('checked-pin', 'asm volatile("":"=r"(h):"0"(h));return consume(h);', True),
        ('select', 'return consume(h?h:0);', True),
        ('nullable', 'if(!h)return -1;return consume(h);', True),
        ('load', 'return consume(h)+*(long*)h;', False),
        ('offset', 'return consume((struct hidden*)((char*)h+1));', False),
        ('integer', 'return consume(h)+(unsigned long)h;', False),
        ('ordering', 'return consume(h)+(h>(struct hidden*)16);', False),
        ('other-pointee', 'return consume_other((struct other*)h);', False),
        ('unknown-call', 'return unknown(h);', False),
        ('indirect-call', 'return callback(h);', False),
        ('different-pin', 'asm volatile("nop":"=r"(h):"0"(h));return consume(h);', False),
        ('missing-call-witness', 'return consume(h);', False),
        ('missing-declaration-witness', 'return consume(h);', False),
        ('stale-function', 'return consume(h);', False),
        ('stale-prototype', 'return consume(h);', False),
        ('missing-ksyms', 'return consume(h);', False),
        ('byval', 'return consume(h);', False),
    ]
    checks = []
    for name, body, accepted in cases:
        source = '''struct hidden;struct other;
extern int consume(struct hidden*);extern int consume_other(struct other*);
extern int unknown(struct hidden*);extern int(*callback)(struct hidden*);
int root(struct hidden *h){''' + body + '}\n'
        (out / (name + '.c')).write_text(source)
        run(name + '-compile', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                               '-S', '-emit-llvm', out / (name + '.c'), '-o', out / (name + '.ll')])
        text = (out / (name + '.ll')).read_text()
        if name == 'checked-pin':
            # The compiler's dependency has exactly this constraint. Clang's
            # C asm adds flag clobbers, which correctly do not match it.
            text = text.replace('"=r,0,~{dirflag},~{fpsr},~{flags}"', '"=r,0"')
        records = []
        for symbol in ['consume', 'consume_other']:
            function, prototype = functions[symbol]
            if name == 'stale-function':
                function += 1
            if name == 'stale-prototype':
                prototype += 1
            index = 99000 + len(records)
            record = f'!{index} = !{{!"{symbol}", !"{symbol}", i32 {function}, i32 {prototype}}}'
            lines = []
            for line in text.splitlines():
                if '@' + symbol + '(' in line:
                    if line.startswith('declare '):
                        if name != 'missing-declaration-witness':
                            line = line.replace('declare ', f'declare !ebpfos.native.entry !{index} ', 1)
                        if name != 'missing-ksyms':
                            line += ' section ".ksyms"'
                    elif 'call ' in line and name != 'missing-call-witness':
                        line += f', !ebpfos.native.entry !{index}'
                lines.append(line)
            text = '\n'.join(lines) + '\n'
            records.append(record)
        if name == 'byval':
            text = text.replace('\ndefine ', '\n%struct.hidden = type { i64, i64 }\n\ndefine ', 1)
            text = re.sub(r'(@consume\(ptr)([^)]*)', r'\1 byval(%struct.hidden)\2', text)
        text += '\n'.join(records) + '\n'
        (out / (name + '.ll')).write_text(text)
        run(name + '-assemble', ['llvm-as-18', out / (name + '.ll'), '-o', out / (name + '.bc')])
        original = (out / (name + '.bc')).read_bytes()
        for arm, tool, expected in [('before', args.before, False), ('after', args.tool, accepted)]:
            report = out / (name + '-' + arm + '.json')
            run(name + '-' + arm, [tool.resolve(), out / (name + '.bc'), out / 'native',
                                  out / 'members', report], 0 if expected else 6)
            value = json.loads(report.read_text())
            checks.append(dict(control=name, arm=arm, compatible=value['compatible'],
                               expected=int(expected), status=value['functions'][0]['status']))
        assert (out / (name + '.bc')).read_bytes() == original
    (out / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(checks).encode()))
    print(f'opaque forwarding: {len(checks)} CLI controls pass; input bitcode unchanged')


if __name__ == '__main__':
    main()
