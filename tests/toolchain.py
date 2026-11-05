"""Compatibility imports for retained tests; CMake builds every tool."""
from functools import cache
from pathlib import Path
import os
import shutil
from tools import toolchain

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get('EBPFOS_TEST_TOOLS', '/var/tmp/orgt-test-tools'))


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
    library = toolchain.path('libbpf')
    shutil.copytree(library.parent.parent/'uapi', WORK/'uapi', dirs_exist_ok=True)
    return library


def build(relative, *, plugin=False, companions=(), defines=()):
    # Retained lit specifications still carry source names and old options.
    libbpf()
    name = 'test-' + str(relative).removeprefix('../').removesuffix('.cpp').replace('/', '-')
    if plugin:
        name += '-plugin'
    if relative == 'plan/asm_file_batch.cpp' and plugin:
        defines = ('EBPFOS_ASM_BATCH_PLUGIN',)
    if defines:
        name += '-' + '-'.join(defines)
    return toolchain.path(name)
