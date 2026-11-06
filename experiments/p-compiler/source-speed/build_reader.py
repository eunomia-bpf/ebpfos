"""Rebuild only the two measured readers against the retained compiler sources."""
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
    parser.add_argument('--btf', action='store_true', help='build the measured BTF readers')
    parser.add_argument('--profile', action='store_true', help='LLVM time trace of BTF setup')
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
               'tools/componentizer/native_set/source_static_variables.h']
    if args.btf or args.profile:
        headers = ['tools/componentizer/btf_image.h',
                   'tools/componentizer/btf_image_types.h',
                   'tools/componentizer/native_set/static_data_identity.h']
    replacements = {name: ROOT/name for name in headers}
    if args.profile:
        headers += ['tools/componentizer/native_set/source_static_functions.h',
                    'tools/componentizer/native_set/source_static_variables.h',
                    'tools/componentizer/native_set/typed_kernel_globals.h',
                    'tools/componentizer/native_set/native_symbol_relocations.h']
        replacements.update({name: ROOT/name for name in headers})
        scopes = {
            headers[0]: [
                ('explicit BTF(const char *path) {', 'BTF.constructor'),
            ],
            headers[1]: [
                ('layout(dl) {', 'ImageTypes.constructor'),
                ('unsigned abiAlignment(unsigned id) {', 'ImageTypes.abiAlignment'),
                ('unsigned fromDebug(DIType *type) {', 'ImageTypes.fromDebug'),
            ],
            headers[2]: [
                ('explicit StaticDataIdentities(const char *path) {', 'StaticDataIdentities.constructor'),
            ],
        }
        scopes.update({
            headers[3]: [('inline unsigned bindSourceStaticFunctions(llvm::Module &module,const char *image) {', 'SourceStaticFunctions')],
            headers[4]: [('void load(llvm::Module &module) {', 'SourceStaticVariables.load')],
            headers[5]: [('const char *imagePath,StorageMatches storageMatches) {', 'importTypedKernelGlobals')],
            headers[6]: [('const char *imagePath, bool preserveConstantPools = false) {', 'importNativeSymbolRelocations')],
        })
        for name in headers:
            text = (ROOT/name).read_text()
            for signature, label in scopes[name]:
                assert signature in text, signature
                text = text.replace(signature, signature+' llvm::TimeTraceScope trace("'+label+'");', 1)
            if name == headers[0]:
                text = text.replace('data = btf__parse(path, nullptr);',
                    'data = [&] { llvm::TimeTraceScope trace("BTF.parse"); return btf__parse(path, nullptr); }();')
            target = output.parent/'profile'/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('#include "llvm/Support/TimeProfiler.h"\n'+text)
            replacements[name] = target
    overlay = output.parent/'reader-overlay.json'
    overlay.write_text(json.dumps(dict(version=0, **{'use-external-names': False}, roots=[
        dict(type='file', name=str(args.source_root.resolve()/name),
             **{'external-contents': str(replacements[name])}) for name in headers]))+'\n')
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
                        **{'external-contents': str(replacements[name])})
                   for base in (args.source_root.resolve(), work/'source')
                   for name in headers]))+'\n')
        subprocess.run(['ninja', '-C', str(work), '-t', 'clean',
                        'kernel-globals.so', 'types.so'], check=True)
    with toolchain.configured(source_root=args.source_root, cxx=cxx) as work:
        toolchain._build_many(['kernel-globals.so', 'types.so'], work)
        for name in ('kernel-globals.so', 'types.so'):
            (output/name).unlink(missing_ok=True)
            toolchain._install(work/'bin'/name, output/name)
    (output.parent/'build-work.txt').write_text(str(work)+'\n')
    print(output, flush=True)


if __name__ == '__main__':
    main()
