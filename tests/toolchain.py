"""Compatibility imports for retained tests; CMake builds every tool."""
from functools import cache
from pathlib import Path
from tools import toolchain

ROOT = Path(__file__).resolve().parents[1]


def kernel_build(runtime_tree=None):
    if runtime_tree is not None:
        return Path(runtime_tree).resolve() / 'build'
    return ROOT / '.build/kernel-x86_64'


def pahole():
    """Keep the host tests' existing encoder fallback without process state."""
    candidate = Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole')
    return candidate if candidate.exists() else Path('/usr/bin/pahole')


def kernel_headers(directory, *headers):
    """Expose selected internal headers beside a host harness's UAPI includes.

    Link the actual kernel headers without adding the full internal include
    tree, whose linux/bpf.h requires a configured kernel compilation.
    """
    directory = Path(directory)
    for name in headers:
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(ROOT / 'kernel/include' / name)
    return directory



@cache
def libbpf():
    return toolchain.path('libbpf')


def build(relative, *, plugin=False, companions=(), defines=(), directory=None):
    # Retained lit specifications still carry source names and old options.
    libbpf()
    name = 'test-' + str(relative).removeprefix('../').removesuffix('.cpp').replace('/', '-')
    if plugin:
        name += '-plugin'
    if relative == 'plan/asm_file_batch.cpp' and plugin:
        defines = ('EBPFOS_ASM_BATCH_PLUGIN',)
    if defines:
        name += '-' + '-'.join(defines)
    if directory is None:
        return toolchain.path(name)
    # Parallel cases can relink the shared target between two invocations.
    output = directory / name
    toolchain.install(name, output)
    return output
