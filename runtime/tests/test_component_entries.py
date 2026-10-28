"""Programs are entries; actual BTF linkage accounts for internal members."""
import errno
import json
from pathlib import Path
import subprocess

import pytest
from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = dict(id='operations:rt_component_operations',
                 members=['rt_component_a', 'rt_component_b', 'rt_member_helper'],
                 entry_points=['rt_component_a', 'rt_component_b'], bindings=[], operations_tables=[])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-entries')
    library = build_library(work/'library')
    for name, flags in [('static', []), ('global', ['-DHELPER_LINKAGE=']), ('legacy', ['-DLEGACY_ROOT'])]:
        command = ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm',
                   '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                   '-I/usr/include/x86_64-linux-gnu', *flags, ROOT/'runtime/tests/component_entries.bpf.c',
                   '-c', '-o', work/(name+'.bc')]
        subprocess.run(command, check=True)
        subprocess.run(['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', work/(name+'.bc'),
                        '-o', work/(name+'.o')], check=True)
    return work, library


def test_entry_only_objects_count_actual_static_fallback(artifacts):
    work, library = artifacts
    for name, expected in [('static', 1), ('global', 0)]:
        with ComponentVersion(COMPONENT, work/(name+'.o'), library=library) as version:
            assert [p['member'] for p in version.programs()] == COMPONENT['entry_points']
            counts = version.verification()
            assert counts['members'] == 3 and counts['entry_programs'] == 2
            assert counts['static_members'] == expected
            assert counts['global_members'] == 3-expected
            assert counts['native_members'] == counts['unknown_members'] == 0
            assert not counts['cross_program_verifier_cache']
    with pytest.raises(OSError) as failure:
        ComponentVersion(COMPONENT, work/'legacy.o', library=library)
    assert failure.value.errno == errno.E2BIG


def test_command_packages_members_as_global_subprograms(artifacts, tmp_path):
    work, library = artifacts
    catalog = tmp_path/'catalog.json'
    catalog.write_text(json.dumps(dict(components=[COMPONENT])))
    result = subprocess.run(['python3', ROOT/'tools/rt.py', 'components', 'load', '--ir', work/'legacy.bc',
        '--catalog', catalog, '--component', COMPONENT['id'], '--work', tmp_path/'build',
        '--out', tmp_path/'version.o', '--prepare-only', '--library', library], capture_output=True)
    assert result.returncode == 0, result.stderr
    counts = json.loads(result.stdout)['verification']
    assert counts['entry_programs'] == 2 and counts['global_members'] == 3
    assert counts['static_members'] == counts['unknown_members'] == counts['native_members'] == 0
    with ComponentVersion(COMPONENT, tmp_path/'version.o', library=library) as version:
        assert len(version.members()) == 3 and len(version.programs()) == 2


def test_argument_annotations_survive_global_promotion(artifacts, tmp_path):
    _, library = artifacts
    source = tmp_path/'contracts.c'
    source.write_text('''
struct state { long value; };
static __attribute__((noinline)) long helper(struct state *p __attribute__((btf_decl_tag("arg:nonnull")))) { return p->value; }
long entry(struct state *p) { return helper(p); }
__attribute__((section("component/entry"))) long root(struct state *p) { return entry(p); }
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
    subprocess.run(['clang-18','-g','-O2','-target','bpf','-emit-llvm','-c',source,'-o',tmp_path/'input.bc'],check=True)
    component=dict(members=['entry','helper'],entry_points=['entry'])
    ComponentVersion.build(component,tmp_path/'input.bc',work=tmp_path/'build',out=tmp_path/'output.o')
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'build/component.bc','-o','-'],text=True)
    assert '!"btf_decl_tag", !"arg:nonnull"' in ir
    with ComponentVersion(component,tmp_path/'output.o',library=library) as version:
        assert version.verification()['global_members']==2
        assert version.verification()['static_members']==0


def test_packaging_preserves_a_native_boundary(artifacts, tmp_path):
    _, library = artifacts
    subprocess.run(['clang-18','-O2','-g','-target','bpf','-emit-llvm','-DMIXED',
        '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I/usr/include/x86_64-linux-gnu',ROOT/'runtime/tests/component_native_versions.bpf.c',
        '-c','-o',tmp_path/'input.bc'],check=True)
    component=dict(members=['rt_component_a','rt_component_b'],entry_points=['rt_component_a','rt_component_b'])
    component['entry_bindings'] = [dict(function=n,target='native_'+n) for n in component['entry_points']]
    ComponentVersion.build(component,tmp_path/'input.bc',work=tmp_path/'build',out=tmp_path/'output.o')
    with ComponentVersion(component,tmp_path/'output.o',library=library) as version:
        counts=version.verification()
        assert counts['entry_programs']==2 and counts['members']==2
        assert counts['global_members']==counts['native_members']==1
        assert counts['static_members']==0
