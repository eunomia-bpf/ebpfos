"""Locate the tools built by the project's CMake/Ninja toolchain."""
from contextlib import contextmanager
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
# Resolve a retained local build alias before passing its path to CMake.
# A fresh checkout builds in its own ignored output directory.
HOME = (ROOT/'.build/toolchain').resolve()
PROJECT = ROOT / 'tools/componentizer/whole_kernel/llvm_bpf'
CCACHE = shutil.which('ccache')


def _environment(jobs=None):
    """ccache keeps compiled objects across build folders; Ninja decides what to rebuild."""
    environment = dict(os.environ)
    if jobs is not None:
        environment['CMAKE_BUILD_PARALLEL_LEVEL'] = str(jobs)
    if CCACHE:
        environment.update(CCACHE_DIR='/workspaces/store/ccache', CCACHE_BASEDIR='/workspaces',
                           CCACHE_NOHASHDIR='1', CCACHE_MAXSIZE='20G')
    return environment


@contextmanager
def configured(source_root=None, kernel_source=None, library=None, *,
               library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto',
               jobs=None):
    root = ROOT if source_root is None else Path(source_root).resolve()
    source = str(bpf_source)
    kernel = root / 'kernel' if kernel_source is None else Path(kernel_source).resolve()
    archive = '' if library is None else str(Path(library).resolve())
    directory = '' if library_dir is None else str(Path(library_dir).resolve())
    compiler = None if cxx in (None, 'clang++-18') else cxx
    llvm = None if llvm_config in (None, 'llvm-config-18') else subprocess.check_output(
        [llvm_config, '--cmakedir'], text=True).strip()
    clang_cpp = None if clang_cpp_library is None else str(Path(clang_cpp_library).resolve())
    work = HOME / 'llvm-bpf'
    work.mkdir(parents=True, exist_ok=True)
    with file_lock(work / 'build.lock'):
        command = ['cmake', '-S', str(PROJECT if source_root is None else
                   root / 'tools/componentizer/whole_kernel/llvm_bpf'),
                   '-B', str(work), '-G', 'Ninja', '-DCMAKE_C_COMPILER=clang-18',
                   '-DLLVM_BPF_SOURCE=' + source, '-DKERNEL_SOURCE=' + str(kernel),
                   '-DINPUT_LIBBPF_ARCHIVE=' + archive, '-DINPUT_LIBBPF_DIRECTORY=' + directory,
                   '-DCMAKE_SUPPRESS_REGENERATION=ON']
        command += ['-DCMAKE_C_COMPILER_LAUNCHER=' + (CCACHE or ''),
                    '-DCMAKE_CXX_COMPILER_LAUNCHER=' + (CCACHE or '')]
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
            subprocess.run(command, check=True, stdout=sys.stderr, env=_environment(jobs))
        yield work


@contextmanager
def _built_target(name, *, jobs=None, **options):
    """Keep the selected build locked until the caller finishes staging it."""
    parallel = dict(jobs=jobs) if jobs is not None else {}
    with configured(**options, **parallel) as work:
        sdk = json.loads((work / 'sdk.json').read_text())
        yield Path(sdk[name]) if name in sdk else _build(name, work, **parallel)


def path(name, *, source_root=None, kernel_source=None, library=None,
         library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto',
         jobs=None):
    """Return the shared path. Use install to retain this build across rebuilds."""
    with _built_target(name, source_root=source_root, kernel_source=kernel_source, library=library,
                       library_dir=library_dir, cxx=cxx, llvm_config=llvm_config,
                       clang_cpp_library=clang_cpp_library, bpf_source=bpf_source, jobs=jobs) as binary:
        return binary


def _build(name, work, *, jobs=None):
    """Ninja rebuilds the target only when its inputs changed. configured() holds the folder's lock."""
    _build_many([name], work, **(dict(jobs=jobs) if jobs is not None else {}))
    return work / 'libbpf/libbpf.a' if name == 'libbpf' else work / 'bin' / name

def _build_many(names, work, *, jobs=None):
    """One Ninja invocation, so independent targets compile in parallel."""
    subprocess.run(['cmake', '--build', str(work), '--target', *names],
                   check=True, stdout=sys.stderr, env=_environment(jobs))


def install(name, output, *, source_root=None, kernel_source=None, library=None,
            library_dir=None, cxx=None, llvm_config=None, clang_cpp_library=None, bpf_source='auto',
            jobs=None):
    """Retain the old named output without overwriting a borrowed inode."""
    with _built_target(name, source_root=source_root, kernel_source=kernel_source, library=library,
                       library_dir=library_dir, cxx=cxx, llvm_config=llvm_config,
                       clang_cpp_library=clang_cpp_library, bpf_source=bpf_source, jobs=jobs) as binary:
        return _install(binary, output)


def _install(binary, output):
    output = Path(output)
    if output.exists() and output.read_bytes() == binary.read_bytes():
        return False
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
    # A failed copy keeps its partial output for diagnosis. Successful atomic
    # replacement consumes the temporary path without deleting build output.
    shutil.copy2(binary, temporary)
    # Changed bytes take the install time, so make sees a newer tool
    # than the outputs it made before (audit 2026-11-07 F31).
    os.utime(temporary)
    os.replace(temporary, output)
    return True


def main(arguments=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', nargs='?')
    parser.add_argument('--target', action='append', default=[], help='build selected targets together under the shared configuration lock')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--kernel-source', type=Path)
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--bpf-source', default='auto')
    parser.add_argument('--library', type=Path)
    parser.add_argument('--library-dir', type=Path)
    parser.add_argument('--cxx')
    parser.add_argument('--llvm-config')
    parser.add_argument('--clang-cpp-library', type=Path)
    parser.add_argument('--jobs', type=int, help='CMake workers; omitted retains the inherited/default choice')
    args = parser.parse_args(arguments)
    options = dict(source_root=args.source_root, kernel_source=args.kernel_source,
                   library=args.library, library_dir=args.library_dir, cxx=args.cxx,
                   llvm_config=args.llvm_config, clang_cpp_library=args.clang_cpp_library,
                   bpf_source=args.bpf_source)
    parallel = dict(jobs=args.jobs) if args.jobs is not None else {}
    options.update(parallel)
    if args.name:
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
            _build_many(names, work, **parallel)
            if args.output is not None:
                args.output.mkdir(parents=True, exist_ok=True)
                for name in names:
                    binary = work/'libbpf/libbpf.a' if name == 'libbpf' else work/'bin'/name
                    _install(binary, args.output/name)
    return 0
