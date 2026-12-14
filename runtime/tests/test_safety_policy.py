"""Safety-policy profile plumbing: flag application on the open path."""
import errno
from pathlib import Path
import subprocess

import pytest

from runtime.cli import parser
from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
KERNEL = ROOT/'kernel'
COMPONENT = dict(id='operations:test', members=['rt_component_a', 'rt_component_b'],
                 entry_points=['rt_component_a', 'rt_component_b'])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('policy-objects')
    library = build_library(work/'library', kernel_source=KERNEL)
    generated_headers = toolchain_path()
    subprocess.run(['clang-18', '-O2', '-g', '-fno-strict-overflow', '-target', 'bpf',
                    '-I'+str(KERNEL/'tools/include/uapi'), '-I'+str(KERNEL/'tools/lib'),
                    '-I'+str(generated_headers), '-I/usr/include/x86_64-linux-gnu',
                    ROOT/'runtime/tests/component_versions.bpf.c', '-c', '-o', work/'same.o'],
                   check=True)
    return work, library


def toolchain_path():
    from tools import toolchain
    return toolchain.path('libbpf', kernel_source=KERNEL).parent


def boundary_driver(work):
    driver = work/'boundary'
    subprocess.run(['clang-18', '-O2', '-static', '-pthread',
                    '-I'+str(KERNEL/'tools/include/uapi'), '-I'+str(KERNEL/'tools/lib'),
                    '-I'+str(KERNEL/'include/uapi'), ROOT/'runtime/tests/safe_boundary_check.c',
                    *(ROOT/'runtime/link'/name for name in ('entry_bpf.c', 'kernel_rule.c', 'cgroup_rule.c')),
                    toolchain_path()/'libbpf.a', '-lelf', '-lz', '-lzstd', '-o', driver], check=True)
    return driver


def test_safe_policy_is_accepted_on_the_open_path(artifacts):
    work, library = artifacts
    args = ['publish', 'example', '--scope', 'global']
    assert parser().parse_args(args+['--safe']).policy == 'safe'
    assert parser().parse_args(args+['--policy', 'safe']).policy == 'safe'
    assert parser().parse_args(args).policy == 'livepatch'
    with ComponentVersion(COMPONENT, work/'same.o', library=library, policy='safe') as version:
        assert version.programs() == [dict(member='rt_component_a', fd=-1),
                                      dict(member='rt_component_b', fd=-1)]
    assert not version.handle.value
    report = subprocess.check_output([boundary_driver(work), work/'same.o'], text=True).splitlines()
    assert 'verified -> trusted: root -> leaf' in report.pop(0)
    assert len(report) == 4
    for row, edge in zip(report, ('root -> leaf', 'leaf -> outside', 'leaf -> <indirect>',
                                  'leaf -> <tail call>')):
        assert 'verified -> unlisted: '+edge in row


def test_livepatch_policy_keeps_the_default_load(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        assert len(version.programs()) == 2
    with ComponentVersion(COMPONENT, work/'same.o', library=library, policy='livepatch') as version:
        assert len(version.programs()) == 2


def test_unknown_policy_is_refused_before_open(artifacts):
    work, library = artifacts
    with pytest.raises(ValueError):
        ComponentVersion(COMPONENT, work/'same.o', library=library, policy='trusted')


def test_set_policy_rejects_invalid_values(artifacts):
    import ctypes as C
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        setter = version.lib.rt_component_version_set_policy
        setter.restype = C.c_int
        assert setter(version.handle, 7) == -errno.EINVAL
        assert setter(version.handle, 1) == 0
        assert setter(version.handle, 0) == 0
