import unittest
from unittest.mock import patch
import tempfile
import gzip,json,hashlib
from types import SimpleNamespace
from function_selection import select, extraction_ranges, restore_prepared, compile_native_selection
from rebuild_snapshot import rewrite
from pathlib import Path

class Selection(unittest.TestCase):
    def test_source_snapshot_retains_build_assets_and_repairs_an_old_complete_cache(self):
        from tools.eval.whole_image import rebuild_snapshot as snapshot
        import io, subprocess, tarfile, sys
        root=Path(__file__).resolve().parents[3]
        assets=['tools/compiler.py','tools/componentizer/driver.py',
                'tools/componentizer/whole_kernel/commands.json',
                'tools/componentizer/whole_kernel/build-native-backend.sh',
                'tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt',
                'tools/componentizer/whole_kernel/llvm_bpf/upstream-files.txt',
                'tools/componentizer/whole_kernel/llvm_bpf/native-abi.patch']
        files={name:(root/name).read_bytes() for name in assets}
        files['tools/componentizer/snapshot-reader.c'] = (
            '#include "../../kernel/include/linux/btf_context.h"\n'
            '#include "../../kernel/include/linux/future-shared.h"\n'
            '#include "../../kernel/kernel/subsystem/future-shared.h"\n'
            '#include "../../kernel/arch/example/shared.inc"\n'
            'int main(void){const char tag[]="context_require:task";'
            'return btf_context_decode(tag,sizeof(tag)-1).operation!='
            'BTF_CONTEXT_REQUIRE || FUTURE_SHARED!=1 || INTERNAL_SHARED!=2 || ARCH_SHARED!=3;}\n').encode()
        kernel_files={'include/linux/btf_context.h':
            (root/'kernel/include/linux/btf_context.h').read_bytes(),
            'include/linux/future-shared.h':b'enum { FUTURE_SHARED=1 };\n',
            'kernel/subsystem/future-shared.h':b'enum { INTERNAL_SHARED=2 };\n',
            'arch/example/shared.inc':b'enum { ARCH_SHARED=3 };\n'}
        def archive(table,names):
            output=io.BytesIO()
            with tarfile.open(fileobj=output,mode='w') as tar:
                for name,data in table.items():
                    if not any(name==prefix or name.startswith(prefix+'/') for prefix in names):
                        continue
                    info=tarfile.TarInfo(name);info.size=len(data)
                    tar.addfile(info,io.BytesIO(data))
            return output.getvalue()
        def git(argv,**kwargs):
            if argv[1]=='ls-tree':return '\n'.join(files)+'\n'
            if argv[1]=='rev-parse':return 'b'*40+'\n'
            if argv[1]=='archive':return archive(files,argv[3:])
            if argv[1]=='-C' and argv[3]=='ls-tree':
                prefixes=argv[argv.index('--')+1:] if '--' in argv else []
                return '\n'.join(name for name in kernel_files if not prefixes or
                    any(name==prefix or name.startswith(prefix+'/') for prefix in prefixes))+'\n'
            if argv[1]=='-C' and argv[3]=='archive':return archive(kernel_files,argv[5:])
            raise AssertionError(argv)
        for cached in [False,True]:
            with self.subTest(cached=cached),tempfile.TemporaryDirectory() as directory:
                destination=Path(directory)
                if cached:
                    (destination/'.complete').write_text('a'*40+'\n')
                    for name,data in files.items():
                        if Path(name).suffix in {'.py','.sh'}:
                            path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
                    driver=destination/'tools/componentizer/driver.py'
                    driver.write_bytes(driver.read_bytes()+b'\n# Retained snapshot patch.\n')
                header=destination/'kernel/include/linux/btf_context.h'
                internal=destination/'kernel/kernel/subsystem/future-shared.h'
                if cached:
                    header.parent.mkdir(parents=True)
                    header.write_bytes(kernel_files['include/linux/btf_context.h']+b'\n/* retained kernel patch */\n')
                    internal.parent.mkdir(parents=True)
                    internal.write_bytes(kernel_files['kernel/subsystem/future-shared.h']+
                                         b'\n/* retained subsystem patch */\n')
                with patch.object(snapshot.subprocess,'check_output',side_effect=git):
                    snapshot.source_tree('a'*40,destination)
                    # Tools are now complete; only a kernel header is missing.
                    future=destination/'kernel/include/linux/future-shared.h'
                    if future.exists():future.unlink()
                    architecture=destination/'kernel/arch/example/shared.inc'
                    if architecture.exists():architecture.unlink()
                    snapshot.source_tree('a'*40,destination)
                executable=destination/'reader'
                subprocess.run(['cc',destination/'tools/componentizer/snapshot-reader.c',
                                '-o',executable],check=True)
                subprocess.run([executable],check=True)
                if cached:self.assertTrue(header.read_bytes().endswith(b'/* retained kernel patch */\n'))
                if cached:self.assertTrue(internal.read_bytes().endswith(b'/* retained subsystem patch */\n'))
                result=subprocess.run([sys.executable,destination/'tools/compiler.py',
                    'whole-kernel','build-native-backend'],capture_output=True,text=True)
                self.assertEqual(result.returncode,2,result.stderr)
                self.assertIn('PATCHED_BPF_SOURCE',result.stderr)
                for name in assets[-3:]:self.assertEqual((destination/name).read_bytes(),files[name])
                if cached:self.assertTrue(driver.read_bytes().endswith(b'# Retained snapshot patch.\n'))

    def test_resumed_archived_runner_can_import_moved_work_pool_and_cache(self):
        from tools.eval.whole_image import regression_matrix as matrix
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);target=work/'framework';target.mkdir()
            (target/'.complete').touch()
            (target/'experiments/wk-whole-kernel').mkdir(parents=True)
            sentinel=target/'compiler.so';sentinel.write_bytes(b'frozen compiler')
            matrix.framework({},work)
            script=matrix.archived_orchestration('tools/eval/whole_image/run.py')
            self.assertIn('sys.path.insert(0, str(ROOT))',script)
            subprocess.run(['python3','-c',
                'import sys;sys.path.insert(0,sys.argv[1]);'
                'from tools.whole_image.work_pool import results;'
                'from tools.whole_image.cache_budget import Budget;'
                'assert list(results([1],lambda x:x,lambda x:None,1))==[1]',
                str(target)],check=True)
            self.assertEqual(sentinel.read_bytes(),b'frozen compiler')

    def test_legacy_overlay_still_runs_its_original_entry_protocol(self):
        from tools.eval.whole_image import regression_matrix as matrix
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'tools/eval/whole_image/run.py'
            source.parent.mkdir(parents=True)
            source.write_text('def main():\n    print("legacy controller entered")\n')
            with patch.object(matrix,'ROOT',root):
                code=matrix.archived_orchestration('tools/eval/whole_image/run.py')
            result=subprocess.run(['python3','-c',code],capture_output=True,text=True,check=True)
            self.assertEqual(result.stdout,'legacy controller entered\n')

    def test_matrix_continuation_launches_a_fresh_census_once_and_keeps_its_receipt(self):
        from tools.eval.whole_image import regression_matrix as matrix
        import subprocess
        with tempfile.TemporaryDirectory()as directory:
            out=Path(directory);config=dict(images=dict(new=str(out/'current image')))
            completed=subprocess.CompletedProcess([],0,'{"supervisor_pid":777,"state":"current"}\n','')
            with patch.object(matrix.subprocess,'run',return_value=completed)as launch:
                receipt=matrix.start_census(config,out,8)
                self.assertEqual(matrix.start_census(config,out,8),receipt)
            launch.assert_called_once();argv=launch.call_args.args[0]
            self.assertIn('link-census',argv)
            self.assertEqual(Path(argv[1]).name,'__main__.py')
            self.assertNotIn('--resume',argv);self.assertNotIn('--compiler-snapshot',argv)
            self.assertEqual(argv[argv.index('--interval-seconds')+1],'43200')

    def test_controlled_attribution_keeps_missing_baselines_and_pending_cells_explicit(self):
        from regression_matrix import attribute
        def cells(oldold,newold,oldnew,newnew):
            return {key:dict(measured=True,linked=value)for key,value in zip(['old-old','new-old','old-new','new-new'],[oldold,newold,oldnew,newnew])}
        self.assertEqual(attribute({}),'pending')
        self.assertEqual(attribute(cells(True,True,False,False)),'image/recipe')
        self.assertEqual(attribute(cells(True,False,True,False)),'compiler snapshot')
        self.assertEqual(attribute(cells(True,False,False,False)),'both factors independently')
        self.assertEqual(attribute(cells(True,True,True,False)),'compiler and environment interaction')
        self.assertEqual(attribute(cells(False,False,False,False)),'old baseline not reproduced')
        self.assertEqual(attribute({},dict(linked=True)),'framework restored')
        self.assertEqual(attribute(cells(True,True,True,True),dict(linked=True)),'admitted on replay')

    def test_matrix_report_retains_a_real_compiler_stop_without_marking_pending_entries_failed(self):
        from tools.eval.whole_image import regression_matrix as matrix
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);out=root/'raw/matrix';out.mkdir(parents=True);source=root/'source';(source/'rows').mkdir(parents=True)
            selection=root/'selection.json.gz';selection.write_bytes(gzip.compress(json.dumps(dict(selected=[dict(function=n)for n in ['good','bad']])).encode()))
            for index,row in enumerate([dict(function='good',compiled=True,verification='pending',admitted=False,compiler_stage='compiled'),
                                        dict(function='bad',compiled=False,verification='not_compiled',admitted=False,compiler_stage='types',compiler_message='unmaterialized native function address')]):
                (source/'rows'/(str(index)+'.json.gz')).write_bytes(gzip.compress(json.dumps(row).encode()))
            (out/'process-source.json').write_text(json.dumps(dict(cell='new-old',source_run=str(source))))
            with patch.object(matrix,'ROOT',root):matrix.report(dict(selection=str(selection)),out,root/'report')
            import csv
            with(root/'report/results.csv').open()as stream:
                rows={r['function']:r for r in csv.DictReader(stream)if r['compiler']=='new'and r['image_recipe']=='old'}
            self.assertEqual((rows['bad']['measured'],rows['bad']['stage'],rows['bad']['linked']),('1','types','False'))
            self.assertEqual((rows['good']['measured'],rows['good']['stage'],rows['good']['linked']),('0','entry_pending',''))
            self.assertIn("'new-old': 'pending'",(root/'report/analysis.md').read_text())

    def native_selection(self,inventory,outcomes):
        with tempfile.TemporaryDirectory()as directory:
            raw=Path(directory)
            (raw/'selection.json.gz').write_bytes(gzip.compress(json.dumps(dict(compiled_closure=[r['function']for r in inventory])).encode()))
            calls=[]
            def compile_all(build,raw,prepared,group,jobs,limit,completed):
                calls.append([r['function']for r in group]);rows=dict(completed)
                for r in group:rows[int(r['id'])]=dict(id=int(r['id']),function=r['function'],**outcomes[r['function']])
                return rows
            runner=SimpleNamespace(compile_all=compile_all,NATIVE_UNITS=SimpleNamespace(update_graph=lambda *args:None),
                packed=lambda p,d:p.write_bytes(gzip.compress(d)))
            rows,selected=compile_native_selection(runner,None,raw,None,[inventory[0]],inventory,2)
            return calls,rows,selected,json.loads(gzip.decompress((raw/'selection.json.gz').read_bytes()))

    def test_per_root_imports_keep_every_real_callee_and_do_not_compile_imported_bodies(self):
        inventory=[dict(id=str(i),function=n,callees=c)for i,n,c in
                   [(1,'root','helper,trusted,stale'),(2,'helper','root,leaf'),(3,'leaf',''),(4,'trusted',''),(5,'stale','')]]
        outcomes={n:dict(compiled=True)for n in ['helper','leaf']}
        outcomes['root']=dict(compiled=True,native_source_graph=dict(callees='helper,trusted',native_callees='trusted'))
        calls,rows,selected,metadata=self.native_selection(inventory,outcomes)
        self.assertEqual(calls,[['root'],['helper'],['leaf']])
        self.assertEqual([r['function']for r in selected],['root','helper','leaf'])
        self.assertEqual(metadata['outside_prepared_inventory'],[])

    def test_failed_body_keeps_its_failure_without_scheduling_irrelevant_descendants(self):
        calls,rows,selected,metadata=self.native_selection(
            [dict(id='1',function='root',callees='unneeded')],dict(root=dict(compiled=False,compiler_stage='types')))
        self.assertEqual(calls,[['root']]);self.assertEqual(rows[1]['compiler_stage'],'types')
        self.assertEqual(metadata['outside_prepared_inventory'],[])

    def test_missing_actual_callee_is_explicit_and_never_supplied_as_a_placeholder(self):
        calls,rows,selected,metadata=self.native_selection(
            [dict(id='1',function='root',callees='missing')],dict(root=dict(compiled=True)))
        self.assertEqual(calls,[['root']]);self.assertEqual(metadata['outside_prepared_inventory'],['missing'])
        self.assertEqual(set(rows),{1})

    def test_killed_reader_resumes_only_the_exact_compiler_recipe_and_image(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);prior=root/'results/wk-before';prior.mkdir(parents=True)
            original=root/'.build/wk-whole-kernel/before/prepared/linked.bc';original.parent.mkdir(parents=True);original.write_bytes(b'generated input')
            build=root/'next';build.mkdir();(build/'pass.so').write_bytes(b'frozen compiler')
            digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            metadata=dict(context=dict(image='old',native_set='frozen'),sha256=digest(original))
            identity=dict(compiler={'pass.so':digest(build/'pass.so')},lowering_stages=[['pass',['pass'],'verify']])
            for name,value in [('prepared-image.json.gz',metadata),('identity.json.gz',identity)]:
                (prior/name).write_bytes(gzip.compress(json.dumps(value).encode()))
            raw=root/'raw';raw.mkdir();cache=SimpleNamespace(context=dict(metadata['context']))
            runner=SimpleNamespace(ROOT=root,CACHE=cache,digest=digest,stages=lambda *_:[('pass',['pass'],'verify')],packed=lambda p,d:p.write_bytes(gzip.compress(d)))
            cache.context=dict(image='new')
            with self.assertRaisesRegex(ValueError,'context'):restore_prepared(runner,build,raw,prior)
            cache.context=dict(metadata['context']);(build/'pass.so').write_bytes(b'changed compiler')
            with self.assertRaisesRegex(ValueError,'compiler'):restore_prepared(runner,build,raw,prior)
            (build/'pass.so').write_bytes(b'frozen compiler')
            target=restore_prepared(runner,build,raw,prior)
            self.assertTrue(target.is_symlink());self.assertEqual(target.resolve(),original)
            target.unlink()
            runner.stages=lambda *_:[['native-root-import',['types'],'ebpfos-native-set,verify'],*identity['lowering_stages']]
            restore_prepared(runner,build,raw,prior)
            self.assertTrue(json.loads(gzip.decompress((raw/'prepared-resume.json.gz').read_bytes()))['body_native_prelude_changed'])
            target.unlink();runner.stages=lambda *_:[['changed-global-recipe',['pass'],'different,verify']]
            with self.assertRaisesRegex(ValueError,'lowering recipe'):restore_prepared(runner,build,raw,prior)
    def test_callee_closure_keeps_real_callees_but_stops_at_declared_native_calls(self):
        rows=[dict(id=4,function='root',callees='helper,trusted',native_callees='trusted'),
              dict(id=9,function='helper',callees='root,leaf'),
              dict(id=12,function='leaf',callees=''),dict(id=14,function='trusted',callees='unrelated')]
        originals,closure=select(rows,rows,['root'])
        self.assertEqual([r['function']for r in originals],['root'])
        self.assertEqual([r['id']for r in closure],[4,9,12])
        self.assertEqual(extraction_ranges(closure,512),[(0,512,'4,9,12')])

    def test_sparse_diagnostics_keep_bounded_reader_contexts(self):
        self.assertEqual(extraction_ranges([dict(id=i)for i in [4,510,700,9000]],512),
                         [(0,512,'4,510'),(512,512,'700'),(8704,512,'9000')])

    def test_absent_names_do_not_become_silent_success(self):
        with self.assertRaisesRegex(ValueError,'absent'):
            select([],[],['lost_name'])

    def test_full_batch_keeps_its_existing_reader_windows(self):
        self.assertEqual(extraction_ranges([dict(id=i)for i in range(5)],2),
                         [(0,2,None),(2,2,None),(4,2,None)])

    def test_archived_command_rewrites_paths_without_changing_flags(self):
        revision='a'*40
        source='/workspaces/repository/.build/old/sources/'+revision
        argv=['clang++-18','-O2','-I'+source+'/kernel/tools/lib',source+'/tools/pass.cpp',
              '/retired/libbpf.a','/workspaces/repository/.build/wk-whole-kernel/old/field.o',
              '-o','/retired/pass.so']
        self.assertEqual(rewrite(argv,Path('/scratch/sources'),Path('/scratch/build'),Path('/borrow/libbpf.a')),
                         ['clang++-18','-O2','-I/scratch/sources/'+revision+'/kernel/tools/lib',
                          '/scratch/sources/'+revision+'/tools/pass.cpp','/borrow/libbpf.a',
                          '/scratch/build/field.o','-o','/scratch/build/pass.so'])
