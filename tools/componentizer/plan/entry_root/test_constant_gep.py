#!/usr/bin/env python3
"""Host layout checks; stock-verifier admission is measured separately in KVM."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + '''
define i32 @reader(ptr %table, i32 %index, i64 %unknown) {
  %slot = getelementptr ptr, ptr %table, i32 %index
  %child = load ptr, ptr %slot, align 8
  %value = load volatile i32, ptr %child, align 4
  ret i32 %value
}
define i32 @target(ptr %object, i32 %index, i64 %unknown) {
  %table = load ptr, ptr %object, align 8
  %value = call i32 @reader(ptr %table, i32 %index, i64 %unknown)
  ret i32 %value
}
define i32 @f_probe_entry(i32 %index, i64 %unknown) {
  %value = call i32 @target(ptr null, i32 0, i64 %unknown)
  ret i32 %value
}
'''


def main():
    plugin = Path(sys.argv[1]).resolve()
    control = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    mask = SOURCE.replace(
        '  %slot = getelementptr ptr, ptr %table, i32 %index',
        '  %fixed = and i64 %unknown, 0\n'
        '  %slot = getelementptr ptr, ptr %table, i64 %fixed')
    shifted = SOURCE.replace(
        '  %slot = getelementptr ptr, ptr %table, i32 %index',
        '  %shifted = lshr i32 %index, 6\n'
        '  %wide = zext i32 %shifted to i64\n'
        '  %slot = getelementptr ptr, ptr %table, i64 %wide')
    wide = SOURCE.replace('i32 %index', 'i64 %index').replace('i32 0', 'i64 0')
    cases = {
        'zero': (SOURCE, 2),
        'nonzero': (SOURCE.replace('ptr null, i32 0', 'ptr null, i32 2'), 2),
        'negative': (SOURCE.replace('ptr null, i32 0', 'ptr null, i32 -1'), 2),
        'integer-identity': (mask, 2),
        'shifted-argument': (shifted, 2),
        'unknown-argument': (SOURCE.replace('ptr null, i32 0', 'ptr null, i32 %index'), 1),
        'unknown-mask': (mask.replace('and i64 %unknown, 0', 'and i64 %unknown, 1'), 1),
        'unknown-map': (SOURCE.replace(
            '  %slot = getelementptr ptr, ptr %table, i32 %index',
            '  %from.map = load i64, ptr %table, align 8\n'
            '  %slot = getelementptr ptr, ptr %table, i64 %from.map'), 1),
        'map-limit': (SOURCE.replace('ptr null, i32 0', 'ptr null, i32 512'), 1),
        'overflow': (wide.replace('ptr null, i64 0', 'ptr null, i64 9223372036854775807'), 1),
    }
    with tempfile.TemporaryDirectory(prefix='root-constant-gep-') as directory:
        work = Path(directory)
        for name, (ir, count) in cases.items():
            source = work / (name + '.ll');source.write_text(ir)
            for number, (binary, wanted) in enumerate([(plugin, count)] + ([(control, 1)] if control else [])):
                output = work / (name + f'-{number}.ll')
                env = dict(os.environ, P_ROOT_TARGET='target', P_ROOT_ARG_INDEX='0',
                           P_ROOT_BYTES='4096', P_ROOT_ENTRIES='16',
                           P_ROOT_INTERNALIZE_TARGET='0', P_ROOT_POINTER_FIELDS='1',
                           P_ROOT_POINTER_GRAPH='1')
                result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(binary),
                    '-passes=p-entry-root,verify', '-S', str(source), '-o', str(output)],
                    env=env, check=True, capture_output=True, text=True)
                after = bodies(output.read_text())
                for function in ['target', 'reader']:
                    assert instructions(bodies(ir)[function]) == instructions(after[function]), (name, function)
                entry = after['f_probe_entry']
                assert entry.count('store ptr ') == wanted, (name, number, result.stderr, entry)
                assert entry.count('alloca [') == wanted, (name, number, entry)
                assert '@llvm.memcpy' in entry, (name, number)
        # Preserve the basic binding before imports obscure a memory operand,
        # and enrich it without looking up the parent map value a second time.
        source.write_text(SOURCE)
        bound, enriched = work / 'bound.ll', work / 'enriched.ll'
        env = dict(os.environ, P_ROOT_TARGET='target', P_ROOT_ARG_INDEX='all-bounded',
                   P_ROOT_BYTES='4096', P_ROOT_ENTRIES='16',
                   P_ROOT_INTERNALIZE_TARGET='0', P_ROOT_POINTER_FIELDS='0',
                   P_ROOT_POINTER_GRAPH='0', P_ROOT_GRAPH_ARGUMENTS='0')
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=p-entry-root,verify', '-S', str(source), '-o', str(bound)],
            env=env, check=True, capture_output=True)
        assert bound.read_text().count('call ptr inttoptr (i64 1 to ptr)') == 1
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=p-entry-root,verify', '-S', str(bound), '-o', str(enriched)],
            env=dict(env, P_ROOT_POINTER_FIELDS='1', P_ROOT_POINTER_GRAPH='1'),
            check=True, capture_output=True)
        after = bodies(enriched.read_text())
        assert after['f_probe_entry'].count('call ptr inttoptr (i64 1 to ptr)') == 3
        assert after['f_probe_entry'].count('store ptr ') == 2
        for function in ['target', 'reader']:
            assert instructions(bodies(SOURCE)[function]) == instructions(after[function])
        opaque = bound.read_text()
        begin = opaque.index('define i32 @target(')
        end = opaque.index('\n}', begin) + 2
        opaque = opaque[:begin] + '''define i32 @target(ptr %object, i32 %index, i64 %unknown) {
  call void asm sideeffect "nop # $0", "r,~{memory}"(ptr %object)
  ret i32 0
}''' + opaque[end:]
        source.write_text(opaque)
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=p-entry-root,verify', '-S', str(source), '-o', str(enriched)],
            env=dict(env, P_ROOT_POINTER_FIELDS='1', P_ROOT_POINTER_GRAPH='1'),
            check=True, capture_output=True)
        after = bodies(enriched.read_text())
        assert after['f_probe_entry'].count('call ptr inttoptr (i64 1 to ptr)') == 1
        assert 'call i32 @target(ptr %root.value,' in after['f_probe_entry']
        assert instructions(bodies(opaque)['target']) == instructions(after['target'])
    print('PASS: actual caller integers and LLVM integer identities fix nested GEP layouts; '
          'negative offsets keep prefixes; source GEPs and volatile reads unchanged; '
          'unknown indices/map bytes, overflowing offsets and map limits keep fallback')


if __name__ == '__main__':
    main()
