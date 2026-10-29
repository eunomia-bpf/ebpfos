#!/usr/bin/env python3
"""Exercise live address observations and publication refusals on host inputs."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('before', 'after', 'plugin', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument("--before-has-address-import", action="store_true")
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    root = Path(__file__).resolve().parents[3]
    commands = []

    def run(label, args, expected=0):
        args = list(map(str, args))
        result = subprocess.run(args, capture_output=True)
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        commands.append(dict(label=label, argv=args, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == expected, (label, result.returncode, result.stderr.decode()[-3000:])
        return result.stdout

    (a.out / 'image.c').write_text('unsigned long sentinel __attribute__((section(".data.sentinel")))=3;\nint main(void){return 0;}\n')
    (a.out / 'symbols.S').write_text('''
.text
.globl marker
marker:
.globl marker_alias
marker_alias:
.byte 0x90
.globl marker_end
marker_end:
.globl padded_marker
.set padded_marker,marker_end+4096
.globl sized_marker
sized_marker:
.space 8
.size sized_marker,8
.local local_marker
local_marker:
.byte 0x90
.globl absent_marker
.globl absolute_marker
.set absolute_marker,4096
.data
.globl object_marker
.type object_marker,@object
object_marker:
.space 8
.size object_marker,8
.globl zero_object_marker
.type zero_object_marker,@object
zero_object_marker:
.size zero_object_marker,0
.section .tbss,"awT",@nobits
.globl tls_marker
tls_marker:
.space 8
.section .note.GNU-stack,"",@progbits
''')
    image = a.out / 'image'
    run('image', ['clang-18', '-g', '-no-pie', '-Wl,--unique=.data.sentinel', a.out / 'image.c', a.out / 'symbols.S', '-o', image])
    run('relocatable', ['clang-18', '-c', a.out / 'symbols.S', '-o', a.out / 'relocatable.o'])
    generator = a.out / 'fixture-btf'
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'object', 'core'], text=True))
    run('fixture-btf-build', ['clang++-18', *flags, '-std=c++17', '-I' + str(root / 'kernel/tools/lib'),
        '-I' + str(root / 'kernel/tools/include'), Path(__file__).with_suffix('.cpp'),
        '-l:libbpf.so.1', '-lelf', '-lz', '-o', generator])
    types = a.out / 'types.btf'
    run('fixture-btf', [generator, types])
    run('attach-btf', ['llvm-objcopy-18', '--add-section', '.BTF=' + str(types), image])
    run('relocatable-btf', ['llvm-objcopy-18', '--add-section', '.BTF=' + str(types), a.out / 'relocatable.o'])
    declarations = 'extern char marker[],marker_end[];\n'
    positives = {
        'lower-bound': 'return x >= (unsigned long)marker;',
        'range': 'return x >= (unsigned long)marker && x < (unsigned long)marker_end;',
        'difference': 'return x < (unsigned long)marker_end-(unsigned long)marker;',
        'masked-address': 'return x == ((unsigned long)marker & ~7UL);',
        'offset': 'return x < (unsigned long)(marker+1);',
        'selected-address': 'return x < (unsigned long)(x&1 ? marker : marker_end);',
    }
    summary = []
    for label, body in positives.items():
        source = a.out / (label + '.c')
        source.write_text(declarations + 'unsigned long observe(unsigned long x){' + body + '}\n')
        unit, before, after = [a.out / (label + suffix) for suffix in ('.bc', '-before.bc', '-after.bc')]
        run(label + '-cc', ['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', source, '-o', unit])
        run(label + '-before', [a.before, unit, image, before, '--require-bound'], 0 if a.before_has_address_import else 6)
        rows = json.loads(run(label + '-after', [a.after, unit, image, after, '--require-bound']))
        assert rows and all(row['status'] == 'live kernel symbol address' for row in rows), rows
        run(label + '-operations', ['llvm-diff-18', unit, after, 'observe'])
        run(label + '-repeat', [a.after, after, image, a.out / (label + '-repeat.bc'), '--require-bound'])
        run(label + '-repeat-identical', ['llvm-diff-18', after, a.out / (label + '-repeat.bc')])
        run(label + '-plugin', ['env', 'EBPFOS_TYPE_BTF=' + str(image.resolve()), 'opt-18',
            '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-native-kernel-globals,verify', unit,
            '-o', a.out / (label + '-plugin.bc')])
        run(label + '-plugin-identical', ['llvm-diff-18', after, a.out / (label + '-plugin.bc')])
        summary.append(dict(case=label, before_rc=0 if a.before_has_address_import else 6, after_rc=0, original_operations_equal=True, executed_original=False))
    uses = {
        'read': declarations + 'unsigned long observe(unsigned long x){return marker[x];}',
        'write': declarations + 'void observe(unsigned long x){marker[x]=1;}',
        'pointer-return': declarations + 'void *observe(void){return marker;}',
        'integer-return': declarations + 'unsigned long observe(void){return (unsigned long)marker;}',
        'call-escape': declarations + 'extern int consume(void*);int observe(void){return consume(marker);}',
        'integer-escape': declarations + 'extern int consume(unsigned long);int observe(void){return consume((unsigned long)marker);}',
        'stored-address': declarations + 'void observe(unsigned long *sink){*sink=(unsigned long)marker;}',
        'recovered-pointer': declarations + 'unsigned long observe(unsigned long x){return *(volatile char *)((unsigned long)marker+x);}',
        'word-array': 'extern unsigned long marker[];unsigned long observe(void){return (unsigned long)marker;}',
        'pointer-array': 'extern void (*marker[])(void);unsigned long observe(void){return (unsigned long)marker;}',
        'absolute-label': 'extern char absolute_marker[];unsigned long observe(void){return (unsigned long)absolute_marker;}',
        'padded-label': 'extern char padded_marker[];unsigned long observe(void){return (unsigned long)padded_marker;}',
    }
    for label, source in uses.items():
        path, unit = a.out / (label + '.c'), a.out / (label + '.bc')
        path.write_text(source)
        run(label + '-cc', ['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', path, '-o', unit])
        run(label + '-before', [a.before, unit, image, a.out / (label + '-before.bc'), '--require-bound'], 6)
        output = a.out / (label + '-out.bc')
        bindings = json.loads(run(label + '-strict', [a.after, unit, image, output, '--require-bound']))
        assert any(row['status'] == 'live kernel symbol address' for row in bindings), bindings
        run(label + '-operations', ['llvm-diff-18', unit, output, 'observe'])
        text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
        assert any(' = external global ' in line and 'section \".ksyms\"' in line for line in text.splitlines()), text
        summary.append(dict(case=label, after_rc=0, original_operations_equal=True, executed_original=False))
    negatives = {
        'global-assembly': '__asm__(".byte 0");\n' + declarations + 'int observe(unsigned long x){return x<(unsigned long)marker;}',
        'opaque-assembly': declarations + 'int observe(unsigned long x){__asm__ volatile(".byte 0");return x<(unsigned long)marker;}',
        'contract': 'extern char marker[] __attribute__((btf_decl_tag("source-contract")));int observe(unsigned long x){return x<(unsigned long)marker;}',
        'sized-label': 'extern char sized_marker[];int observe(unsigned long x){return x<(unsigned long)sized_marker;}',
        'data-object': 'extern char object_marker[];int observe(unsigned long x){return x<(unsigned long)object_marker;}',
        'zero-data-object': 'extern char zero_object_marker[];int observe(unsigned long x){return x<(unsigned long)zero_object_marker;}',
        'local-label': 'extern char local_marker[];int observe(unsigned long x){return x<(unsigned long)local_marker;}',
        'missing-label': 'extern char absent_marker[];int observe(unsigned long x){return x<(unsigned long)absent_marker;}',
        'tls-label': 'extern char tls_marker[];int observe(unsigned long x){return x<(unsigned long)tls_marker;}',
    }
    for label, source in negatives.items():
        path, unit = a.out / (label + '.c'), a.out / (label + '.bc')
        path.write_text(source)
        run(label + '-cc', ['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', path, '-o', unit])
        if label == 'contract':
            # Clang18 omits declaration-only variable attributes here. Put
            # the explicit source contract into the host metadata control.
            text = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
            text = '\n'.join(line[:-1] + ', annotations: !90002)' if 'DIGlobalVariable(name: "marker"' in line else line for line in text.splitlines())
            text += '\n!90002 = !{!90003}\n!90003 = !{!"btf_decl_tag", !"source-contract"}\n'
            fixture = a.out / 'contract.ll'
            fixture.write_text(text)
            run('contract-metadata', ['llvm-as-18', fixture, '-o', unit])
        run(label + '-strict', [a.after, unit, image, a.out / (label + '-out.bc'), '--require-bound'], 6)
        bindings = json.loads(run(label + '-bindings', [a.after, unit, image, a.out / (label + '-diagnostic.bc')]))
        assert not any(row['status'] == 'live kernel symbol address' for row in bindings), bindings
        summary.append(dict(case=label, after_rc=6, executed_original=False))
    run('relocatable-strict', [a.after, a.out / 'lower-bound.bc', a.out / 'relocatable.o', a.out / 'relocatable-out.bc', '--require-bound'], 6)
    summary.append(dict(case='relocatable', after_rc=6, executed_original=False))
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
