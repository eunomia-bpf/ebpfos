"""Host controls for name selection, not Linux execution evidence."""
import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import patch
from runtime.link.source_names import source_manifest, missing_source_providers, extend_source_manifest, resolve_source_manifest


class SourceNameTests(unittest.TestCase):
    def test_original_import_alias_retains_its_configured_source_unit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);build=root/'build';source=root/'source'
            for tree in [build,source]:(tree/'sub').mkdir(parents=True)
            (build/'source').symlink_to(source)
            import shlex
            def member(name,text):
                path=source/'sub'/(name+'.c');path.write_text(text)
                argv=['clang-18','-O2','-g','-emit-llvm','-c',str(path),'-o','sub/'+name+'.o']
                subprocess.run(argv,cwd=build,check=True,capture_output=True)
                (build/'sub'/('.'+name+'.o.cmd')).write_text('savedcmd_sub/'+name+'.o := '+shlex.join(argv)+'\nsource_sub/'+name+'.o := '+str(path)+'\n')
                return 'sub/'+name+'.o'
            alias=member('alias','static int helper(int x){return x+1;}extern typeof(helper) __ebpfos_native_import_helper __attribute__((alias("helper")));int root(int x){return helper(x);}')
            subprocess.run(['llvm-ar-18','rcsTP','vmlinux.a',alias],cwd=build,check=True,capture_output=True)
            names=subprocess.check_output(['llvm-nm-18','--defined-only',build/'vmlinux.a'],text=True)
            self.assertNotRegex(names,r'\bt helper\b')
            row,=source_manifest(['helper'],build,source)
            self.assertNotIn('source_error',row)
            self.assertEqual(row['source_command'],'sub/.alias.o.cmd')
            self.assertEqual(row['source_symbol'],'__ebpfos_native_import_helper')
            # A real original definition wins over the other unit's alias.
            direct=member('direct','int helper(int x){return x+3;}')
            subprocess.run(['llvm-ar-18','rcsTP','vmlinux.a',direct],cwd=build,check=True,capture_output=True)
            row,=source_manifest(['helper'],build,source)
            self.assertEqual(row['source_command'],'sub/.direct.o.cmd')
            self.assertNotIn('source_symbol',row)

    def test_restored_archive_resolves_names_without_or_with_stale_source_link(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            build, old, selected = (root / name for name in ['build', 'old', 'selected'])
            for tree in [build, old, selected]:
                (tree / 'sub').mkdir(parents=True)
            source = old / 'sub/owner.c'
            source.write_text('int member(void) { return 1; }\n')
            (selected / 'sub/owner.c').write_text('int member(void) { return 2; }\n')
            argv = ['clang-18', '-c', '-o', 'sub/owner.o', str(source)]
            subprocess.run(argv, cwd=build, check=True, capture_output=True)
            subprocess.run(['llvm-ar-18', 'rcsTP', 'vmlinux.a', 'sub/owner.o'],
                           cwd=build, check=True, capture_output=True)
            import shlex
            (build / 'sub/.owner.o.cmd').write_text(
                'savedcmd_sub/owner.o := ' + shlex.join(argv) + '\n' +
                'source_sub/owner.o := ' + str(source) + '\n')
            for anchor in [None, root / 'unrelated']:
                with self.subTest(anchor=anchor):
                    if anchor is not None:
                        anchor.mkdir()
                        (build / 'source').symlink_to(anchor)
                    rows = source_manifest(['member', 'missing'], build, selected)
                    self.assertNotIn('source_error', rows[0])
                    self.assertEqual(rows[0]['source'], str(selected / 'sub/owner.c'))
                    self.assertEqual(rows[0]['source_command'], 'sub/.owner.o.cmd')
                    self.assertEqual(rows[1]['source_error'], 'no native archive definition')
            # A frozen revision can contain a TU that has not been extracted
            # yet and was removed or renamed in the live checkout.
            (selected / 'sub/owner.c').unlink()
            rows = source_manifest(['member'], build, selected,
                                   available_sources=['sub/owner.c'])
            self.assertNotIn('source_error', rows[0])
            self.assertEqual(rows[0]['source'], str(selected / 'sub/owner.c'))
            (selected / 'sub/owner.c').write_text('/* unrelated checkout copy */')
            rows = source_manifest(['member'], build, selected, available_sources=[])
            self.assertEqual(rows[0]['source_error'], 'configured C source absent from selected tree')

    def test_manifest_move_keeps_relative_source_and_build_targets(self):
        roots=[dict(id=4,function='root',source='revised.c',
                    source_build='../native',source_command='sub/.root.o.cmd'),
               dict(id=8,function='peer',source='/already/peer.bc.gz')]
        resolved=resolve_source_manifest(roots,Path('/original/manifest'))
        self.assertEqual(resolved[0],dict(roots[0],source='/original/manifest/revised.c',
                                         source_build='/original/native'))
        self.assertEqual(resolved[1],roots[1])
        self.assertEqual(roots[0]['source_build'],'../native')

    def test_unavailable_native_calls_request_source_not_permission(self):
        def refusal(caller, callee, admitted=False):
            return dict(function=caller, verdict=dict(
                load_verification='admitted' if admitted else 'verifier_failure',
                load_verifier_message='calling kernel function '+callee+' is not allowed'))
        rows=[refusal('root','alloc'),refusal('root','alloc'),
              refusal('root','root'),refusal('root','stale',True),
              refusal('alloc','next'),refusal('foreign','unselected'),
              dict(function='root',diagnostic='calling kernel function diagnostic is not allowed')]
        self.assertEqual(missing_source_providers(['root'],rows),
                         [dict(function='alloc',callers=['root'])])

    def test_explicit_versions_and_sparse_ids_survive_provider_extension(self):
        roots=[dict(id=4,function='root',source='revised.c',source_command='sub/.root.o.cmd'),
               dict(id=19,function='peer',source='peer.bc.gz',custom={'version':2})]
        failures=[dict(function='root',verdict=dict(load_verification='verifier_failure',
            load_verifier_message='calling kernel function alloc is not allowed'))]
        provider=dict(id=1,function='alloc',source='/configured/alloc.c',source_build='/native')
        with patch('runtime.link.source_names.source_manifest',return_value=[provider.copy()]) as resolve:
            rows,requests=extend_source_manifest(roots,failures,Path('/native'),Path('/configured'))
        self.assertEqual(rows[:2],roots)
        self.assertEqual(rows[2],dict(provider,id=20,unchanged_provider=True))
        self.assertEqual(requests,[dict(function='alloc',callers=['root'])])
        self.assertEqual(roots[0]['source'],'revised.c')
        self.assertEqual(provider['id'],1)
        resolve.assert_called_once_with(['alloc'],Path('/native'),Path('/configured'))

    def test_explicit_manifest_without_new_provider_needs_no_archive_scan(self):
        roots=[dict(id=7,function='root',source='variant.c')]
        with patch('runtime.link.source_names.source_manifest') as resolve:
            self.assertEqual(extend_source_manifest(roots,[],Path('.'),Path('.')),(roots,[]))
        resolve.assert_not_called()

    def test_unavailable_other_fix_version_requests_unchanged_image_definition(self):
        roots=[dict(id=4,function='root',version='fix-a',source='root.bc.gz'),
               dict(id=19,function='helper',version='fix-b',source='other-fix.bc.gz')]
        failure=dict(id=4,function='root',provider='helper',stage='provider-selection',
                     reason='provider_version_unavailable',rc=1)
        base=dict(id=1,function='helper',source='/configured/helper.c',source_build='/native')
        with patch('runtime.link.source_names.source_manifest',return_value=[base]) as resolve:
            result,requests=extend_source_manifest(roots,[failure],Path('/native'),Path('/configured'))
        self.assertEqual(result[:2],roots)
        self.assertEqual(result[2],dict(base,id=20,unchanged_provider=True))
        self.assertEqual(requests,[dict(function='helper',callers=['root'])])
        resolve.assert_called_once_with(['helper'],Path('/native'),Path('/configured'))
        for available in [dict(base,id=20),dict(base,id=20,version='fix-a')]:
            with patch('runtime.link.source_names.source_manifest') as resolve:
                result,requests=extend_source_manifest([*roots,available],[failure],Path('/native'),Path('/configured'))
            self.assertEqual(result,[*roots,available]);self.assertEqual(requests,[])
            resolve.assert_not_called()

    def test_missing_provider_wave_is_scoped_deduplicated_and_nonrecursive(self):
        def refused(caller, callee, load='libbpf_failure'):
            return dict(function=caller, verdict=dict(load_verification=load,
                load_verifier_message="libbpf: failed to find BTF for extern '"+callee+"' [7] section: -2"))
        failures=[refused('a','helper'),refused('b','helper'),
                  refused('a','b'),refused('helper','next'),
                  refused('foreign','unselected'),refused('a','stale','admitted'),
                  dict(function='a',diagnostic="failed to find BTF for extern 'compiler_text'")]
        self.assertEqual(missing_source_providers(['a','b'],failures),
                         [dict(function='helper',callers=['a','b'])])

    def test_archive_owner_and_recipes_resolve_header_defined_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            build, old, selected = (root / name for name in ['build', 'old', 'selected'])
            for path in [build / 'sub', old / 'sub', selected / 'sub']:
                path.mkdir(parents=True)
            (build / 'source').symlink_to(old, target_is_directory=True)
            (old / 'sub/owner.c').write_text('/* old source */')
            (selected / 'sub/owner.c').write_text('/* selected source */')
            (build / 'sub/.owner.o.cmd').write_text(
                f'source_sub/owner.o := {build}/source/sub/owner.c\n')
            output = 'sub/owner.o:\nfrom_header t 0 8\nhelper t 8 8\nweak_root W 16 8\n'
            with patch('runtime.link.source_names.subprocess.check_output', return_value=output) as nm:
                rows = source_manifest(['from_header', 'missing', 'from_header', 'weak_root'], build, selected)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]['source'], str(selected / 'sub/owner.c'))
            self.assertEqual(rows[0]['source_command'], 'sub/.owner.o.cmd')
            self.assertEqual(rows[1]['source_error'], 'no native archive definition')
            self.assertNotIn('source_error', rows[2])
            self.assertEqual(nm.call_args.args[0][-1], str(build / 'vmlinux.a'))

    def test_ambiguous_missing_recipe_and_missing_selected_source_stay_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); build = root / 'build'; old = root / 'old'
            build.mkdir(); old.mkdir(); (build / 'source').symlink_to(old)
            for name in ['a', 'b']:
                (old / (name + '.c')).touch()
                (build / ('.' + name + '.o.cmd')).write_text(
                    f'source_{name}.o := {build}/source/{name}.c\n')
            output = ('a.o:\nambiguous t 0 8\nabsent_source t 8 8\n'
                      'b.o:\nambiguous t 0 8\n'
                      'no_recipe.o:\nmissing_recipe t 0 8\n')
            with patch('runtime.link.source_names.subprocess.check_output', return_value=output):
                rows = source_manifest(['ambiguous', 'missing_recipe', 'absent_source'], build, root / 'new')
            self.assertEqual([row['source_error'] for row in rows], [
                'ambiguous configured C source recipes', 'no configured C source recipe',
                'configured C source absent from selected tree'])

    def test_strong_definition_wins_without_falling_back_on_missing_recipe(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);build=root/'build';old=root/'old';selected=root/'selected'
            for path in [build,old,selected]:path.mkdir()
            (build/'source').symlink_to(old)
            for name in ['weak','strong']:
                (old/(name+'.c')).touch();(selected/(name+'.c')).touch()
                (build/('.'+name+'.o.cmd')).write_text(f'source_{name}.o := {build}/source/{name}.c\n')
            output=('weak.o:\nmember W 0 8\nmissing_recipe W 8 8\n'
                    'strong.o:\nmember T 0 8\n'
                    'unconfigured.o:\nmissing_recipe T 0 8\n')
            with patch('runtime.link.source_names.subprocess.check_output',return_value=output):
                result=source_manifest(['member','missing_recipe'],build,selected)
            self.assertEqual(result[0]['source_command'],'.strong.o.cmd')
            self.assertEqual(result[1]['source_error'],'no configured C source recipe')

    def test_empty_list_does_not_start_archive_scan(self):
        with patch('runtime.link.source_names.subprocess.check_output') as nm:
            with self.assertRaisesRegex(ValueError, 'empty function-name list'):
                source_manifest([], Path('.'), Path('.'))
            nm.assert_not_called()


