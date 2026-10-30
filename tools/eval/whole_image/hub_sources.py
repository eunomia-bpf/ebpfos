"""Build scoped compiler tools from committed sources using existing P9 recipes.

Only small compiler inputs are archived. Canonical IR, BTF and images remain
at their original paths. The caller owns the build/results directories and
publication; this module neither starts a whole-image run nor publishes one.
"""
import ast
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile


PREFIXES = ('tools/compiler.py', 'tools/componentizer', 'tools/componentizer/btf',
            'tools/eval', 'experiments/wk-whole-kernel', 'experiments/p-asm-files',
            'tools/kvm_guest', 'tools/kvm_guest.py', 'runtime/link', 'runtime/tests', 'tools/aot')
SOURCE_SUFFIXES = {'.c', '.cc', '.cpp', '.h', '.inc', '.def'}
SOURCE_DATA = frozenset({'tools/compiler.py'})
# These are execution/pass inputs, not inputs to compiling the host tools.
# Compiler/shared LLVM, libbpf, argv, source/header and library bytes remain.
HOST_BUILD_UNCONSUMED = frozenset({'image', 'btf', 'ir', 'source_btf',
    'source_table', 'features', 'native_set', 'preparation_native_set',
    'native-inline.bc'})


@dataclass(frozen=True)
class Snapshot:
    revision: str
    root: Path

    @property
    def runner(self):
        current = self.root / 'tools/eval/whole_image/run.py'
        return current if current.exists() else self.root / 'experiments/wk-whole-kernel/run.py'


def _git(repository, *args, input_bytes=None):
    return subprocess.check_output(['git', '-C', str(repository), *args], input=input_bytes)


def snapshot(repository, revision='HEAD', store=None):
    """Capture an exact commit, refusing to overwrite a different private tree.

    The returned runner and its sibling Python modules belong to that commit.
    A fresh controller process can import them by adding runner.parent to its
    sys.path; importing over already loaded live siblings would mix revisions.
    """
    repository = Path(repository).resolve()
    revision = _git(repository, 'rev-parse', '--verify', '--end-of-options',
                    str(revision) + '^{commit}').decode().strip()
    store = Path(store) if store is not None else repository / '.build/wk-hub-source'
    store.mkdir(parents=True, exist_ok=True)
    # Leave earlier, smaller source captures intact for active consumers.
    store = store / 'compiler-package-v2'
    store.mkdir(parents=True, exist_ok=True)
    target = store / revision
    entries = []
    tree = _git(repository, 'ls-tree', '-rz', revision, '--', *PREFIXES)
    for record in tree.split(b'\0'):
        if not record:
            continue
        metadata, name = record.split(b'\t', 1)
        name = name.decode()
        path = Path(name)
        compiler_area = name.startswith('tools/componentizer/')
        # The upstream target builder is part of the compiler. Its dispatcher,
        # command manifests, shell recipe and patches must share the captured
        # source revision instead of borrowing unfinished live build inputs.
        recipe = compiler_area and (metadata.split()[0] == b'120000' or
            path.suffix in {'.sh', '.patch', '.cmake', '.ll'} or
            path.name in {'commands.json', 'CMakeLists.txt', 'upstream-files.txt'})
        python_input = path.suffix == '.py' and (compiler_area or name.startswith(
            ('experiments/', 'tools/eval/', 'runtime/link/', 'runtime/tests/',
             'tools/aot/', 'tools/kvm_guest/')) or name == 'tools/kvm_guest.py')
        fixture = name.startswith('runtime/tests/') and path.suffix == '.ll'
        if not (name in SOURCE_DATA or path.suffix in SOURCE_SUFFIXES or
                recipe or python_input or fixture):
            continue
        if metadata.split()[0] not in (b'100644', b'100755', b'120000'):
            raise ValueError('unsupported committed compiler source kind: ' + name)
        mode, _, blob = metadata.split()
        entries.append((name, int(mode, 8), blob))
    if not entries:
        raise ValueError('commit contains no compiler source inputs')
    # Read the Git blobs directly: archive export-subst/export-ignore attributes
    # must not change committed compiler bytes or silently omit a header.
    blobs = _git(repository, 'cat-file', '--batch',
                 input_bytes=b''.join(blob + b'\n' for _, _, blob in entries))
    names = [name for name, _, _ in entries]
    def same_input(current, expected):
        if current.is_symlink() != expected.is_symlink():
            return False
        if expected.is_symlink():
            return current.readlink() == expected.readlink()
        return current.is_file() and current.read_bytes() == expected.read_bytes()
    with tempfile.TemporaryDirectory(prefix='.capture-', dir=store) as temporary:
        private = Path(temporary)
        offset = 0
        for name, mode, blob in entries:
            end = blobs.index(b'\n', offset)
            actual, kind, size = blobs[offset:end].split()
            if actual != blob or kind != b'blob':
                raise ValueError('not a committed source blob: ' + name)
            offset = end + 1
            size = int(size)
            path = private / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = blobs[offset:offset + size]
            if mode == 0o120000:
                # Preserve the source alias and its relative include layout;
                # do not follow the live worktree or duplicate its owner.
                path.symlink_to(data.decode())
            else:
                path.write_bytes(data)
                path.chmod(mode & 0o777)
            offset += size + 1
        if target.exists():
            # Do not replace a snapshot another controller may be consuming.
            for name in names:
                current = target / name
                if not same_input(current, private / name):
                    raise ValueError('existing compiler snapshot differs: ' + str(current))
        else:
            try:
                private.rename(target)
            except OSError:
                # A concurrent identical capture may have won the rename.
                if not target.is_dir():
                    raise
                for name in names:
                    current = target / name
                    if not same_input(current, private / name):
                        raise ValueError('concurrent compiler snapshot differs: ' + str(current))
    kernel = target / 'kernel'
    expected = repository / 'kernel'
    if kernel.is_symlink():
        if kernel.readlink() != expected:
            raise ValueError('compiler snapshot kernel link differs: ' + str(kernel))
    elif kernel.exists():
        raise ValueError('refusing to overwrite compiler snapshot kernel: ' + str(kernel))
    else:
        try:
            kernel.symlink_to(expected, target_is_directory=True)
        except FileExistsError:
            if not kernel.is_symlink() or kernel.readlink() != expected:
                raise
    return Snapshot(revision, target.resolve())


