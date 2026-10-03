#!/usr/bin/env python3
"""Host check for copied pointer inputs; stock admission is measured in KVM."""
import os
import pathlib
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + '''
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)
define i32 @target(ptr %destination, ptr %source, i64 %length) {
  %scalar = load i32, ptr %destination, align 4
  %slot = getelementptr i8, ptr %source, i64 8
  %leaf = load ptr, ptr %slot, align 8
  %before = load i32, ptr %leaf, align 4
  call void @llvm.memcpy.p0.p0.i64(ptr align 8 %destination, ptr align 8 %source, i64 16, i1 false)
  %copied.slot = getelementptr i8, ptr %destination, i64 8
  %copied = load ptr, ptr %copied.slot, align 8
  %after = load i32, ptr %copied, align 4
  %sum = add i32 %scalar, %after
  ret i32 %sum
}
define i32 @f_probe_entry(i64 %length) {
  %value = call i32 @target(ptr null, ptr null, i64 %length)
  ret i32 %value
}
'''

INTERIOR_SOURCE = PREFIX + '''
define i32 @target(ptr %interior, ptr %output) {
  %prefix = getelementptr i8, ptr %interior, i64 -16
  %old = load i64, ptr %prefix, align 8
  %slot = getelementptr i8, ptr %interior, i64 8
  %child = load ptr, ptr %slot, align 8
  %value = load i64, ptr %child, align 8
  %sum = add i64 %old, %value
  store i64 %sum, ptr %output, align 8
  %result = trunc i64 %sum to i32
  ret i32 %result
}
define i32 @f_probe_entry() {
  %value = call i32 @target(ptr null, ptr null)
  ret i32 %value
}
'''


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    nullable = SOURCE.replace(
        '  %slot = getelementptr i8, ptr %source, i64 8',
        '  %missing = icmp eq ptr %source, null\n'
        '  br i1 %missing, label %done, label %copy\ncopy:\n'
        '  %slot = getelementptr i8, ptr %source, i64 8'
    ).replace('  ret i32 %sum\n}', '  ret i32 %sum\ndone:\n  ret i32 %scalar\n}')
    conditional = SOURCE.replace(
        '  %slot = getelementptr i8, ptr %source, i64 8',
        '  %skip = icmp eq i32 %scalar, 0\n'
        '  br i1 %skip, label %done, label %copy\ncopy:\n'
        '  %slot = getelementptr i8, ptr %source, i64 8'
    ).replace('  ret i32 %sum\n}', '  ret i32 %sum\ndone:\n  ret i32 %scalar\n}')
    cases = {
        'required': (SOURCE, True, 2),
        'interior-required': (INTERIOR_SOURCE, True, 1),
        'interior-disabled': (INTERIOR_SOURCE, False, 0),
        'disabled': (SOURCE, False, 1),
        'nullable': (nullable, True, 1),
        'conditional-pointer': (conditional, True, 2),
        'dynamic-copy': (SOURCE.replace('i64 16, i1 false', 'i64 %length, i1 false'), True, 0),
        'volatile-copy': (SOURCE.replace('i64 16, i1 false', 'i64 16, i1 true'), True, 0),
        'oversized-copy': (SOURCE.replace('i64 16, i1 false', 'i64 512, i1 false'), True, 0),
    }
    with tempfile.TemporaryDirectory(prefix='root-graph-arguments-') as directory:
        work = pathlib.Path(directory)
        for name, (ir, enabled, objects) in cases.items():
            source, output = work / (name + '.ll'), work / (name + '-after.ll')
            source.write_text(ir)
            env = dict(os.environ, P_ROOT_TARGET='target', P_ROOT_ARG_INDEX='all-bounded',
                P_ROOT_BYTES='4096', P_ROOT_ENTRIES='16', P_ROOT_INTERNALIZE_TARGET='0',
                P_ROOT_POINTER_FIELDS='1', P_ROOT_POINTER_GRAPH='1',
                P_ROOT_GRAPH_ARGUMENTS=str(int(enabled)))
            subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                '-passes=p-entry-root,verify', '-S', str(source), '-o', str(output)],
                env=env, check=True, capture_output=True)
            before, after = bodies(ir), bodies(output.read_text())
            assert instructions(before['target']) == instructions(after['target']), name
            entry = after['f_probe_entry']
            assert entry.count('alloca [') == objects, name
            call = next(line for line in entry.splitlines() if 'call i32 @target(' in line)
            if name == 'required':
                assert 'ptr null' not in call, 'both required caller roots must be bound'
                assert entry.count('@llvm.memcpy') == 2, 'both scalar snapshots must remain unknown'
            elif name == 'interior-required':
                assert 'ptr null' not in call, 'a preselected output must not suppress the required interior input'
                assert 'alloca [32 x i8]' in entry
                assert 'getelementptr i8, ptr %root.object' in entry
            elif name == 'conditional-pointer':
                assert 'ptr null' not in call, 'a complete conditional pointer graph must be bound'
            elif name in {'disabled', 'nullable', 'interior-disabled'}:
                assert 'ptr null' in call, 'disabled or nullable additional input must stay unbound'
        print('PASS: copied and conditional pointers constructed; source body preserved; '
              'nullable inputs and unsupported copy extents retain established contracts')


if __name__ == '__main__':
    main()
