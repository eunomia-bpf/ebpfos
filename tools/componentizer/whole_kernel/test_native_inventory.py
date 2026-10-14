#!/usr/bin/env python3
"""Host inventory controls for NativeSet's actual-call metadata boundary."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

IR = '''
declare i64 @native_func(i64) section ".ksyms"
define i64 @lowered(i64 %x) {
  %r = call i64 @native_func(i64 %x), !ebpfos.native.entry !0
  ret i64 %r
}
define i64 @ordinary(i64 %x) {
  %r = call i64 @native_func(i64 %x)
  ret i64 %r
}
define i64 @mixed(i64 %x) {
  %a = call i64 @native_func(i64 %x), !ebpfos.native.entry !0
  %b = call i64 @native_func(i64 %a)
  ret i64 %b
}
define i64 @missing_binding(i64 %x) !ebpfos.binding !2 {
  ret i64 %x
}
define i64 @missing_binding_caller(i64 %x) {
  %r = call i64 @missing_binding(i64 %x), !ebpfos.binding !2
  ret i64 %r
}
define i64 @partial_binding(i64 %x) !ebpfos.binding !4 {
  ret i64 %x
}
define i64 @partial_binding_caller(i64 %x) {
  %r = call i64 @partial_binding(i64 %x)
  ret i64 %r
}
!ebpfos.native.entries = !{!0, !1}
!0 = !{!"native_func", !"native_func", i32 11, i32 12}
!1 = !{!"removed_source_alias", !"native_func", i32 11, i32 12}
!2 = !{i1 true, !"missing", !"slot", !3}
!3 = !{null}
!4 = !{i1 true, !"partial", !"slot", !5}
!5 = !{ptr @ordinary, null}
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--units', type=Path, required=True)
    tool = parser.parse_args().units.resolve()
    with tempfile.TemporaryDirectory(prefix='native-inventory-controls-') as directory:
        work = Path(directory); source = work/'source.ll'; source.write_text(IR)
        subprocess.run([tool, '--input', source, '--out', work/'units'],
                       check=True, capture_output=True)
        with (work/'units/functions-0.tsv').open() as stream:
            rows = {r['function']:r for r in csv.DictReader(stream, delimiter='\t')}
        assert rows['lowered']['native_callees'] == 'native_func'
        assert rows['ordinary']['native_callees'] == ''
        assert rows['mixed']['native_callees'] == ''
        for name in ('native_func','removed_source_alias'):
            assert rows[name]['native_entry'] == 'native_func'
            assert not (work/'units'/(rows[name]['id']+'.bc')).exists()
        for name in ('lowered','ordinary','mixed'):
            assert (work/'units'/(rows[name]['id']+'.bc')).exists()
        for name in ('missing_binding','missing_binding_caller','partial_binding','partial_binding_caller'):
            assert int(rows[name]['indirect']) > 0, name
        assert 'ordinary' in rows['partial_binding_caller']['callees'].split(',')
        print('native_inventory_controls=12 PASS; host extraction only, no KVM')


if __name__ == '__main__':
    main()
