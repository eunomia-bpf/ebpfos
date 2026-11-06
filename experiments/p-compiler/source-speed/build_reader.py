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
    parser.add_argument('--controls', action='store_true', help='run existing BTF/storage host controls')
    parser.add_argument('--candidate', action='store_true', help='apply the committed BTF candidate overlay')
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
    if args.candidate:
        candidate = output.parent/'candidate'
        patch = Path(__file__).with_name('btf.patch')
        headers = [line[6:] for line in patch.read_text().splitlines() if line.startswith('--- a/')]
        for name in headers:
            target=candidate/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/name,target)
            replacements[name]=target
        subprocess.run(['patch','--batch','-s','-p1','-d',str(candidate),'-i',str(patch)],check=True)
    if args.profile:
        headers += ['tools/componentizer/native_set/source_static_functions.h',
                    'tools/componentizer/native_set/source_static_variables.h',
                    'tools/componentizer/native_set/typed_kernel_globals.h',
                    'tools/componentizer/native_set/native_symbol_relocations.h',
                    'tools/componentizer/btf/btf_debug_types.h',
                    'tools/componentizer/btf_type_pass.cpp']
        headers = list(dict.fromkeys(headers))
        for name in headers: replacements.setdefault(name, ROOT/name)
        scopes = {
            'tools/componentizer/btf_image.h': [
                ('explicit BTF(const char *path) {', 'BTF.constructor'),
            ],
            'tools/componentizer/btf_image_types.h': [
                ('layout(dl) {', 'ImageTypes.constructor'),
                ('unsigned abiAlignment(unsigned id) {', 'ImageTypes.abiAlignment'),
                ('unsigned fromDebug(DIType *type) {', 'ImageTypes.fromDebug'),
            ],
            'tools/componentizer/native_set/static_data_identity.h': [
                ('explicit StaticDataIdentities(const char *path) {', 'StaticDataIdentities.constructor'),
            ],
        }
        scopes.update({
            'tools/componentizer/btf/btf_debug_types.h': [('DIType *get(unsigned id) {', 'DebugTypes.get')],
            'tools/componentizer/native_set/source_static_functions.h': [('inline unsigned bindSourceStaticFunctions(llvm::Module &module,const char *image) {', 'SourceStaticFunctions')],
            'tools/componentizer/native_set/source_static_variables.h': [('void load(llvm::Module &module) {', 'SourceStaticVariables.load')],
            'tools/componentizer/native_set/typed_kernel_globals.h': [('const char *imagePath,StorageMatches storageMatches) {', 'importTypedKernelGlobals')],
            'tools/componentizer/native_set/native_symbol_relocations.h': [('const char *imagePath, bool preserveConstantPools = false) {', 'importNativeSymbolRelocations')],
        })
        for name in headers:
            text = replacements[name].read_text()
            for signature, label in scopes.get(name, []):
                assert signature in text, signature
                text = text.replace(signature, signature+' llvm::TimeTraceScope trace("'+label+'");', 1)
            if name == 'tools/componentizer/btf_type_pass.cpp':
                start=text.index('struct TypeRecovery :')
                stop=text.index('// Without an argument contract',start)
                body=text[start:stop]
                boundaries=[
                    ('    unsigned restoredNativeCalls=', 'early'),
                    ('    component_link::inlineNativeReadonlyBodies(module,true,&types);', 'inline'),
                    ('    unsigned stockReads=', 'stock'),
                    ('    unsigned globalIdentities=', 'global-identities'),
                    ('    unsigned representationReaders=', 'representations'),
                    ('    unsigned scalarObjectWriters=', 'writers'),
                    ('    auto storeRoots=', 'store-roots'),
                    ('    unsigned bulkStoreWidths=', 'bulk'),
                    ('    unsigned fieldStoreWidths=', 'widths'),
                    ('    unsigned globalReads=', 'global-reads'),
                    ('    unsigned initializerWitnesses=', 'witnesses'),
                    ('    auto &context=module.getContext();DIBuilder debug(module,true);', 'descriptions'),
                    ('    for (Function &function:module) {', 'functions'),
                    ('    // Finish retained parameter nodes before annotating ordinary BPF calls.', 'trusted'),
                    ('    unsigned objectParameters=0;', 'objects'),
                    ('    unsigned pointerDifferences=', 'operations'),
                    ('    unsigned unused=0,callTypes=', 'calls'),
                    ('    globalReads+=', 'globals'),
                ]
                for marker,label in boundaries:
                    assert marker in body,marker
                    timer=('    std::optional<llvm::TimeTraceScope> phase;'+chr(10) if label=='early' else '')
                    timer+='    phase.reset();phase.emplace("TypeRecovery.'+label+'");'+chr(10)
                    body=body.replace(marker,timer+marker,1)
                text=text[:start]+body+text[stop:]
            if name == 'tools/componentizer/btf/btf_debug_types.h':
                text = text.replace('invalidGraph(id,seen)',
                    '[&] { llvm::TimeTraceScope trace("DebugTypes.invalidGraph"); return invalidGraph(id,seen); }()')
            if name == 'tools/componentizer/btf_image.h':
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
        if not args.controls:
            subprocess.run(['ninja', '-C', str(work), '-t', 'clean',
                            'kernel-globals.so', 'types.so', 'subprograms.so'], check=True)
    names = ['kernel-globals.so', 'types.so'] + (['subprograms.so'] if args.candidate else [])
    controls = ['native_set/test_global_identities.cpp', 'component_link/test_native_entry_pointees.cpp',
                'native_set/append_static_vars.cpp', 'native_set/test_encoded_storage.cpp',
                'native_set/typed_kernel_globals.cpp', 'idioms/test_container_vocabulary.cpp']
    if args.controls:
        names = ['test-'+p.removesuffix('.cpp').replace('/', '-') for p in controls]
        os.environ['CMAKE_BUILD_PARALLEL_LEVEL']='2'
    with toolchain.configured(source_root=args.source_root, cxx=cxx) as work:
        toolchain._build_many(names, work)
        for name in names:
            (output/name).unlink(missing_ok=True)
            toolchain._install(work/'bin'/name, output/name)
    (output.parent/'build-work.txt').write_text(str(work)+'\n')
    if args.controls:
        from unittest.mock import patch
        import runpy
        artifacts = {p: output/name for p,name in zip(controls,names)}
        fixture = output.parent/'fixtures'
        fixture.mkdir(exist_ok=True)
        for p in controls[:2]:
            subprocess.run([str(artifacts[p]),str(fixture)],check=True)
        module = runpy.run_path(str(ROOT/'tools/componentizer/native_set/test_native_memory_contracts.py'))
        with patch('tests.toolchain.build', side_effect=lambda source, **kw: artifacts[source]):
            module['test_scalar_fragment_read_contract'](fixture)
        print('BTF/storage existing host controls passed',flush=True)
    print(output, flush=True)


if __name__ == '__main__':
    main()
