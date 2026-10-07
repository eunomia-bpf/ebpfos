#!/usr/bin/env python3
"""Original-source RCU thunk compiler diagnostics, not a complete pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ROOTS = ['bpf_rcu_read_lock', 'get_task_cred', 'bpf_rcu_read_unlock']


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('canonical', 'lifter', 'sections-plugin', 'closure-tool', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--linker-storage', type=Path)
    parser.add_argument('--lifter-sources', type=Path,
        help='Source directory for the prebuilt lifter snapshot; defaults to the working tree')
    args = parser.parse_args()
    canonical, lifter, sections, selector, out = (getattr(args, name).resolve()
        for name in ('canonical', 'lifter', 'sections_plugin', 'closure_tool', 'out'))
    out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def run(label, argv, allow_failure=False):
        argv = list(map(str, argv))
        record = {'label': label, 'argv': argv}
        commands.append(record)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        record['returncode'] = status
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if status and not allow_failure:
            raise subprocess.CalledProcessError(status, argv)
        return status

    run('compiler', ['clang-18', '--version'])
    run('repository-revision', ['git', 'rev-parse', 'HEAD'])
    run('sections', ['opt-18', '-load-pass-plugin', sections,
        '-passes=u-section-conventions,verify', canonical / 'linked-ir.bc', '-o', out / 'sections.bc'])
    # This projection binds the original two caller sites. It does not claim
    # the scheduler declaration or other missing dependencies are compiled.
    run('project-callers', ['llvm-extract-18', *('--func=' + name for name in ROOTS),
        '--func=preempt_schedule', '--glob=__preempt_count', out / 'sections.bc',
        '-o', out / 'callers.bc'])
    (out / 'symbols.txt').write_text('preempt_schedule_thunk\n')
    run('lift-thunk', [lifter, out / 'callers.bc', canonical / 'vmlinux', out / 'symbols.txt',
        out / 'thunk.bc', out / 'lifting.json', '--no-inline'])
    run('verify-thunk', ['opt-18', '-passes=verify', '-disable-output', out / 'thunk.bc'])
    run('strip-debug', ['opt-18', '-passes=strip', out / 'thunk.bc', '-o', out / 'thunk-stripped.bc'])
    run('thunk-ir', ['llvm-dis-18', out / 'thunk-stripped.bc', '-o', out / 'thunk.ll'])
    # Add only the machine body to the original module. Linking a projection
    # containing source callers back would turn their references to internal
    # C definitions into external declarations and change symbol resolution.
    # The caller projection is never a whole-closure admission input.
    run('isolate-thunk', ['llvm-extract-18', '--func=preempt_schedule_thunk',
        out / 'thunk.bc', '-o', out / 'thunk-only.bc'])
    run('restore-source', ['llvm-link-18', out / 'sections.bc', out / 'thunk-only.bc',
        '-o', out / 'complete-source.bc'])
    source = out / 'complete-source.bc'
    storage = args.linker_storage.resolve() if args.linker_storage else None
    if storage:
        run('retain-linker-storage', [storage, source, canonical / 'vmlinux', canonical / 'linker.map',
            out / 'owned-source.bc', out / 'storage.json'])
        source = out / 'owned-source.bc'
    status = run('select-machine-closure', [selector, '--input', source,
        *(item for name in ROOTS for item in ('--root', name)),
        '--selection', out / 'selection.json', '--out', out / 'unused.bc',
        '--graph', out / 'machine-closure.tsv'], allow_failure=True)
    full_status = run('all-source-callers', [lifter, out / 'sections.bc', canonical / 'vmlinux',
        out / 'symbols.txt', out / 'all-callers.bc', out / 'all-callers.json', '--no-inline'],
        allow_failure=True)
    lifter_sources = args.lifter_sources.resolve() if args.lifter_sources else ROOT / 'tools/componentizer/plan'
    for path in (Path(__file__), lifter_sources / 'asm_file_lift.cpp',
                 *lifter_sources.glob('*.h'),
                 *([ROOT / 'tools/componentizer/idioms/linker_storage.cpp', canonical / 'linker.map'] if storage else [])):
        shutil.copy2(path, out / path.name)
    (out / 'identities.json').write_text(json.dumps({str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (canonical / 'linked-ir.bc', canonical / 'vmlinux', lifter, sections, selector,
                     *([storage, canonical / 'linker.map'] if storage else []))}, indent=2) + '\n')
    summary = {'caller_projection': json.loads((out / 'lifting.json').read_text()),
        'whole_source_selection_returncode': status, 'all_source_callers_returncode': full_status,
        'stock_admission_attempted': False, 'kvm_execution_attempted': False,
        'rcu_read_side_completed': False, 'new_linux_admitted_functions': 0,
        'linker_storage': json.loads((out / 'storage.json').read_text()) if storage else None}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
