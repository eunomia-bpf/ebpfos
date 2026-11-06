"""Rebuild only the measured readers against the retained compiler sources."""
import argparse
import json
import os
import shutil
from pathlib import Path
import shlex
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools import toolchain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'source-root', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for original in args.compiler.resolve().iterdir():
        target = output/original.name
        if not target.exists():
            target.symlink_to(original.resolve(), target_is_directory=original.is_dir())
    # Clang's standard overlay substitutes only the changed repository headers.
    # Every other compiler source and artifact stays at the measured snapshot.
    headers = ['tools/componentizer/native_set/source_static_functions.h',
               'tools/componentizer/native_set/source_static_variables.h',
               'tools/componentizer/native_set/encoded_storage_values.h',
               'tools/componentizer/native_set/source_line_table.h']
    overlay = output.parent/'reader-overlay.json'
    overlay.write_text(json.dumps(dict(version=0, **{'use-external-names': False}, roots=[
        dict(type='file', name=str(args.source_root.resolve()/name),
             **{'external-contents': str(ROOT/name)}) for name in headers]))+'\n')
    compiler = output.parent/'clang++-18'
    if not compiler.exists():
        compiler.symlink_to(shutil.which('clang++-18'))
    # Give this diagnostic build its own toolchain identity and let CMake
    # consume its ordinary initial CXXFLAGS; no compiler wrapper is needed.
    os.environ['CXXFLAGS'] = (os.environ.get('CXXFLAGS', '')+' '+
                             shlex.join(['-ivfsoverlay', str(overlay)])).strip()
    cxx = str(compiler)
    with toolchain.configured(source_root=args.source_root, cxx=cxx) as work:
        # The standard build captures its sources before compilation. Redirect
        # those include paths too, retaining every other captured header.
        overlay.write_text(json.dumps(dict(version=0, **{'use-external-names': False},
            roots=[dict(type='file', name=str(base/name),
                        **{'external-contents': str(ROOT/name)})
                   for base in (args.source_root.resolve(), work/'source')
                   for name in headers]))+'\n')
        subprocess.run(['ninja', '-C', str(work), '-t', 'clean',
                        'kernel-globals.so', 'types.so'], check=True)
    for name in ('kernel-globals.so', 'types.so'):
        toolchain.install(name, output/name, source_root=args.source_root, cxx=cxx)
    print(output, flush=True)


if __name__ == '__main__':
    main()
