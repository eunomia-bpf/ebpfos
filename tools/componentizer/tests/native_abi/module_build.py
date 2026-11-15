"""Build a native ABI fixture module against a persistent kernel tree."""
from pathlib import Path

from tests.toolchain import ROOT
from tools import toolchain
from tools.common import run_logged


def pahole(argument=None):
    """The pahole that matches the tree's vmlinux.

    make only warns when pahole differs from the one that built the kernel, so
    the PATH one (v1.25 here) silently wins unless it is named.
    """
    return Path(argument or toolchain.path('pahole')).resolve()


def build(tag, module, tree, out, argument=None):
    """Link the fixture into <module>/<tag>.ko and return the .ko path."""
    module, tree = Path(module), Path(tree).resolve()
    run_logged(['make', '-C', ROOT / 'kernel', 'O=' + str(tree), 'LLVM=-18',
                'M=' + str(module), '-j2', 'modules',
                # A tree that links its own vmlinux holds vmlinux.symvers and
                # never a Module.symvers, and modpost reads the latter.
                'KBUILD_EXTRA_SYMBOLS=' + str(tree / 'vmlinux.symvers'),
                # Module BTF -- the kfunc table a program resolves its externs
                # through -- is gated with `ifdef` at Makefile.modfinal:60, so
                # it has to be defined on the make line.
                'CONFIG_DEBUG_INFO_BTF_MODULES=y',
                'PAHOLE=' + str(pahole(argument))],
               out / ('module' + '.log.gz'))
    return module / tag