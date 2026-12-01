"""Compile one unit's body with a debug check, without touching the image.

Case study 1's debug arm publishes a version body that carries a check the
image does not compile in (`DEBUG_LIST`, `BUG_ON_DATA_CORRUPTION`). The check
lives in function bodies and leaves data layouts alone, so the body is the
same function compiled with the check's define - the image, its
`kernel.config` and every other task's measurements stay as they are.

The unit's exact Kbuild command is already in the tree (`build/<unit>.cmd`,
written by the same compile that produced the image), so this replays it with
the fragment's defines and writes private bitcode. Verified on
`mm/.shmem.o.cmd`: 0 references to `__list_add_valid_or_report` without the
defines, 3 with them.

`substitute` turns that into a publishable input: the shared linked IR with
each unit's own definitions replaced by the checked body. Verified on the real
image (2026-11-17): 90,238 of 90,157 definitions retained, one call to the
reporter inside `shmem_get_folio_gfp`, no undeclared reference. Three things
are load-bearing and each cost a wrong attempt: `__DISABLE_EXPORTS` keeps the
body from repeating the image's export_symbol asm records (an llvm-link
collision); file-local metadata (`.str`, `__UNIQUE_ID`, `__func__`) is shared
with other units, so deleting it takes most of the image with it (`llvm-extract`
prunes to what it keeps); and a name's kind must be read from the image, since
the same name can be a function here and an object there.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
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


def compile_with_check(tree, unit, output, fragment, source=None):
    """Replay `unit`'s saved command with the fragment's defines, to `output`.

    `source` substitutes the translation unit, which compiles a file the image
    does not build (lib/list_debug.c) with a neighbouring unit's flags.
    """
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
    if source is not None:
        # A saved command's last argument is its translation unit.
        for index in range(len(result)-1, -1, -1):
            if result[index].endswith('.c'):
                result[index] = str(Path(source).resolve())
                break
        else:
            raise SystemExit('no translation unit in '+unit)
    # The image already carries every export_symbol asm record; a body that
    # repeated them would collide in llvm-link, and `__DISABLE_EXPORTS` is the
    # kernel's own switch for reusing a C unit without them.
    result += defines(fragment) + ['-D__DISABLE_EXPORTS=1', '-emit-llvm', '-fno-lto']
    run = subprocess.run(result, cwd=str(build), capture_output=True, text=True)
    return run


def text(path):
    """The module's IR as text, read once per call site."""
    return subprocess.run(['llvm-dis-18', str(path), '-o', '-'], check=True,
                          capture_output=True, text=True).stdout


def dangling(path, defined, functions=None):
    """Names the extraction left declared-only that its input defined.

    `llvm-extract --recursive --func=ROOT` follows calls, so a name the kept
    code uses without calling it - a comparator passed to `bsearch` - keeps
    its declaration and loses its definition. The loader then refuses the
    whole object because that name has an address in no symbol table.
    """
    listing = subprocess.run(['llvm-nm-18', str(path)], capture_output=True,
                             text=True, check=True)
    undefined = set()
    for line in listing.stdout.splitlines():
        row = line.split()
        if row and row[0] == '----------------':
            row = row[1:]
        if len(row) == 2 and row[0] in ('U', 'u'):
            undefined.add(row[1])
    lost = undefined & defined
    return sorted(lost & functions if functions is not None else lost)


def function_names(path, functions):
    """Names the module defines as functions, given an `llvm-dis` listing.

    `llvm-nm`'s kind letter is not this distinction: `C_A_D` and
    `arena_kfuncs` both read T while neither has a body, and `--func` refuses
    both. A definition line is the fact.
    """
    return set(re.findall(r'^define [^@]*@([A-Za-z0-9_.$]+)', functions, re.M))


