"""Recovered worker progress must not retain an earlier terminal failure."""
import json
import gzip
import os
from pathlib import Path
import sys
import tempfile
import unittest
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

from tools.eval.whole_image import link_census as census
from tools.eval.whole_image import link_entries
from tools.eval.whole_image.link_entries import completed_runtime_failure, candidate_counts, failure_clusters


class CompletedFailure(unittest.TestCase):
    def test_entry_preparation_does_not_request_retired_check_passes(self):
        base=Path('/var/tmp/ebpfos-wk/direct-entry-control');base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            root=Path(temporary);work=root/'work';out=root/'out'
            work.mkdir();out.mkdir();provider=root/'provider';provider.mkdir()
            (provider/'component-final.bc').write_bytes(b'retained direct IR')
            (provider/'compiled.o.gz').write_bytes(gzip.compress(b'\x7fELF retained compiler output'))
            args=SimpleNamespace(work=work,out=out,framework=root,kernel_build=root/'image')
            commands=[]
            def command(path,argv,**kwargs):
                commands.append(argv)
                target=out/'prepare/7/component/entry-sites.json.gz';target.parent.mkdir(parents=True)
                target.write_bytes(gzip.compress(json.dumps(dict(entries=[dict(function='body',status='prepared')])).encode()))
                return subprocess.CompletedProcess(argv,0,b'',b'')
            with patch.object(link_entries,'command',side_effect=command),patch.object(link_entries,'instruction_count',return_value=12):
                result=link_entries.prepare_one(dict(id=7,function='body',compiled=True),args,root/'tools',
                    {'body':dict(status='compiled',object=str(provider/'compiled.o.gz'),fields='source-fields.tsv')},root/'fields.tsv',root/'image/vmlinux')
            self.assertEqual(result['status'],'emitted')
            self.assertFalse({'--null-pass','--global-bounds-pass','--percpu-bounds-pass'} & set(commands[0]))

    def test_provider_positions_do_not_split_the_same_binding_failure(self):
        rows=[dict(function=name,compiled=True,admitted=False,verification='link_failure',verifier_class='linked_prepare',preparation_cause='provider-imports-'+position+': incompatible logical source prototype: bpf_iter_num_next',idiom_candidates=[])
              for name,position in [('caller_a','0-0'),('caller_b','0-2')]]
        clusters=failure_clusters(rows)
        self.assertEqual(len(clusters),1);self.assertEqual(clusters[0]['functions'],2)
        self.assertEqual(clusters[0]['owner'],'V')

    def test_candidate_counts_preserve_overlaps_without_combination_rows(self):
        cluster=dict(idiom_breakdown=[dict(idioms=['load','store'],functions=3),dict(idioms=['load'],functions=2),dict(idioms=[],functions=1)])
        self.assertEqual(dict(candidate_counts(cluster)),dict(load=5,store=3,none=1))

    def test_completed_workload_fault_is_measured(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for name,value in [('native/controller.rc.gz','0'),('compiled/workload-status.csv.gz','phase,rc\n0,0\n1,139\n')]:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value.encode()))
            self.assertEqual(completed_runtime_failure(root)[0],'runtime_differential')

    def test_controller_failure_preserves_recovery_reply(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for name,value in [('native/controller.rc.gz','0'),('compiled/controller.rc.gz','1'),('compiled/command-replies.jsonl.gz','{"recovery_errno":-524}')]:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value.encode()))
            result=completed_runtime_failure(root)
            self.assertEqual(result[0],'runtime_controller');self.assertIn('-524',result[1])

    def test_missing_or_failed_native_control_remains_unmeasured(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);self.assertIsNone(completed_runtime_failure(root))
            for name,value in [('native/controller.rc.gz','1'),('compiled/controller.rc.gz','1')]:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value.encode()))
            self.assertIsNone(completed_runtime_failure(root))


