"""Keep linked compiler stops distinct from body verdicts, grouped by cause."""
import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from unittest.mock import patch
import report

from report import cause, compiler_cause, failure_clusters, owner, refresh_preparation_failures, incremental_measurement


class SavedReportClock(unittest.TestCase):
    def test_completed_cache_clock_does_not_replace_original_phase_time(self):
        prior = dict(incremental=dict(pre_report_seconds=10117.349645284005,
                                     operations=dict(stock_load_executed=17245)))
        metrics = dict(complete=True, elapsed_seconds=10513.4, operations=dict(stock_load_executed=17245))
        saved = copy.deepcopy(prior)
        self.assertEqual(incremental_measurement(metrics, prior), prior['incremental'])
        self.assertEqual(prior, saved)

    def test_first_publication_records_its_actual_phase_snapshot(self):
        metrics = dict(complete=False, elapsed_seconds=42.5, operations=dict(stock_load_reused=12))
        self.assertEqual(incremental_measurement(metrics),
                         dict(pre_report_seconds=42.5, operations=dict(stock_load_reused=12)))


class LinkedCompilerCauses(unittest.TestCase):
    def test_undefined_null_guard_roots_share_the_actual_cause(self):
        expected='types: checked NULL use: undefined pointer requires a defined source operand'
        rows=[dict(compiled=False,compiler_stage='types',compiler_message=
              'error: checked NULL use: '+name+': undefined pointer requires a defined source operand')
              for name in ['sched_cpu_wait_empty','fair_server_pick_task','long_'*30]]
        saved=copy.deepcopy(rows)
        self.assertEqual({cause(r)for r in rows},{expected})
        for label in ['types: error: checked NULL use: pick_next_task_fair: undefined pointer requires a defined source ',
                      'types: error: checked NULL use: fair_server_pick_task: undefined pointer requires a defined sourc']:
            self.assertEqual(report.normalize_cause_label(label),expected)
        other=dict(rows[0],compiler_message='error: checked NULL use: root: NULL conflicts with native source operation')
        self.assertNotEqual(cause(other),expected)
        self.assertEqual(rows,saved)

    def test_legacy_unsupported_opcode_is_not_displayed_as_resolved(self):
        rows=[dict(function='caller'+str(i),compiled=False,admitted=False,
                   compiler_cause=label,idiom_candidates=[])
              for i,label in enumerate(['codegen: unsupported LLVM opcode',
                                        'codegen: unimplemented opcode'])]
        before=copy.deepcopy(rows)
        clusters=failure_clusters(rows)
        self.assertEqual(len(clusters),1)
        self.assertEqual(clusters[0]['cause'],'codegen: unimplemented opcode')
        self.assertEqual(clusters[0]['functions'],2)
        displayed=report.page_clusters(clusters)
        self.assertEqual([r['functions']for r in displayed
                          if r['cause']=='codegen: unimplemented opcode'],[2])
        self.assertEqual(rows,before)
        self.assertEqual(report.normalize_cause_label('assembly: opcode=RDPMC; effect instruction requires its lowering: RDPMC'),
                         'assembly: opcode=RDPMC; effect instruction requires its lowering: RDPMC')

    def test_native_packet_targets_do_not_truncate_and_split_the_shared_cause(self):
        rows = [dict(compiled=False, compiler_stage='native-reconcile',
                     compiler_message='LLVM ERROR: native-set __ebpfos_bound_tp_func_' + name +
                     ': unresolved compiler packet ABI at native boundary')
                for name in ['cpuhp_multi_enter', 'signal_generate']]
        before = copy.deepcopy(rows)
        expected = 'native-reconcile: unresolved compiler packet ABI at native boundary'
        self.assertEqual({cause(row) for row in rows}, {expected})
        for row in rows:
            label, diagnostic = compiler_cause(row, row['compiler_message'] + '\nstack trace\n')
            self.assertEqual(label, expected)
            self.assertEqual(diagnostic, row['compiler_message'])
        self.assertEqual(rows, before)
        other = dict(rows[0], compiler_message=rows[0]['compiler_message'].replace(
                     'at native boundary', 'has a different source signature'))
        self.assertNotEqual(cause(other), expected)

    def test_pointer_exchange_opcodes_share_the_typed_storage_stop(self):
        rows=[dict(compiled=False,compiler_cause='assembly: opcode='+opcode+
                   '; pointer exchange requires source alignment and typed pointer storage')
              for opcode in ['XCHG64rm','CMPXCHG64rm']]
        saved=copy.deepcopy(rows)
        self.assertEqual({cause(row)for row in rows},
            {'assembly: pointer exchange requires source alignment and typed pointer storage'})
        self.assertEqual(rows,saved)
        other='assembly: opcode=CMPXCHG64rm; unimplemented instruction'
        self.assertEqual(report.normalize_cause_label(other),other)

    def test_btf_pointee_names_do_not_split_the_same_offset_check(self):
        rows = [dict(compiled=True, verification='verifier_failure',
                     verifier_class='other',
                     verifier_message=f'R2 is ptr_{name} invalid variable offset: off=16, var_off=(0x0; 0xff)')
                for name in ['root_domain', 'cpumask', '__btf_global_storage_7554']]
        before = copy.deepcopy(rows)
        keys = {cause(row) for row in rows}
        self.assertEqual(keys, {'other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #)'})
        self.assertEqual(rows, before)
        self.assertEqual(report.normalize_cause_label(next(iter(keys))), next(iter(keys)))

    def test_negative_btf_access_keeps_a_different_cause_and_non_btf_types(self):
        keys = {cause(dict(compiled=True, verification='verifier_failure',
                          verifier_class='other',
                          verifier_message=f'R1 is ptr_{name} invalid negative access: off=-16'))
                for name in ['list_head', 'sched_dl_entity']}
        self.assertEqual(keys, {'other: # is ptr_<type> invalid negative access: off=-#'})
        self.assertNotEqual(next(iter(keys)), cause(dict(compiled=True,
            verification='verifier_failure', verifier_class='other',
            verifier_message='R1 is ptr_list_head invalid variable offset: off=16, var_off=(0; 255)')))
        for text in ['other: R1 is map_value invalid negative access: off=-16',
                     "pointer_provenance: R1 invalid mem access 'scalar'",
                     'other: pointer store: destination is not writable']:
            self.assertEqual(report.normalize_cause_label(text), text)

    def test_native_frame_setup_and_kernel_storage_have_their_actual_owners(self):
        self.assertEqual(owner('native-reconcile: LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR', []), 'WK')
        self.assertEqual(owner('native-reconcile: LLVM ERROR: native inline template target differs from source module', []), 'SC')
        self.assertEqual(owner('kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage', []), 'U')
        self.assertEqual(owner('native-boundary: outside module function lacks a checked native binding', []), 'P')
        self.assertEqual(owner('btf_prototype: native argument pointee must be scalar or a scalar-only struct', []), 'V')

    def test_compiled_dependency_error_survives_later_import_progress(self):
        rows=[]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for index, provider in enumerate(['entity_lag', 'another_provider'], 1):
                logs=root/'link'/str(index); logs.mkdir(parents=True)
                text=('component unit ABI mismatch: '+provider+'\n'
                      'compiled_argument_extensions cpudl_clear attributes=1\n'
                      'restored_packet_import __update_load_avg_se calls=1\n')
                (logs/'compiled-dependencies.gz').write_bytes(gzip.compress(
                    (json.dumps(dict(rc=1))+'\n'+text).encode()))
                rows.append(dict(id=index,function='caller'+str(index),compiled=True,
                    admitted=False,verification='link_failure',verifier_class='component_link',
                    verifier_message=text.splitlines()[-1],own_body_verdict='not_checked'))
            with patch('run.message', return_value='restored_packet_import stale calls=1'):
                refresh_preparation_failures(root,rows)
        self.assertEqual({cause(row) for row in rows},
                         {'component_link: component unit ABI mismatch: <symbol>'})
        self.assertTrue(all(row['preparation_stage']=='compiled-dependencies'
                            and row['preparation_rc']==1 for row in rows))
        self.assertTrue(all(not row['admitted'] and row['own_body_verdict']=='not_checked'
                            for row in rows))
        self.assertTrue(rows[0]['verifier_message'].endswith('entity_lag'))

    def test_provider_names_do_not_split_linker_type_mechanisms(self):
        rows=[]
        for name in ['update_curr_dl_se','__wake_up_common_lock']:
            row=dict(compiled=True,verification='link_failure',verifier_class='component_link',
                     verifier_message='component unit source type mismatch: '+name)
            rows.append(row)
            self.assertEqual(cause(row),'component_link: component unit source type mismatch: <symbol>')
            saved=dict(row,verifier_class='linked_source',
                       preparation_cause='component_link: component unit source type mismatch: '+name)
            self.assertEqual(cause(saved),cause(row))
            self.assertTrue(row['verifier_message'].endswith(name))
        self.assertEqual(report.normalize_cause_label('component_link: component unit ABI mismatch: cpupri_set'),
                         'component_link: component unit ABI mismatch: <symbol>')
        self.assertNotEqual(cause(rows[0]),report.normalize_cause_label('component_link: component unit ABI mismatch: cpupri_set'))

    def test_module_cut_refusal_survives_successful_native_pass_log(self):
        for warning in ['', 'native inline helper in caller: refused frame; uses existing lowering\n']:
            row=dict(id=1,function='caller',compiled=False,compiler_stage='native-boundary',
                     compiler_message='outside module functions cannot become BPF support: helper',
                     compiler_cause='native-boundary: outside module function lacks a checked native binding')
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);logs=root/'compile/1';logs.mkdir(parents=True)
                (logs/'native-boundary.gz').write_bytes(gzip.compress((
                    json.dumps(dict(rc=0))+'\n'+warning+'{"native_entries":4}\n').encode()))
                report.enrich_compiler_failures(root,[row])
            self.assertEqual(row['compiler_cause'],'native-boundary: outside module function lacks a checked native binding')
            self.assertEqual(row['compiler_diagnostic'],'outside module functions cannot become BPF support: helper')

    def test_original_body_scope_refusal_recovers_from_older_progress_relabel(self):
        for prior in ['', '{"native_entries":4}',
                      'native inline helper in caller: refused frame; uses existing lowering']:
            row=dict(id=1,function='caller',compiled=False,compiler_stage='native-boundary',
                compiler_message=prior,native_boundary_scope='post-lowering unit including generated helpers',
                native_boundary_unavailable=['real_original'])
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);logs=root/'compile/1';logs.mkdir(parents=True)
                (logs/'native-boundary.gz').write_bytes(gzip.compress(
                    (json.dumps(dict(rc=0))+'\n'+prior+'\n').encode()))
                report.enrich_compiler_failures(root,[row])
            self.assertEqual(cause(row),'native-boundary: outside original function lacks a checked native binding')
            self.assertEqual(row['compiler_diagnostic'],
                'outside original functions cannot become BPF support: real_original')
            self.assertEqual(owner(cause(row),[]),'P')
            self.assertFalse(row['compiled'])

    def row(self, stage, text, **fields):
        row = dict(id=1, compiled=True, admitted=False, verification='link_failure',
                    verifier_class='linked_'+stage, verifier_message=text,
                    function='root', own_body_verdict='not_checked',
                    idiom_candidates=[], **fields)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);logs=root/'link/1';logs.mkdir(parents=True)
            (logs/(stage+'.gz')).write_bytes(gzip.compress((json.dumps(dict(rc=1))+'\n'+text).encode()))
            refresh_preparation_failures(root,[row])
        return row

    def test_segmented_opcodes_share_actual_missing_cpu_binding(self):
        rows=[]
        for opcode in ['MOV8rm','MOV16rm','MOV32rm','MOV64rm','MOV64mi32']:
            text=f'error: unlowered x86 assembly: segmented opcode={opcode}; typed CPU/context storage binding required in caller_{opcode}'
            row=self.row('assembly-requirements',text)
            rows.append(row)
            self.assertEqual(cause(row), compiler_cause(dict(compiled=False,compiler_stage='assembly-requirements'),text)[0])
            self.assertEqual(owner(cause(row),[]),'U')
        rows[0]['idiom_candidates']=['per_cpu']
        saved=copy.deepcopy(rows)
        clusters=failure_clusters(rows)
        self.assertEqual([(c['cause'],c['functions']) for c in clusters],
                         [('assembly: typed CPU/context storage binding required',5)])
        self.assertEqual(len(clusters[0]['idiom_breakdown']),2)
        self.assertEqual(len(clusters[0]['diagnostic_breakdown']),5)
        self.assertEqual(rows,saved)

    def test_first_requirement_and_exception_kind_remain_distinct(self):
        cpu='error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in caller'
        fault='error: unlowered x86 assembly: exception opcode=MOV64rm type=3 data=3 fixup=.text:9 in caller'
        self.assertEqual(cause(self.row('assembly-requirements',cpu+'\n'+fault)),
                         'assembly: typed CPU/context storage binding required')
        self.assertEqual(cause(self.row('assembly-requirements',fault+'\n'+cpu)),
                         'assembly: Linux exception recovery (MOV64rm, type 3)')
        other=cause(self.row('assembly-requirements',fault.replace('type=3','type=20')))
        self.assertEqual(other,'assembly: Linux exception recovery (MOV64rm, type 20)')
        self.assertEqual(owner(other,[]),'P')

    def test_backend_abi_and_opcode_use_existing_compiler_causes(self):
        for text,expected in [
                ('error: src.c:91:9: in function caller void (ptr): too many args', 'codegen: unsupported argument ABI'),
                ('LLVM ERROR: unimplemented opcode', 'codegen: unimplemented opcode'),
                ("error: couldn't allocate output register for constraint 'q'", 'codegen: x86 inline assembly reached BPF backend')]:
            self.assertEqual(cause(self.row('codegen',text)),expected)

    def test_observed_debug_emitter_crash_is_not_a_generic_bug_report_cause(self):
        for address in ['0x1234', '0x9876']:
            text=('PLEASE submit a bug report and include the crash backtrace.\n'
                  f'#4 {address} llvm::DIE::getUnitDie() const\n'
                  f'#5 {address} llvm::DwarfDebug::finalizeModuleInfo()')
            normalized, diagnostic=compiler_cause(dict(compiler_stage='codegen',compiled=False),text)
            self.assertEqual(normalized,'codegen: LLVM crash during DWARF finalization')
            self.assertEqual(diagnostic,text)
            self.assertEqual(owner(normalized,[]),'WK')
            self.assertEqual(compiler_cause(dict(compiler_stage='codegen',compiled=False),
                'LLVM ERROR: unimplemented opcode\n'+text)[0], 'codegen: unimplemented opcode')

    def test_finite_iterator_crash_ignores_progress_preambles_and_keeps_stack(self):
        rows=[]
        for name,prefix in [('cp_in_range16','halving_loop_bound'),
                            ('check_attach_modify_return','finite_memory_loop_iterator')]:
            text=(f'{prefix} {name} iterations=64\nSCALAR_ARG_PACKETS functions=0\n'
                  'PLEASE submit a bug report and include the crash backtrace.\n'
                  '#5 0x1234 llvm::SplitEdge(llvm::BasicBlock*, llvm::BasicBlock*)\n'
                  '#6 0x5678 ebpfos::FiniteMemoryLoopIterators::lower(llvm::Function&)')
            normalized,diagnostic=compiler_cause(dict(compiler_stage='refine'),text)
            self.assertEqual(diagnostic,text)
            self.assertEqual(owner(normalized,[]),'U')
            self.assertEqual(compiler_cause(dict(compiler_stage='refine'),
                'LLVM ERROR: unimplemented opcode\n'+text)[0],'refine: unimplemented opcode')
            rows.append(dict(function=name,compiled=False,admitted=False,
                compiler_cause=normalized,compiler_diagnostic=diagnostic,idiom_candidates=[]))
        clusters=failure_clusters(rows)
        self.assertEqual([(r['cause'],r['functions']) for r in clusters],
            [('refine: LLVM crash in finite-memory loop edge splitting',2)])
        self.assertEqual(len(clusters[0]['diagnostic_breakdown']),2)

    def test_native_callback_addresses_rank_by_cause_without_splitting_symbols(self):
        rows=[]
        for symbol in ['special_mapping_close', 'other_native_callback']:
            text=f'LLVM ERROR: native function {symbol}: unmaterialized native function address'
            normalized, diagnostic=compiler_cause(dict(compiler_stage='types',compiled=False),text)
            self.assertEqual(normalized,'types: unmaterialized native function address')
            self.assertEqual(diagnostic,text)
            self.assertEqual(owner(normalized,[]),'SC')
            rows.append(dict(function=symbol,compiled=False,admitted=False,
                compiler_cause=normalized,compiler_diagnostic=diagnostic,idiom_candidates=[]))
        clusters=failure_clusters(rows)
        self.assertEqual([(row['cause'],row['functions'],row['owner']) for row in clusters],
            [('types: unmaterialized native function address',2,'SC')])
        self.assertEqual(len(clusters[0]['diagnostic_breakdown']),2)

    def test_native_prototype_mismatches_rank_together_and_retain_callees(self):
        rows=[]
        for symbol in ['__mutex_unlock_slowpath', 'do_getname', 'in_group_p']:
            text=f'LLVM ERROR: native-set {symbol}: source ABI differs from matching-image FUNC_PROTO'
            normalized,diagnostic=compiler_cause(dict(compiler_stage='native-boundary'),text)
            self.assertEqual(diagnostic,text)
            rows.append(dict(function=symbol,compiled=False,admitted=False,
                compiler_cause=normalized,compiler_diagnostic=diagnostic,idiom_candidates=[]))
        clusters=failure_clusters(rows)
        self.assertEqual([(r['cause'],r['functions'],r['owner']) for r in clusters],
            [('native-boundary: source ABI differs from matching-image FUNC_PROTO',3,'P')])
        self.assertEqual(len(clusters[0]['diagnostic_breakdown']),3)

    def test_native_binding_ownership_keeps_indirect_sets_and_pointer_proofs_separate(self):
        for normalized, expected in [
            ('unresolved_symbol: unresolved extern or call binding', 'P'),
            ('blocked_subprogram: unresolved_symbol: unresolved extern or call binding', 'P'),
            ('types: LLVM ERROR: unresolved indirect call target set before BPF code generation', 'SC'),
            ('types: unmaterialized native function address', 'SC'),
            ('pointer_provenance: invalid mem access scalar', 'V'),
            ('btf_prototype: native argument pointee must be scalar or a scalar-only struct', 'V'),
            ('codegen: unsupported argument ABI', 'V'),
            ('dependency not compiled', 'P/U/V/SC (callees)'),
        ]:
            self.assertEqual(owner(normalized, []), expected)

    def test_linked_debug_locations_keep_the_actual_failure_and_named_diagnostics(self):
        rows=[]
        for symbol,idioms in [('strlen',[]),('release_reference_state',['loop'])]:
            text=('bounded_loop_callback source_function callbacks=15\n'
                  'inlinable function call in a function with debug info must have a !dbg location\n'
                  f'  call void @{symbol}(ptr %value)\n'
                  'LLVM ERROR: Broken module found, compilation aborted!')
            row=self.row('refine',text)
            row['idiom_candidates']=idioms
            rows.append(row)
            self.assertEqual(cause(row),'refine: missing direct-call debug location')
            self.assertEqual(row['verifier_message'],text)
            self.assertEqual(owner(cause(row),[]),'U')
            self.assertEqual(row['own_body_verdict'],'not_checked')
            self.assertEqual(compiler_cause(dict(compiler_stage='refine'),
                'LLVM ERROR: unimplemented opcode\n'+text)[0],'refine: unimplemented opcode')
        clusters=failure_clusters(rows)
        self.assertEqual([(r['cause'],r['functions']) for r in clusters],
            [('refine: missing direct-call debug location',2)])
        self.assertEqual(len(clusters[0]['diagnostic_breakdown']),2)
        self.assertEqual(len(clusters[0]['idiom_breakdown']),2)
        self.assertEqual(owner('codegen: missing direct-call debug location',[]),'WK')

    def test_dependencies_process_stops_and_named_verdicts_keep_priority(self):
        text='error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required'
        row=self.row('assembly-requirements',text,dependency_status='dependency not compiled')
        self.assertEqual(cause(row),'dependency not compiled')
        for stage,expected in [('batch_process','batch_process: killed'),('batch_timeout','batch_timeout: killed'),('component_link','component_link: killed')]:
            row=self.row('types','killed');row['verifier_class']=stage
            self.assertEqual(cause(row),expected)
        row=self.row('types','invalid mem access scalar')
        row.update(verification='rejected',verifier_class='pointer_provenance',own_body_verdict='rejected')
        saved=copy.deepcopy(row)
        self.assertEqual(cause(row),'pointer_provenance: invalid mem access scalar')
        self.assertEqual(row,saved)

    def test_legacy_partition_waits_for_raw_log_enrichment(self):
        text='error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required'
        row=dict(id=1,compiled=True,verification='link_failure',verifier_class='linked_assembly-requirements',
                 verifier_message=text,own_body_verdict='not_checked',admitted=False)
        self.assertTrue(cause(row).startswith('linked_assembly-requirements:'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);logs=root/'link/1';logs.mkdir(parents=True)
            raw=gzip.compress((json.dumps(dict(rc=1))+'\n'+text).encode())
            (logs/'assembly-requirements.gz').write_bytes(raw)
            refresh_preparation_failures(root,[row])
            self.assertEqual((logs/'assembly-requirements.gz').read_bytes(),raw)
            self.assertEqual(cause(row),'assembly: typed CPU/context storage binding required')
            row.update(verification='admitted',admitted=True,own_body_verdict='admitted')
            refresh_preparation_failures(root,[row])
            self.assertNotIn('preparation_cause',row)
        self.assertTrue(row['admitted'])


if __name__=='__main__': unittest.main()


class DurableIdiomLabels(unittest.TestCase):
    def test_committed_labels_work_after_raw_retirement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            labels = root/'idiom-candidates'; labels.mkdir()
            (labels/'part-01.csv').write_text('function,idioms\nempty,[]\nknown,"[""per_cpu""]"\n')
            with patch.object(report, 'HERE', root), patch.object(report, 'ROOT', root):
                self.assertEqual(report.idioms(), {'empty': (), 'known': ('per_cpu',)})

    def test_unavailable_annotations_differ_from_observed_empty_set(self):
        rows = [dict(function=name, compiled=False, admitted=False,
                     compiler_cause='same cause') for name in ['missing', 'empty']]
        with patch.object(report, 'idioms', return_value={'empty': ()}):
            clusters = report.failure_clusters(rows)
        self.assertEqual(clusters[0]['functions'], 2)
        self.assertEqual({x['annotation_status'] for x in clusters[0]['idiom_breakdown']},
                         {'available', 'unavailable'})


if __name__ == '__main__':
    unittest.main()
