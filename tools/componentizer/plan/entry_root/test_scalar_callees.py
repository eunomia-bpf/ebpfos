#!/usr/bin/env python3
"""Host layout check; stock admission is measured separately in KVM."""
import os
import pathlib
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions


SOURCE = PREFIX + r"""
define i32 @reader(ptr %input) {
  %address = getelementptr i8, ptr %input, i64 32
  %value = load i32, ptr %address, align 4
  ret i32 %value
}
define i32 @target(ptr %output, ptr %input) {
  %before = load i32, ptr %output, align 4
  %skip = icmp eq i32 %before, 0
  br i1 %skip, label %done, label %read
read:
  %value = call i32 @reader(ptr %input)
  store i32 %value, ptr %output, align 4
  ret i32 %value
done:
  ret i32 %before
}
define i32 @f_probe_entry() {
  %value = call i32 @target(ptr null, ptr null)
  ret i32 %value
}
"""


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    cases = {
        'scalar-callee': (SOURCE, True, True),
        'map-limit': (SOURCE.replace('i64 32', 'i64 4092'), True, True),
        'disabled': (SOURCE, False, False),
        'nullable': (SOURCE.replace(
            '  %skip = icmp eq i32 %before, 0',
            '  %skip = icmp eq ptr %input, null'), True, False),
        'oversized': (SOURCE.replace('i64 32', 'i64 4096'), True, False),
        'unknown-offset': (SOURCE.replace(
            '  %address = getelementptr i8, ptr %input, i64 32',
            '  %offset = load i64, ptr %input, align 8\n'
            '  %address = getelementptr i8, ptr %input, i64 %offset'), True, False),
        'recursive': (SOURCE.replace(
            '  ret i32 %value\n}',
            '  %next = call i32 @reader(ptr %input)\n  ret i32 %next\n}', 1), True, False),
        'zero-extent': (SOURCE.replace(
            '  %address = getelementptr i8, ptr %input, i64 32\n'
            '  %value = load i32, ptr %address, align 4\n  ret i32 %value',
            '  ret i32 42'), True, False),
    }
    with tempfile.TemporaryDirectory(prefix='root-scalar-callees-') as directory:
        work = pathlib.Path(directory)
        for name, (ir, enabled, bound) in cases.items():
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
            for function in before.keys() - {'f_probe_entry'}:
                assert instructions(before[function]) == instructions(after[function]), (name, function)
            entry = after['f_probe_entry']
            call = next(line for line in entry.splitlines() if 'call i32 @target(' in line)
            assert ('ptr null' not in call) == bound, (name, call)
            assert 'alloca [' not in entry, name
            assert '@llvm.memcpy' not in entry, name
    print('PASS: scalar callees use checked map roots; source bodies unchanged; '
          'nullable, oversized, dynamic, recursive and empty layouts stay unbound')


if __name__ == "__main__":
    main()
