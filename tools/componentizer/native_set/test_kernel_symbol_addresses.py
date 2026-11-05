#!/usr/bin/env python3
"""Exercise live address observations and publication refusals on host inputs."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
from tools import toolchain
import argparse
import gzip
import json
from pathlib import Path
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
    run = partial(run_logged, commands=commands, newline='\n', log_first=True, check=__debug__, failure=lambda result, label, expected: AssertionError((label, result.returncode, result.stderr.decode()[-3000:])))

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
    run(['clang-18', '-g', '-no-pie', '-Wl,--unique=.data.sentinel', a.out / 'image.c', a.out / 'symbols.S', '-o', image], a.out / ('image' + '.log.gz'), record=a.out / 'commands.json', label='image', expected=0).stdout
    run(['clang-18', '-c', a.out / 'symbols.S', '-o', a.out / 'relocatable.o'], a.out / ('relocatable' + '.log.gz'), record=a.out / 'commands.json', label='relocatable', expected=0).stdout
    generator = a.out / 'fixture-btf'
    toolchain.install('kernel-symbol-fixture', generator)
    types = a.out / 'types.btf'
    run([generator, types], a.out / ('fixture-btf' + '.log.gz'), record=a.out / 'commands.json', label='fixture-btf', expected=0).stdout
    run(['llvm-objcopy-18', '--add-section', '.BTF=' + str(types), image], a.out / ('attach-btf' + '.log.gz'), record=a.out / 'commands.json', label='attach-btf', expected=0).stdout
    run(['llvm-objcopy-18', '--add-section', '.BTF=' + str(types), a.out / 'relocatable.o'], a.out / ('relocatable-btf' + '.log.gz'), record=a.out / 'commands.json', label='relocatable-btf', expected=0).stdout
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
        run(['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', source, '-o', unit], a.out / (label + '-cc' + '.log.gz'), record=a.out / 'commands.json', label=label + '-cc', expected=0).stdout
        run([a.before, unit, image, before, '--require-bound'], a.out / (label + '-before' + '.log.gz'), record=a.out / 'commands.json', label=label + '-before', expected=0 if a.before_has_address_import else 6).stdout
        rows = json.loads(run([a.after, unit, image, after, '--require-bound'], a.out / (label + '-after' + '.log.gz'), record=a.out / 'commands.json', label=label + '-after', expected=0).stdout)
        assert rows and all(row['status'] == 'live kernel symbol address' for row in rows), rows
        run(['llvm-diff-18', unit, after, 'observe'], a.out / (label + '-operations' + '.log.gz'), record=a.out / 'commands.json', label=label + '-operations', expected=0).stdout
        run([a.after, after, image, a.out / (label + '-repeat.bc'), '--require-bound'], a.out / (label + '-repeat' + '.log.gz'), record=a.out / 'commands.json', label=label + '-repeat', expected=0).stdout
        run(['llvm-diff-18', after, a.out / (label + '-repeat.bc')], a.out / (label + '-repeat-identical' + '.log.gz'), record=a.out / 'commands.json', label=label + '-repeat-identical', expected=0).stdout
        run(['env', 'EBPFOS_TYPE_BTF=' + str(image.resolve()), 'opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-native-kernel-globals,verify', unit, '-o', a.out / (label + '-plugin.bc')], a.out / (label + '-plugin' + '.log.gz'), record=a.out / 'commands.json', label=label + '-plugin', expected=0).stdout
        run(['llvm-diff-18', after, a.out / (label + '-plugin.bc')], a.out / (label + '-plugin-identical' + '.log.gz'), record=a.out / 'commands.json', label=label + '-plugin-identical', expected=0).stdout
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
        run(['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', path, '-o', unit], a.out / (label + '-cc' + '.log.gz'), record=a.out / 'commands.json', label=label + '-cc', expected=0).stdout
        run([a.before, unit, image, a.out / (label + '-before.bc'), '--require-bound'], a.out / (label + '-before' + '.log.gz'), record=a.out / 'commands.json', label=label + '-before', expected=6).stdout
        output = a.out / (label + '-out.bc')
        bindings = json.loads(run([a.after, unit, image, output, '--require-bound'], a.out / (label + '-strict' + '.log.gz'), record=a.out / 'commands.json', label=label + '-strict', expected=0).stdout)
        assert any(row['status'] == 'live kernel symbol address' for row in bindings), bindings
        run(['llvm-diff-18', unit, output, 'observe'], a.out / (label + '-operations' + '.log.gz'), record=a.out / 'commands.json', label=label + '-operations', expected=0).stdout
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
        run(['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', path, '-o', unit], a.out / (label + '-cc' + '.log.gz'), record=a.out / 'commands.json', label=label + '-cc', expected=0).stdout
        if label == 'contract':
            # Clang18 omits declaration-only variable attributes here. Put
            # the explicit source contract into the host metadata control.
            text = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
            text = '\n'.join(line[:-1] + ', annotations: !90002)' if 'DIGlobalVariable(name: "marker"' in line else line for line in text.splitlines())
            text += '\n!90002 = !{!90003}\n!90003 = !{!"btf_decl_tag", !"source-contract"}\n'
            fixture = a.out / 'contract.ll'
            fixture.write_text(text)
            run(['llvm-as-18', fixture, '-o', unit], a.out / ('contract-metadata' + '.log.gz'), record=a.out / 'commands.json', label='contract-metadata', expected=0).stdout
        run([a.after, unit, image, a.out / (label + '-out.bc'), '--require-bound'], a.out / (label + '-strict' + '.log.gz'), record=a.out / 'commands.json', label=label + '-strict', expected=6).stdout
        bindings = json.loads(run([a.after, unit, image, a.out / (label + '-diagnostic.bc')], a.out / (label + '-bindings' + '.log.gz'), record=a.out / 'commands.json', label=label + '-bindings', expected=0).stdout)
        assert not any(row['status'] == 'live kernel symbol address' for row in bindings), bindings
        summary.append(dict(case=label, after_rc=6, executed_original=False))
    run([a.after, a.out / 'lower-bound.bc', a.out / 'relocatable.o', a.out / 'relocatable-out.bc', '--require-bound'], a.out / ('relocatable-strict' + '.log.gz'), record=a.out / 'commands.json', label='relocatable-strict', expected=6).stdout
    summary.append(dict(case='relocatable', after_rc=6, executed_original=False))
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