def assembly_passes(runner):
    """Use the frozen runner's recipe, including revisions before its hook."""
    hook = getattr(runner, 'assembly_passes', None)
    if hook is not None:
        return hook()
    # Older runners spell their actual flag in the image/assembly command.
    # Reading its AST keeps historical plugins paired with that exact recipe.
    tree = ast.parse(Path(runner.__file__).read_text())
    flags = {node.value.removeprefix('-passes=') for node in ast.walk(tree)
             if isinstance(node, ast.Constant) and isinstance(node.value, str)
             and node.value.startswith('-passes=')
             and 'ebpfos-asm-file-batch' in node.value.removeprefix('-passes=').split(',')}
    if len(flags) != 1:
        raise ValueError('frozen runner has no unique assembly pass recipe')
    return flags.pop()


def normalized_build_recipe(recipe, source_root, repository):
    """Normalize host build paths and omit only known execution-only context.

    This operates on the recipe, never the argv sent to Clang or its validation
    closure. Input labels embed absolute source paths in WK's build recipes;
    changing only argv would leave those labels cold across private snapshots.
    Only build receipts use this translation, with a path-boundary check.
    LLVM/libbpf context, unknown fields and every actual source/header/library
    hash remain; pass and verifier recipes are unchanged.
    """
    if not recipe.get('kind', '').startswith('build/'):
        return recipe
    source = str(Path(source_root).resolve())
    original = str(Path(repository).resolve())

    def path(value):
        if not isinstance(value, str):
            return value
        for marker in ('', '$INPUT:', '$OUTPUT:', '-I', '-L'):
            prefix = marker + source
            if value == prefix or value.startswith(prefix + '/'):
                return marker + original + value[len(prefix):]
        return value

    result = dict(recipe)
    result['argv'] = [path(arg) for arg in recipe.get('argv', [])]
    result['inputs'] = {path(label): digest for label, digest in recipe.get('inputs', {}).items()}
    if 'context' in recipe:
        result['context'] = {name: value for name, value in recipe['context'].items()
                             if name not in HOST_BUILD_UNCONSUMED}
    if 'environment' in recipe:
        result['environment'] = {name: path(value) for name, value in recipe['environment'].items()}
    return result


@contextmanager
def build_sources(runner, captured, repository):
    """Temporarily delegate existing build_all to this controller's snapshot.

    Use an independently imported runner/cache, never a running watcher module.
    Actual header/tool/library hashes and the existing unchanged closure stay
    intact. Cache.command is restored to its original instance/class binding.
    """
    source = captured.root
    previous = {name: getattr(runner, name) for name in ('ROOT', 'TOOLS', 'HERE')}
    cache = runner.CACHE
    original_command = cache.command if cache is not None else None
    instance_command = cache.__dict__.get('command') if cache is not None else None
    had_instance_command = cache is not None and 'command' in cache.__dict__
    try:
        runner.ROOT = source
        runner.TOOLS = source / 'tools/componentizer'
        runner.HERE = source / 'experiments/wk-whole-kernel'
        if cache is not None:
            def command(recipe, *args, **kwargs):
                if not recipe.get('kind', '').startswith('build/'):
                    return original_command(recipe, *args, **kwargs)
                from cache import key
                normalized = normalized_build_recipe(recipe, source, repository)
                legacy = dict(normalized, context=recipe.get('context', {}))
                if (legacy != normalized and cache.read(key(normalized)) is None
                        and cache.read(key(legacy)) is not None):
                    # Restore/validate actual output bytes through the existing
                    # cache command before aliasing an exact-context receipt.
                    result = original_command(legacy, *args, **kwargs)
                    saved = cache.read(key(legacy))
                    validate = kwargs.get('validate', args[7] if len(args) > 7 else None)
                    if saved is not None and (validate is None or validate()):
                        cache.put(key(normalized), *saved)
                    return result
                return original_command(normalized, *args, **kwargs)
            cache.command = command
        yield source
    finally:
        for name, value in previous.items():
            setattr(runner, name, value)
        if cache is not None:
            if had_instance_command:
                cache.command = instance_command
            else:
                cache.__dict__.pop('command', None)


def build_all(runner, captured, repository, build, run, jobs):
    """Reuse WK's tool builder; no independent compiler/build implementation."""
    with build_sources(runner, captured, repository):
        return runner.build_all(build, run, jobs)
