"""Locate the tools built by the project's CMake/Ninja toolchain."""
from contextlib import contextmanager
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common import file_lock
HOME = Path('/workspaces/.agent-state/toolchain')
PROJECT = ROOT / 'tools/componentizer/whole_kernel/llvm_bpf'


@contextmanager
def configured(source_root=None, kernel_source=None, library=None, *,
               library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto'):
    root = ROOT if source_root is None else Path(source_root).resolve()
    source = str(bpf_source)
    kernel = root / 'kernel' if kernel_source is None else Path(kernel_source).resolve()
    archive = '' if library is None else str(Path(library).resolve())
    directory = '' if library_dir is None else str(Path(library_dir).resolve())
    compiler = None if cxx in (None, 'clang++-18') else cxx
    llvm = None if llvm_config in (None, 'llvm-config-18') else subprocess.check_output(
        [llvm_config, '--cmakedir'], text=True).strip()
    clang_cpp = None if clang_cpp_library is None else str(Path(clang_cpp_library).resolve())
    identity = str(root) + source + (str(kernel) if kernel != root / 'kernel' else '') + archive
    if any((directory, compiler, llvm, clang_cpp)):
        identity += json.dumps([directory, compiler, llvm, clang_cpp])
    work = HOME / hashlib.sha256(identity.encode()).hexdigest()[:16]
    work.mkdir(parents=True, exist_ok=True)
    with file_lock(work / 'build.lock'):
        command = ['cmake', '-S', str(PROJECT if source_root is None else
                   root / 'tools/componentizer/whole_kernel/llvm_bpf'),
                   '-B', str(work), '-G', 'Ninja', '-DCMAKE_C_COMPILER=clang-18',
                   '-DLLVM_BPF_SOURCE=' + source, '-DKERNEL_SOURCE=' + str(kernel),
                   '-DINPUT_LIBBPF_ARCHIVE=' + archive, '-DINPUT_LIBBPF_DIRECTORY=' + directory,
                   '-DCMAKE_SUPPRESS_REGENERATION=ON']
        command.append('-DCMAKE_CXX_COMPILER=' + (compiler or 'clang++-18'))
        if llvm is not None:
            command.append('-DLLVM_DIR=' + llvm)
        if clang_cpp is not None:
            command.append('-DCLANG_CPP_LIBRARY=' + clang_cpp)
        # The queue's source-state is the authority for an immutable tree.
        # Mutable checkouts still recapture contents on every invocation.
        state = root.parent / 'source-state.json'
        frozen = state.is_file() and json.loads(state.read_text()).get('source') == str(root)
        captured_archive = work / 'libbpf/libbpf.a'
        same_archive = not archive or (captured_archive.is_file() and
                       captured_archive.read_bytes() == Path(archive).read_bytes())
        if not (frozen and kernel.resolve().is_relative_to(root) and
                (work / 'build.ninja').is_file() and same_archive):
            subprocess.run(command, check=True, stdout=sys.stderr)
        yield work


def key(source_root=None, kernel_source=None, **flags):
    """Campaign identity: tool sources and recipes, independent of Git or location."""
    root = ROOT if source_root is None else Path(source_root).resolve()
    kernel = root/'kernel' if kernel_source is None else Path(kernel_source).resolve()
    identity = hashlib.sha256()
    suffixes = {'.c', '.cc', '.cpp', '.h', '.hpp', '.inc', '.def', '.td',
                '.cmake', '.patch', '.awk'}
    def sources(base):
        if (base/'.git').exists():
            return [base/name for name in subprocess.check_output(
                ['git', '-C', str(base), 'ls-files', '-z']).decode().split(chr(0)) if name]
        return sorted((path for path in base.rglob('*') if path.is_file()),
                      key=lambda path: path.relative_to(base).as_posix())
    recipes = ''.join(path.read_text() for path in (root/'tools/toolchain').glob('*.cmake'))
    experiment_sources = set(re.findall(r'experiments/[^\s\";)]+\.(?:cpp|c|h)', recipes))
    for base, label in ((root, ''), (kernel, 'kernel/')):
        for path in sources(base):
            relative = path.relative_to(base).as_posix()
            if base == root:
                selected = relative.startswith(('tools/', 'runtime/', 'tests/')) or relative in experiment_sources
            else:
                selected = relative.startswith(('tools/', 'include/uapi/')) or relative in (
                    'scripts/unifdef.c', 'scripts/headers_install.sh')
            recipe = path.name == 'CMakeLists.txt' or path.name.startswith('Makefile')
            recipe |= relative.endswith('llvm_bpf/upstream-files.txt')
            if selected and (path.suffix in suffixes or recipe) and path.is_file():
                identity.update((label+relative).encode()+bytes([0]))
                with path.open('rb') as stream:
                    identity.update(hashlib.file_digest(stream, 'sha256').digest())
    flags = {name:value for name,value in flags.items()
             if value is not None and not (name == 'bpf_source' and value == 'auto')}
    normalized = json.dumps(flags, sort_keys=True, default=str).replace(str(kernel), '$KERNEL').replace(str(root), '$SOURCE')
    identity.update(normalized.encode())
    identity.update(subprocess.check_output(['llvm-config-18', '--version']))
    return identity.hexdigest()


def _tool_key(name, root, work):
    from tools.eval.whole_image.cache import Cache, key as content_key
    from tools.toolchain.source_keys import SourceKeys
    cache = Cache('/workspaces/store/source-units', work)
    sources = SourceKeys(root, cache, work)
    if name == 'libbpf':
        kernel = Path(next(line.split('=', 1)[1] for line in
            (work/'CMakeCache.txt').read_text().splitlines() if line.startswith('KERNEL_SOURCE:')))
        files = {}
        for directory in ('tools/lib/bpf', 'tools/include', 'include/uapi'):
            for path in sorted((kernel/directory).rglob('*')):
                if path.is_file() and path.suffix in ('.c', '.h'):
                    files[str(path.relative_to(kernel))] = sources.tokens(path)
        descriptor = dict(source=files, flags=['make', '-fPIC'], llvm=sources.version)
    elif name == 'pahole':
        recipe = (Path(root)/'tools/toolchain/targets.cmake').read_text()
        recipe = recipe[recipe.index('include(ExternalProject)'):recipe.index('file(READ', recipe.index('EXCLUDE_FROM_ALL TRUE)'))]
        patches = {path.name:path.read_text() for path in
            (Path(root)/'tools/componentizer/native_set').glob('pahole-*.patch')}
        descriptor = dict(recipe=recipe, patches=patches, llvm=sources.version)
    else:
        descriptor = sources.tool(name)
    return content_key(descriptor)


def path(name, *, source_root=None, kernel_source=None, library=None,
         library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto'):
    """Build with Ninja, then retain the result for callers already using it."""
    with configured(source_root, kernel_source, library, library_dir=library_dir,
                    cxx=cxx, llvm_config=llvm_config, clang_cpp_library=clang_cpp_library,
                    bpf_source=bpf_source) as work:
        sdk = json.loads((work / 'sdk.json').read_text())
        if name in sdk:
            return Path(sdk[name])
        root = ROOT if source_root is None else Path(source_root).resolve()
        return _shared_path(name, root, work)


def _shared_path(name, root, work):
    source_key = _tool_key(name, root, work)
    target = Path('/workspaces/store/toolchain') / source_key / ('libbpf/libbpf.a' if name == 'libbpf' else name)
    target.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(target.parent / (name.replace('/', '_')+'.lock')):
        return _build(name, work, target)


def _build(name, work, target):
    if target.exists():
        return target
    subprocess.run(['cmake', '--build', str(work), '--target', name],
                   check=True, stdout=sys.stderr)
    output = work / 'libbpf/libbpf.a' if name == 'libbpf' else work / 'bin' / name
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        if name == 'libbpf':
            shutil.copytree(work / 'uapi', target.parent.parent / 'uapi', dirs_exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            shutil.copy2(output, temporary)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    return target

def install(name, output, *, source_root=None, kernel_source=None, library=None,
            library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto'):
    """Retain the old named output without overwriting a borrowed inode."""
    binary = path(name, source_root=source_root, kernel_source=kernel_source, library=library,
                  library_dir=library_dir, cxx=cxx, llvm_config=llvm_config,
                  clang_cpp_library=clang_cpp_library, bpf_source=bpf_source)
    output = Path(output)
    if output.exists() and output.read_bytes() == binary.read_bytes():
        return False
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copy2(binary, temporary)
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def main(arguments=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', nargs='?')
    parser.add_argument('--target', action='append', default=[], help='build selected targets together under the shared configuration lock')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--print-key', action='store_true', help='print the sources/flags campaign key without building')
    parser.add_argument('--kernel-source', type=Path)
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--bpf-source', default=os.environ.get('LLVM_BPF_SOURCE', 'auto'))
    parser.add_argument('--library', type=Path)
    parser.add_argument('--library-dir', type=Path)
    parser.add_argument('--cxx')
    parser.add_argument('--llvm-config')
    parser.add_argument('--clang-cpp-library', type=Path)
    args = parser.parse_args(arguments)
    options = dict(source_root=args.source_root, kernel_source=args.kernel_source,
                   library=args.library, library_dir=args.library_dir, cxx=args.cxx,
                   llvm_config=args.llvm_config, clang_cpp_library=args.clang_cpp_library,
                   bpf_source=args.bpf_source)
    if args.print_key:
        print(key(**options))
    elif args.name:
        if args.output is None:
            print(path(args.name, **options))
        else:
            install(args.name, args.output, **options)
    else:
        with configured(**options) as work:
            if args.target:
                names = sorted(set(args.target))
            else:
                query = subprocess.check_output(['ninja', '-C', str(work), '-t', 'query', 'toolchain'], text=True)
                names = sorted({line.strip()[4:] for line in query.splitlines()
                                if line.strip().startswith('bin/')} | {'pahole'})
            for name in names:
                _shared_path(name, args.source_root or ROOT, work)
    return 0
