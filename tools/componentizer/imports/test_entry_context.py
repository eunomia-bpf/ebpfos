#!/usr/bin/env python3
"""Check conservative, read-only summaries of declared preemption calls."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--before-plugin', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    declarations = '''declare void @bpf_preempt_disable()
declare void @bpf_preempt_enable()
declare void @unknown()
'''
    cases = [
        ('balanced', declarations + '''define void @entry() {
 call void @bpf_preempt_disable()
 call void @bpf_preempt_enable()
 ret void
}''', 'delta=0 minimum=0'),
        ('underflow', declarations + '''define void @entry() {
 call void @bpf_preempt_enable()
 ret void
}''', 'delta=-1 minimum=-1'),
        ('unreleased', declarations + '''define void @entry() {
 call void @bpf_preempt_disable()
 ret void
}''', 'delta=1 minimum=0'),
        ('unknown_callee', declarations + '''define void @entry() {
 call void @unknown()
 ret void
}''', 'unresolved'),
        ('transitive_unknown', declarations + '''define void @inner() {
 call void @unknown()
 ret void
}
define void @entry() {
 call void @inner()
 ret void
}''', 'unresolved'),
        ('memory_none_is_not_context_contract', '''declare void @opaque() memory(none)
define void @entry() {
 call void @opaque()
 ret void
}''', 'unresolved'),
        ('machine_assembly', '''define void @entry() {
 call void asm sideeffect "cli", "~{memory}"()
 ret void
}''', 'unresolved'),
        ('compiler_barrier', declarations + '''define void @entry() {
 call void @bpf_preempt_disable()
 call void asm sideeffect "", "~{memory}"()
 call void @bpf_preempt_enable()
 ret void
}''', 'delta=0 minimum=0'),
        ('whitespace_compiler_barrier', declarations + """define void @entry() {
 call void @bpf_preempt_disable()
 call void asm sideeffect "   ", "~{memory},~{cc}"()
 call void @bpf_preempt_enable()
 ret void
}""", 'delta=0 minimum=0'),
        ('numeric_helper', '''define void @entry() {
 call void inttoptr (i64 5 to ptr)()
 ret void
}''', 'unresolved'),
        ('indirect', '''define void @entry(ptr %callee) {
 call void %callee()
 ret void
}''', 'unresolved'),
        ('unknown_intrinsic', '''declare i64 @llvm.read_register.i64(metadata)
define i64 @entry() {
 %value = call i64 @llvm.read_register.i64(metadata !0)
 ret i64 %value
}
!0 = !{!"rsp"}''', 'unresolved'),
        ('ordinary_memory_intrinsic', '''declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)
define void @entry(ptr %memory) {
 call void @llvm.memset.p0.i64(ptr %memory, i8 0, i64 8, i1 false)
 ret void
}''', 'delta=0 minimum=0'),
        ('malformed_primitive', '''declare i32 @bpf_preempt_disable()
define i32 @entry() {
 %value = call i32 @bpf_preempt_disable()
 ret i32 %value
}''', 'unresolved'),
        ('defined_primitive', '''declare void @unknown()
define void @bpf_preempt_disable() {
 call void @unknown()
 ret void
}
define void @entry() {
 call void @bpf_preempt_disable()
 ret void
}''', 'unresolved'),
        ('alias', declarations + '''@alias = alias void (), ptr @inner
define void @inner() {
 call void @bpf_preempt_disable()
 ret void
}
define void @entry() {
 call void @alias()
 ret void
}''', 'delta=1 minimum=0'),
        ('unequal_exits', declarations + '''define void @entry(i1 %condition) {
 br i1 %condition, label %take, label %exit
take:
 call void @bpf_preempt_disable()
 br label %exit
exit:
 ret void
}''', 'unresolved'),
        ('cycle', '''define void @entry(i1 %condition) {
 br label %loop
loop:
 br i1 %condition, label %loop, label %exit
exit:
 ret void
}''', 'unresolved'),
        ('recursion', '''define void @entry() {
 call void @entry()
 ret void
}''', 'unresolved'),
    ]
    results = []
    with tempfile.TemporaryDirectory(prefix='declared-preemption-') as directory:
        build = Path(directory)
        for name, ir, expected in cases:
            source = build / 'input.ll'
            source.write_text(ir + '\n')
            baseline = build / 'baseline.ll'
            subprocess.run(['opt-18', '-passes=verify', '-S', source,
                            '-o', baseline], check=True)
            result = {'case': name, 'expected': expected}
            for label, plugin in (('after', args.plugin), ('before', args.before_plugin)):
                if plugin is None:
                    continue
                output = build / (label + '.ll')
                run = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                    '-passes=u-entry-context,verify', '-S', source, '-o', output],
                    capture_output=True, text=True, check=True)
                lines = [line.split(' ', 2)[2] for line in run.stderr.splitlines()
                         if line.startswith(('declared_preemption entry ', 'component_context entry '))]
                assert len(lines) == 1, (name, run.stderr)
                result[label] = lines[0]
                assert output.read_bytes() == baseline.read_bytes(), (name, label, 'IR changed')
            assert result['after'] == expected, result
            result['source_unchanged'] = True
            results.append(result)
            print(name, 'PASS', flush=True)
    if args.report:
        args.report.write_text(json.dumps(results, indent=2) + '\n')
