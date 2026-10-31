import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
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
        self.previous = time.time()

    def tearDown(self):
        self.tmp.cleanup()

    def command(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.root,stderr=subprocess.DEVNULL)

    def write(self,path,body):
        target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(body)
        return path

    def count(self):
        return int(self.command('rev-list','--count','HEAD'))






    def test_note_only_submission_does_not_claim_a_push(self):
        self.assertFalse(publication.submit(self.root,[],now=self.previous+1,note='Pending phase note.'))
        self.assertEqual(self.count(),1)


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


    def test_foreign_staged_file_remains_outside_explicit_commit(self):
        foreign=self.write('foreign','foreign')
        self.command('add','--',foreign)
        a=self.write('a.md','a')
        self.assertTrue(publication.submit(self.root,[a],now=self.previous+1800))
        self.assertEqual(self.command('diff','--cached','--name-only').decode().strip(),foreign)
        self.assertEqual(self.command('diff-tree','--no-commit-id','--name-only','-r','HEAD').decode().strip(),a)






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


class UpstreamIntegration(unittest.TestCase):
    """Coordinator-style commits never modify this fixture's checkout."""
    setUp = Publication.setUp
    tearDown = Publication.tearDown
    command = Publication.command
    write = Publication.write
    def upstream(self, path, data):
        import os
        from tools.eval.whole_image.owned_rows import _git
        parent=self.command('rev-parse','origin/main').decode().strip()
        with tempfile.TemporaryDirectory() as folder:
            index=Path(folder)/'index'
            _git(self.root,'read-tree',parent,index=index)
            blob=_git(self.root,'hash-object','-w','--stdin',data=data.encode()).decode().strip()
            _git(self.root,'update-index','--add','--cacheinfo','100644,'+blob+','+path,index=index)
            tree=_git(self.root,'write-tree',index=index).decode().strip()
            commit=_git(self.root,'commit-tree',tree,'-p',parent,data=b'Coordinator update\n').decode().strip()
        self.command('push','origin',commit+':main')
        self.command('fetch','origin')
        return commit

    def test_refresh_clean_files_preserve_staged_and_unstaged_drafts(self):
        base='upstream line\n'+'context\n'*12+'staged line\n'+'context\n'*12+'unstaged line\n'
        self.write('shared.md',base);self.command('add','--','shared.md')
        self.command('commit','-m','COMPILER: shared document fixture')
        self.command('push','origin','main')
        self.upstream('initial','coordinator version')
        remote=self.upstream('shared.md',base.replace('upstream line','new upstream line'))
        staged=base.replace('staged line\n','local staged line\n',1)
        self.write('shared.md',staged);self.command('add','--','shared.md')
        self.write('shared.md',staged.replace('unstaged line','local unstaged line'))
        self.write('pending','staged version');self.command('add','--','pending')
        self.write('pending','unstaged draft')
        before=self.command('diff','--cached','--binary','--','pending')
        commit=publication.integrate_remote(self.root)
        self.assertEqual(commit,remote)
        self.assertEqual((self.root/'initial').read_text(),'coordinator version')
        self.assertEqual((self.root/'pending').read_text(),'unstaged draft')
        self.assertEqual(self.command('show',':pending'),b'staged version')
        self.assertEqual(self.command('diff','--cached','--binary','--','pending'),before)
        self.assertEqual(self.command('show',':shared.md').decode(),
                         staged.replace('upstream line','new upstream line'))
        self.assertEqual((self.root/'shared.md').read_text(),
                         staged.replace('upstream line','new upstream line').replace('unstaged line','local unstaged line'))
        self.assertEqual(self.command('show','HEAD:shared.md').decode(),
                         base.replace('upstream line','new upstream line'))
        self.assertEqual(self.command('rev-parse','HEAD').decode().strip(),remote)

    def test_diverged_main_refreshes_clean_files_and_retains_local_commit(self):
        self.write('local','local');self.command('add','--','local');self.command('commit','-m','AUDIT: local step')
        local=self.command('rev-parse','HEAD').decode().strip()
        remote=self.upstream('initial','new shared rules')
        self.write('draft','pending');self.command('add','--','draft')
        self.write('draft','pending work')
        merged=publication.integrate_remote(self.root)
        self.assertEqual(self.command('rev-parse',merged+'^1').decode().strip(),local)
        self.assertEqual(self.command('rev-parse',merged+'^2').decode().strip(),remote)
        self.assertEqual((self.root/'initial').read_text(),'new shared rules')
        self.assertEqual((self.root/'draft').read_text(),'pending work')
        self.assertEqual(self.command('show',':draft'),b'pending')
        self.assertEqual((self.root/'local').read_text(),'local')

    def test_overlapping_draft_gets_git_conflict_without_ref_or_index_movement(self):
        remote=self.upstream('initial','upstream change')
        old=self.command('rev-parse','HEAD')
        self.write('initial','foreign draft')
        before=self.command('ls-files','--stage')
        with self.assertRaises(RuntimeError):publication.integrate_remote(self.root)
        self.assertEqual(self.command('rev-parse','HEAD'),old)
        self.assertEqual(self.command('ls-files','--stage'),before)
        self.assertEqual((self.root/'initial').read_text(),'foreign draft')
        self.command('add','--','initial')
        before=self.command('ls-files','--stage')
        with self.assertRaises(RuntimeError):publication.integrate_remote(self.root)
        self.assertEqual(self.command('rev-parse','HEAD'),old)
        self.assertEqual(self.command('ls-files','--stage'),before)
        self.assertEqual((self.root/'initial').read_text(),'foreign draft')
