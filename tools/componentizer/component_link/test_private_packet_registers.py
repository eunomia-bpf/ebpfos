#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private checked reads disappear; native arguments and undefined-body refusals hold."""
import argparse
import json
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['tool', 'abi', 'out']:
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    controls = []
    pairs = 0

    def run(command):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        assert result.returncode == 0, (command, result.stdout, result.stderr)
        return result.stdout

    for count in [6, 7, 8, 10]:
        params = ','.join('unsigned long a' + str(i) for i in range(count))
        native = 'unsigned long root(' + params + '){return a0;}\n'
        folder = args.out / str(count)
        folder.mkdir(exist_ok=True)
        (folder / 'native.c').write_text(native + 'int main(void){return 0;}\n')
        run(['clang-18', '-g', '-O1', '-fno-pie', '-no-pie',
             folder / 'native.c', '-o', folder / 'native'])
        run(['pahole', '-J', folder / 'native'])
        for used in [False, True]:
            case = folder / ('used' if used else 'unused')
            case.mkdir(exist_ok=True)
            body = '''extern void fault(unsigned long);
__attribute__((noinline)) unsigned long reader(const unsigned long *p){
 if(!p){fault(14);return 0;}return *p;}
'''
            body += 'unsigned long logical(' + params + '){return a0;}\n'
            body += 'struct frame {unsigned long word[' + str(count - 4) + '];};\n'
            body += 'unsigned long root(unsigned long a0,unsigned long a1,unsigned long a2,unsigned long a3,const struct frame *p){\n'
            for i in range(count - 4):
                body += 'const unsigned long *p' + str(i) + '=&p->word[' + str(i) + '];\n'
                if i:
                    body += 'asm volatile("":"=r"(p' + str(i) + '):"0"(p' + str(i) + '));\n'
                body += 'unsigned long v' + str(i) + '=reader(p' + str(i) + ');\n'
            body += 'return a0' + ('+v0' if used else '') + ';}\n'
            (case / 'source.c').write_text(body)
            run(['clang-18', '-target', 'bpf', '-g', '-O1', '-emit-llvm', '-c', case / 'source.c',
                 '-o', case / 'source.bc'])
            text = run(['llvm-dis-18', case / 'source.bc', '-o', '-'])
            logical = next(line for line in text.splitlines() if line.startswith('define ') and '@logical(' in line)
            scope = re.search(r'!dbg !(\d+)', logical)[1]
            signature = re.search(r'type: !(\d+)', next(line for line in text.splitlines()
                                 if line.startswith('!' + scope + ' =')))[1]
            root = next(line for line in text.splitlines() if line.startswith('define ') and '@root(' in line)
            descriptor = 'r0,1,2,3,;' + ''.join(str(i) + ':i64;' for i in range(4, count))
            revised = root.replace(' !dbg', ' "ebpfos.scalar-tail"="' + descriptor + '" !dbg')
            # The packet ABI's compiler-owned readonly/nocapture contract is
            # explicit even when source inline asm obscures Clang's inference.
            revised = re.sub(r'ptr noundef (%\d+)', r'ptr nocapture noundef readonly \1', revised)
            revised = revised.replace(' {', ' !ebpfos.source.value-abi !99999 {')
            text = text.replace(root, revised) + '\n!99999 = !{!' + signature + '}\n'
            (case / 'source.ll').write_text(text)
            run(['llvm-as-18', case / 'source.ll', '-o', case / 'source.bc'])
            (case / 'members').write_text('root\n')
            run([args.tool, case / 'source.bc', folder / 'native', case / 'members',
                 case / 'result.bc', case / 'report.json'])
            report = json.loads((case / 'report.json').read_text())[0]
            assert report['status'] == 'registers_restored', report
            assert report['packet_eliminated'], report
            assert report['private_packet_identities_folded'] == count - 5, report
            run([args.abi, case / 'result.bc', folder / 'native', case / 'members', case / 'abi.json'])
            ir = run(['llvm-dis-18', case / 'result.bc', '-o', '-'])
            root_body = re.search(r'define [^\n]*@root\([^\n]*\{(.*?)\n}', ir, re.S)
            assert root_body and 'alloca' not in root_body[1] and 'call i64 @reader' not in root_body[1]
            oracle = 'extern unsigned long root(' + ','.join(['unsigned long'] * count) + ');\n'
            oracle += 'void fault(unsigned long x){__builtin_trap();}\nint main(void){for(unsigned long i=0;i<1024;++i){unsigned long x=i*18446744073709551557UL;'
            values = ','.join('x+' + str(i) + 'UL' for i in range(count))
            oracle += 'if(root(' + values + ')!=(x' + ('+(x+4UL)' if used else '') + '))return 1;}return 0;}\n'
            (case / 'oracle.c').write_text(oracle)
            run(['clang-18', '-O2', case / 'result.bc', case / 'oracle.c', '-o', case / 'oracle'])
            run([case / 'oracle'])
            pairs += 1024
            controls.append(dict(arguments=count, used=used, status=report['status']))
            # A poison operand in the original body must still prevent suffix
            # removal even if control-flow cleanup could discard its branch.
            start = text.index(revised)
            cases = {
                'undefined-result': text[:start] + text[start:].replace('ret i64 ', 'ret i64 poison ; ', 1),
                'undefined-dead-branch': text.replace(revised, revised +
                    '\n br i1 false,label %undefined,label %original\nundefined:\n ret i64 poison\noriginal:'),
            }
            for label, bad in cases.items():
                (case / (label + '.ll')).write_text(bad)
                run(['llvm-as-18', case / (label + '.ll'), '-o', case / (label + '.bc')])
                run([args.tool, case / (label + '.bc'), folder / 'native', case / 'members',
                     case / (label + '-refused.bc'), case / (label + '-refused.json')])
                refused = json.loads((case / (label + '-refused.json')).read_text())[0]
                assert refused['status'] == 'native_register_limit', refused
                controls.append(dict(arguments=count, used=used, case=label, status=refused['status']))
    result = dict(controls=controls, host_pairs=pairs, kvm=False)
    (args.out / 'summary.json').write_text(json.dumps(result) + '\n')
    print(json.dumps(dict(controls=len(controls), host_pairs=pairs)))


if __name__ == '__main__':
    main()
