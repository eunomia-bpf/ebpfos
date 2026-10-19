#!/usr/bin/env python3
"""Check MC-discovered runtime-constant storage; no admission/execution claim."""
import argparse
import json
import resource
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--previous-tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    source = r'''
target triple = "x86_64-pc-linux-gnu"
@limit = internal global i64 4095, section ".data..ro_after_init"
@shift = internal global i8 4, section ".data..ro_after_init"
@backing = internal global i64 17
@pointer = internal global ptr @backing, section ".data..ro_after_init"
@declaration = external global i64
@unrelated = internal global i64 99
'''
    for name, section, flags in [
        ('root', 'runtime_ptr_limit', 'a'),
        ('shift_root', 'runtime_shift_shift', 'a'),
        ('pointer_root', 'runtime_ptr_pointer', 'a'),
        ('missing_root', 'runtime_ptr_absent', 'a'),
        ('external_root', 'runtime_ptr_declaration', 'a'),
        ('wrong_flags', 'runtime_ptr_unrelated', 'ax'),
    ]:
        # Keep LLVM's unexpanded operands: dependency inventory must still
        # retain the named ELF section when instruction parsing is partial.
        source += rf'''
define i64 @{name}() {{
  %v = call i64 asm "mov $1,$0\0A1:\0A.pushsection {section},\22{flags}\22\0A.long 1b - ${{2:c}} - .\0A.popsection", "=r,i,i,~{{dirflag}},~{{fpsr}},~{{flags}}"(i64 123, i64 8)
  ret i64 %v
}}
'''
    source += r'''
define void @data_string() {
  call void asm sideeffect ".pushsection .rodata\0A.asciz \22runtime_ptr_unrelated\22\0A.popsection", ""()
  ret void
}
'''
    fixture = out / 'source.ll'
    fixture.write_text(source)
    commands = []

    def run(label, argv, expected=0):
        argv = list(map(str, argv))
        process = subprocess.run(argv, capture_output=True, text=True)
        (out / (label + '.log')).write_text(process.stdout + process.stderr)
        commands.append({'label': label, 'argv': argv, 'returncode': process.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert process.returncode == expected, (label, process.returncode)

    def select(label, tool, root, expected=0, llvm_only=False):
        argv = [tool.resolve(), '--input', fixture, '--root', root,
                '--selection', out / (label + '.json'), '--out', out / (label + '.bc'),
                '--graph', out / (label + '.tsv')]
        if llvm_only:
            argv.append('--llvm-only')
        if expected:
            argv += ['--diagnostics', out / (label + '-failures.json')]
        run(label, argv, expected)
        assert not (out / (label + '.bc')).exists()
        if expected:
            assert not (out / (label + '.json')).exists()
            return None
        return json.loads((out / (label + '.json')).read_text())

    run('verify-source', ['opt-18', '-passes=verify', '-disable-output', fixture])
    assert select('previous', args.previous_tool, 'root')['globals'] == []
    for root, globals_ in [('root', ['limit']), ('shift_root', ['shift']),
                           ('pointer_root', ['backing', 'pointer']),
                           ('wrong_flags', []), ('data_string', [])]:
        assert select(root, args.tool, root)['globals'] == globals_, root
    assert select('llvm-projection', args.tool, 'root', llvm_only=True)['globals'] == []
    select('missing', args.tool, 'missing_root', expected=1)
    select('external', args.tool, 'external_root', expected=1)
    assert 'missing runtime constant storage: absent' in (out / 'missing.log').read_text()
    assert 'external storage dependency: declaration' in (out / 'external.log').read_text()
    run('extract', [args.tool.resolve(), '--input', fixture, '--root', 'root',
        '--retain-members', '--out', out / 'selected.bc', '--graph', out / 'selected.tsv'])
    run('verify-selected', ['opt-18', '-passes=verify', '-disable-output', out / 'selected.bc'])
    run('disassemble-selected', ['llvm-dis-18', out / 'selected.bc', '-o', out / 'selected.ll'])
    selected = (out / 'selected.ll').read_text()
    assert '@limit = internal global i64 4095' in selected
    assert 'runtime_ptr_limit' in selected and 'call i64 asm "mov $1,$0' in selected
    assert '@unrelated' not in selected and '@backing' not in selected
    summary = {'positive_selections': 3, 'irrelevant_section_controls': 2,
               'missing_storage_refusals': 2, 'source_instruction_retained': True,
               'previous_storage_loss_reproduced': True, 'admissions': 0, 'paired_cases': 0}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
