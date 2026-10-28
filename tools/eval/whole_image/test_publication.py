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
