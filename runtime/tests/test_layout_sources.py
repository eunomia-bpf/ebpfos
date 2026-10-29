"""Configured archive intake retains every TU and cannot publish partial users."""
import copy
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

import pytest

from tests.toolchain import build as compiler_tool
from runtime.link.layout_sources import scan_archive
from runtime.link.layout_users import publication

ROOT = Path(__file__).resolve().parents[2]


def prepare_archive(work, plugin, reader, *, mapped=False):
    """Build real objects/archive and record the commands that produced them."""
    work = Path(work).resolve()
    build = work/'build'
    build.mkdir(parents=True, exist_ok=True)
    sources = ['type_user_functions.c', 'type_user_offset.c', 'type_user_host.c']
    objects, bitcode = [], []
    for number, name in enumerate(sources):
        source = ROOT/'runtime/tests'/name
        output = Path('runtime/tests')/Path(name).with_suffix('.o')
        (build/output).parent.mkdir(parents=True, exist_ok=True)
        flags = ['-fdebug-prefix-map='+str(ROOT)+'=/kernel-source'] if mapped else []
        argv = ['clang-18', '-g', '-O2', '-fno-pie', *flags, '-c', '-o', str(output), str(source)]
        (build/output.with_name('.'+output.name+'.cmd')).write_text('savedcmd := '+shlex.join(argv)+'\n')
        subprocess.run(argv, cwd=build, check=True)
        objects.append(output)
        if name != 'type_user_host.c':
            argv.insert(1, '-emit-llvm')
            destination = work/(str(number)+'.bc')
            argv[argv.index('-o')+1] = str(destination)
            subprocess.run(argv, cwd=build, check=True)
            bitcode.append(destination)
    subprocess.run(['llvm-ar-18', 'rcST', 'vmlinux.a', *objects], cwd=build, check=True)
    subprocess.run(['clang-18', '-fno-pie', '-no-pie', *objects, '-o', work/'native'], cwd=build, check=True)
    subprocess.run(['llvm-link-18', *bitcode, '-o', work/'source.bc'], check=True)
    inventory = json.loads(subprocess.check_output([reader, work/'source.bc', work/'native']))
    catalog = json.loads(subprocess.check_output([reader, work/'source.bc', work/'native', '--components']))
    retained = work/'source'
    for name in [*sources, 'type_user_layout.h']:
        target = retained/'runtime/tests'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/'runtime/tests'/name, target)
    intake = scan_archive(build, build/'vmlinux.a', ['rt_layout'], plugin=plugin,
                          source_tree=retained, out=work/'users')
    plan = publication(catalog, [intake], inventory, ['rt_layout'])
    for name, document in [('inventory', inventory), ('catalog', catalog), ('epoch-plan', plan)]:
        (work/(name+'.json')).write_text(json.dumps(document, indent=2)+'\n')
    return intake, inventory, catalog, plan


@pytest.mark.parametrize('mapped', [False, True])
def test_archive_users_cover_source_units_and_debug_prefixes(tmp_path, mapped):
    plugin = compiler_tool('migrate/layout_users.cpp', plugin=True)
    reader = compiler_tool('component_link/link_units.cpp')
    intake, inventory, catalog, plan = prepare_archive(tmp_path, plugin, reader, mapped=mapped)
    assert len(intake['units']) == 3
    assert all(unit['status']=='prepared' for unit in intake['units'])
    assert plan['targets'] == ['rt_users_add', 'rt_users_offset', 'rt_users_read']
    assert len(plan['source_users']) == 4
    # The folded offsetof is in a separate configured source unit.
    assert any(user['name']=='rt_users_offset' and user['file'].endswith('type_user_offset.c')
               for user in plan['source_users'])
    if mapped:
        assert all(user['debug_file'].startswith('/kernel-source/') for user in plan['source_users'])
    else:
        assert all(user['debug_file'].startswith(str(ROOT)+'/') for user in plan['source_users'])
    command = [sys.executable, ROOT/'tools/rt.py', 'components', 'discover-users',
               '--build', tmp_path/'build', '--archive', tmp_path/'build/vmlinux.a',
               '--source-tree', tmp_path/'source', '--type', 'rt_layout', '--plugin', plugin,
               '--work', tmp_path/'cli-users', '--out', tmp_path/'intake.json']
    subprocess.run(command, check=True)
    subprocess.run([sys.executable, ROOT/'tools/rt.py', 'components', 'plan-epoch',
                   '--catalog', tmp_path/'catalog.json', '--inventory', tmp_path/'inventory.json',
                   '--source-users', tmp_path/'intake.json', '--type', 'rt_layout',
                   '--out', tmp_path/'cli-plan.json'], check=True)
    assert json.loads((tmp_path/'cli-plan.json').read_text()) == plan


