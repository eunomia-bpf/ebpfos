"""Compatibility adapters for compiler consumers of the shared source snapshots."""
import ast
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import subprocess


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



def snapshot(repository, revision='HEAD', store=None):
    """Compatibility result shape over the one queued source exporter."""
    from tools.eval.whole_image.rebuild_snapshot import snapshot as capture
    revision = subprocess.check_output(
        ['git', '-C', str(repository), 'rev-parse', revision], text=True).strip()
    source, _ = capture(repository, revision,
        Path('/workspaces/store/snapshots')/revision)
    return Snapshot(revision, source)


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
def build_sources(runner, captured, repository, *, library=None):
    """Temporarily delegate existing build_all to this controller's snapshot.

    Use an independently imported runner, never a running watcher module.
    An explicit archive binds the legacy runner's existing getter for this
    build and restores it on exit; it does not change the shared CMake ABI.
    """
    source = captured.root
    previous = {name: getattr(runner, name) for name in ('ROOT', 'TOOLS', 'HERE')}
    if library is not None:
        previous['libbpf_archive'] = runner.libbpf_archive
    try:
        runner.ROOT = source
        runner.TOOLS = source / 'tools/componentizer'
        runner.HERE = source / 'archive/experiments/wk-whole-kernel'
        if library is not None:
            selected = Path(library).resolve()
            runner.libbpf_archive = lambda: selected
        yield source
    finally:
        for name, value in previous.items():
            setattr(runner, name, value)


def build_all(runner, captured, repository, build, run, jobs, *, library=None):
    """Reuse WK's tool builder; no independent compiler/build implementation."""
    with build_sources(runner, captured, repository, library=library):
        return runner.build_all(build, run, jobs)
