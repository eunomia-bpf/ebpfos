"""Safety-policy profile plumbing: flag application on the open path."""
import errno
from pathlib import Path
import subprocess

import pytest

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


def test_safe_policy_is_accepted_on_the_open_path(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library, policy='safe') as version:
        assert version.programs() == [dict(member='rt_component_a', fd=-1),
                                      dict(member='rt_component_b', fd=-1)]
    assert not version.handle.value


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


def test_policy_fixture_controls(tmp_path):
    """Verify the control pairs survive optimization before guest admission."""
    from runtime.tests.fixtures.safety_policy import build_fixtures
    from runtime.tests.test_safety_policy_kvm import CASES, REGRESSIONS
    from tools.aot.elf import ELF

    files, _ = build_fixtures(tmp_path, lambda argv: subprocess.run(argv, check=True),
                              CASES | REGRESSIONS)

    def sections(name):
        obj = ELF(files[name+'.o'], machine=247)
        return {section.name: section.data for section in obj.sections}

    tagged = sections('b1_wrapper_tagged')
    untagged = sections('b1_wrapper_untagged')
    assert tagged['.text'] and tagged['.text'] == untagged['.text']
    assert tagged['kprobe/finish_task_switch'] == untagged['kprobe/finish_task_switch']
    assert b'fn:sleepable\0' in tagged['.BTF']
    assert b'fn:sleepable\0' not in untagged['.BTF']

    allowed = sections('b3_allowlisted_write')
    other = sections('b3_wrong_field')
    assert allowed['kprobe/finish_task_switch'] == other['kprobe/finish_task_switch']
    assert b'component.write/init_task/pid\0' in allowed['.BTF']
    assert b'component.write/init_task/tgid\0' in other['.BTF']

    pair = sections('b2_pair')
    native = sections('native_record')
    assert pair['syscall'] == native['syscall']
    assert '.bpf.native' not in pair and native['.bpf.native']

    color = sections('node_color')
    parent = sections('parent_color')
    claimed = sections('parent_color_tagged')
    entry = 'component.s/node_color'
    assert parent[entry] == claimed[entry]
    assert b'caller-validated\0' not in parent['.BTF']
    assert b'caller-validated\0' in claimed['.BTF']
    for obj, loads in ((color, 1), (parent, 2)):
        assert b'__rb_parent_color\0' in obj['.BTF']
        assert obj[entry][::8].count(0x79) == loads