def test_failed_member_stays_in_intake_and_refuses_publication(tmp_path):
    plugin = compiler_tool('migrate/layout_users.cpp', plugin=True)
    reader = compiler_tool('component_link/link_units.cpp')
    intake, inventory, catalog, plan = prepare_archive(tmp_path, plugin, reader)
    recipe = tmp_path/'build/runtime/tests/.type_user_offset.o.cmd'
    saved = recipe.read_text()
    recipe.unlink()
    failed = scan_archive(tmp_path/'build', tmp_path/'build/vmlinux.a', ['rt_layout'],
                          plugin=plugin, out=tmp_path/'missing')
    assert failed['status']=='refused' and len(failed['units'])==3
    assert any(unit.get('reason')=='configured_source_unavailable' for unit in failed['units'])
    with pytest.raises(ValueError, match='incomplete'):
        publication(catalog, [failed], inventory, ['rt_layout'])
    # Even an accidentally promoted summary cannot hide a failed member.
    failed['status']='prepared'
    with pytest.raises(ValueError, match='incomplete'):
        publication(catalog, [failed], inventory, ['rt_layout'])
    wrong = copy.deepcopy(intake)
    wrong['types'] = ['other']
    with pytest.raises(ValueError, match='lacks changed types'):
        publication(catalog, [wrong], inventory, ['rt_layout'])
    recipe.write_text(saved)
    source = tmp_path/'source/runtime/tests/type_user_functions.c'
    source.write_text('#include "missing-layout-input.h"\n')
    failed = scan_archive(tmp_path/'build', tmp_path/'build/vmlinux.a', ['rt_layout'],
                          source_tree=tmp_path/'source', plugin=plugin, out=tmp_path/'parse-failure')
    unit = next(unit for unit in failed['units'] if unit.get('reason')=='frontend_failure')
    assert 'missing-layout-input.h' in Path(unit['log']).read_text()
    with pytest.raises(ValueError, match='incomplete'):
        publication(catalog, [failed], inventory, ['rt_layout'])


def test_assembly_archive_member_cannot_disappear_from_users(tmp_path):
    plugin = compiler_tool('migrate/layout_users.cpp', plugin=True)
    reader = compiler_tool('component_link/link_units.cpp')
    intake, inventory, catalog, _ = prepare_archive(tmp_path, plugin, reader)
    build = tmp_path/'build'
    assembly = build/'extra.S'
    assembly.write_text('.text\n.globl v_layout_asm\nv_layout_asm:\nret\n')
    argv = ['clang-18', '-c', '-o', 'extra.o', str(assembly)]
    subprocess.run(argv, cwd=build, check=True)
    (build/'.extra.o.cmd').write_text('savedcmd := '+shlex.join(argv)+'\n')
    subprocess.run(['llvm-ar-18', 'rST', 'vmlinux.a', 'extra.o'], cwd=build, check=True)
    failed = scan_archive(build, build/'vmlinux.a', ['rt_layout'], plugin=plugin, out=tmp_path/'assembly')
    assert len(failed['units'])==4 and failed['units'][-1]['status']=='refused'
    with pytest.raises(ValueError, match='incomplete'):
        publication(catalog, [failed], inventory, ['rt_layout'])


def test_source_symlinks_move_but_generated_c_stays_in_build(tmp_path):
    plugin = compiler_tool('migrate/layout_users.cpp', plugin=True)
    original, selected, build = [tmp_path/name for name in ['original', 'selected', 'build']]
    for directory in [original, selected, build]:
        directory.mkdir()
    previous = tmp_path/'previous'
    previous.symlink_to(original, target_is_directory=True)
    (build/'source').symlink_to(previous, target_is_directory=True)
    source = '#include <configured.h>\nstruct state {unsigned a,b;};unsigned f(void){return sizeof(struct state);}\n'
    for directory in [original, selected]:
        (directory/'configured.h').write_text('/* retained source include */\n')
    (original/'selected.c').write_text(source)
    (selected/'selected.c').write_text(source)
    (build/'configuration.h').write_text('#define WIDTH 5\n')
    (build/'generated.c').write_text('#include "configuration.h"\n#include <configured.h>\n'
        'struct state {unsigned a[WIDTH];};unsigned generated(void){return sizeof(struct state);}\n')
    for name, location in [('selected', previous/'selected.c'), ('generated', build/'generated.c')]:
        argv = ['clang-18', '-Isource', '-I'+str(build),
                '-fdebug-prefix-map='+str(previous)+'=/source-image',
                '-c', '-o', name+'.o', str(location)]
        subprocess.run(argv, cwd=build, check=True)
        (build/('.'+name+'.o.cmd')).write_text('savedcmd := '+shlex.join(argv)+'\n')
    subprocess.run(['llvm-ar-18', 'rcST', 'vmlinux.a', 'selected.o', 'generated.o'], cwd=build, check=True)
    unchanged = scan_archive(build, build/'vmlinux.a', ['state'], plugin=plugin, out=tmp_path/'unchanged')
    assert unchanged['units'][0]['document']['records'][0]['users'][0]['debug_file']=='/source-image/selected.c'
    # A relative source include must follow the new tree, unlike generated
    # build includes. Its old symlink no longer contains the selected header.
    (original/'configured.h').unlink()
    intake = scan_archive(build, build/'vmlinux.a', ['state'], source_tree=selected,
                          plugin=plugin, out=tmp_path/'users')
    assert intake['status']=='prepared'
    assert intake['units'][0]['source']==str(selected/'selected.c')
    user = intake['units'][0]['document']['records'][0]['users'][0]
    assert user['debug_file']=='/source-image/selected.c'
    assert intake['units'][1]['source']==str(build/'generated.c')
