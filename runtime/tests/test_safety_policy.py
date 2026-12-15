"""Safety-policy profile plumbing: flag application on the open path."""
import errno
import json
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
                    ROOT/'tools/componentizer/idioms/field_authority.c',
                    ROOT/'tools/componentizer/idioms/field_authority_load.c',
                    toolchain_path()/'libbpf.a', '-lelf', '-lz', '-lzstd', '-o', driver], check=True)
    return driver


def test_safe_policy_is_accepted_on_the_open_path(artifacts):
    work, library = artifacts
    args = ['publish', 'example', '--scope', 'global']
    assert parser().parse_args(args+['--policy', 'safe']).policy == 'safe'
    assert parser().parse_args(args).policy == 'livepatch'
    with ComponentVersion(COMPONENT, work/'same.o', library=library, policy='safe') as version:
        assert version.programs() == [dict(member='rt_component_a', fd=-1),
                                      dict(member='rt_component_b', fd=-1)]
    assert not version.handle.value
    report = subprocess.check_output([boundary_driver(work), work/'same.o'], text=True).splitlines()
    assert 'verified -> trusted: root -> leaf' in report.pop(0)
    assert len(report) == 2
    for row, edge in zip(report, ('root -> leaf', 'leaf -> leaf')):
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


def test_contract_compile_failure_is_recorded(tmp_path, tmp_path_factory, pytestconfig, monkeypatch):
    from runtime.tests.fixtures.safety_policy import build_contract_objects

    monkeypatch.setattr(pytestconfig.option, 'guest_results', tmp_path)
    source = 'missing-contract-fixture.bpf.c'
    with pytest.raises(AssertionError):
        build_contract_objects(tmp_path_factory, pytestconfig, 'failed', source, {'missing': ([], None)})
    record, = json.loads((tmp_path/'failed/objects.json').read_text())
    assert record['rc'] != 0 and source in record['stderr']
    assert str(ROOT/'runtime/tests'/source) in record['argv']


def test_policy_fixture_controls(tmp_path):
    """Verify the control pairs survive optimization before guest admission."""
    from runtime.tests.fixtures.safety_policy import build_fixtures, read_tag
    from runtime.tests.test_safety_policy_kvm import CASES, REGRESSIONS
    from tools.aot.elf import ELF

    files, _ = build_fixtures(tmp_path, lambda argv: subprocess.run(argv, check=True),
                              CASES | REGRESSIONS)

    def sections(name):
        obj = ELF(files[name+'.o'], machine=247)
        return {section.name: section.data for section in obj.sections}

    read = sections('readonly_load')
    denied = sections('readonly_store')
    writable = sections('writable_store')
    assert read['syscall'] == denied['syscall'] == writable['syscall']
    assert read['syscall'][::8].count(0x85) == 1
    assert denied['.text'] == writable['.text']
    assert 0x79 in read['.text'][::8] and 0x7b not in read['.text'][::8]
    assert 0x7b in denied['.text'][::8]
    for obj, readonly in ((read, True), (denied, True), (writable, False)):
        assert b'arg:nonnull\0' in obj['.BTF']
        assert (b'arg:readonly\0' in obj['.BTF']) == readonly

    tagged = sections('b1_wrapper_tagged')
    untagged = sections('b1_wrapper_untagged')
    assert tagged['.text'] and tagged['.text'] == untagged['.text']
    assert tagged['kprobe/finish_task_switch'] == untagged['kprobe/finish_task_switch']
    assert b'fn:sleepable\0' in tagged['.BTF']
    assert b'fn:sleepable\0' not in untagged['.BTF']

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

    allowed = sections('b3_allowlisted_write')
    other = sections('b3_wrong_field')
    plain = sections('b3_plain_write')
    for obj, field in [(allowed, b'pid'), (other, b'tgid'), (plain, None)]:
        assert obj['kprobe/finish_task_switch'] == plain['kprobe/finish_task_switch']
        for member in (b'pid', b'tgid'):
            tag = b'component.write/init_task/' + member + b'\0'
            assert (tag in obj['.BTF']) == (field == member)

    pair = sections('b2_pair')
    native = sections('native_record')
    assert pair['syscall'] == native['syscall']
    assert '.bpf.native' not in pair and native['.bpf.native']

    bare, annotated = sections('parent_read'), sections('parent_read_tagged')
    hook = 'kprobe/finish_task_switch'
    assert bare[hook] == annotated[hook]
    assert b'source:unchecked:' not in bare['.BTF']
    tag = read_tag(files['parent_read_tagged.o'], hook)
    assert tag.encode() + b'\0' in annotated['.BTF'], tag

    for prefix in ('optional', 'task'):
        plain = sections(prefix)
        for suffix in ('', '_claimed', '_tagged', '_checked'):
            name = prefix + suffix
            obj = sections(name)
            assert obj[hook] == plain[hook], name
            for tag in (b'arg:trusted\0', b'arg:nullable\0'):
                assert (tag in obj['.BTF']) == (prefix == 'task'), name
            assert (b'caller-validated\0' in obj['.BTF']) == (suffix == '_claimed'), name
            assert (b'source:unchecked:' in obj['.BTF']) == (suffix == '_tagged'), name
            if suffix == '_tagged':
                tag = read_tag(files[name+'.o'], '.text')
                assert tag.encode() + b'\0' in obj['.BTF'], name
            if suffix != '_checked':
                assert obj['.text'] == plain['.text'], name
            ops = obj['.text'][::8]
            assert ops.count(0x61) == 1, name
            assert any(op in (0x15, 0x55) for op in ops) == (suffix == '_checked'), name

    provider = sections('indirect_provider')['syscall']
    assert provider == sections('indirect_wrong_hook')['kprobe/finish_task_switch']
    # BPF_JMP | BPF_CALL | BPF_X in the opcode byte of each instruction.
    assert provider[::8].count(0x8d) == 1
    assert sections('indirect_pair')['syscall'][::8].count(0x8d) == 2
    assert sections('indirect_sleep')['kprobe/finish_task_switch'][::8].count(0x8d) == 1
