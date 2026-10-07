#!/usr/bin/env python3
"""Host diagnostics for section interpretation before type-closure MC lowering."""
import argparse
import importlib.util
import json
from pathlib import Path
import resource
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--sections', type=Path, required=True)
    parser.add_argument('--mc', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[2]
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    spec = importlib.util.spec_from_file_location('cmpxchg_fixture',
        root / 'tools/componentizer/plan/test_asm_cmpxchg.py')
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    # Exercise exactly the aggregate flag/old-value assembly shape observed
    # in get_task_cred, including its source .smp_locks record.
    metadata = r'.pushsection .smp_locks,\22a\22\0A.balign 4\0A.long 671f - .\0A.popsection\0A671:\0A\09'
    ir = fixture.IR.replace('"lock cmpxchgq $3, $1"',
        '"' + metadata + 'lock cmpxchgq $3, $1"')
    (out / 'input.ll').write_text(ir)
    (out / 'native.ll').write_text(ir.replace('@lift_', '@native_'))
    (out / 'negative.ll').write_text(fixture.NEGATIVE_IR)
    (out / 'harness.c').write_text(fixture.HARNESS)
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('w') as log:
            result = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT)
        commands.append({'label': label, 'argv': argv, 'returncode': result.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert result.returncode != 0, label
        else:
            result.check_returncode()

    run('sections', ['opt-18', '-load-pass-plugin', args.sections.resolve(),
        '-passes=u-section-conventions,verify', out / 'input.ll', '-o', out / 'sections.bc'])
    run('mc', ['opt-18', '-load-pass-plugin', args.mc.resolve(),
        '-passes=v-closure-asm,verify', out / 'sections.bc', '-o', out / 'lowered.bc'])
    run('ir', ['llvm-dis-18', out / 'lowered.bc', '-o', out / 'lowered.ll'])
    lowered = (out / 'lowered.ll').read_text()
    assert ' asm ' not in lowered
    assert lowered.count('cmpxchg ptr ') == 6
    run('native-codegen', ['llc-18', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o'])
    run('lowered-codegen', ['llc-18', '-filetype=obj', out / 'lowered.bc', '-o', out / 'lowered.o'])
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        out / 'lowered.bc', '-o', out / 'lowered-bpf.o'])
    run('link', ['clang-18', '-O2', out / 'harness.c', out / 'native.o', out / 'lowered.o',
        '-o', out / 'compare'])
    run('compare', [out / 'compare'])
    run('reject-unknown', ['opt-18', '-load-pass-plugin', args.mc.resolve(),
        '-passes=v-closure-asm,verify', out / 'negative.ll', '-o', out / 'negative.bc'], failure=True)
    assert not (out / 'negative.bc').exists()
    assert (out / 'reject-unknown.log').read_text().count('CLOSURE_ASM_UNSUPPORTED function=') == 2
    result = {'host_atomic_cases': 600000, 'differences': 0,
              'flag_and_old_value': True, 'locked_metadata_aggregate': True,
              'unsupported_forms_retained_and_rejected': 2,
              'bpf_codegen_completed': True, 'stock_admission_attempted': False,
              'kvm_execution_attempted': False}
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