def symbols(path):
    """`llvm-nm`'s defined names with their kind letter, pad line dropped."""
    listing = subprocess.run(['llvm-nm-18', '--defined-only', path],
                             capture_output=True, text=True, check=True)
    result = {}
    for line in listing.stdout.splitlines():
        row = line.split()
        if row and row[0] == '----------------':
            row = row[1:]
        if len(row) == 2:
            result[row[1]] = row[0]
    return result


def substitute(tree, linked, units, output, fragment, reporter=None):
    """`linked` with each unit's own definitions replaced by its checked body.

    `llvm-link` rejects a duplicate definition, so the image's copy is deleted
    first; only the public functions and data a unit defines are removed, which
    is what lets a checked body take their place. The reporter
    (`lib/list_debug.c`) is built only under `CONFIG_LIST_HARDENED`, so its own
    checked body is linked in when the check calls it.
    """
    tree, output = Path(tree).resolve(), Path(output).resolve()
    work = output.parent/('debug-'+output.stem)
    work.mkdir(parents=True, exist_ok=True)
    bodies = []
    for index, unit in enumerate(units):
        body = work/('body-%d.bc' % index)
        run = compile_with_check(tree, unit, body, fragment)
        if run.returncode:
            sys.stderr.write(run.stderr[-4000:])
            raise SystemExit(run.returncode)
        bodies.append(body)
    if reporter:
        body = work/'reporter.bc'
        run = compile_with_check(tree, reporter[0], body, fragment,
                                 source=reporter[1])
        if run.returncode:
            sys.stderr.write(run.stderr[-4000:])
            raise SystemExit(run.returncode)
        bodies.append(body)
    # A replacement may only touch what the image itself defines under that
    # name: file-local metadata (`.str`, `__UNIQUE_ID`, `__func__`) is shared
    # with other units, and an `__export_symbol` alias is the export table's
    # own record, which `llvm-extract` cannot delete. The image's symbol kind
    # decides whether a name is a function or an object.
    image = symbols(str(linked))
    metadata = ('.str', '__UNIQUE_ID', '__func__', '__export_symbol')
    functions, objects = [], []
    for body in bodies:
        for name, kind in symbols(str(body)).items():
            if name not in image or name.startswith(metadata):
                continue
            target = (functions if image[name] in 'TtWw' else
                      objects if image[name] in 'DdBbRr' else None)
            if target is not None:
                target.append(name)
    options = []
    for name in dict.fromkeys(functions):
        options += ['--delete', '--func='+name]
    for name in dict.fromkeys(objects):
        options += ['--delete', '--glob='+name]
    without = work/'without.bc'
    subprocess.run(['llvm-extract-18', *options, str(linked), '-o', str(without)],
                   check=True)
    subprocess.run(['llvm-link-18', str(without), *map(str, bodies),
                    '-o', str(output)], check=True)
    return output



def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--unit', action='append', default=[], required=True,
                        help='a saved Kbuild command, e.g. mm/.shmem.o.cmd')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source', type=Path,
                        help='substitute this translation unit for the saved one')
    parser.add_argument('--linked', type=Path,
                        help='with --unit (repeatable): or the shared linked IR '
                             'with every listed unit replaced by its checked body')
    parser.add_argument('--reporter', metavar='CMD:SOURCE',
                        help='unit command and source of a reporter the check calls')
    parser.add_argument('--fragment', type=Path,
                        default=ROOT/'experiments/case1-per-process-config/debug-arm.config')
    args = parser.parse_args()
    if args.linked:
        substitute(args.tree, args.linked, args.unit, args.output, args.fragment,
                   tuple(args.reporter.rsplit(':', 1)) if args.reporter else None)
        print(str(args.output))
        return 0
    run = compile_with_check(args.tree, args.unit[0], args.output, args.fragment,
                              args.source)
    if run.returncode:
        sys.stderr.write(run.stderr[-4000:])
        return run.returncode
    print(str(args.output))


if __name__ == '__main__':
    raise SystemExit(main())