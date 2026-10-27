#!/usr/bin/env python3
"""Read-use diagnostics must follow loaded pointers and preserve source files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='scope-read-uses-', dir='/var/tmp/ebpfos-p') as directory:
        source = Path(directory)/'uses.ll'
        source.write_text('''
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
@saved = global ptr null
declare i64 @unknown(ptr nocapture readonly)
define i64 @direct(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %x = load i64, ptr %p
  ret i64 %x
}
define i64 @nested_read(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %q = load ptr, ptr %p
  %x = load i64, ptr %q
  ret i64 %x
}
define i64 @direct_write(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  store i64 1, ptr %p
  ret i64 0
}
define i64 @nested_write(ptr readonly "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %q = load ptr, ptr %p
  store i64 1, ptr %q
  ret i64 0
}
define i64 @atomic_read(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %x = load atomic i64, ptr %p monotonic, align 8
  ret i64 %x
}
define i64 @escape(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  store ptr %p, ptr @saved
  ret i64 0
}
define ptr @return_input(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  ret ptr %p
}
define internal i64 @helper(ptr %p) {
  %x = load i64, ptr %p
  ret i64 %x
}
define i64 @forward(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %x = call i64 @helper(ptr %p)
  ret i64 %x
}
define i64 @unresolved_call(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  %x = call i64 @unknown(ptr %p)
  ret i64 %x
}
define i64 @unused(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !0 {
  ret i64 0
}
define i64 @mixed(ptr "ebpfos.scope.inferred.object" %p, ptr "ebpfos.scope.inferred.object" %q) !ebpfos.verifier.scope !0 {
  %x = load i64, ptr %p
  store i64 %x, ptr %q
  ret i64 %x
}
define i64 @absent(ptr "ebpfos.scope.inferred.object" %p) {
  %x = load i64, ptr %p
  ret i64 %x
}
define i64 @invalid(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !1 {
  %x = load i64, ptr %p
  ret i64 %x
}
define i64 @empty(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !2 {
  %x = load i64, ptr %p
  ret i64 %x
}
define i64 @B_only(ptr "ebpfos.scope.inferred.object" %p) !ebpfos.verifier.scope !3 {
  %x = load i64, ptr %p
  ret i64 %x
}
!0 = !{!"A"}
!1 = !{!"A", !"unknown"}
!2 = !{}
!3 = !{!"B"}
''')
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        output = subprocess.check_output([str(args.tool.resolve()), str(source)], text=True)
        rows = {row['function']: row for row in map(json.loads, output.splitlines())}
        assert len(rows) == 16
        for name in ['direct', 'nested_read', 'forward']:
            assert (rows[name]['A_parameters'], rows[name]['closed_read_parameters']) == (1, 1), rows[name]
        for name in ['direct_write', 'nested_write', 'atomic_read', 'escape', 'return_input',
                     'unresolved_call', 'unused']:
            assert (rows[name]['A_parameters'], rows[name]['closed_read_parameters']) == (1, 0), rows[name]
        assert (rows['mixed']['A_parameters'], rows['mixed']['closed_read_parameters']) == (2, 1)
        for name, status, recorded in [('absent', 'absent', None), ('invalid', 'invalid', None),
                                       ('empty', 'recorded', False), ('B_only', 'recorded', False)]:
            assert rows[name]['scope_record_status'] == status
            assert rows[name]['A_recorded'] is recorded
            assert rows[name]['A_parameters'] == 0
        assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    print('16 definitions checked; nested writes, atomics, escapes and unknown calls excluded; input unchanged')


if __name__ == '__main__':
    main()
