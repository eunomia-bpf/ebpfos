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
        runner.HERE = source / 'archive/experiments/wk-whole-kernel'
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
