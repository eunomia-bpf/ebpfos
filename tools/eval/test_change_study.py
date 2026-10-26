"""Real Git/Clang controls for stable-patch projection onto an image."""
import json
import csv
import gzip
import hashlib
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from tools.eval.change_study import Study


class ReplayTest(unittest.TestCase):
    def test_direct_only_policy_never_retries_a_verifier_refusal_with_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'history/.git').mkdir(parents=True)
            study=Study.__new__(Study)
            study.args=SimpleNamespace(rediscover=False,through='verify',jobs=1)
            study.config=dict(commits=1,checked_policy='direct_only')
            study.history=root/'history';study.out=root;study.build=root/'image'
            candidate=dict(commit='one',functions=[dict(function='f',path='unit.c',
                recipe='unit.cmd',versions=dict(new=dict(source='unit.c')))])
            for name,value in [('selected',[dict(commit='one')]),('one/frontend',candidate)]:
                path=root/(name+'.json.gz');path.parent.mkdir(exist_ok=True)
                path.write_bytes(gzip.compress(json.dumps(value).encode()))
            study.toolkit=Mock(return_value=dict(source='framework'))
            study.effects=Mock(return_value={})
            study.admission=Mock(return_value=[dict(id=1,verdict=dict(admitted=False))])
            study.report=Mock();study.classify_stages=Mock()
            study.run()
            study.admission.assert_called_once()
            self.assertEqual(study.admission.call_args.args[1],'direct')
            self.assertEqual(study.admission.call_args.kwargs,dict(compile_mode='direct'))
            self.assertEqual(study.report.call_args.args[2],[])

    def fixture(self, root, value):
        history = root / 'history'; history.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-C', history, '-c', 'user.name=Study test',
                '-c', 'user.email=study@example.invalid', *args], stderr=subprocess.DEVNULL).decode().strip()
        git('init', '-q', '-b', 'main')
        text = lambda n: 'int value(void) { return '+str(n)+'; }\nconst char *origin(void) { return __FILE__; }\n'
        (history / 'unit.c').write_text(text(1));git('add','unit.c');git('commit','-qm','before')
        parent=git('rev-parse','HEAD')
        (history / 'unit.c').write_text(text(2));git('commit','-qam','after')
        commit=git('rev-parse','HEAD')
        source=root/'sdk/source';source.mkdir(parents=True);(root/'sdk/image').mkdir()
        (source/'unit.c').write_text(text(value))
        config=root/'config.json';config.write_text(json.dumps(dict(kernel_build=str(root/'sdk/image'),history=str(history))))
        study=Study(SimpleNamespace(config=config,work=root/'work',out=root/'out',report=root/'report',jobs=1))
        candidate=dict(commit=commit,parent=parent,members=[dict(path='unit.c',seeds=['value'],recipe='unused')],header_changes=[])
        return study,candidate,text

    def test_forward_changes_content_and_preserves_logical_filename(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);study,candidate,text=self.fixture(root,1);result=study.replay(candidate)
            self.assertEqual(result['mode'],'forward')
            self.assertEqual((study.source/'unit.c').read_text(),text(1))
            output=root/'new.ll'
            subprocess.run(['clang-18','-ivfsoverlay',result['new_overlay'],'-O1','-S','-emit-llvm',
                '-c',study.source/'unit.c','-o',output],capture_output=True,check=True)
            code=output.read_text();self.assertIn('ret i32 2',code)
            self.assertIn(str(study.source/'unit.c'),code)
            self.assertNotIn(str(result['new']/'unit.c'),code)

    def test_reverse_reconstructs_before_without_changing_the_image(self):
        with tempfile.TemporaryDirectory()as directory:
            study,candidate,text=self.fixture(Path(directory),2);result=study.replay(candidate)
            self.assertEqual(result['mode'],'reverse')
            self.assertEqual((result['old']/'unit.c').read_text(),text(1))
            self.assertEqual((result['new']/'unit.c').read_text(),text(2))
            self.assertEqual((study.source/'unit.c').read_text(),text(2))

    def test_unappliable_fix_never_becomes_an_unchanged_compilation(self):
        with tempfile.TemporaryDirectory()as directory:
            study,candidate,text=self.fixture(Path(directory),9)
            study.command=lambda *args,**kwargs: self.fail('unappliable fix must not invoke the compiler')
            row=study.frontend(candidate)
            self.assertEqual(row['applicability'],'refused')
            self.assertIn('does not apply',row['functions'][0]['source_error'])
            self.assertEqual((study.source/'unit.c').read_text(),text(9))

    def test_failed_source_analysis_does_not_offer_a_guessed_changed_body(self):
        with tempfile.TemporaryDirectory()as directory:
            study,candidate,_=self.fixture(Path(directory),1)
            candidate['members'][0].update(recipe='unit.cmd',image_functions=['value'])
            (study.build/'unit.cmd').write_text('cmd_unit := clang-18 -invalid-study-option -c -o unit.o '+str(study.source/'unit.c')+'\n')
            result=study.frontend(candidate);function=result['functions'][0]
            self.assertFalse(function['versions']['new']['compiled'])
            self.assertFalse(function['footprint_complete'])
            self.assertIn('source footprint unavailable',function['source_error'])


