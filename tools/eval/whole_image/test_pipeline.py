"""Recovery regression: changed pass wiring with unchanged saved binaries."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from runtime.link.pipeline import recorded_stages, discard_changed_preparations
import run


class PipelineRecovery(unittest.TestCase):
    def test_current_build_plan_has_live_sources_for_every_stage(self):
        # A removed packet pass left a malformed entry that stopped build_all
        # before any compiler ran. Exercise task construction, then check the
        # sources and libraries actually requested by the current pipeline.
        built = set()
        def compile_command(kind, argv, *args, **kwargs):
            for value in argv:
                source = Path(value)
                if source.suffix in {'.c', '.cpp'}:
                    self.assertTrue(source.is_file(), str(source))
            built.add(Path(argv[-1]).name)
            return 0, ''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(run, 'CACHE', None), \
                 patch.object(run, 'flags', return_value=[]), \
                 patch.object(run, 'libbpf_archive', return_value=root/'libbpf.a'), \
                 patch.object(run.subprocess, 'check_output', return_value='output: \n'), \
                 patch.object(run, 'cached_command', side_effect=compile_command):
                run.build_all(root/'build', root/'raw', jobs=2)
        with patch.object(run, 'FROZEN_STAGES', None), \
             patch.object(run, 'NATIVE_SET', None), \
             patch.object(run, 'NATIVE_UNITS', None):
            for _, libraries, _ in run.stages(None, None, None):
                for library in libraries:
                    self.assertIn(library+'.so', built)

    def test_native_retry_follows_initializer_retirement(self):
        # Module cuts provide their own per-function subsets and do not use
        # NativeUnits. The registered native set still needs the late retry.
        with patch.object(run,'FROZEN_STAGES',None),patch.object(run,'NATIVE_SET',Path('/set.def')),patch.object(run,'NATIVE_UNITS',None):
            stages=run.stages(None,None,None)
        self.assertEqual(stages[-1],('native-reconcile',['types'],'ebpfos-native-reconcile,verify'))
        # Native entry restoration can change a body's public verifier
        # contract (including its result), even if its machine ABI matches.
        # Keep that explicit entry-link operation out of own-body admission.
        self.assertNotIn('native-register-arguments',[s[0] for s in stages])
        self.assertLess([s[0] for s in stages].index('kernel-globals'),len(stages)-1)
        with patch.object(run,'FROZEN_STAGES',None),patch.object(run,'NATIVE_SET',None),patch.object(run,'NATIVE_UNITS',None):
            self.assertNotIn('native-reconcile',[s[0] for s in run.stages(None,None,None)])

    def test_native_graph_observes_late_checked_import(self):
        from per_function_native import NativeUnits
        boundary=NativeUnits.__new__(NativeUnits)
        boundary.names={7:'caller'};boundary.local=SimpleNamespace(graph=None)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def inventory(build,output,directory,log,kind):
                directory.mkdir(exist_ok=True)
                callee={'early.bc':'bound','late.bc':'registered'}[output.name]
                native='' if callee=='bound' else callee
                (directory/'functions-0.tsv').write_text(
                    'function\tcallees\tnative_callees\tnative_entry\n'+
                    f'caller\t{callee}\t{native}\t\n')
                return 0,''
            runner=SimpleNamespace(inventory_table=inventory,packed=lambda *args:None)
            completed=boundary.capture_graph(runner,root,root,root/'7')
            completed('native-boundary',root/'early.bc')
            self.assertEqual(boundary.local.graph['callees'],'bound')
            completed('native-reconcile',root/'late.bc')
            self.assertEqual(boundary.local.graph['native_callees'],'registered')
            self.assertEqual(boundary.local.graph['id'],'7')

    def test_module_catalog_reconciliation_does_not_replace_strict_unit_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);build=root/'build';build.mkdir()
            for catalog,expected in [(False,'ebpfos-native-set'),
                                     (True,'ebpfos-native-preparation-reconcile')]:
                commands=[]
                def command(kind,argv,log,inputs,outputs,env,**options):
                    commands.append(list(map(str,argv)))
                    for path in outputs.values():
                        path.parent.mkdir(parents=True,exist_ok=True)
                        path.write_bytes(b'{}')
                    return 0,''
                with patch.object(run,'NATIVE_SET',root/'native.def'), \
                     patch.object(run,'NATIVE_PREPARATION_SET',None), \
                     patch.object(run,'environment',return_value={}), \
                     patch.object(run,'image_btf',return_value=root/'image.btf'), \
                     patch.object(run,'native_inline_ir',return_value=None), \
                     patch.object(run,'cached_command',side_effect=command):
                    run.prepare_native_boundaries(build,root/str(catalog),catalog=catalog)
                passes=next(x.removeprefix('-passes=') for x in commands[0] if x.startswith('-passes='))
                self.assertEqual(passes.split(',')[0],expected)
                self.assertEqual(passes.split(',')[-2:], [expected,'verify'])
        with patch.object(run,'FROZEN_STAGES',None),patch.object(run,'NATIVE_SET',Path('/native')):
            self.assertEqual(run.stages(None,None,None)[-1][2],'ebpfos-native-reconcile,verify')

    def test_kernel_storage_follows_assembly_and_precedes_optimization(self):
        with patch.object(run,'FROZEN_STAGES',None):
            stages=run.stages(None,None,None)
        names=[s[0] for s in stages]
        self.assertLess(names.index('assembly'),names.index('kernel-globals'))
        self.assertLess(names.index('assembly'),names.index('constant-data'))
        self.assertLess(names.index('constant-data'),names.index('kernel-globals'))
        self.assertLess(names.index('kernel-globals'),names.index('optimize'))

    def test_callback_initializer_storage_precedes_native_address_rejection(self):
        # Type recovery rejects native code addresses left in emitted data.
        # Original kernel objects must first have their checked storage binding;
        # otherwise valid scalar users stop at an initializer they do not own.
        for kernel in (None,Path('/l1')):
            with self.subTest(kernel=kernel), \
                 patch.object(run,'FROZEN_STAGES',None), \
                 patch.object(run,'KERNEL_BUILD',kernel):
                stages=run.stages(None,None,None)
            storage=[i for i,(_,_,passes) in enumerate(stages)
                     if 'ebpfos-native-kernel-globals' in passes.split(',')]
            recovery=[i for i,(_,_,passes) in enumerate(stages)
                      if {'ebpfos-btf-types','ebpfos-btf-object-types'} & set(passes.split(','))]
            self.assertEqual(len(storage),1)
            self.assertTrue(recovery)
            for position in recovery:
                self.assertLess(storage[0],position)

    def test_typed_objects_follow_live_l1_recipe(self):
        with patch.object(run,'FROZEN_STAGES',None):
            for kernel,expected in [(None,'ebpfos-btf-types'),(Path('/l1'),'ebpfos-btf-object-types')]:
                with patch.object(run,'KERNEL_BUILD',kernel):
                    stage=next(s for s in run.stages(None,None,None) if s[0]=='types')
                    self.assertIn(expected,stage[2].split(','))
                    self.assertNotIn('ebpfos-checked-null-uses',stage[2].split(','))
                    self.assertNotIn('null-checks',stage[1])
        frozen=[['types',[],'historical-btf']]
        with patch.object(run,'FROZEN_STAGES',frozen),patch.object(run,'KERNEL_BUILD',Path('/l1')):
            self.assertEqual(run.stages(None,None,None),frozen)

    def test_saved_late_stage_failure_survives_recovery(self):
        # A new diagnostic pass ran after types, before codegen. Recovery
        # must retain its rejection even when today's wiring differs.
        for stage in ['assembly-requirements','later-saved-diagnostic']:
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); logs=root/'link/7'; logs.mkdir(parents=True)
                text='error: unlowered x86 assembly: exception opcode=MOV64rm type=3'
                for name,rc in [('types',0),(stage,1)]:
                    with gzip.open(logs/(name+'.gz'),'wt') as stream:
                        json.dump(dict(rc=rc),stream); stream.write('\n'+(text if rc else ''))
                recipe=[['types',[], 'saved-types'],[stage,[], 'saved-diagnostic']]
                row=dict(id=7,compiled=True,admitted=False,verification='pending')
                with patch.object(run,'FROZEN_STAGES',recipe):
                    self.assertTrue(run.recover_preparation(root,row))
                self.assertEqual(row['verification'],'link_failure')
                self.assertEqual(row['verifier_class'],'linked_'+stage)
                self.assertEqual(row['verifier_message'],text)
                self.assertFalse(row['admitted'])
                self.assertFalse((root/'load-objects/7.o.gz').exists())

    def test_legacy_recipe_comes_from_real_saved_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'rows').mkdir(); (root/'compile/7').mkdir(parents=True)
            with gzip.open(root/'rows/7.json.gz','wt') as stream: json.dump(dict(id=7,compiled=True),stream)
            expected=[]
            for stage in ['idioms','assembly','optimize','types']:
                recipe=[stage,[stage],stage+'-original,verify']; expected.append(recipe)
                with gzip.open(root/'compile/7'/f'{stage}.gz','wt') as stream:
                    json.dump(dict(rc=0,argv=['opt-18',f'-load-pass-plugin=/old/{stage}.so',
                        f'-passes={recipe[2]}','source.bc','-o','result.bc']),stream)
                    stream.write('\n')
            self.assertEqual(recorded_stages(root,{}),expected)
            current=run.FROZEN_STAGES
            try:
                run.FROZEN_STAGES=recorded_stages(root,{})
                actual=run.stages(Path('/new-build'),None,None)
                self.assertEqual(actual,expected)
                self.assertNotIn('wide-integers',str(actual))
            finally: run.FROZEN_STAGES=current
            # New metadata preserves this recipe without reopening old logs.
            self.assertEqual(recorded_stages(Path('/not-a-run'),dict(lowering_stages=expected)),expected)

    def test_changed_preparations_are_archived_and_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'load-objects').mkdir()
            recipe=[['types',['types'],'original-types,verify']]
            for index in ['7','8']:
                logs=root/'link'/index; logs.mkdir(parents=True)
                argv=['opt-18','-load-pass-plugin=/old/types.so','-passes=original-types,verify']
                if index=='8':
                    argv[1:1]=['-load-pass-plugin=/old/wide-integers.so']
                    argv[-1]='-passes=wide-integers,original-types,verify'
                with gzip.open(logs/'types.gz','wt') as stream:
                    json.dump(dict(rc=1 if index=='8' else 0,argv=argv),stream)
                    stream.write('\nmissing plugin\n' if index=='8' else '\n')
                with gzip.open(root/'load-objects'/f'{index}.o.gz','wb') as stream: stream.write(b'recorded object')
            self.assertEqual(discard_changed_preparations(root,recipe),['8'])
            self.assertTrue((root/'load-objects/7.o.gz').exists())
            self.assertTrue((root/'link/7/types.gz').exists())
            self.assertFalse((root/'load-objects/8.o.gz').exists())
            self.assertFalse((root/'link/8').exists())
            partial=next(root.glob('interrupted-load-preparation-*'))
            with gzip.open(partial/'link/8/types.gz','rt') as stream: self.assertIn('missing plugin',stream.read())
            self.assertTrue((partial/'load-objects/8.o.gz').exists())
            with gzip.open(partial/'recipe-recovery.json.gz','rt') as stream: self.assertEqual(json.load(stream)['retry_ids'],['8'])
            self.assertEqual(discard_changed_preparations(root,recipe),[])
            # Packing must retain the existing recipe check and retire only
            # affected preparations, without leaving stale archived failures.
            from retention import bundle_raw, RawDirectory
            before=set(root.glob('interrupted-load-preparation-*'))
            kept=(root/'link/7/types.gz').read_bytes()
            changed=root/'link/9'; changed.mkdir()
            stale=gzip.compress((json.dumps(dict(rc=1,argv=['opt-18','-load-pass-plugin=/old/types.so','-passes=changed-types']))+'\nstale recipe failure\n').encode())
            (changed/'types.gz').write_bytes(stale)
            (root/'load-objects/9.o.gz').write_bytes(gzip.compress(b'stale object'))
            bundle_raw(root/'link')
            self.assertEqual(discard_changed_preparations(root,recipe),['9'])
            archived=(set(root.glob('interrupted-load-preparation-*'))-before).pop()
            with RawDirectory(root/'link') as raw:
                self.assertEqual(raw.read('7/types.gz'),kept)
                self.assertIsNone(raw.read('9/types.gz'))
            with RawDirectory(archived/'link') as raw:
                self.assertEqual(raw.read('7/types.gz'),kept)
                self.assertEqual(raw.read('9/types.gz'),stale)
            self.assertTrue((archived/'load-objects/9.o.gz').exists())
            self.assertFalse((root/'load-objects/9.o.gz').exists())
            self.assertEqual(discard_changed_preparations(root,recipe),[])
