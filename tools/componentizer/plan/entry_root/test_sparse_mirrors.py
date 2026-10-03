#!/usr/bin/env python3
"""Host IR regression; stock load admission is measured separately in KVM."""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + '''
define i32 @reader(ptr %child) {
  %value = load i32, ptr %child, align 4
  ret i32 %value
}
define i32 @target(ptr %input) {
  %slot = getelementptr i8, ptr %input, i64 1024
  %child = load ptr, ptr %slot, align 8
  %tag.slot = getelementptr i8, ptr %input, i64 2048
  %tag = load i64, ptr %tag.slot, align 8
  %skip = icmp eq i64 %tag, 0
  br i1 %skip, label %done, label %read
read:
  %value = call i32 @reader(ptr %child)
  ret i32 %value
done:
  ret i32 7
}
define i32 @f_probe_entry() {
  %value = call i32 @target(ptr null)
  ret i32 %value
}
'''

ALIAS_SOURCE = SOURCE.replace(
    'define i32 @target(ptr %input) {',
    'define ptr @alias(ptr %input) alwaysinline {\n'
    '  %address = getelementptr i8, ptr %input, i64 1536\n'
    '  ret ptr %address\n}\n'
    'define i32 @target(ptr %input) {'
).replace(
    '  %tag = load i64, ptr %tag.slot, align 8',
    '  %alias = call ptr @alias(ptr %input)\n'
    '  %hidden = load i64, ptr %alias, align 8\n'
    '  %visible = load i64, ptr %tag.slot, align 8\n'
    '  %tag = xor i64 %hidden, %visible'
)


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    bulk = SOURCE.replace('define i32 @reader',
        'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)\n'
        'define i32 @reader', 1).replace(
        '  %slot = getelementptr i8, ptr %input, i64 1024',
        '  %snapshot = alloca [512 x i8], align 8\n'
        '  call void @llvm.memcpy.p0.p0.i64(ptr %snapshot, ptr %input, i64 512, i1 false)\n'
        '  %slot = getelementptr i8, ptr %input, i64 1024')
    cases = {
        'sparse': (SOURCE, True, True),
        'map-limit': (SOURCE.replace('i64 2048', 'i64 4088'), True, True),
        'negative-child': (SOURCE.replace(
            '  %value = load i32, ptr %child, align 4',
            '  %prefix = getelementptr i8, ptr %child, i64 -16\n'
            '  %value = load i32, ptr %prefix, align 4'), True, True),
        'external-target': (SOURCE, False, False),
        'returned-alias': (ALIAS_SOURCE, True, False),
        'dense-access': (bulk, True, False),
        'map-oob': (SOURCE.replace('i64 2048', 'i64 4096'), True, False),
    }
    with tempfile.TemporaryDirectory(prefix='root-sparse-mirrors-') as directory:
        work = pathlib.Path(directory)
        for name, (ir, internal, optimized) in cases.items():
            source, output = work / (name + '.ll'), work / (name + '-after.ll')
            source.write_text(ir)
            env = dict(os.environ, P_ROOT_TARGET='target', P_ROOT_ARG_INDEX='all-bounded',
                P_ROOT_BYTES='4096', P_ROOT_ENTRIES='16',
                P_ROOT_INTERNALIZE_TARGET=str(int(internal)), P_ROOT_POINTER_FIELDS='1',
                P_ROOT_POINTER_GRAPH='1', P_ROOT_GRAPH_ARGUMENTS='1')
            result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                '-passes=p-entry-root,verify', '-S', str(source), '-o', str(output)],
                env=env, check=True, capture_output=True, text=True)
            text = output.read_text()
            before, after = bodies(ir), bodies(text)
            entry = after['f_probe_entry']
            if optimized:
                assert 'sparse=1' in result.stderr, (name, result.stderr)
                assert 'call i32 @target(' not in entry, name
                if name == 'negative-child':
                    assert 'alloca [16 x i8]' in entry, name
                    assert entry.count('alloca [') == 1, name
                else:
                    assert 'alloca [' not in entry, name
                    assert '@llvm.memcpy' not in entry, name
                assert 'load i64' in entry and 'icmp eq i64' in entry, name
                assert not re.search(r'\b(?:undef|poison)\b', entry), name
            else:
                assert 'sparse=1' not in result.stderr, name
                assert 'call i32 @target(' in entry, name
                for function in before.keys() - {'f_probe_entry'}:
                    assert instructions(before[function]) == instructions(after[function]), (name, function)
    print('PASS: padding removed from bounded private mirrors; map scalars stay unknown; '
          'returned aliases, dense accesses, external targets and oversized extents keep fallback')


if __name__ == '__main__':
    main()
