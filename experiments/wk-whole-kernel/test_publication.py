import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import publication


class Publication(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)/'repo'
        self.remote = Path(self.tmp.name)/'remote.git'
        subprocess.run(['git','init','--bare',str(self.remote)],check=True,capture_output=True)
        subprocess.run(['git','init','--initial-branch=main',str(self.root)],check=True,capture_output=True)
        self.command('config','user.name','WK test')
        self.command('config','user.email','wk@example.invalid')
        self.command('remote','add','origin',str(self.remote))
        self.write('initial','initial')
        self.command('add','--','initial')
        self.command('commit','-m','WK: previous verified step')
        self.command('push','-u','origin','main')
        self.previous = publication.last_publication(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def command(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.root,stderr=subprocess.DEVNULL)

    def write(self,path,body):
        target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(body)
        return path

    def count(self):
        return int(self.command('rev-list','--count','HEAD'))

    def test_different_publishers_and_scope_updates_share_one_commit(self):
        a=self.write('hub.md','running')
        b=self.write('retention.csv','counts')
        self.assertFalse(publication.submit(self.root,[a],now=self.previous+1))
        self.assertFalse(publication.submit(self.root,[b],now=self.previous+2))
        self.write(a,'completed named verdict')
        self.assertFalse(publication.submit(self.root,[a],now=self.previous+3))
        self.assertEqual(self.count(),1)
        self.assertFalse(publication.flush(self.root,now=self.previous+1799))
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))
        self.assertEqual(self.count(),2)
        self.assertEqual(self.command('show','origin/main:hub.md'),b'completed named verdict')
        self.assertEqual(set(self.command('diff-tree','--no-commit-id','--name-only','-r','HEAD').decode().splitlines()),{a,b})

    def test_manual_wk_commit_starts_shared_cooldown(self):
        a=self.write('new.md','new')
        self.assertFalse(publication.submit(self.root,[a],now=self.previous+1799))
        self.assertEqual(self.count(),1)

    def test_absolute_selected_paths_use_the_same_relative_git_object_name(self):
        name=self.write('nested/data.csv','first')
        publication.submit(self.root,[self.root/name],now=self.previous+1)
        path=publication.state_path(self.root);state=json.loads(path.read_text())
        state['paths'][str(self.root/name)]=state['paths'].pop(name)
        path.write_text(json.dumps(state))
        self.write(name,'verified')
        publication.submit(self.root,[name],now=self.previous+2)
        state=json.loads(publication.state_path(self.root).read_text())
        self.assertEqual(list(state['paths']),[name])
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))
        self.assertEqual(self.command('show','origin/main:'+name),b'verified')

    def test_legacy_absolute_committed_receipt_retries_without_another_commit(self):
        name=self.write('lesson.md','verified text')
        actual=publication.git
        def fail(root,*args):
            if args[0]=='push':raise RuntimeError('remote unavailable')
            return actual(root,*args)
        with patch.object(publication,'git',side_effect=fail):
            publication.submit(self.root,[name],now=self.previous+1800)
        path=publication.state_path(self.root);state=json.loads(path.read_text())
        for selection in [state['paths'],state['committed']['paths']]:
            selection[str(self.root/name)]=selection.pop(name)
        path.write_text(json.dumps(state))
        self.assertTrue(publication.flush(self.root,now=self.previous+1801))
        self.assertEqual(self.count(),2)
        self.assertEqual(self.command('show','origin/main:'+name),b'verified text')

    def test_phase_notes_accumulate_without_an_extra_commit(self):
        a=self.write('api.md','verified API')
        b=self.write('retirement.csv','pushed old raw retired')
        self.assertFalse(publication.submit(self.root,[a],now=self.previous+1,note='WK implemented the shared task API.'))
        self.assertFalse(publication.submit(self.root,[b],now=self.previous+2,note='Retired inactive raw outputs.'))
        self.assertEqual(self.count(),1)
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))
        self.assertEqual(self.count(),2)
        message=self.command('log','-1','--format=%B').decode()
        self.assertIn('WK implemented the shared task API.',message)
        self.assertIn('Retired inactive raw outputs.',message)
        self.assertEqual(json.loads(publication.state_path(self.root).read_text())['notes'],[])

    def test_note_only_submission_does_not_claim_a_push(self):
        self.assertFalse(publication.submit(self.root,[],now=self.previous+1,note='Pending phase note.'))
        self.assertEqual(self.count(),1)

    def test_persistent_state_blocks_next_phase_after_restart(self):
        a=self.write('a.md','a')
        publication.submit(self.root,[a],now=self.previous+1800)
        b=self.write('b.md','b')
        self.assertFalse(publication.submit(self.root,[b],now=self.previous+1801))
        self.assertFalse(publication.flush(self.root,now=self.previous+3599))
        self.assertTrue(publication.flush(self.root,now=self.previous+3600))
        self.assertEqual(self.count(),3)

    def test_failed_push_retries_exact_commit_without_new_commit(self):
        a=self.write('a.md','a')
        actual=publication.git
        def fail(root,*args):
            if args[0]=='push':raise RuntimeError('remote unavailable')
            return actual(root,*args)
        with patch.object(publication,'git',side_effect=fail):
            self.assertFalse(publication.submit(self.root,[a],now=self.previous+1800))
        self.assertIn('remote unavailable',publication.state_path(self.root).with_name('publication-error.json').read_text())
        self.assertEqual(self.count(),2)
        state=json.loads(publication.state_path(self.root).read_text())
        self.assertIn('committed',state)
        self.assertTrue(publication.flush(self.root,now=self.previous+1801))
        self.assertEqual(self.count(),2)
        self.assertEqual(self.command('show','origin/main:a.md'),b'a')

    def test_failed_push_preserves_newer_submission_until_next_interval(self):
        a=self.write('a.md','a')
        actual=publication.git
        with patch.object(publication,'git',side_effect=lambda root,*args: (_ for _ in ()).throw(RuntimeError('offline')) if args[0]=='push' else actual(root,*args)):
            self.assertFalse(publication.submit(self.root,[a],now=self.previous+1800))
        self.write(a,'next completed phase')
        self.assertFalse(publication.submit(self.root,[a],now=self.previous+1801))
        self.assertEqual(self.count(),2)
        self.assertFalse(publication.flush(self.root,now=self.previous+3599))
        self.assertTrue(publication.flush(self.root,now=self.previous+3601))
        self.assertEqual(self.count(),3)

    def test_foreign_staged_file_remains_outside_explicit_commit(self):
        foreign=self.write('foreign','foreign')
        self.command('add','--',foreign)
        a=self.write('a.md','a')
        self.assertTrue(publication.submit(self.root,[a],now=self.previous+1800))
        self.assertEqual(self.command('diff','--cached','--name-only').decode().strip(),foreign)
        self.assertEqual(self.command('diff-tree','--no-commit-id','--name-only','-r','HEAD').decode().strip(),a)

    def test_changed_shared_file_is_preserved_and_requires_new_submission(self):
        a=self.write('a.md','a')
        publication.submit(self.root,[a],now=self.previous+1)
        self.write(a,'concurrent edit')
        with self.assertRaisesRegex(RuntimeError,'changed before batching'):
            publication.flush(self.root,now=self.previous+1800)
        self.assertEqual((self.root/a).read_text(),'concurrent edit')
        self.assertEqual(self.count(),1)
        self.assertTrue(publication.submit(self.root,[a],now=self.previous+1800))

    def test_tracked_extract_becoming_parts_commits_deletion_and_all_rows(self):
        old=self.write('functions.csv','function\na\n')
        self.command('add','--',old);self.command('commit','-m','existing table')
        self.command('push','origin','main')
        publication.submit(self.root,[old],now=self.previous+1)
        (self.root/old).unlink()
        a=self.write('functions-01.csv','function\na\n')
        b=self.write('functions-02.csv','function\nb\n')
        self.assertFalse(publication.submit(self.root,[a,b],removed=[old],now=self.previous+2))
        self.assertIsNone(json.loads(publication.state_path(self.root).read_text())['paths'][old])
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))
        self.assertTrue(publication.published(self.root,{old:None}))
        self.assertEqual(self.command('show','origin/main:'+a),b'function\na\n')
        self.assertEqual(self.command('show','origin/main:'+b),b'function\nb\n')

    def test_untracked_superseded_extract_does_not_leave_missing_pathspec(self):
        old=self.write('functions.csv','function\na\n')
        publication.submit(self.root,[old],now=self.previous+1)
        (self.root/old).unlink()
        a=self.write('functions-01.csv','function\na\nb\n')
        self.assertFalse(publication.submit(self.root,[a],removed=[old],now=self.previous+2))
        self.assertNotIn(old,json.loads(publication.state_path(self.root).read_text())['paths'])
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))
        self.assertEqual(self.command('show','origin/main:'+a),b'function\na\nb\n')

    def test_missing_queued_file_requires_explicit_retirement(self):
        a=self.write('data.csv','value\n1\n')
        publication.submit(self.root,[a],now=self.previous+1)
        (self.root/a).unlink()
        with self.assertRaisesRegex(RuntimeError,'changed before batching'):
            publication.flush(self.root,now=self.previous+1800)
        self.assertIn(a,json.loads(publication.state_path(self.root).read_text())['paths'])
        self.assertEqual(self.count(),1)

    def test_recreated_retired_path_stops_before_commit(self):
        # Explicit retirement cannot silently discard a still present file.
        with self.assertRaisesRegex(ValueError,'still exists'):
            publication.submit(self.root,[],removed=['initial'],now=self.previous+1)
        (self.root/'initial').unlink()
        publication.submit(self.root,[],removed=['initial'],now=self.previous+1)
        self.write('initial','concurrent replacement')
        with self.assertRaisesRegex(RuntimeError,'changed before batching'):
            publication.flush(self.root,now=self.previous+1800)
        self.assertEqual((self.root/'initial').read_text(),'concurrent replacement')
        self.assertEqual(self.count(),1)

    def test_failed_deletion_push_retries_the_same_commit(self):
        (self.root/'initial').unlink()
        actual=publication.git
        def fail(root,*args):
            if args[0]=='push':raise RuntimeError('offline')
            return actual(root,*args)
        with patch.object(publication,'git',side_effect=fail):
            self.assertFalse(publication.submit(self.root,[],removed=['initial'],now=self.previous+1800))
        self.assertEqual(self.count(),2)
        self.assertTrue(publication.flush(self.root,now=self.previous+1801))
        self.assertEqual(self.count(),2)
        self.assertTrue(publication.published(self.root,{'initial':None}))

    def test_completed_full_run_also_waits_for_shared_interval(self):
        a=self.write('status.md','completed counts')
        run=self.root/'results/wk-full';run.mkdir(parents=True)
        (run/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(diagnostic=False)).encode()))
        (run/'whole-run-audit.json.gz').write_bytes(gzip.compress(b'{}'))
        self.assertFalse(publication.submit(self.root,[a],completed_run=run,now=self.previous+1))
        self.assertEqual(self.count(),1)
        self.assertTrue(publication.flush(self.root,now=self.previous+1800))

    def test_411_classification_updates_accumulate_without_git_mutations(self):
        a=self.write('classification.csv','batch,count\n0,0\n')
        b=self.write('coverage.md','linked names')
        actual=publication.git
        mutations=[]
        def observe(root,*args):
            if args[0] in ['add','commit','push']:mutations.append(args[0])
            return actual(root,*args)
        with patch.object(publication,'git',side_effect=observe):
            for batch in range(411):
                self.write(a,f'batch,count\n{batch},{batch}\n')
                self.assertFalse(publication.submit(self.root,[a],now=self.previous+batch+1))
            self.assertFalse(publication.submit(self.root,[b],now=self.previous+1799))
            self.assertEqual(mutations,[])
            self.assertTrue(publication.flush(self.root,now=self.previous+1800))
            self.assertEqual(mutations,['add','commit','push'])
            self.assertEqual(self.command('show','origin/main:'+a),b'batch,count\n410,410\n')
            self.assertTrue(publication.submit(self.root,[a],now=self.previous+1801))
        self.assertEqual(self.count(),2)

    def test_concurrent_publishers_have_only_one_commit(self):
        a=self.write('a.md','a');b=self.write('b.md','b')
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda name:publication.submit(self.root,[name],now=self.previous+1800),[a,b]))
        self.assertEqual(self.count(),2)
        self.assertTrue(publication.flush(self.root,now=self.previous+3600))
        self.assertEqual(self.count(),3)

    def test_unchanged_phase_does_not_repeat_git_mutations_after_cooldown(self):
        actual=publication.git
        mutations=[]
        def observe(root,*args):
            if args[0] in ['add','commit','push']:mutations.append(args[0])
            return actual(root,*args)
        with patch.object(publication,'git',side_effect=observe):
            self.assertTrue(publication.submit(self.root,['initial'],now=self.previous+1800))
            self.assertEqual(mutations,['add','push'])
            self.assertTrue(publication.submit(self.root,['initial'],now=self.previous+1801))
            self.assertEqual(mutations,['add','push'])
        self.assertEqual(self.count(),1)


if __name__=='__main__':unittest.main()
