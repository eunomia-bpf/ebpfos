import unittest
from unittest.mock import patch
import hub_checks
from pathlib import Path
import tempfile
import json,gzip


class HubChecks(unittest.TestCase):
    def test_matching_image_library_and_frozen_native_list_are_used(self):
        import os
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); image=root/'image'; build=root/'build'; raw=root/'raw'
            archive=image/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
            archive.parent.mkdir(parents=True);archive.write_bytes(b'matching image library')
            native=root/'native.def';native.write_bytes(b'actual frozen native list\n')
            runner=SimpleNamespace(KERNEL_BUILD=image,NATIVE_SET=native,
                libbpf_archive=lambda:Path(os.environ.get('EBPFOS_LIBBPF_ARCHIVE',str(root/'source/tools/lib/bpf/libbpf.a'))))
            with patch.dict(os.environ,{},clear=True):
                selected=hub_checks.configure_scope_inputs(runner,build,raw)
                self.assertEqual(selected,archive.resolve())
                self.assertEqual(runner.libbpf_archive(),selected)
            self.assertEqual((build/'inputs/native-set.def').read_bytes(),native.read_bytes())
            self.assertEqual(gzip.decompress((raw/'native-set.def.gz').read_bytes()),native.read_bytes())

    def test_explicit_missing_library_is_not_silently_replaced(self):
        import os
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);archive=root/'image/tools/bpf/resolve_btfids/libbpf/libbpf.a'
            archive.parent.mkdir(parents=True);archive.write_bytes(b'other archive')
            runner=SimpleNamespace(KERNEL_BUILD=root/'image',NATIVE_SET=None,
                libbpf_archive=lambda:Path(os.environ['EBPFOS_LIBBPF_ARCHIVE']))
            with patch.dict(os.environ,{'EBPFOS_LIBBPF_ARCHIVE':str(root/'missing')},clear=True):
                with self.assertRaises(FileNotFoundError):
                    hub_checks.configure_scope_inputs(runner,root/'build',root/'raw')
                self.assertEqual(os.environ['EBPFOS_LIBBPF_ARCHIVE'],str(root/'missing'))

    def test_scope_keeps_ordinary_edges_but_stops_at_actual_native_imports(self):
        root=next(iter(hub_checks.HUBS))
        graph={root:dict(callees='hardware,ordinary',native_callees='hardware'),
               'hardware':dict(callees='native_body_internals',native_entry='hardware'),
               'ordinary':dict(callees='real_callee'), 'real_callee':dict(callees='')}
        self.assertEqual(hub_checks.source_closure(graph),{root,'ordinary','real_callee'})
        graph[root]['native_callees']=''
        self.assertEqual(hub_checks.source_closure(graph),{root,'hardware','ordinary','real_callee'})

    def test_apic_alias_requires_prepared_native_entry_and_no_ebpf_credit(self):
        from native_dependencies import native_rows
        name='__ebpfos_bound_apic_call_read';target='__SCT__apic_call_read'
        graph={target:dict(id='1',function=target,callees='',native_entry='')}
        self.assertIsNone(hub_checks.native_hub_entry(name,graph))
        graph[target]['native_entry']=target
        self.assertEqual(hub_checks.native_hub_entry(name,graph),target)
        self.assertEqual(hub_checks.source_closure(graph),{target})
        row=native_rows(graph.values())[1]
        self.assertFalse(row['compiled']);self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'],'native')

    def test_completed_new_scope_retires_old_retry_work_without_changing_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'.build').mkdir()
            state=root/'.build/wk-hub-checks-state.json'
            state.write_text(json.dumps(dict(cursor='old-cursor',last_completed='previous-good',
                incomplete=['frozen-missing-header'],guest_context=['image','btf'])))
            history=root/'failed-analysis.md';history.write_text('prior scope failed; no verdict\n')
            class EndLoop(Exception):pass
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'git',return_value='old-cursor'), \
                 patch.object(hub_checks,'pushed_events',return_value=['new-rule']), \
                 patch.object(hub_checks,'rule_change',return_value=['compiler.cpp']), \
                 patch.object(hub_checks,'latest_prepared_parent',return_value=root/'parent'), \
                 patch.object(hub_checks,'previous_hub_result',return_value=('new',dict(image='image',btf='btf'))), \
                 patch.object(hub_checks.subprocess,'run',return_value=type('Completed',(),{'returncode':0})()) as executed, \
                 patch.object(hub_checks.time,'sleep',side_effect=EndLoop):
                with self.assertRaises(EndLoop):hub_checks.watch(root/'parent')
            saved=json.loads(state.read_text())
            self.assertEqual(saved['last_completed'],'new-rule')
            self.assertEqual(saved['incomplete'],[])
            self.assertEqual(executed.call_count,1)
            self.assertEqual(history.read_text(),'prior scope failed; no verdict\n')

    def test_captured_tool_stderr_survives_scope_failure_publication(self):
        import subprocess
        failure=subprocess.CalledProcessError(1,['clang++','-MM'],
            output=b'actual dependency scan\n',stderr=b"fatal error: 'missing.h' file not found\n")
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'results').mkdir()
            with patch.object(hub_checks,'ROOT',root), \
                 patch.object(hub_checks,'scoped',side_effect=failure), \
                 patch.object(hub_checks,'publish') as published, \
                 patch.object(hub_checks,'retain_scope_manifests'),patch.object(hub_checks,'retire_scope'):
                with self.assertRaisesRegex(RuntimeError,'missing.h'):hub_checks.check('revision',root/'parent')
            error=published.call_args.args[2]
            self.assertIn('actual dependency scan',error)
            self.assertIn("'missing.h' file not found",error)
            raw=next((root/'results').glob('wk-hubs-*'))
            self.assertIn(failure.stderr,gzip.decompress((raw/'failure.txt.gz').read_bytes()))

    def test_comparison_prefers_matching_guest_and_population_over_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'results/wk-hubs-20261012T000005Z'
            rows=[dict(function=name,compiled=True,own_body_verdict='rejected',reason='barrier')
                  for name in list(hub_checks.HUBS)[:2]]
            current=dict(image='full',btf='full-btf',rows=rows,closed_names=[])
            same=root/'results/wk-hubs-20261012T000001Z'
            hub_checks.packed(same/'result.json.gz',current)
            candidate=dict(current,image='candidate',rows=[dict(rows[0]),dict(rows[1],compiled=False)])
            for name,result in [('000002',candidate),('000003',dict(current,btf='different-btf')),
                                ('000004',dict(current,rows=rows[:1])),('000006',current)]:
                hub_checks.packed(root/('results/wk-hubs-20261012T'+name+'Z/result.json.gz'),result)
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'previous_hub_result',return_value=('candidate',candidate)):
                reference,previous,context=hub_checks.comparison_baseline(current,raw)
            self.assertEqual(reference,str(same.relative_to(root)))
            self.assertEqual(context,'same image/BTF and hub population')
            self.assertEqual(hub_checks.hub_comparison(previous,current)['delta']['compiled'],0)
            self.assertEqual(hub_checks.hub_comparison(candidate,current)['delta']['compiled'],1)

    def test_missing_matching_baseline_preserves_labelled_transition(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'results/wk-hubs-20261012T000005Z'
            prior=dict(image='old',btf='old-btf',rows=[])
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'previous_hub_result',return_value=('old',prior)):
                self.assertEqual(hub_checks.comparison_baseline(dict(image='new',btf='new-btf',rows=[]),raw),
                                 ('old',prior,'context or population transition'))

    def test_scope_cleanup_uses_live_policy_after_frozen_imports(self):
        import sys,types
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);raw=root/'scope';raw.mkdir()
            snapshot=root/'frozen';snapshot.mkdir()
            (snapshot/'retention.py').write_text('raise AssertionError("frozen cleanup imported")\n')
            hub_checks.packed(raw/'result.json.gz',{'rows':[]})
            hub_checks.packed(raw/'unused.json.gz',{'published':True})
            stale=types.ModuleType('retention')
            with patch.dict(sys.modules,{'retention':stale}),patch.object(sys,'path',[str(snapshot),*sys.path]):
                hub_checks.retire_scope(raw)
                self.assertIs(sys.modules['retention'],stale)
            self.assertEqual(hub_checks.read(raw/'result.json.gz'),{'rows':[]})
            self.assertFalse((raw/'unused.json.gz').exists())

    def test_published_scope_retains_board_comparison_and_guest_command(self):
        from retention import retire_published_payload
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp)/'scope';(raw/'kvm').mkdir(parents=True)
            hub_checks.packed(raw/'result.json.gz',{'rows':[{'function':'hub','compiled':True}]})
            hub_checks.packed(raw/'hub-comparison.json.gz',{'delta':{'compiled':0}})
            (raw/'per-function.jsonl.gz').write_bytes(gzip.compress(b'published table'))
            (raw/'kvm/0.tar.gz').write_bytes(b'published duplicate triplets')
            command=b'{"argv":["qemu","-smp","4","-m","4096"]}\n'
            (raw/'kvm/0.serial.gz').write_bytes(gzip.compress(command+b'published serial tail\n'))
            retire_published_payload(raw,keep={'result.json.gz','hub-comparison.json.gz'})
            self.assertEqual(hub_checks.read(raw/'result.json.gz')['rows'][0]['function'],'hub')
            self.assertEqual(hub_checks.read(raw/'hub-comparison.json.gz')['delta']['compiled'],0)
            self.assertEqual(gzip.decompress((raw/'kvm/0.serial.gz').read_bytes()),command)
            self.assertFalse((raw/'per-function.jsonl.gz').exists())
            self.assertFalse((raw/'kvm/0.tar.gz').exists())

    def test_only_hubs_and_real_reachable_definitions_are_selected(self):
        root=next(iter(hub_checks.HUBS))
        graph={root:dict(callees='real_callee,missing_binding'),
               'real_callee':dict(callees=root),
               'unrelated':dict(callees='another_unrelated')}
        self.assertEqual(hub_checks.source_closure(graph),{root,'real_callee'})

    def test_all_pushed_revisions_survive_a_long_running_check(self):
        with patch.object(hub_checks,'git',return_value='third\nsecond\nsecond\nfirst\nolder'):
            self.assertEqual(hub_checks.pushed_events('first'),['second','third'])

    def test_rule_pushes_include_shared_headers_but_skip_report_only_pushes(self):
        paths='docs/report.md\ntools/componentizer/plan/asm_user_window.h\nexperiments/wk-whole-kernel/hubs.json\nexperiments/wk-whole-kernel/pipeline.py'
        with patch.object(hub_checks,'git',return_value=paths):
            self.assertEqual(hub_checks.rule_change('before','after'),[
                'tools/componentizer/plan/asm_user_window.h','experiments/wk-whole-kernel/pipeline.py'])

    def test_helper_that_never_starts_is_not_an_admitted_closure_body(self):
        checks=[dict(function='root',verdict='admitted')]
        self.assertEqual(hub_checks.missing_global_checks({'root','real_helper'},checks),['real_helper'])
        checks.append(dict(function='real_helper',verdict='admitted'))
        self.assertEqual(hub_checks.missing_global_checks({'root','real_helper'},checks),[])

    def test_snapshot_dependency_repair_restarts_failed_scopes(self):
        paths='experiments/wk-whole-kernel/hub_sources.py\ntools/kvm_guest.py\nexperiments/wk-whole-kernel/hub_checks.py\ndocs/lessons/frozen-compiler-header-layout.md'
        with patch.object(hub_checks,'git',return_value=paths):
            self.assertEqual(hub_checks.rule_change('before','after'),[
                'experiments/wk-whole-kernel/hub_sources.py','tools/kvm_guest.py',
                'experiments/wk-whole-kernel/hub_checks.py'])

    def test_hub_delta_ignores_growth_in_real_callee_population(self):
        rows=[dict(function=name,compiled=False,own_body_verdict='not compiled',reason='missing body') for name in hub_checks.HUBS]
        previous=dict(rows=rows,closed_names=[],compiled=10,admitted=4,closure_complete=4)
        current=dict(rows=rows,closed_names=['new_real_callee'],compiled=18,admitted=8,closure_complete=8)
        self.assertEqual(hub_checks.hub_comparison(previous,current)['delta'],dict(compiled=0,own_body_admitted=0,closure_complete=0))

    def test_named_hub_success_does_not_imply_closure_or_erase_diagnostic(self):
        rows=[dict(function=name,compiled=False,own_body_verdict='not compiled',reason='missing body') for name in hub_checks.HUBS]
        previous=dict(rows=rows,closed_names=[])
        changed=[dict(row) for row in rows]
        changed[0].update(compiled=True,own_body_verdict='admitted',reason='later real callee rejects')
        comparison=hub_checks.hub_comparison(previous,dict(rows=changed,closed_names=[]))
        self.assertEqual(comparison['delta'],dict(compiled=1,own_body_admitted=1,closure_complete=0))
        self.assertIn(changed[0]['function'],comparison['verdict_changes'])
        self.assertEqual(comparison['diagnostic_changes'][changed[0]['function']]['current'],'later real callee rejects')
        self.assertIsNone(hub_checks.hub_comparison(None,previous))

    def test_previous_completed_measurement_reads_legacy_board_link(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);here=root/'experiments/wk-whole-kernel';here.mkdir(parents=True)
            reference='results/wk-hubs-20261012T004324528629Z'
            expected=dict(rows=[],closed_names=[])
            hub_checks.packed(root/reference/'result.json.gz',expected)
            (here/'hubs.json').write_text(json.dumps(dict(note='[CSV](../../docs/history/wk-runs/wk-hubs-20261012T004324528629Z.md)')))
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'HERE',here):
                self.assertEqual(hub_checks.previous_hub_result(),(reference,expected))

    def test_pending_publication_retries_concurrent_remote_ref_race(self):
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);here=root/'experiments/wk-whole-kernel';here.mkdir(parents=True)
            raw=root/'results/wk-hubs-control';raw.mkdir(parents=True)
            (root/'docs/history/wk-runs').mkdir(parents=True)
            pushes=[]
            def invoke(args,**kwargs):
                if args[:2]==['git','push']:
                    pushes.append(args)
                    if len(pushes)==1:return subprocess.CompletedProcess(args,1,b'cannot lock ref refs/heads/main: expected older head')
                return subprocess.CompletedProcess(args,0,b'OK')
            def published(args,**kwargs):
                return (root/args[-1].split(':',1)[1]).read_bytes()
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'HERE',here),patch.object(hub_checks.subprocess,'run',side_effect=invoke),patch.object(hub_checks.subprocess,'check_output',side_effect=published),patch.object(hub_checks.time,'sleep'):
                hub_checks.publish(raw,'pushed-revision',pending=True)
            self.assertEqual(len(pushes),2)
            self.assertTrue((root/'docs/history/wk-runs/wk-hubs-control.csv').is_file())

    def test_rejected_push_accepts_only_exact_published_evidence(self):
        import subprocess
        for matching in (True,False):
            with self.subTest(matching=matching),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);here=root/'experiments/wk-whole-kernel';here.mkdir(parents=True)
                raw=root/'results/wk-hubs-control';raw.mkdir(parents=True)
                (root/'docs/history/wk-runs').mkdir(parents=True)
                hub_checks.packed(raw/'unpublished-payload.json.gz',{'real':True})
                def invoke(args,**kwargs):
                    failed=args[:2]==['git','push']
                    return subprocess.CompletedProcess(args,int(failed),b'remote rejected main -> main (failed)' if failed else b'OK')
                def published(args,**kwargs):
                    return (root/args[-1].split(':',1)[1]).read_bytes() if matching else b'older remote evidence'
                with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'HERE',here),patch.object(hub_checks.subprocess,'run',side_effect=invoke),patch.object(hub_checks.subprocess,'check_output',side_effect=published):
                    if matching:hub_checks.publish(raw,'pushed-revision',pending=True)
                    else:
                        with self.assertRaisesRegex(RuntimeError,'hub publication failed'):
                            hub_checks.publish(raw,'pushed-revision',pending=True)
                self.assertTrue((raw/'unpublished-payload.json.gz').is_file())

    def test_guest_follow_waits_for_new_full_preparation_context(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);old=root/'results/wk-20261011T210138Z';new=root/'results/wk-20261011T235356Z'
            old.mkdir(parents=True);new.mkdir()
            (old/'identity.json.gz').touch();(old/'prepared-image.json.gz').touch();(new/'identity.json.gz').touch()
            with patch.object(hub_checks,'ROOT',root):
                self.assertEqual(hub_checks.latest_prepared_parent(old),old)
                (new/'prepared-image.json.gz').touch()
                self.assertEqual(hub_checks.latest_prepared_parent(old),new)

    def test_prepared_guest_transition_ignores_run_and_compiler_only_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            parent=Path(directory)
            identity=dict(source_key='first',input={'image.bzImage':'old-image','vmlinux.btf':'old-btf'})
            hub_checks.packed(parent/'identity.json.gz',identity)
            before=hub_checks.prepared_guest_context(parent)
            identity['source_key']='next-compiler'
            hub_checks.packed(parent/'identity.json.gz',identity)
            self.assertEqual(hub_checks.prepared_guest_context(parent),before)
            identity['input'].update({'image.bzImage':'new-image','vmlinux.btf':'new-btf'})
            hub_checks.packed(parent/'identity.json.gz',identity)
            self.assertEqual(hub_checks.prepared_guest_context(parent),['new-image','new-btf'])

    def test_watch_refreshes_guest_without_a_push_and_keeps_failed_context_pending(self):
        import subprocess
        for rc in (0,1):
            with self.subTest(rc=rc),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);(root/'.build').mkdir()
                old=root/'results/wk-20261012T000001Z';new=root/'results/wk-20261012T000002Z'
                for parent,image in [(old,'old'),(new,'new')]:
                    parent.mkdir(parents=True)
                    hub_checks.packed(parent/'identity.json.gz',dict(input={'image.bzImage':image,'vmlinux.btf':image+'-btf'}))
                    (parent/'prepared-image.json.gz').touch()
                state=root/'.build/wk-hub-checks-state.json'
                state.write_text(json.dumps(dict(cursor='unchanged-source',last_completed='before',incomplete=[],guest_context=['old','old-btf'])))
                with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'git',return_value='unchanged-source'),patch.object(hub_checks,'pushed_events',return_value=[]),patch.object(hub_checks,'previous_hub_result',return_value=('new-result',dict(image='new',btf='new-btf'))),patch.object(hub_checks.subprocess,'run',return_value=subprocess.CompletedProcess([],rc)) as invoke,patch.object(hub_checks.time,'sleep',side_effect=StopIteration):
                    with self.assertRaises(StopIteration):hub_checks.watch(old)
                self.assertEqual(invoke.call_count,1)
                self.assertEqual(invoke.call_args.args[0][-1],str(new))
                saved=json.loads(state.read_text())
                self.assertEqual(saved['cursor'],'unchanged-source')
                self.assertEqual(saved['guest_context'],['old','old-btf'] if rc else ['new','new-btf'])
                self.assertEqual(saved['incomplete'],['unchanged-source'] if rc else [])

    def test_candidate_image_label_does_not_relabel_full_totals_or_other_hubs(self):
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);here=root/'experiments/wk-whole-kernel';here.mkdir(parents=True)
            (root/'docs/history/wk-runs').mkdir(parents=True)
            raw=root/'results/wk-hubs-candidate';raw.mkdir(parents=True)
            names=list(hub_checks.HUBS)
            rows=[dict(function=n,compiled=False,own_body_verdict='not compiled',reason='barrier',owner=hub_checks.HUBS[n]) for n in names]
            (here/'hubs.json').write_text(json.dumps(dict(rows=rows,note='previous image')))
            (here/'STATUS.md').write_text('# Whole-image batch\n\nFull verifier image `full12345678`; totals 10/3/2.\n')
            hub_checks.packed(raw/'result.json.gz',dict(rows=rows[:2],image='candidate123'+('0'*52),required_real_units=2,compiled=0,admitted=0,closure_complete=0,closed_names=[]))
            def published(args,**kwargs):return (root/args[-1].split(':',1)[1]).read_bytes()
            with patch.object(hub_checks,'ROOT',root),patch.object(hub_checks,'HERE',here),\
                 patch.object(hub_checks.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'OK')),\
                 patch.object(hub_checks.subprocess,'check_output',side_effect=published):
                hub_checks.publish(raw,'pushed-revision')
            text=(here/'STATUS.md').read_text()
            self.assertIn('verifier image `candidate123`',text)
            self.assertIn('Full verifier image `full12345678`; totals 10/3/2.',text)
            self.assertIn('Measured hubs: '+', '.join(names[:2])+';',text)
            self.assertEqual(json.loads((here/'hubs.json').read_text())['rows'],rows)

    def test_scoped_manifests_leave_full_completed_quota_intact(self):
        from cache import Cache
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cache=Cache(root/'results/wk-cache',root/'results/wk-hubs-third')
            self.addCleanup(cache.close)
            manifests=cache.root/'manifests';manifests.mkdir(exist_ok=True)
            names=['wk-full-first','wk-full-second','wk-hubs-first','wk-hubs-second','wk-hubs-third']
            # Reproduce the original quota bug using the actual cache pruner.
            for n,name in enumerate(names):
                hub_checks.packed(manifests/(name+'.json.gz'),dict(complete=True,observed_unix=n,records=[],blobs=[],run=str(root/'results'/name)))
            cache.lease.close();cache.prune()
            self.assertFalse((manifests/'wk-full-first.json.gz').exists())
            self.assertFalse((manifests/'wk-full-second.json.gz').exists())
            for n,name in enumerate(names):
                hub=name.startswith('wk-hubs-')
                data=dict(complete=not hub,observed_unix=n,records=[],blobs=[],run=str(root/'results'/name))
                if hub:data['scoped_complete']=True
                hub_checks.packed(manifests/(name+'.json.gz'),data)
            with patch.object(hub_checks,'ROOT',root):hub_checks.retain_scope_manifests(root/'results/wk-hubs-third')
            cache.prune()
            self.assertTrue((manifests/'wk-full-first.json.gz').exists())
            self.assertTrue((manifests/'wk-full-second.json.gz').exists())
            self.assertFalse((manifests/'wk-hubs-first.json.gz').exists())
            self.assertTrue((manifests/'wk-hubs-second.json.gz').exists())
