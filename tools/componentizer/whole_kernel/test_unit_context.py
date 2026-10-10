#!/usr/bin/env python3
"""Unrelated LLVMContext metadata registrations must not invalidate a unit."""
import argparse
from pathlib import Path
import subprocess
import tempfile


IR = '''
source_filename = "unit-context-control"
target triple = "x86_64-unknown-linux-gnu"
@storage = global [2 x i64] [i64 7, i64 11], align 8, !ebpfos.percpu.source !0
@callback = global ptr @callee
declare i64 @callee(i64) #0
define i64 @root(i64 %n) #0 !source.contract !0 {
  %old = load volatile i64, ptr @storage, align 8, !source.read !0
  %value = call i64 @callee(i64 %n)
  %sum = add i64 %value, %old
  ret i64 %sum, !source.return !0
}
define i64 @unrelated(i64 %n) {
  ret i64 %n UNRELATED_METADATA
}
attributes #0 = { nounwind "source.attribute"="retained" }
!llvm.module.flags = !{!1, !2}
!0 = !{i64 42, !"retained contract"}
!1 = !{i32 1, !"source.flag", i32 7}
!2 = !{i32 2, !"Debug Info Version", i32 3}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    tool = p.parse_args().tool.resolve()
    with tempfile.TemporaryDirectory(prefix='wk-unit-context-') as tmp:
        work = Path(tmp)
        for label, attachment in [('before', ''), ('unrelated', ', !unrelated.kind !0'),
                                  ('changed', ', !unrelated.kind !0')]:
            text = IR.replace('UNRELATED_METADATA', attachment)
            if label == 'changed':
                text = text.replace('i64 42,', 'i64 43,')
            source = work/(label+'.ll'); source.write_text(text)
            subprocess.run(['llvm-as-18', source, '-o', work/(label+'.bc')], check=True)
            for shared in (False, True):
                dest = work/(label+'-'+str(shared))
                subprocess.run([tool, '--input', work/(label+'.bc'), '--out', dest,
                                '--select=0', '--unit-context='+str(not shared).lower()],
                               check=True, capture_output=True)
                subprocess.run(['opt-18', '-passes=verify', dest/'0.bc', '-disable-output'], check=True)
        data = lambda label, shared: (work/(label+'-'+str(shared))/'0.bc').read_bytes()
        assert data('before', True) != data('unrelated', True), 'must reproduce the old cache miss'
        assert data('before', False) == data('unrelated', False), 'unused context kind changed the unit'
        assert data('changed', False) != data('unrelated', False), 'actual contract change was erased'
        def printed(label, shared):
            return subprocess.check_output(['llvm-dis-18', '-o', '-'], input=data(label, shared))
        assert printed('before', False) == printed('before', True)
        assert printed('unrelated', False) == printed('unrelated', True)
        text = printed('before', False)
        for retained in (b'!ebpfos.percpu.source', b'!source.contract', b'!source.read',
                         b'!source.return', b'!llvm.module.flags', b'"source.attribute"'):
            assert retained in text, retained
        # The same real BPF code/data/prototypes must reach LLVM's backend.
        for shared in (False, True):
            src = work/('before-'+str(shared))/'0.bc'
            subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                            src, '-o', work/(str(shared)+'.o')], check=True)
        assert (work/'False.o').read_bytes() == (work/'True.o').read_bytes()
        print('PASS: observed unused-kind miss, stable unit bytes, retained changed metadata, identical full IR and BPF ELF')


if __name__ == '__main__':
    main()