def configured_archive(root, sources, headers=None):
    """Tiny real Native archive with the same saved-command layout as Kbuild."""
    import shlex
    build, source = root/'build', root/'source'
    build.mkdir();source.mkdir();(build/'source').symlink_to(source)
    for name,text in (headers or {}).items():(source/name).write_text(text)
    members=[]
    for name, text in sources.items():
        path=source/(name+'.c');path.write_text(text)
        command=['clang-18','-O1','-g','-fno-inline','-fno-pie','-c','-o',name+'.o',str(path)]
        subprocess.run(command,cwd=build,check=True,capture_output=True)
        (build/('.'+name+'.o.cmd')).write_text('savedcmd_'+name+'.o := '+shlex.join(command)+'\nsource_'+name+'.o := '+str(path)+'\n')
        members.append(name+'.o')
    subprocess.run(['llvm-ar-18','rcsTP','vmlinux.a',*members],cwd=build,check=True,capture_output=True)
    return build,source,members


def test_archive_users_include_weak_and_data_references_but_not_local_spellings(tmp_path):
    build,source,_=configured_archive(tmp_path,{
        'owner':'long live(long x){return x+7;} __attribute__((used,noinline)) static long local(long x){return x+8;}',
        'weak':'extern long live(long) __attribute__((weak)); long call(long x){return live(x);}',
        'table':'extern long live(long);struct ops {long (*call)(long);}; const struct ops methods={live};',
        'other':'extern long local(long); long unrelated(long x){return local(x);}',
    })
    rows=source_manifest(['live','local'],build,source,include_users=True)
    assert {Path(row['source']).name for row in rows[0]['source_users']}=={'weak.c','table.c'}
    assert rows[1]['source_users']==[]
    assert all('source_error' not in row for row in rows[0]['source_users'])
    # A missing recipe stays an input obligation, not an omitted caller.
    (build/'.table.o.cmd').unlink()
    rows=source_manifest(['live'],build,source,include_users=True)
    assert any(row.get('source_error')=='no configured C source recipe' for row in rows[0]['source_users'])


