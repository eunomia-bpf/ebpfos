"""Lower one Source unit in a persistent build tree, for make.

All LLVM stages run as one opt pipeline, then BPF codegen. An output whose
bytes did not change keeps its file and time, so later make rules see no
change (docs/design/engineering.md, "Three minutes from edit to boot").
"""
import argparse
import filecmp
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAFE = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.')


def unit_name(module, function):
    """Module index and function name; other characters become -xHH."""
    return f'{module}-' + ''.join(c if c in SAFE else '-x%02x' % ord(c) for c in function)


def unit_function(name):
    return re.sub(r'-x([0-9a-f]{2})', lambda m: chr(int(m.group(1), 16)), name.split('-', 1)[1])


def runner(tree, native):
    """The existing lowering code, without its content cache."""
    sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
    import run
    image = Path(tree)/'native-image'
    image.mkdir(parents=True, exist_ok=True)
    link = image/'vmlinux'
    if not link.is_symlink() or os.readlink(link) != str(native):
        link.unlink(missing_ok=True)
        link.symlink_to(native)
    run.CACHE, run.BPF_CPU, run.FROZEN_STAGES, run.KERNEL_BUILD = None, 'v4', None, image
    return run


def replace_if_changed(new, old):
    """Keep the old file and its time when the bytes are equal."""
    if old.is_file() and not old.is_symlink() and filecmp.cmp(new, old, shallow=False):
        new.unlink()
        return False
    os.replace(new, old)
    return True


def write_if_changed(path, text):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        stream.write(text)
    replace_if_changed(Path(stream.name), path)


def lower(compiler, native, source, unit):
    from runtime.link.image import pack_object
    from runtime.link.pipeline import PipelineBug
    tree = unit.parent.parent
    run = runner(tree, native)
    unit.mkdir(parents=True, exist_ok=True)
    link = unit/'source.bc'
    if not link.is_symlink() or os.readlink(link) != os.path.relpath(source, unit):
        link.unlink(missing_ok=True)
        link.symlink_to(os.path.relpath(source, unit))
    with tempfile.TemporaryDirectory(dir=unit, prefix='.lower-') as scratch:
        work = Path(scratch)
        (work/'logs').mkdir()
        planned = run.stages(compiler, source, work)
        try:
            stage, message, obj = run.lower(compiler, source, work, work/'logs', planned, combine=True)
        except PipelineBug as error:
            stage, message, obj = str(error).split(':', 1)[0], str(error), None
        names = [name for name, _, _ in planned]
        kept = {}
        if obj is not None:
            pack_object(obj, obj, compress=False)
            kept['program.o'] = obj
        if stage in ('compiled', 'codegen') and names:
            kept['lowered.bc'] = run.final_lowered_unit(work, planned)
        elif stage in names and names.index(stage):
            # A failed stage keeps its input, as compile-source did.
            kept['failed-input.bc'] = work/(names[names.index(stage)-1]+'.bc')
        for name in ('program.o', 'lowered.bc', 'failed-input.bc'):
            if name not in kept:
                (unit/name).unlink(missing_ok=True)
        for name, path in kept.items():
            replace_if_changed(path, unit/name)
        logs = unit/'logs'
        logs.mkdir(exist_ok=True)
        for path in (work/'logs').glob('*'):
            replace_if_changed(path, logs/path.name)
    result = dict(id=unit.name, function=unit_function(unit.name), stage=stage,
                  object=str(unit/'program.o') if obj is not None else '', error=message)
    write_if_changed(unit/'result.json', json.dumps(result, indent=2)+'\n')
    # make compares this target's time with its prerequisites.
    os.utime(unit/'result.json')


def collect(units, sources):
    """compilation.json for preparation, in the order of the stable names."""
    names = sorted(path.stem for path in Path(sources).glob('*.bc'))
    records = [json.loads((Path(units)/name/'result.json').read_text()) for name in names]
    # Unchanged results keep the table's time, so preparation does not rerun.
    write_if_changed(Path(units)/'compilation.json', json.dumps(records, indent=2)+'\n')


def tools(compiler, native):
    """Every compiler tool from the shared Ninja build; unchanged tools keep their files."""
    from tools import toolchain
    run = runner(Path(compiler).parent, native)
    Path(compiler).mkdir(parents=True, exist_ok=True)
    (Path(compiler).parent/'raw/build').mkdir(parents=True, exist_ok=True)
    run.build_all(Path(compiler), Path(compiler).parent/'raw', os.cpu_count())
    for name in ('census-unit', 'constant-names', 'split', 'koperation-ids', 'native-functions', 'link-units'):
        toolchain.install(name, Path(compiler)/name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--unit', type=Path)
    parser.add_argument('--collect', type=Path, help='units folder: write compilation.json')
    parser.add_argument('--sources', type=Path)
    parser.add_argument('--tools', action='store_true', help='build the compiler tools into --compiler')
    args = parser.parse_args()
    if args.tools:
        tools(args.compiler.resolve(), args.native.resolve())
    elif args.collect:
        collect(args.collect, args.sources)
    else:
        lower(args.compiler.resolve(), args.native.resolve(), args.source.resolve(), args.unit.resolve())


if __name__ == '__main__':
    main()
