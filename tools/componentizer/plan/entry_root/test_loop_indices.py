#!/usr/bin/env python3
"""Host layout regression; actual stock admission is measured separately in KVM."""
import os
import pathlib
import subprocess
import sys
import tempfile
from test_pointer_fields import PREFIX, bodies, instructions

SOURCE = PREFIX + '''
%struct.box = type { [3 x ptr] }
define i32 @target(ptr %object, i1 %choice, i64 %limit) {
  br i1 %choice, label %first, label %second
first:
  br label %begin
second:
  br label %begin
begin:
  %start = phi i64 [ 1, %first ], [ 2, %second ]
  br label %loop
loop:
  %index = phi i64 [ %start, %begin ], [ %next, %loop ]
  %sum = phi i32 [ 0, %begin ], [ %added, %loop ]
  %slot = getelementptr %struct.box, ptr %object, i64 0, i32 0, i64 %index
  %child = load ptr, ptr %slot, align 8
  %scalar = load volatile i32, ptr %child, align 4
  %added = add i32 %sum, %scalar
  %next = add nuw nsw i64 %index, 1
  %done = icmp eq i64 %next, 3
  br i1 %done, label %exit, label %loop
exit:
  ret i32 %added
}
define i32 @f_probe_entry(i1 %choice, i64 %limit) {
  %value = call i32 @target(ptr null, i1 %choice, i64 %limit)
  ret i32 %value
}
'''


def main():
    plugin = pathlib.Path(sys.argv[1]).resolve()
    control = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    multiple = SOURCE.replace(', %loop ]', ', %latch ]').replace(
        '  %next = add nuw nsw i64 %index, 1',
        '  br i1 %choice, label %exit, label %latch\nlatch:\n'
        '  %next = add nuw nsw i64 %index, 1')
    cases = {
        'correlated-exit': (SOURCE, 2, 0),
        'extra-room': (SOURCE.replace('[3 x ptr]', '[4 x ptr]'), 2, 3),
        'initial-oob': (SOURCE.replace('[ 2, %second ]', '[ 3, %second ]'), 0, 0),
        'unknown-exit': (SOURCE.replace('icmp eq i64 %next, 3', 'icmp eq i64 %next, %limit'), 0, 0),
        'multiple-exits': (multiple, 0, 0),
        'wide-access-set': (SOURCE.replace('[3 x ptr]', '[12 x ptr]').replace(
            '[ 2, %second ]', '[ 10, %second ]').replace('icmp eq i64 %next, 3',
            'icmp eq i64 %next, 11'), 0, 0),
    }
    with tempfile.TemporaryDirectory(prefix='root-loop-indices-') as directory:
        work = pathlib.Path(directory)
        for name, (ir, wanted, old_wanted) in cases.items():
            source = work / (name + '.ll');source.write_text(ir)
            variants = [(plugin, wanted)] + ([(control, old_wanted)] if control else [])
            for number, (binary, fields) in enumerate(variants):
                output = work / (name + f'-{number}.ll')
                env = dict(os.environ, P_ROOT_TARGET='target', P_ROOT_ARG_INDEX='0',
                    P_ROOT_BYTES='4096', P_ROOT_ENTRIES='16', P_ROOT_INTERNALIZE_TARGET='0',
                    P_ROOT_POINTER_FIELDS='1', P_ROOT_POINTER_GRAPH='1')
                result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(binary),
                    '-passes=p-entry-root,verify', '-S', str(source), '-o', str(output)],
                    env=env, check=True, capture_output=True, text=True)
                after = bodies(output.read_text())
                assert instructions(bodies(ir)['target']) == instructions(after['target']), name
                entry = after['f_probe_entry']
                assert entry.count('store ptr %root.field') == fields, (name, number, result.stderr, entry)
                assert entry.count('alloca [') == int(fields > 0), (name, number)
                if fields:
                    assert '@llvm.memcpy' in entry, (name, number)
    print('PASS: correlated affine endpoints select only valid array slots; source loops '
          'and volatile reads remain; unknown exits, multiple exits, out-of-bounds starts '
          'and wide access sets keep fallback')


if __name__ == '__main__':
    main()
