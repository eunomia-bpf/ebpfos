#!/usr/bin/env python3
"""Compare the actual linear and indexed L1 C guards using host kernel APIs."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--linear-source', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    fake = out / 'include'
    (fake / 'linux').mkdir(parents=True, exist_ok=True)
    for name in ('bpf.h', 'kallsyms.h', 'kernel.h', 'init.h', 'slab.h', 'sort.h', 'string.h'):
        (fake / 'linux' / name).write_text('/* APIs supplied by checked_index_host.h */\n')
    (fake / 'linux/btf.h').write_text('#include_next <linux/btf.h>\n')
    (fake / 'linear_guard_under_test.h').write_text('#include ' + json.dumps(str(args.linear_source.resolve())) + '\n')
    commands = []
    for label, command in [
        ('build', ['clang-18', '-std=gnu11', '-O0', '-g', '-I'+str(fake), '-I'+str(root/'kernel/tools/lib'),
                   here/'test_checked_index.c', '-o', out/'control', '-l:libbpf.so.1']),
        ('matrix', [out/'control', 'matrix']),
        ('oom', [out/'control', 'oom']),
    ]:
        command = list(map(str, command))
        run = subprocess.run(command, capture_output=True, text=True)
        (out/(label+'.stdout')).write_text(run.stdout)
        (out/(label+'.stderr')).write_text(run.stderr)
        commands.append(dict(label=label, argv=command, rc=run.returncode))
        (out/'commands.json').write_text(json.dumps(commands, indent=2))
        if run.returncode:
            raise RuntimeError(label + ': ' + run.stderr[-3000:])
        print(run.stdout, end='')


if __name__ == '__main__':
    main()
