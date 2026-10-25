#!/usr/bin/env python3
"""Retained opaque registers keep their audited ABI across packet elimination."""
import argparse
import gzip
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--abi', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    def run(label, command, expected=0, env=None):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, env=env)
        (out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=result.returncode, stdout=result.stdout.decode(),
            stderr=result.stderr.decode())).encode()))
        assert result.returncode == expected, (label, result.stderr.decode())
        return result.stdout.decode()
    common = 'typedef unsigned long word;extern word observed[2];\n'
    body = 'observed[0]=(word)h;return delta^0xa5a5;'
    (out / 'native.c').write_text(common + 'struct hidden {word value,guard;};\n'
        'word root(struct hidden *h,word delta){' + body + '}\nint main(void){return 0;}\n')
    (out / 'support.c').write_text('unsigned long observed[2];\n')
    run('native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types', '-fno-pie',
        '-no-pie', out / 'native.c', out / 'support.c', '-o', out / 'native'])
    run('native-btf', ['pahole', '-J', out / 'native'])
    (out / 'members').write_text('root\n')
    cases = [
        ('integer-copy', 'observed[0]=(word)h;', True),
        ('pointer-copy', '*(struct hidden **)&observed[0]=h;', True),
        ('equality', 'observed[0]=(h==0);', True),
        ('unused', 'observed[0]=0;', True),
        ('tagged', 'observed[0]=(word)h;', True),
        ('wrong-record', 'observed[0]=(word)h;', False),
        ('read', 'observed[0]=*(word*)h;', False),
        ('offset', 'observed[0]=(word)((char*)h+1);', False),
        ('narrow', 'observed[0]=(unsigned int)(word)h;', False),
        ('arithmetic', 'observed[0]=(word)h^5;', False),
        ('unknown-call', 'unknown(h);', False),
        ('inlined-read', 'observed[0]=*(word*)h;', False),
    ]
    checks = []
    for name, code, accepted in cases:
        text = common + 'struct hidden;struct frame {word slot;};extern void unknown(struct hidden*);\n'
        text += 'word logical(struct hidden *h,word delta){' + body + '}\n'
        annotation = ' __attribute__((btf_decl_tag("arg:untrusted"),btf_decl_tag("arg:nullable")))' if name == 'tagged' else ''
        text += 'word root(struct hidden *h' + annotation + ',const struct frame *p){' + code + 'return p->slot^0xa5a5;}\n'
        if name == 'wrong-record': text = text.replace('struct hidden', 'struct other')
        (out / (name + '.c')).write_text(text)
        optimize = ['-O0', '-Xclang', '-disable-O0-optnone'] if name == 'inlined-read' else ['-O1']
        run(name + '-compile', ['clang-18', '-target', 'bpf', '-g', *optimize, '-fno-eliminate-unused-debug-types',
            '-emit-llvm', '-c', out / (name + '.c'), '-o', out / (name + '.source.bc')])
        ir = run(name + '-disassemble', ['llvm-dis-18', out / (name + '.source.bc'), '-o', '-'])
        logical = next(line for line in ir.splitlines() if line.startswith('define ') and '@logical(' in line)
        scope = re.search(r'!dbg !(\d+)', logical)[1]
        description = next(line for line in ir.splitlines() if line.startswith('!' + scope + ' ='))
        signature = re.search(r'type: !(\d+)', description)[1]
        def header(line):
            if not line.startswith('define ') or '@root(' not in line: return line
            # This actual packet input is read-only; O0 does not infer the attributes.
            line = re.sub(r', ptr[^%]* (%[A-Za-z0-9_.]+)\)', r', ptr nocapture readonly \1)', line)
            return line.replace(' !dbg', ' "ebpfos.scalar-tail"="r0,;1:i64;" !dbg').replace(
                ' {', ' !ebpfos.source.value-abi !99999 {')
        ir = '\n'.join(map(header, ir.splitlines())) + '\n!99999 = !{!' + signature + '}\n'
        (out / (name + '.ll')).write_text(ir)
        run(name + '-assemble', ['llvm-as-18', out / (name + '.ll'), '-o', out / (name + '.bc')])
        original = (out / (name + '.bc')).read_bytes()
        for arm, tool in [('before', args.before), ('after', args.tool)]:
            output = out / (name + '-' + arm + '.bc'); report = out / (name + '-' + arm + '.json')
            run(name + '-' + arm, [tool.resolve(), out / (name + '.bc'), out / 'native',
                out / 'members', output, report])
            row = json.loads(report.read_text())[0]
            expected = 'registers_restored' if accepted and arm == 'after' else 'pointer_transport_access' if name == 'inlined-read' and arm == 'after' else 'source_prototype_layout'
            assert row['status'] == expected, (name, arm, row)
            assert (out / (name + '.bc')).read_bytes() == original
            if expected != 'registers_restored':
                run(name + '-' + arm + '-unchanged', ['llvm-diff-18', out / (name + '.bc'), output])
            else:
                assert row['pointer_transport_formals'] == row['native_pointees_restored'] == 1, row
                run(name + '-ABI', [args.abi.resolve(), output, out / 'native', out / 'members',
                    out / (name + '-abi.json')])
            checks.append(dict(case=name, arm=arm, status=row['status']))
        # Replay the actual compiler pass, including physical BTF completion.
        import os
        run(name + '-plugin', ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-native-register-arguments,verify', out / (name + '.bc'),
            '-o', out / (name + '-plugin.bc')], env=dict(os.environ, EBPFOS_TYPE_BTF=str(out / 'native')))
        run(name + '-plugin-same-body', ['llvm-diff-18', out / (name + '-after.bc'), out / (name + '-plugin.bc')])
        if accepted:
            plugin_report = out / (name + '-plugin-abi.json')
            run(name + '-plugin-ABI', [args.abi.resolve(), out / (name + '-plugin.bc'),
                out / 'native', out / 'members', plugin_report])
            for arm in ['after', 'plugin']:
                object_file = out / (name + '-' + arm + '.o')
                run(name + '-' + arm + '-emit', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                    '-filetype=obj', out / (name + '-' + arm + '.bc'), '-o', object_file])
                types = btf_types(object_file)
                ident, function = next((ident, t) for ident, t in types.items()
                    if t['kind'] == 12 and t['name'] == 'root')
                prototype = types[function['target']]
                pointer = types[struct.unpack_from('<II', prototype['payload'])[1]]
                assert pointer['kind'] == 2
                record = types[pointer['target']]
                assert record['kind'] == 4 and record['name'] == 'hidden' and record['target'] == 16, record
                tags = {t['name'] for t in types.values() if t['kind'] == 17 and
                    t['target'] == ident and struct.unpack('<i', t['payload'])[0] == 0}
                assert tags == ({'arg:untrusted', 'arg:nullable'} if name == 'tagged' else set()), tags
        checks.append(dict(case=name, arm='plugin', status='matches_CLI'))
    driver = '''#include <stdio.h>
typedef unsigned long word;struct hidden;word observed[2];extern word root(struct hidden*,word);
int main(void){word slots[64][2];for(word i=0;i<8192;i++){
 struct hidden *h=i%7?(struct hidden*)slots[i%64]:0;word delta=i*0x100010001UL;
 observed[0]=~i;observed[1]=i^0xababUL;word result=root(h,delta);
 if(result!=(delta^0xa5a5UL)||observed[0]!=(word)h||observed[1]!=(i^0xababUL))return 1;
}return 0;}
'''
    (out / 'driver.c').write_text(driver)
    run('native-object', ['clang-18', '-O2', '-c', out / 'native.c', '-Dmain=unused_main', '-o', out / 'native.o'])
    for name, source in [('native', out / 'native.o'), ('CLI', out / 'integer-copy-after.bc'),
                         ('plugin', out / 'integer-copy-plugin.bc')]:
        run(name + '-host-link', ['clang-18', '-O2', source, out / 'driver.c', '-o', out / (name + '-host')])
        run(name + '-host-run', [out / (name + '-host')])
    summary = dict(controls=checks, host_pairs=16384, input_bitcode_unchanged=True,
                   refused_bodies_unchanged=True, CLI_and_plugin_bodies_equal=True, KVM=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(f'{len(checks)} packet-prefix ABI controls; 16384 native host result/state pairs pass; no KVM claim')


if __name__ == '__main__': main()
