"""Controls for replaying one fixed benchmark without losing prior evidence."""
import unittest
import gzip
import json
import tempfile
import subprocess
import time
import csv
import io
from unittest.mock import patch
from pathlib import Path
from tools.eval.change_study_update import merge, effects_pairs, replace_unchanged, merge_effect_replay, collect, replay_state


def row(commit, compiled, admitted):
    return dict(commit=commit, parent='parent-'+commit, upstream='upstream-'+commit,
        functions='function-'+commit, patch_application='reverse', compiled=str(compiled),
        direct_admitted=str(admitted), checks_admitted='0', direct_verifier_attempted='1',
        direct_extern_binding_failures='0', effects_complete='1', effects_allowed='0',
        binding_failed='0',verifier_reached='1',unreached_without_binding='0')


class ReplayUpdateTest(unittest.TestCase):
    def test_checked_compile_failure_retains_direct_emission_and_verifier_reach(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);out=root/'results/run';report=root/'report';study=out/'study';binding=study/'direct'
            for path in [out,report,study,binding]:path.mkdir(parents=True,exist_ok=True)
            preceding=root/'previous-binding';preceding.mkdir()
            item=dict(row('one',1,0),effects_complete='0',effects_unresolved='0',both_direct='0',both_checks='0',
                binding_replay_raw=str(preceding),direct_emitted='0',binding_failed='1',verifier_reached='0',
                unreached_without_binding='0')
            stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(item));writer.writeheader();writer.writerow(item);data=stream.getvalue().encode()
            (report/'results.csv').write_bytes(data)
            for name,value in [('before.csv.gz',data),('fresh.csv.gz',data)]:(out/name).write_bytes(gzip.compress(value))
            fresh=dict(item,binding_failed='0',verifier_reached='1')
            fresh_stream=io.StringIO();fresh_writer=csv.DictWriter(fresh_stream,fieldnames=list(fresh))
            fresh_writer.writeheader();fresh_writer.writerow(fresh)
            (out/'fresh.csv.gz').write_bytes(gzip.compress(fresh_stream.getvalue().encode()))
            (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(revision='revision',source_run=str(study),guard_shared_benchmark=True)).encode()))
            instance=dict(commit='one',function=dict(id=1,function='function-one',versions=dict(new=dict(compiled=False)),effects={}))
            (study/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(instance)+'\n').encode()))
            direct=dict(id=1,function='function-one',version='one',ready=True,verdict=dict(stock_verifier_attempted=True,admitted=False))
            prior=dict(direct,verdict=dict(stock_verifier_attempted=False,admitted=False,verifier_class='unresolved_symbol'))
            for name in ['verified.json.gz','direct-verified.json.gz']:
                (preceding/name).write_bytes(gzip.compress(json.dumps([prior]).encode()))
            final=dict(direct,ready=False,checked_retry=True,direct_verdict=direct['verdict'],verdict=dict(own_body_verdict='not_compiled'))
            for name,value in [('verified.json.gz',[final]),('direct-verified.json.gz',[direct])]:
                (binding/name).write_bytes(gzip.compress(json.dumps(value).encode()))
            with patch('tools.eval.change_study_update.ROOT',root),patch('tools.eval.change_study_update.Study.classify_stages'):
                collect(out,report)
            with (report/'results.csv').open()as stream:actual=next(csv.DictReader(stream))
            self.assertEqual(actual['direct_emitted'],'1');self.assertEqual(actual['final_ready'],'0')
            self.assertEqual(actual['compiled'],'0');self.assertEqual(actual['direct_verifier_attempted'],'1')
            self.assertEqual(actual['previous_admission_direct_emitted'],'1')
            self.assertEqual(actual['delta_binding_failed'],'-1')
            self.assertEqual(actual['delta_verifier_reached'],'1')
            delta=json.loads(gzip.decompress((out/'delta.json.gz').read_bytes()))['delta']
            self.assertEqual(delta['delta_binding_failed'],-1)
            self.assertEqual(delta['delta_verifier_reached'],1)

    def test_new_worker_replaces_stale_state_but_old_completion_cannot_replace_new_worker(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);report=root/'experiments/wk-change-study';old=root/'results/old';new=root/'results/new'
            with patch('tools.eval.change_study_update.ROOT',root):
                replay_state(old,root/'old-work',report,phase='running',started_at=1,pid=10)
                replay_state(new,root/'new-work',report,phase='running',started_at=2,pid=20)
                replay_state(old,root/'old-work',report,phase='completed',returncode=0)
                path=root/'.build/wk-change-update-current.json';state=json.loads(path.read_text())
                self.assertEqual(state['pid'],20);self.assertEqual(state['phase'],'running')
                replay_state(new,root/'new-work',report,phase='completed',returncode=0)
                self.assertEqual(json.loads(path.read_text())['returncode'],0)
                before=path.read_bytes()
                replay_state(old,root/'old-work',root/'private-report',phase='running',started_at=3)
                self.assertEqual(path.read_bytes(),before)

    def test_binding_join_keeps_the_byte_baseline_for_the_concurrent_update_guard(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);out=root/'results/run';report=root/'report';study=out/'study';binding=out/'binding'
            for path in [out,report,study,binding]:path.mkdir(parents=True,exist_ok=True)
            item=dict(row('one',0,0),effects_complete='0',effects_unresolved='0',both_direct='0',both_checks='0')
            stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(item));writer.writeheader();writer.writerow(item);data=stream.getvalue().encode()
            (report/'results.csv').write_bytes(data)
            for name,value in [('before.csv.gz',data),('fresh.csv.gz',data)]:(out/name).write_bytes(gzip.compress(value))
            (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(revision='revision',source_run=str(study),binding_results=str(binding),guard_shared_benchmark=True)).encode()))
            instance=dict(commit='one',function=dict(id=1,function='function-one',versions=dict(new=dict(compiled=False)),effects={}))
            (study/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(instance)+'\n').encode()))
            (binding/'verified.json.gz').write_bytes(gzip.compress(json.dumps([dict(id=1,function='function-one',ready=False,verdict={})]).encode()))
            with patch('tools.eval.change_study_update.ROOT',root),patch('tools.eval.change_study_bindings.join_benchmark',side_effect=lambda rows,*args:rows),patch('tools.eval.change_study_update.Study.classify_stages'):
                collect(out,report)
            with(report/'results.csv').open()as stream:self.assertEqual(next(csv.DictReader(stream))['compiled'],'0')

    def test_detached_failure_retains_a_compressed_trace_and_real_exit_status(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);out=root/'out'
            process=subprocess.run(['python3','tools/eval/change_study_update.py','--config',str(root/'config.json'),'--retained-run',str(root/'source'),'--out',str(out),'--work',str(root/'work'),'--report',str(root/'report'),'--jobs','1','--collect-only','--detach'],capture_output=True,text=True)
            self.assertEqual(process.returncode,0,process.stderr)
            deadline=time.monotonic()+10
            while not(out/'exit.json.gz').exists()and time.monotonic()<deadline:time.sleep(.05)
            receipt=json.loads(gzip.decompress((out/'exit.json.gz').read_bytes()))
            self.assertNotEqual(receipt['returncode'],0)
            self.assertIn('FileNotFoundError',gzip.decompress((out/'supervisor.log.gz').read_bytes()).decode())

    def test_effects_join_preserves_new_u_metadata_and_refuses_new_compiler_results(self):
        def table(values):
            import csv,io
            stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(values));writer.writeheader();writer.writerow(values);return stream.getvalue().encode()
        old=dict(row('one',1,0),effects_replay_raw='old')
        current=dict(old,effects_replay_raw='U update',effects_memory_note='new U class')
        after=dict(old,effects_complete='2',effects_replay_raw='full current source replay')
        import csv,io
        result=next(csv.DictReader(io.StringIO(merge_effect_replay(table(current),table(old),table(after)).decode())))
        self.assertEqual(result['effects_memory_note'],'new U class');self.assertEqual(result['effects_complete'],'2')
        current['direct_admitted']='1'
        with self.assertRaisesRegex(RuntimeError,'compiler/source'):
            merge_effect_replay(table(current),table(old),table(after))

    def test_concurrent_binding_update_is_not_overwritten_by_an_old_replay(self):
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'results.csv';path.write_bytes(b'new P results\n')
            with self.assertRaisesRegex(RuntimeError,'changed during replay'):
                replace_unchanged(path,b'old P results\n',b'completed older run\n')
            self.assertEqual(path.read_bytes(),b'new P results\n')

    def test_effects_pairs_use_retained_exact_ir_after_build_scratch_retirement(self):
        with tempfile.TemporaryDirectory()as directory:
            prior=Path(directory);base=prior/'commit'/'group';base.mkdir(parents=True)
            for version in ['old','new']:(base/(version+'-input.bc.gz')).write_bytes(gzip.compress(version.encode()))
            item=dict(commit='commit',function=dict(function='inline_owner',versions={v:dict(compiled=True,ir='/retired/scratch/group/'+v+'.bc')for v in ['old','new']}))
            with gzip.open(prior/'per-function.jsonl.gz','wt')as stream:stream.write(json.dumps(item)+'\n')
            pairs=effects_pairs(prior)
            self.assertEqual(pairs[0]['function'],'inline_owner')
            self.assertEqual(Path(pairs[0]['new']['ir']),base/'new-input.bc.gz')
            (base/'old-input.bc.gz').unlink()
            with self.assertRaises(FileNotFoundError):effects_pairs(prior)

    def test_reordered_replay_preserves_native_and_historical_evidence_and_reports_delta(self):
        old=[dict(row('one',1,0),native_version_loaded='1',historical_context_admitted='2'),
             dict(row('two',0,0),native_version_loaded='0',historical_context_admitted='0')]
        new=[row('two',1,1),row('one',1,0)]
        revised=merge(old,new,'revision','raw')
        by_commit={item['commit']:item for item in revised}
        self.assertEqual(by_commit['one']['native_version_loaded'],'1')
        self.assertEqual(by_commit['one']['historical_context_admitted'],'2')
        self.assertEqual(by_commit['two']['delta_compiled'],1)
        self.assertEqual(by_commit['two']['delta_direct_admitted'],1)
        self.assertEqual(by_commit['one']['delta_direct_admitted'],0)
        self.assertEqual(by_commit['one']['previous_admission_compiled'],'1')
        self.assertEqual(by_commit['two']['previous_admission_compiled'],'0')

    def test_missing_fix_refuses_to_replace_the_benchmark(self):
        with self.assertRaisesRegex(ValueError,'cohort'):
            merge([row('one',1,0),row('two',1,0)],[row('one',1,0)],'revision','raw')

    def test_different_changed_functions_refuse_a_misleading_compiler_delta(self):
        old=row('one',1,0);new=dict(old,functions='other')
        with self.assertRaisesRegex(ValueError,'source cut'):
            merge([old],[new],'revision','raw')

    def test_effects_delta_uses_the_latest_join_instead_of_the_initial_reader(self):
        old=dict(row('one',1,0),effects_complete='0',effects_replay_complete='1',effects_replay_allowed='0')
        new=row('one',1,0)
        self.assertEqual(merge([old],[new],'revision','raw')[0]['delta_effects_complete'],0)

    def test_explicit_footprint_refresh_allows_added_targets_but_never_drops_a_failure(self):
        old=row('one',1,0);new=dict(old,functions=old['functions']+';new')
        result=merge([old],[new],'revision','raw',True)[0]
        self.assertEqual(result['source_functions_added'],'new')
        self.assertEqual(result['footprint_refresh'],1)
        with self.assertRaisesRegex(ValueError,'source cut'):
            merge([new],[old],'revision','raw',True)


if __name__=='__main__':unittest.main()
