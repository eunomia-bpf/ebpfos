"""Compare composition before/after with finite-state and effect controls.

Arguments: before C++ test driver, after C++ test driver, output directory.
Build test_composed_finite_state_loops.cpp against each compiler header.
"""

from pathlib import Path

import json

import subprocess

import sys

source = 'target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\ntarget triple="bpf"\ndefine internal i8 @step(ptr %p, i8 %x) nosync nounwind {\n %wide=zext i8 %x to i64\n %at=getelementptr i8,ptr %p,i64 %wide\n %v=load i8,ptr %at\n ret i8 %v\n}\ndefine i32 @owner(ptr %p,i16 %stop) null_pointer_is_valid {\nentry:\n br label %head\nhead:\n %x=phi i8 [0,%entry],[%a,%head]\n %y=phi i8 [0,%entry],[%b,%head]\n %v=call i8 @step(ptr %p,i8 %x)\n %a=add i8 %x,%v\n %b=xor i8 %y,%a\n %wx=zext i8 %a to i16\n %wy=zext i8 %b to i16\n %hi=shl i16 %wx,8\n %pair=or i16 %hi,%wy\n %again=icmp ne i16 %pair,%stop\n br i1 %again,label %head,label %exit,!llvm.loop !0\nexit:\n %r=zext i16 %pair to i32\n ret i32 %r\n}\n!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'

rows = []

commands = []


def main():
    global after, arm, before, cases, cmd, driver, eligible, helper, input_path, ir, name, out, output, represented, result, text
    before, after, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    helper = source[source.index('define internal'):source.index('define i32')]
    cases = {
        'defined_reader': (source, True),
        'opaque_reader': (source.replace(helper, 'declare i8 @step(ptr, i8) nosync nounwind\n'), False),
        'volatile_reader': (source.replace('load i8', 'load volatile i8'), False),
        'atomic_reader': (source.replace('load i8,ptr %at', 'load atomic i8,ptr %at monotonic, align 1'), False),
        'no_progress_promise': (source.replace(',!llvm.loop !0', ''), False),
        'opaque_effect': (source.replace('target triple="bpf"', 'target triple="bpf"\ndeclare void @effect()').replace(' %v=load', ' call void @effect()\n %v=load'), False),
    }
    for name, (ir, eligible) in cases.items():
        input_path = out/(name+'.ll')
        input_path.write_text(ir)
        for arm, driver in [('before', before), ('after', after)]:
            output = out/(name+'-'+arm+'.bc')
            cmd = list(map(str, [driver, input_path, output]))
            result = subprocess.run(cmd, capture_output=True, text=True)
            (out/(name+'-'+arm+'.log')).write_text(result.stdout+result.stderr)
            commands.append(dict(command=cmd, rc=result.returncode))
            (out/'commands.json').write_text(json.dumps(commands, indent=2))
            result.check_returncode()
            text = subprocess.check_output(['llvm-dis-18', str(output), '-o', '-'], text=True)
            represented = 'call ptr @bpf_iter_num_next' in text
            assert represented == (arm == 'after' and eligible), (name, arm, text)
            assert text.count('load volatile i8') == ir.count('load volatile i8')
            assert text.count('load atomic i8') == ir.count('load atomic i8')
            # The original memory operation and helper call remain in the module.
            assert ('call i8 @step' in text) == ('call i8 @step' in ir)
            rows.append(dict(case=name, arm=arm, represented=represented, passed=True))
    (out/'summary.json').write_text(json.dumps(rows, indent=2))
    print(len(rows), 'composition controls passed')