def test_local_identity_does_not_inherit_a_different_global_definition_users(tmp_path):
    build,source,_=configured_archive(tmp_path,{
        'local':'__attribute__((used,noinline)) static long same(long x){return x+1;}',
        'global':'long same(long x){return x+2;}',
        'caller':'extern long same(long);long call(long x){return same(x);}',
    })
    identities={'same':dict(unit=str(source/'local.c'),source_function='same')}
    row,=source_manifest(['same'],build,source,include_users=True,source_identities=identities)
    assert row['source']==str(source/'local.c') and row['source_users']==[]


def test_scoped_requests_keep_equal_static_symbols_separate(tmp_path):
    build,source,_=configured_archive(tmp_path,{
        'first':'__attribute__((used,noinline)) static long same(long x){return x+1;}',
        'second':'__attribute__((used,noinline)) static long same(long x){return x+2;}',
        'global':'long same(long x){return x+3;}',
        'caller':'extern long same(long);long call(long x){return same(x);}',
    })
    identities={name:dict(native_symbol='same',unit=str(build/'source'/(name+'.c')),
                          source_function='same') for name in ('first','second','global')}
    rows=source_manifest(identities,build,source,include_users=True,source_identities=identities)
    assert [row['source'] for row in rows]==[str(source/(name+'.c')) for name in identities]
    assert all(row['source_entry']=='same' and row['source_symbol']=='same' for row in rows)
    assert rows[0]['source_users']==rows[1]['source_users']==[]
    assert [Path(row['source']).name for row in rows[2]['source_users']]==['caller.c']
    # No unscoped choice silently replaces the missing requested owner.
    identities['absent']=dict(native_symbol='same',unit=str(source/'absent.c'),source_function='same')
    absent=source_manifest(['absent'],build,source,source_identities=identities)[0]
    assert absent['source_error']=='no configured C source recipe'
