import gzip
import json
from pathlib import Path
import tempfile
import unittest
from tools.eval.change_study_bindings import classify,retained_manifest,retained_objects,summarize,join_benchmark


class StableBindings(unittest.TestCase):
    def test_checked_and_direct_load_indices_name_different_ELFs(self):
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);replay=root/'replay'
            rows=[dict(function='first',ready=True,load_index=1),
                  dict(function='second',ready=True,load_index=1,checked_retry=True)]
            replay.mkdir();(replay/'verified.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
            for phase,value in [(replay,b'direct'),(replay/'checked-retry',b'checked')]:
                out=phase/'verify/load-objects';out.mkdir(parents=True)
                (out/'1.o.gz').write_bytes(gzip.compress(value))
            restored=retained_objects(root,root/'work',replay)
            self.assertEqual([Path(r['object']).read_bytes()for r in restored],[b'direct',b'checked'])
            # A later replay may reuse an index for another ELF. Materialize
            # its actual retained bytes even when the work directory survives.
            (replay/'verify/load-objects/1.o.gz').write_bytes(gzip.compress(b'new direct'))
            restored=retained_objects(root,root/'work',replay)
            self.assertEqual([Path(r['object']).read_bytes()for r in restored],[b'new direct',b'checked'])
    def test_benchmark_join_keeps_effects_and_counts_actual_checked_retry(self):
        previous=[dict(commit='fix',functions='changed',effects_allowed='0',native_compiled='1',
            direct_admitted='0',checks_admitted='0',direct_extern_binding_failures='1')]
        result=[dict(version='fix',function='changed',ready=True,checked_retry=True,
            direct_verdict=dict(stock_verifier_attempted=True,admitted=False),
            verdict=dict(stock_verifier_attempted=True,admitted=True))]
        row=join_benchmark(previous,result,'raw')[0]
        self.assertEqual((row['direct_admitted'],row['checks_admitted']),(0,1))
        self.assertEqual(row['binding_baseline_direct_extern_binding_failures'],'1')
        self.assertEqual(row['delta_direct_extern_binding_failures'],-1)
        self.assertEqual(row['delta_checks_admitted'],1)
        self.assertEqual(row['effects_allowed'],'0');self.assertEqual(row['native_compiled'],'1')
        with self.assertRaisesRegex(ValueError,'source cut'):
            join_benchmark(previous,[dict(result[0],function='other')],'raw')
    def test_real_receipt_classes_keep_unsupported_and_uncontracted_calls_separate(self):
        names=['ordinary','unknown','wide','data','gone']
        rows=[dict(id=i,function='root',version='fix',verdict=dict(verifier_class='unresolved_symbol',
            verifier_message="failed to find BTF for extern '"+name+"'"))for i,name in enumerate(names)]
        protos={name:dict(status='abi_shape',abi_signature='void ()')for name in names[:2]}
        protos['wide']=dict(status='abi_shape',abi_signature='void (ptr, ptr, ptr, ptr, ptr, ptr)')
        result=classify(rows,protos,'NATIVE_FUNCTION(ordinary, ordinary, KF_SLEEPABLE)\n',{'data':'D'})
        self.assertEqual([r['classification']for r in result],[
            'checked_native_declaration_not_selected','no_checked_native_declaration',
            'native_abi_adapter_required','native_data_import','native_symbol_absent'])
        self.assertEqual(result[2]['abi_detail'],'argument_register_overflow')
        self.assertEqual(result[2]['abi_signature'],protos['wide']['abi_signature'])
    def test_new_verdicts_do_not_retain_an_old_image_or_tool_selection(self):
        previous=[dict(commit='fix',functions='changed',effects_allowed='0',
            binding_image='old-image',binding_compiler_tools='old-tools',
            binding_selection='old-set',binding_source_manifest='old-source',
            binding_comparison_raw='historical-baseline')]
        result=[dict(version='fix',function='changed',ready=True,verdict=dict(
            stock_verifier_attempted=True,admitted=False))]
        inputs=dict(binding_image='new-image',binding_compiler_tools='new-tools',
            binding_selection='new-set',binding_source_manifest='new-source')
        row=join_benchmark(previous,result,'new-replay',replay_inputs=inputs)[0]
        self.assertEqual({key:row[key]for key in inputs},inputs)
        self.assertEqual(row['binding_comparison_raw'],'historical-baseline')
        self.assertEqual(row['effects_allowed'],'0')
        unknown=join_benchmark(previous,result,'new-replay')[0]
        self.assertTrue(all(unknown[key]==''for key in inputs))
    def test_fix_counts_include_empty_footprints_and_refused_siblings(self):
        rows=[dict(version='mixed',verdict=dict(stock_verifier_attempted=True,admitted=True)),
              dict(version='mixed',verdict=dict(verifier_class='unresolved_symbol')),
              dict(version='checked',checked_retry=True,
                   direct_verdict=dict(stock_verifier_attempted=True,admitted=False),
                   verdict=dict(stock_verifier_attempted=True,admitted=True))]
        counts=summarize(rows,['mixed','checked','empty'])
        self.assertEqual(counts,dict(fixes=3,verifier_reached=2,direct_admitted=1,
            checked_admitted=1,binding_failed=1,complete_direct_fix=0))
    def test_retained_source_is_not_marked_as_a_fresh_C_frontend(self):
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);(root/'direct/frontend/3').mkdir(parents=True)
            source=root/'direct/frontend/3/source.bc.gz';source.write_bytes(gzip.compress(b'fixture'))
            row=dict(id=9,function='changed',version='fix',module='file.c',
                     source='/retired/direct/frontend/3/units/0.bc',source_c='/original/file.c')
            (root/'direct/compiled.json.gz').write_bytes(gzip.compress(json.dumps([row]).encode()))
            result=retained_manifest(root)[0]
            self.assertEqual(result['source'],str(source.resolve()))
            self.assertNotIn('source_c',result)
            self.assertEqual(result['captured_source_c'],row['source_c'])


if __name__=='__main__':unittest.main()
