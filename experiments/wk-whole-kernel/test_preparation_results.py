"""Terminal preparation reuse retains exact loaded bodies and dependencies."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content
from preparation_results import PreparationResults
import run


class TerminalPreparation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache', self.root/'origin')
        self.addCleanup(self.cache.close)
        self.cache.context = {'canonical': 'fixed'}
        for name in ['opt-18', 'llc-18', 'pass.so', 'driver', 'linker', 'vmlinux.btf']:
            (self.root/name).write_bytes(name.encode())
        self.runner = SimpleNamespace(CACHE=self.cache, packed=run.packed,
            CANONICAL=self.root,
            stages=lambda *_: [('types', ['pass'], 'lower,verify')],
            environment=lambda: {'EBPFOS_TYPE_BTF': str(self.root/'vmlinux.btf')})

    def plan(self):
        with patch('compile_results.shutil.which', side_effect=lambda name: str(self.root/name)):
            return PreparationResults(self.runner, self.root)

    def identity(self, plan, standalone=False, source=b'real source bodies/prototypes/data'):
        return plan.identity(content(source), 'root', ['root', 'callee'], standalone)

    def logs(self, rc=0):
        return {'codegen.gz': gzip.compress(json.dumps(dict(rc=rc)).encode()+b'\nactual compiler output')}

    def test_codegen_replacement_invalidates_standalone_and_image_preparation(self):
        before=self.plan()
        identities=[self.identity(before,standalone=value) for value in [False,True]]
        for identity in identities:self.assertTrue(before.save(identity,b'old ELF',self.logs()))
        emitter=self.root/'bpf-codegen';emitter.write_bytes(b'new LLVM frame layout')
        self.runner.codegen_binary=lambda build:build/'bpf-codegen'
        after=self.plan()
        for standalone,old in zip([False,True],identities):
            current=self.identity(after,standalone=standalone)
            self.assertNotEqual(old,current)
            self.assertFalse(after.restore(current,17,self.root/'restored'))
        emitter.write_bytes(b'changed actual emitter')
        self.assertFalse(after.unchanged())

    def test_exact_loaded_object_and_logs_restored_without_intermediates_or_admission(self):
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'real loaded ELF', self.logs()))
        result = self.root/'restored'
        with patch.object(self.runner, 'packed', side_effect=AssertionError('unchanged object recompressed')):
            self.assertTrue(plan.restore(identity, 17, result))
        self.assertEqual(gzip.decompress((result/'load-objects/17.o.gz').read_bytes()), b'real loaded ELF')
        self.assertEqual((result/'load-objects/17.o.gz').resolve(),
                         self.cache.path('blobs', content(b'real loaded ELF'), '.gz'))
        self.assertEqual((result/'link/17/codegen.gz').read_bytes(), self.logs()['codegen.gz'])
        self.assertEqual(sorted(p.name for p in result.iterdir()), ['link', 'load-objects'])

    def test_changed_restore_replaces_link_without_mutating_old_blob_or_open_reader(self):
        plan = self.plan(); first = self.identity(plan)
        second = self.identity(plan, source=b'changed actual callee body')
        self.assertTrue(plan.save(first, b'first real callee ELF', self.logs()))
        self.assertTrue(plan.save(second, b'second real callee ELF', self.logs()))
        result = self.root/'restored'
        self.assertTrue(plan.restore(first, 17, result))
        target = result/'load-objects/17.o.gz'
        with target.open('rb') as opened:
            self.assertTrue(plan.restore(second, 17, result))
            self.assertEqual(gzip.decompress(opened.read()), b'first real callee ELF')
        self.assertEqual(gzip.decompress(target.read_bytes()), b'second real callee ELF')
        self.assertEqual(self.cache.read_blob(content(b'first real callee ELF')), b'first real callee ELF')

    def test_native_graph_is_retained_as_data_alongside_command_receipts(self):
        plan = self.plan(); identity = self.identity(plan)
        graph = gzip.compress(json.dumps({'root': ['actual_callee']}).encode())
        logs = dict(self.logs(), **{'native-source-graph.json.gz': graph})
        self.assertTrue(plan.save(identity, b'real native-edge ELF', logs))
        result = self.root/'with-graph'
        self.assertTrue(plan.restore(identity, 17, result))
        self.assertEqual((result/'link/17/native-source-graph.json.gz').read_bytes(), graph)
        logs.update(self.logs(rc=1))
        self.assertFalse(plan.save(identity, b'failed ELF', logs))
        self.assertFalse(plan.save(identity, b'no command evidence', {'native-source-graph.json.gz': graph}))

    def test_new_prepared_elf_replaces_existing_link_and_repairs_invalid_blob(self):
        target = self.root/'prepared/load-objects/17.o.gz'
        old = self.cache.blob(b'old real ELF')
        target.parent.mkdir(parents=True)
        target.symlink_to(self.cache.path('blobs', old, '.gz'))
        with patch.object(run, 'CACHE', self.cache):
            run.packed_compiler_output(target, b'new real ELF', share=True)
        self.assertEqual(gzip.decompress(target.read_bytes()), b'new real ELF')
        self.assertEqual(self.cache.read_blob(old), b'old real ELF')
        target.resolve().write_bytes(b'damaged gzip')
        with patch.object(run, 'CACHE', self.cache):
            run.packed_compiler_output(target, b'new real ELF', share=True)
        self.assertEqual(gzip.decompress(target.read_bytes()), b'new real ELF')
        self.assertTrue(list((self.cache.run/'invalid-cache-outputs').glob('*/observation.json.gz')))

    def test_body_prototype_data_and_selected_callee_changes_miss(self):
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        for source in [b'changed callee body', b'changed prototype', b'changed initialized data']:
            self.assertFalse(plan.restore(self.identity(plan, source=source), 0, self.root/'restored'))
        changed = plan.identity(content(b'real source bodies/prototypes/data'), 'root', ['root', 'other'], False)
        self.assertFalse(plan.restore(changed, 0, self.root/'restored'))
        self.assertFalse(plan.restore(self.identity(plan, True), 0, self.root/'restored'))

    def test_relevant_binaries_btf_context_and_pass_lists_invalidate(self):
        for name in ['driver', 'linker', 'pass.so', 'vmlinux.btf', 'llc-18']:
            plan = self.plan(); identity = self.identity(plan)
            self.assertTrue(plan.save(identity, b'ELF', self.logs()))
            p = self.root/name; original = p.read_bytes(); p.write_bytes(original+b'changed')
            self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))
            self.assertFalse(plan.restore(identity, 0, self.root/'restored'))
            p.write_bytes(original)
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        self.cache.context = {'canonical': 'changed'}
        self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))
        self.cache.context = {'canonical': 'fixed'}
        self.runner.stages = lambda *_: [('types', ['pass'], 'changed,verify')]
        self.assertFalse(self.plan().restore(self.identity(self.plan()), 0, self.root/'restored'))

    def test_unreached_lowering_changes_do_not_invalidate_direct_unit_codegen(self):
        plan = self.plan(); identity = self.identity(plan, True)
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        (self.root/'pass.so').write_bytes(b'changed unreached image lowering')
        new = self.plan()
        self.assertTrue(new.restore(self.identity(new, True), 0, self.root/'restored'))

    def test_direct_unit_reuses_across_guest_context_but_changed_llvm_misses(self):
        self.cache.context = {'llvm':'fixed library', 'image':'first image', 'btf':'first guest BTF'}
        plan = self.plan(); identity = self.identity(plan, True)
        self.assertTrue(plan.save(identity, b'actual direct ELF', self.logs()))
        self.cache.context = {'llvm':'fixed library', 'image':'changed image', 'btf':'changed guest BTF'}
        new = self.plan()
        self.assertTrue(new.restore(self.identity(new, True), 0, self.root/'restored'))
        self.assertEqual(gzip.decompress((self.root/'restored/load-objects/0.o.gz').read_bytes()), b'actual direct ELF')
        self.cache.context['llvm'] = 'changed library'
        changed = self.plan()
        self.assertFalse(changed.restore(self.identity(changed, True), 0, self.root/'miss'))

    def test_direct_driver_capability_uses_actual_btf_input(self):
        image=self.root/'driver-image.btf';image.write_bytes(b'legacy argument capability')
        self.runner.environment=lambda: {'EBPFOS_TYPE_BTF':str(image)}
        before=self.plan();identity=self.identity(before,True)
        self.assertTrue(before.save(identity,b'legacy caller ELF',self.logs()))
        image.write_bytes(b'sized argument capability')
        after=self.plan()
        self.assertNotEqual(identity,self.identity(after,True))
        self.assertFalse(after.restore(self.identity(after,True),0,self.root/'miss'))
        self.assertFalse(before.restore(identity,0,self.root/'mutated'))

    def test_linked_authority_round_trip_and_tool_changes_invalidate(self):
        self.runner.KERNEL_BUILD = self.root
        (self.root/'field-tool').write_bytes(b'field analysis')
        self.runner.image_btf=lambda:self.root/'vmlinux.btf'
        plan=self.plan();identity=self.identity(plan,True)
        logs=self.logs()
        authority=gzip.compress(b'function\tbtf_id\toffset\tsize\nprivate\t2\t8\t1\n')
        logs['field-authority.tsv.gz']=authority
        self.assertTrue(plan.save(identity,b'ELF with inlined store',logs))
        target=self.root/'restored'
        self.assertTrue(plan.restore(identity,3,target))
        self.assertEqual((target/'link/3/field-authority.tsv.gz').read_bytes(),authority)
        (self.root/'field-tool').write_bytes(b'new field analysis')
        changed=self.plan()
        self.assertNotEqual(identity,self.identity(changed,True))
        self.assertFalse(plan.restore(identity,3,self.root/'stale'))

    def test_canonical_preparation_does_not_restore_l1_load_options(self):
        (self.root/'field-tool').write_bytes(b'field analysis')
        self.runner.image_btf=lambda:self.root/'vmlinux.btf'
        canonical=self.plan();identity=self.identity(canonical,True)
        self.runner.KERNEL_BUILD=self.root
        l1=self.plan();l1_identity=self.identity(l1,True)
        self.assertNotEqual(identity,l1_identity)
        logs=self.logs()
        logs['field-authority.tsv.gz']=gzip.compress(b'function\tbtf_id\toffset\tsize\n')
        self.assertTrue(l1.save(l1_identity,b'ELF',logs))
        self.assertFalse(canonical.restore(identity,3,self.root/'canonical'))

    def test_direct_unit_reached_inputs_still_invalidate(self):
        plan = self.plan(); identity = self.identity(plan, True)
        self.assertTrue(plan.save(identity, b'actual direct ELF', self.logs()))
        self.assertFalse(plan.restore(self.identity(plan, True, b'changed real unit'), 0, self.root/'miss'))
        for name in ['driver', 'vmlinux.btf', 'llc-18']:
            path = self.root/name; original = path.read_bytes()
            path.write_bytes(original+b'changed reached input')
            fresh = self.plan()
            self.assertFalse(fresh.restore(self.identity(fresh, True), 0, self.root/'miss'))
            path.write_bytes(original)

    def test_image_route_still_invalidates_on_guest_descriptor_changes(self):
        self.cache.context = {'llvm':'fixed library', 'image':'first image', 'btf':'first guest BTF'}
        plan = self.plan(); identity = self.identity(plan)
        self.assertTrue(plan.save(identity, b'real global callee ELF', self.logs()))
        self.cache.context = {'llvm':'fixed library', 'image':'changed image', 'btf':'changed guest BTF'}
        new = self.plan()
        self.assertFalse(new.restore(self.identity(new), 0, self.root/'miss'))

    def test_image_preparation_migrates_legacy_receipt_then_ignores_unused_guest_fields(self):
        self.cache.context = dict(llvm='fixed', btf='descriptor', image='before', libbpf='before')
        plan = self.plan()
        with patch.object(plan, 'context', return_value=self.cache.context):
            legacy = self.identity(plan)
        self.assertTrue(plan.save(legacy, b'actual callee ELF', self.logs()))
        fresh = self.plan(); identity = self.identity(fresh)
        self.assertNotEqual(identity, legacy)
        self.assertTrue(fresh.restore(identity, 0, self.root/'migrated'))
        self.assertIsNotNone(self.cache.read(identity))
        for field in ('image', 'libbpf'):
            self.cache.context[field] = 'after'
            changed = self.plan()
            self.assertEqual(self.identity(changed), identity)
            self.assertTrue(changed.restore(identity, 0, self.root/field))
            self.assertEqual(gzip.decompress((self.root/field/'load-objects/0.o.gz').read_bytes()), b'actual callee ELF')
        self.cache.context['btf'] = 'changed consumed descriptor'
        changed = self.plan()
        self.assertFalse(changed.restore(self.identity(changed), 0, self.root/'descriptor-miss'))

    def test_legacy_preparation_corrupt_object_is_not_migrated(self):
        self.cache.context = dict(image='before', libbpf='before', btf='fixed')
        plan = self.plan()
        with patch.object(plan, 'context', return_value=self.cache.context):
            legacy = self.identity(plan)
        self.assertTrue(plan.save(legacy, b'legacy ELF', self.logs()))
        self.cache.path('blobs', content(b'legacy ELF'), '.gz').write_bytes(b'')
        fresh = self.plan(); identity = self.identity(fresh)
        self.assertFalse(fresh.restore(identity, 0, self.root/'corrupt'))
        self.assertIsNone(self.cache.read(identity))
        self.assertFalse((self.root/'corrupt/load-objects').exists())

    def test_image_preparation_failure_migrates_without_inventing_body_verdict(self):
        self.cache.context = dict(image='before', libbpf='before', btf='fixed')
        plan = self.plan()
        with patch.object(plan, 'context', return_value=self.cache.context):
            legacy = plan.failure_identities('input', 'root', ['root','callee'], False)
        self.assertTrue(plan.save_failure(legacy, 'driver', self.failure(), self.failed_logs(standalone=False)))
        fresh = self.plan(); ids = fresh.failure_identities('input', 'root', ['root','callee'], False)
        row = dict(self.failure(), verification='pending')
        self.assertTrue(fresh.restore_failure(ids, 0, self.root/'migrated-failure', row))
        self.cache.context.update(image='after', libbpf='after')
        changed = self.plan(); row = dict(self.failure(), verification='pending')
        self.assertTrue(changed.restore_failure(changed.failure_identities('input','root',['root','callee'],False),
                                               0, self.root/'changed-failure', row))
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertFalse((self.root/'changed-failure/load-objects').exists())

    def test_transient_failed_missing_and_damaged_outputs_fall_back(self):
        plan = self.plan(); identity = self.identity(plan)
        for rc in [-9, 124, 1]:
            self.assertFalse(plan.save(identity, None, self.logs(rc)))
        self.assertFalse(plan.save(identity, b'ELF', {}))
        self.assertTrue(plan.save(identity, b'ELF', self.logs()))
        blob = self.cache.path('blobs', content(b'ELF'), '.gz')
        blob.write_bytes(b'')
        self.assertFalse(plan.restore(identity, 0, self.root/'restored'))
        self.assertFalse((self.root/'restored/load-objects/0.o.gz').exists())
        blob.unlink()
        self.assertFalse(plan.restore(identity, 0, self.root/'restored'))

    def test_warm_open_graph_skips_working_directory_but_miss_uses_real_body(self):
        inventory = [dict(id='0', function='root', callees='callee', indirect='0'),
                     dict(id='1', function='callee', callees='', indirect='0')]
        rows = {0: dict(function='root', compiled=True, verification='pending'),
                1: dict(function='callee', compiled=False, verification='pending')}
        result = self.root/'prepared'
        body = b'actual typed root with unresolved callee'
        run.packed(result/'units/0.bc.gz', body)
        stages = [('types', ['pass'], 'lower,verify')]
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'CANONICAL', self.root), \
             patch.object(run, 'FROZEN_STAGES', stages), \
             patch.object(run, 'environment', return_value={}), \
             patch('compile_results.shutil.which', side_effect=lambda name: str(self.root/name)):
            plan = PreparationResults(run, self.root)
            identity = plan.identity(content(body), 'root', ['root', 'callee'], True)
            self.assertTrue(plan.save(identity, b'actual load object', self.logs()))
            mkdir = Path.mkdir
            def forbid_work(path, *args, **kwargs):
                self.assertNotEqual(path, self.root/'loads/0')
                return mkdir(path, *args, **kwargs)
            with patch.object(Path, 'mkdir', forbid_work), \
                 patch.object(run, 'cached_command', side_effect=AssertionError('warm preparation ran compiler')):
                self.assertEqual(run.assemble_all(self.root, result, None, inventory, rows, 1), [0])
            self.assertEqual(rows[0]['blocking_callees'], ['callee'])
            self.assertEqual(rows[0]['closure_blocker'], 'uncompiled_callee')
            self.assertEqual(gzip.decompress((result/'load-objects/0.o.gz').read_bytes()), b'actual load object')
            self.assertFalse((self.root/'loads/0').exists())

            self.cache.path('blobs', content(b'actual load object'), '.gz').write_bytes(b'')
            rows[0]['verification'] = 'pending'
            observed = []
            def compile_real(_, argv, log, inputs, outputs, env=None):
                if Path(argv[0]).name == 'driver':
                    self.assertEqual(env, {})  # actual workflow forwards its environment
                observed.append(next(iter(inputs.values())).read_bytes())
                for output in outputs.values(): output.write_bytes(body if 'driver' in str(output) else b'actual load object')
                log.parent.mkdir(parents=True, exist_ok=True)
                log.write_bytes(self.logs()['codegen.gz'])
                return 0, ''
            with patch.object(run, 'cached_command', compile_real):
                self.assertEqual(run.assemble_all(self.root, result, None, inventory, rows, 1), [0])
            self.assertEqual(observed, [body, body])
            self.assertFalse((self.root/'loads/0').exists())

    def failure(self):
        return dict(verification='link_failure', verifier_class='component_link',
                    verifier_message='actual driver diagnostic', admitted=False,
                    own_body_verdict='not_checked')

    def failed_logs(self, terminal='driver', rc=1, standalone=True):
        names = ['driver'] if standalone else ['source', 'driver', 'types', 'codegen']
        return {name+'.gz':gzip.compress(json.dumps(dict(rc=rc if name==terminal else 0)).encode()
                    +b'\nactual '+name.encode()+b' output') for name in names[:names.index(terminal)+1]}

    def test_failure_restores_exact_diagnostics_without_object_or_body_verdict(self):
        plan = self.plan()
        identities = plan.failure_identities('source hash', 'root', ['root','callee'], True)
        row = self.failure(); logs = self.failed_logs()
        self.assertTrue(plan.save_failure(identities, 'driver', row, logs))
        restored = dict(admitted=False, own_body_verdict='not_checked', verification='pending')
        target = self.root/'failed'
        self.assertTrue(plan.restore_failure(identities, 12, target, restored))
        self.assertEqual(restored['verifier_message'], row['verifier_message'])
        self.assertEqual(restored['verification'], 'link_failure')
        self.assertEqual(restored['own_body_verdict'], 'not_checked')
        self.assertFalse(restored['admitted'])
        self.assertFalse((target/'load-objects').exists())
        self.assertEqual((target/'link/12/driver.gz').read_bytes(),logs['driver.gz'])

    def test_failure_prefix_survives_only_unreached_tool_changes(self):
        plan = self.plan()
        identities = plan.failure_identities('input', 'root', ['root','callee'], False)
        self.assertTrue(plan.save_failure(identities,'driver',self.failure(),self.failed_logs(standalone=False)))
        for name in ['pass.so','llc-18']:
            path=self.root/name;path.write_bytes(path.read_bytes()+b'changed unreached tool')
        new=self.plan()
        self.assertTrue(new.restore_failure(new.failure_identities('input','root',['root','callee'],False),0,self.root/'hit',self.failure()))
        for source,members,route in [('changed body/prototype/storage',['root','callee'],False),
                                      ('input',['root','other'],False),('input',['root','callee'],True)]:
            self.assertFalse(new.restore_failure(new.failure_identities(source,'root',members,route),0,self.root/'miss',self.failure()))
        for name in ['driver','linker','vmlinux.btf']:
            path=self.root/name;original=path.read_bytes();path.write_bytes(original+b'changed reached tool')
            fresh=self.plan()
            self.assertFalse(fresh.restore_failure(fresh.failure_identities('input','root',['root','callee'],False),0,self.root/'miss',self.failure()))
            path.write_bytes(original)
        self.cache.context={'canonical':'changed'}
        fresh=self.plan()
        self.assertFalse(fresh.restore_failure(fresh.failure_identities('input','root',['root','callee'],False),0,self.root/'miss',self.failure()))

    def test_direct_failure_reuses_guest_changes_without_body_verdict(self):
        self.cache.context = {'llvm':'fixed library', 'image':'first image', 'btf':'first guest BTF'}
        plan = self.plan(); ids = plan.failure_identities('input', 'root', [], True)
        self.assertTrue(plan.save_failure(ids, 'driver', self.failure(), self.failed_logs()))
        self.cache.context = {'llvm':'fixed library', 'image':'changed image', 'btf':'changed guest BTF'}
        new = self.plan(); row = dict(self.failure(), admitted=False, own_body_verdict='not_checked')
        self.assertTrue(new.restore_failure(new.failure_identities('input', 'root', [], True), 0, self.root/'hit', row))
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertFalse((self.root/'hit/load-objects').exists())
        self.cache.context['llvm'] = 'changed library'
        fresh = self.plan()
        self.assertFalse(fresh.restore_failure(fresh.failure_identities('input', 'root', [], True), 0, self.root/'miss', self.failure()))

    def test_failed_lowering_depends_on_reached_pipeline(self):
        plan=self.plan();ids=plan.failure_identities('input','root',['root','callee'],False)
        row=dict(self.failure(),verifier_class='linked_types')
        self.assertTrue(plan.save_failure(ids,'types',row,self.failed_logs('types',standalone=False)))
        (self.root/'pass.so').write_bytes(b'changed reached types pass')
        new=self.plan()
        self.assertFalse(new.restore_failure(new.failure_identities('input','root',['root','callee'],False),0,self.root/'miss',row))

    def test_source_failure_survives_unreached_driver_change(self):
        plan=self.plan();ids=plan.failure_identities('input','root',['root','callee'],False)
        logs=self.failed_logs('source',standalone=False)
        self.assertTrue(plan.save_failure(ids,'source',self.failure(),logs))
        (self.root/'driver').write_bytes(b'changed unreached driver')
        new=self.plan()
        self.assertTrue(new.restore_failure(new.failure_identities('input','root',['root','callee'],False),0,self.root/'hit',self.failure()))

    def test_transient_or_incomplete_preparations_never_become_terminal_failures(self):
        plan=self.plan();ids=plan.failure_identities('input','root',[],True)
        for rc in [0,-9,124]:
            self.assertFalse(plan.save_failure(ids,'driver',self.failure(),self.failed_logs(rc=rc)))
        self.assertFalse(plan.save_failure(ids,'driver',self.failure(),{}))
        self.assertFalse(plan.save_failure(ids,'source',self.failure(),self.failed_logs()))
        linked=plan.failure_identities('input','root',[],False)
        logs=self.failed_logs(standalone=False);logs['source.gz']=self.logs(1)['codegen.gz']
        self.assertFalse(plan.save_failure(linked,'driver',self.failure(),logs))
        self.assertFalse(plan.restore_failure(ids,0,self.root/'miss',self.failure()))

    def test_assembly_workflow_restores_failure_without_compiler_or_scratch(self):
        inventory=[dict(id='0',function='root',callees='callee',indirect='0'),
                   dict(id='1',function='callee',callees='',indirect='0')]
        rows={0:dict(function='root',compiled=True,verification='pending',admitted=False),
              1:dict(function='callee',compiled=False,verification='pending')}
        result=self.root/'prepared-failure';body=b'actual typed root with unresolved callee'
        run.packed(result/'units/0.bc.gz',body)
        with patch.object(run,'CACHE',self.cache),patch.object(run,'CANONICAL',self.root), \
             patch.object(run,'FROZEN_STAGES',[('types',['pass'],'lower,verify')]), \
             patch.object(run,'environment',return_value={}), \
             patch('compile_results.shutil.which',side_effect=lambda name:str(self.root/name)):
            plan=PreparationResults(run,self.root)
            ids=plan.failure_identities(content(body),'root',['root','callee'],True)
            calls=[]
            def fail_driver(_,argv,log,inputs,outputs,env=None):
                calls.append((next(iter(inputs.values())).read_bytes(),Path(argv[0]).name))
                log.parent.mkdir(parents=True,exist_ok=True)
                log.write_bytes(gzip.compress(b'{"rc": 1}\nactual driver diagnostic'))
                return 1,'actual driver diagnostic'
            with patch.object(run,'cached_command',fail_driver):
                self.assertEqual(run.assemble_all(self.root,result,None,inventory,rows,1),[])
            self.assertEqual(calls,[(body,'driver')])
            rows[0]['verification']='pending'
            with patch.object(run,'cached_command',side_effect=AssertionError('failure restore ran compiler')), \
                 patch('preparation_results.PreparationResults',side_effect=AssertionError('stale helper API')):
                self.assertEqual(run.assemble_all(self.root,result,None,inventory,rows,1),[])
            self.assertFalse((self.root/'loads/0').exists())
            self.assertFalse((result/'load-objects').exists())
            self.assertEqual(rows[0]['blocking_callees'],['callee'])
            self.assertEqual(rows[0]['verifier_message'],'actual driver diagnostic')
            self.assertEqual(rows[0]['verification'],'link_failure')




if __name__ == '__main__':
    unittest.main()