class StoppingStagesTest(unittest.TestCase):
    def test_admitted_sibling_does_not_remove_a_fix_from_the_extern_group(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary);prior = root/'prior';prior.mkdir();report = root/'report';report.mkdir()
            rows = [dict(commit='mixed', direct_extern_binding_failures=2, patch_application='reverse',
                         functions_evaluated=3, native_compiled=3, compiled=3, direct_verifier_attempted=2,
                         direct_admitted=1, checks_admitted=0),
                    dict(commit='macro', direct_extern_binding_failures=0, patch_application='forward',
                         functions_evaluated=0, native_compiled=0, compiled=0, direct_verifier_attempted=0,
                         direct_admitted=0, checks_admitted=0),
                    dict(commit='checked',direct_extern_binding_failures=0,patch_application='forward',
                         functions_evaluated=1,native_compiled=1,compiled=1,direct_verifier_attempted=1,
                         direct_admitted=0,checks_admitted=1),
                    dict(commit='retry-failed',direct_extern_binding_failures=0,patch_application='forward',
                         functions_evaluated=1,native_compiled=1,compiled=0,direct_verifier_attempted=1,
                         direct_admitted=0,checks_admitted=0)]
            with (report/'results.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            (prior/'per-function.jsonl.gz').write_bytes(gzip.compress(b''))
            study=Study.__new__(Study);study.args=SimpleNamespace(retained_run=prior,report=report);study.out=root
            study.classify_stages()
            with (report/'results.csv').open() as stream:revised=list(csv.DictReader(stream))
            self.assertEqual([row['stopping_stage'] for row in revised], ['extern_binding','source_footprint','verifier_admitted_with_checks','verifier_refused'])
            self.assertEqual(revised[0]['direct_admitted'],'1')
            self.assertEqual(revised[0]['binding_failed'],'1')
            self.assertEqual(revised[0]['verifier_reached'],'1')
            self.assertEqual(revised[0]['unreached_without_binding'],'0')
            self.assertEqual(revised[1]['unreached_without_binding'],'1')
            summary=json.loads(gzip.decompress((root/'stopping-stages.json.gz').read_bytes()))
            self.assertEqual(sum(summary['partition'].values()),4)
            analysis=(report/'analysis.md').read_text()
            self.assertIn('3 fixes reach verification, 1 contain binding failures (1 overlap)',analysis)
            self.assertIn('1 reach neither stage (source discovery 1)',analysis)
            self.assertEqual(len(analysis.strip().split('\n\n')),1)


class HistoricalJoinTest(unittest.TestCase):
    def fixture(self, root):
        config = root/'config.json'
        config.write_text(json.dumps(dict(kernel_build=str(root/'sdk/image'), history=str(root/'history'))))
        report = root/'report'; report.mkdir()
        original = dict(commit='stable-fix', patch_application='refused', native_compiled='0',
                        compiled='0', direct_admitted='0', checks_admitted='0')
        with (report/'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=original); writer.writeheader(); writer.writerow(original)
        context = root/'context'; (context/'direct/verify/kvm').mkdir(parents=True)
        def packed(path, value): path.write_bytes(gzip.compress(json.dumps(value).encode()))
        packed(context/'frontends.json.gz', [dict(commit='stable-fix', footprint_complete=True,
            functions=[dict(function='value', path='unit.c', versions=dict(new=dict(compiled=True)),
                            effects=dict(complete=True, allowed=False))])])
        packed(context/'direct/verified.json.gz', [dict(version='stable-fix', module='unit.c',
            function='value', id=1, ready=True, verdict=dict(stock_verifier_attempted=True, admitted=True))])
        packed(context/'abandoned.json.gz', dict(kvm_runs=0))
        serial = context/'direct/verify/kvm/one.serial.gz'
        serial.write_bytes(gzip.compress((json.dumps(dict(argv=['qemu-system-x86_64', '-enable-kvm'], rc=0))+'\nWK_COMPLETE\n').encode()))
        study = Study(SimpleNamespace(config=config, work=root/'work', out=root/'out',
                       report=report, historical_context=context))
        return study, original, serial

    def test_archived_admission_never_becomes_an_image_admission(self):
        with tempfile.TemporaryDirectory() as temporary:
            study, original, _ = self.fixture(Path(temporary))
            study.import_historical()
            with (study.args.report/'results.csv').open() as stream: row = next(csv.DictReader(stream))
            self.assertEqual({key: row[key] for key in original}, original)
            self.assertEqual(row['historical_context_admitted'], '1')
            audit = json.loads(gzip.decompress((study.out/'historical-context.json.gz').read_bytes()))
            self.assertEqual(audit['completed_kvm_boots'], 1)
            self.assertEqual(audit['original_abandonment']['kvm_runs'], 0)
            self.assertEqual(audit['new_kvm_boots'], 0)

    def test_verifier_metadata_without_a_completed_guest_refuses_the_join(self):
        with tempfile.TemporaryDirectory() as temporary:
            study, _, serial = self.fixture(Path(temporary)); serial.unlink()
            before = (study.args.report/'results.csv').read_bytes()
            with self.assertRaisesRegex(ValueError, 'no completed KVM transcript'): study.import_historical()
            self.assertEqual((study.args.report/'results.csv').read_bytes(), before)


class EffectsJoinTest(unittest.TestCase):
    def fixture(self, root):
        report = root / 'report';report.mkdir()
        prior = root / 'prior';prior.mkdir()
        replay = root / 'replay';replay.mkdir()
        rows, originals = [], []
        for index, commit in enumerate(('first-fix', 'second-fix')):
            versions, hashes = {}, {}
            for version in ('old', 'new'):
                data = (commit + version).encode()
                artifact = prior / commit / '0' / (version + '-input.bc.gz')
                artifact.parent.mkdir(parents=True, exist_ok=True)
                artifact.write_bytes(gzip.compress(data))
                versions[version] = dict(ir='/retired/sources/' + commit + '/0/' + version + '.bc', compiled=True)
                hashes[version] = hashlib.sha256(data).hexdigest()
            # The same name appears in two distinct Linux commits.
            originals.append(dict(commit=commit, function=dict(function='same_name', versions=versions),
                                  direct=dict(verdict=dict(admitted=True)), checked={}))
            allowed = index == 1
            verdict = dict(inputs=hashes, tool=dict(allowed=allowed))
            (replay / (str(index) + '-comparison.json.gz')).write_bytes(gzip.compress(json.dumps(verdict).encode()))
            rows.append(dict(index=index, commit=commit, function='same_name', allowed=int(allowed),
                             old_complete=1, new_complete=1, reason='accepted' if allowed else 'source_effects_differ'))
        with gzip.open(prior / 'per-function.jsonl.gz', 'wt') as stream:
            stream.writelines(json.dumps(row) + '\n' for row in originals)
        with (replay / 'pairs.csv').open('w') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        (report / 'results.csv').write_text('commit,compiled\nfirst-fix,1\nsecond-fix,1\n')
        (report / 'analysis.md').write_text('Header/inlining effects remain open.\n')
        config=root/'config.json';config.write_text(json.dumps(dict(kernel_build=str(root/'sdk/image'),history=str(root/'history'))))
        args=SimpleNamespace(config=config, work=root/'work',out=root/'out', report=report,
                             retained_run=prior,effects_results=replay)
        return Study(args)

    def test_same_function_name_keeps_commit_outcomes_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            study=self.fixture(Path(directory));totals=study.import_effects()
            with (study.args.report/'results.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual([row['effects_replay_allowed'] for row in rows], ['0','1'])
            self.assertEqual(totals['both_checks'],1)
            text=(study.args.report/'analysis.md').read_text()
            study.import_effects()
            self.assertEqual((study.args.report/'analysis.md').read_text(),text)

    def test_changed_source_ir_cannot_update_the_report(self):
        with tempfile.TemporaryDirectory() as directory:
            study=self.fixture(Path(directory))
            report=study.args.report/'results.csv';before=report.read_bytes()
            artifact=study.args.retained_run/'second-fix/0/new-input.bc.gz'
            artifact.write_bytes(gzip.compress(b'another version'))
            with self.assertRaisesRegex(ValueError,'different (?:executable )?source IR'):study.import_effects()
            self.assertEqual(report.read_bytes(),before)


if __name__=='__main__':unittest.main()
