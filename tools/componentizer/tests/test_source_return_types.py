#!/usr/bin/env python3
"""Caller-owned return views keep caller debug frames after ordinary inlining."""
import argparse
import json
from pathlib import Path
import re
import resource
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('before', 'after', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert p.returncode and 'mismatched subprogram' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    fixture = Path(__file__).parents[1] / 'idioms/fixtures/scalar_arg_pointer_tail.c'
    run('source', ['clang-18', '-O2', '-g', '-DRETURN_VIEW_CONTROL', '-emit-llvm',
                   '-c', fixture, '-o', a.out / 'source.bc'])
    passes = '-passes=ebpfos-source-return-types,verify'
    run('before', ['opt-18', '-load-pass-plugin', a.before.resolve(), passes,
                  a.out / 'source.bc', '-o', a.out / 'before.bc'], failure=True)
    run('after', ['opt-18', '-load-pass-plugin', a.after.resolve(), passes,
                 a.out / 'source.bc', '-o', a.out / 'after.bc'])
    run('repeat', ['opt-18', '-load-pass-plugin', a.after.resolve(), passes,
                  a.out / 'after.bc', '-o', a.out / 'repeat.bc'])
    text = run('after-ir', ['llvm-dis-18', a.out / 'after.bc', '-o', '-'])
    repeated = run('repeat-ir', ['llvm-dis-18', a.out / 'repeat.bc', '-o', '-'])
    assert text.splitlines()[1:] == repeated.splitlines()[1:]
    nodes = dict(re.findall(r'^!(\d+) = (.*)$', text, re.MULTILINE))
    views = {n: re.search(r'scope: !(\d+)', value)[1] for n, value in nodes.items()
             if 'DILocalVariable(name: "ebpfos.return"' in value}
    assert views
    seen = set()
    for line in text.splitlines():
        if '@llvm.dbg.value(' not in line:
            continue
        match = re.search(r'metadata !(\d+), metadata !DIExpression\(\)\).* !dbg !(\d+)', line)
        if not match or match[1] not in views:
            continue
        scope = re.search(r'scope: !(\d+)', nodes[match[2]])[1]
        while 'DISubprogram(' not in nodes[scope]:
            scope = re.search(r'scope: !(\d+)', nodes[scope])[1]
        assert scope == views[match[1]]
        seen.add(match[1])
    assert seen == set(views)
    for phase in ('source', 'after'):
        run(phase + '-strip', ['opt-18', '-strip-debug', '-passes=verify',
                              a.out / (phase + '.bc'), '-o', a.out / (phase + '-code.bc')])
    run('code', ['llvm-diff-18', a.out / 'source-code.bc', a.out / 'after-code.bc'])
    summary = dict(caller_frames_match=True, ordinary_inlined_call_reproduces_old_failure=True,
                   executable_code_unchanged=True, idempotent=True, return_views=len(views),
                   stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
