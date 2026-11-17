"""Compile one unit's body with a debug check, without touching the image.

Case study 1's debug arm publishes a version body that carries a check the
image does not compile in (`DEBUG_LIST`, `BUG_ON_DATA_CORRUPTION`). The check
lives in function bodies and leaves data layouts alone, so the body is the
same function compiled with the check's define - the image, its
`kernel.config` and every other lane's measurements stay as they are.

The unit's exact Kbuild command is already in the tree (`build/<unit>.cmd`,
written by the same compile that produced the image), so this replays it with
the fragment's defines and writes private bitcode. Verified on
`mm/.shmem.o.cmd`: 0 references to `__list_add_valid_or_report` without the
defines, 3 with them.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.componentizer.native_set.compile_original_unit import configured_command


def defines(fragment):
    """The `CONFIG_...=y` lines of a fragment as clang -D arguments."""
    out = []
    for line in Path(fragment).read_text().splitlines():
        line = line.split('#', 1)[0].strip()
        if not line.endswith('=y'):
            continue
        name = line[:-2]
        out += ['-D'+name+'=1', '-D'+name+'_MODULE=0']
    return out


def compile_with_check(tree, unit, output, fragment):
    """Replay `unit`'s saved command with the fragment's defines, to `output`."""
    tree, output = Path(tree).resolve(), Path(output).resolve()
    build = tree/'build'
    argv = configured_command(build, unit)
    result = []
    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument == '-o':
            result += ['-o', str(output)]
            index += 2
            continue
        if argument.startswith(('-save-temps', '--save-temps')):
            index += 1
            continue
        result.append(argument)
        index += 1
    result += defines(fragment) + ['-emit-llvm', '-fno-lto']
    run = subprocess.run(result, cwd=str(build), capture_output=True, text=True)
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--unit', required=True,
                        help='a saved Kbuild command, e.g. mm/.shmem.o.cmd')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fragment', type=Path,
                        default=Path(__file__).with_name('debug-arm.config'))
    args = parser.parse_args()
    run = compile_with_check(args.tree, args.unit, args.output, args.fragment)
    if run.returncode:
        sys.stderr.write(run.stderr[-4000:])
        return run.returncode
    print(str(args.output))


if __name__ == '__main__':
    raise SystemExit(main())