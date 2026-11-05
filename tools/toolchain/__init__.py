"""Locate the tools built by the project's CMake/Ninja toolchain."""
from contextlib import contextmanager
import hashlib
import json
import os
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
               library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source=None):
    root = ROOT if source_root is None else Path(source_root).resolve()
    source = os.environ.get('LLVM_BPF_SOURCE', 'auto') if bpf_source is None else str(bpf_source)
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
        if compiler is None:
            command.append('-DCMAKE_CXX_COMPILER=clang++-18')
        if llvm is not None:
            command.append('-DLLVM_DIR=' + llvm)
        if clang_cpp is not None:
            command.append('-DCLANG_CPP_LIBRARY=' + clang_cpp)
        environment = None if compiler is None else dict(os.environ, CXX=compiler)
        # The queue's source-state is the authority for an immutable tree.
        # Mutable checkouts still recapture contents on every invocation.
        state = root.parent / 'source-state.json'
        frozen = state.is_file() and json.loads(state.read_text()).get('source') == str(root)
        captured_archive = work / 'libbpf/libbpf.a'
        same_archive = not archive or (captured_archive.is_file() and
                       captured_archive.read_bytes() == Path(archive).read_bytes())
        if not (frozen and kernel.resolve().is_relative_to(root) and
                (work / 'build.ninja').is_file() and same_archive):
            subprocess.run(command, check=True, stdout=sys.stderr, env=environment)
        yield work


def path(name, *, source_root=None, kernel_source=None, library=None,
         library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source=None):
    """Build with Ninja, then retain the result for callers already using it."""
    with configured(source_root, kernel_source, library, library_dir=library_dir,
                    cxx=cxx, llvm_config=llvm_config, clang_cpp_library=clang_cpp_library,
                    bpf_source=bpf_source) as work:
        sdk = json.loads((work / 'sdk.json').read_text())
        if name in sdk:
            return Path(sdk[name])
        subprocess.run(['cmake', '--build', str(work), '--target', name],
                       check=True, stdout=sys.stderr)
        output = work / 'libbpf/libbpf.a' if name == 'libbpf' else work / 'bin' / name
        with output.open('rb') as stream:
            identity = hashlib.file_digest(stream, 'sha256')
        if name == 'libbpf':
            for header in sorted((work / 'uapi').rglob('*.h')):
                identity.update(str(header.relative_to(work / 'uapi')).encode())
                identity.update(header.read_bytes())
        key = identity.hexdigest()
        target = Path('/workspaces/store/toolchain') / key / ('libbpf/libbpf.a' if name == 'libbpf' else name)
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
            library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source=None):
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
    parser.add_argument('--output', type=Path)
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
    if args.name:
        if args.output is None:
            print(path(args.name, **options))
        else:
            install(args.name, args.output, **options)
    else:
        with configured(**options) as work:
            subprocess.run(['cmake', '--build', str(work)], check=True)
    return 0