class Progress(unittest.TestCase):
    def test_compile_units_do_not_become_original_admissions(self):
        state=dict(verified_linked=1465)
        progress=census.SourceProgress(state)
        progress.feed(b'compiled attempts 900/21594; emit')
        self.assertNotIn('source_compile_attempts',state)
        progress.feed(b'ted 738\n')
        self.assertEqual(state['source_compile_attempts'],900)
        self.assertEqual(state['source_compile_total'],21594)
        self.assertEqual(state['source_emitted_units'],738)
        self.assertEqual(state['verified_linked'],1465)
        self.assertNotIn('source_admitted_programs',state)

    def test_direct_child_script_can_import_shared_tools_without_inherited_pythonpath(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);script=root/'child.py';script.write_text('from tools.eval.whole_image.scratch_space import CAP_BYTES\nprint(CAP_BYTES)\n')
            with patch.object(census,'STATE',root/'state.json'),patch.dict(os.environ,{'PYTHONPATH':''}),patch('tools.eval.whole_image.scratch_space.allocated',return_value=0):
                code=census.execute([sys.executable,script],root,'source-import-control',{})
            self.assertEqual(code,0)

    def test_completed_supervisor_resumes_the_schedule_without_replaying_old_entries(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);state=dict(pid=9999,child_pid=8888,raw='retained',returncode=0,child_running=False,next_run_at=123456)
            (root/'state.json').write_text(json.dumps(state))
            with patch.object(census,'STATE',root/'state.json'),patch.object(census,'active',return_value=False),patch.object(census,'entries')as entries:
                result=census.recover(SimpleNamespace())
            self.assertEqual(result['next_run_at'],123456);self.assertEqual(result['phase'],'waiting for next scheduled census');entries.assert_not_called()

    def test_pending_report_uses_the_latest_completed_count(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);(root/'link-census').mkdir();out=root/'next';out.mkdir()
            (root/'link-census/current.csv').write_text('verified_ebpf_running,census_date\n1465,2026-10-24\n')
            with patch.object(census,'HERE',root):census.pending_report(SimpleNamespace(kernel_build='borrowed',interval_seconds=43200),dict(raw='results/next'),out)
            self.assertIn('1,465 (2026-10-24)',(out/'analysis.md').read_text());self.assertIn('prior_verified_linked,1465',(out/'results.csv').read_text());self.assertNotIn('3707',(out/'results.csv').read_text())

    def test_split_lines_and_final_line_preserve_the_link_headline(self):
        state = dict(verified_linked=3707)
        progress = census.SourceProgress(state)
        text = (b'run results/current; compiler\nload preparation 10/12\n'
                b'compiled 7; stock-load candidates 3\n'
                b'stock verdict cache: 1 reused; 2 need KVM\n'
                b'KVM batch complete; admitted 2')
        for offset in range(0, len(text), 3): progress.feed(text[offset:offset+3])
        progress.feed(b'', final=True)
        self.assertEqual(state['source_run'], 'results/current')
        self.assertEqual(state['source_load_candidates'], 3)
        self.assertEqual(state['source_admitted_programs'], 2)
        self.assertEqual(state['verified_linked'], 3707)

    def test_restarted_child_clears_old_failure_and_retains_actual_child_exit(self):
        base = Path('/var/tmp/ebpfos-wk/census-supervision'); base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            root = Path(temporary); state = dict(returncode=2, child_returncode=-9)
            with patch.object(census, 'STATE', root/'state.json'), \
                 patch('tools.eval.whole_image.scratch_space.ROOT', root/'scratch'), \
                 patch('tools.eval.whole_image.scratch_space.allocated', return_value=0):
                code = census.execute([sys.executable, '-c',
                    "print('compiled 7; stock-load candidates 3'); print('KVM batch complete; admitted 2')"],
                    root, 'source-resume-control', state)
                saved = json.loads((root/'state.json').read_text())
            self.assertEqual(code, 0)
            self.assertNotIn('returncode', saved)
            self.assertEqual(saved['previous_returncode'], 2)
            self.assertEqual(saved['child_returncode'], 0)
            self.assertFalse(saved['child_running'])
            self.assertEqual(saved['source_admitted_programs'], 2)

    def test_adopted_worker_keeps_scratch_stop_without_immediate_restart(self):
        base = Path('/var/tmp/ebpfos-wk/census-supervision'); base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            root = Path(temporary); raw = root/'raw'; raw.mkdir()
            state = dict(pid=9999, child_pid=8888, raw=str(raw), source_run=str(root/'incomplete'), cache_policy='terminal', returncode=2)
            (root/'state.json').write_text(json.dumps(state))
            read, write = os.pipe(); running = {'value': True}
            def stop(pid, sig):
                self.assertEqual(pid, 8888)
                running['value'] = False
            try:
                with patch.object(census, 'STATE', root/'state.json'), \
                     patch.object(census, 'active', side_effect=lambda pid: pid == 8888 and running['value']), \
                     patch.object(census.os, 'open', return_value=read), \
                     patch.object(census.os, 'killpg', side_effect=stop) as killed, \
                     patch('tools.eval.whole_image.scratch_space.allocated', return_value=40000000000), \
                     patch.object(census, 'execute') as restarted:
                    saved = census.recover(SimpleNamespace())
                self.assertEqual(saved['returncode'], 2)
                self.assertIn('scratch cap stopped adopted worker', saved['phase'])
                self.assertFalse(saved['child_running'])
                killed.assert_called_once()
                restarted.assert_not_called()
            finally: os.close(write)


if __name__ == '__main__': unittest.main()
