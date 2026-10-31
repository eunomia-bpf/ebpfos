"""Local Git controls for pull/rebase, dirty shared work and stale locks."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import publication


class PublicationGitTests(unittest.TestCase):
    def git(self, root, *args):
        return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)

    def repository(self, directory):
        root = Path(directory)/'repository'
        root.mkdir()
        self.git(root, 'init', '-b', 'main')
        self.git(root, 'config', 'user.email', 'test@example.invalid')
        self.git(root, 'config', 'user.name', 'control')
        (root/'evidence.csv').write_text('count\n0\n')
        (root/'foreign').write_text('original\n')
        self.git(root, 'add', '--', 'evidence.csv', 'foreign')
        self.git(root, 'commit', '-m', 'initial')
        remote = Path(directory)/'origin.git'
        self.git(root, 'init', '--bare', str(remote))
        self.git(root, 'remote', 'add', 'origin', str(remote))
        self.git(root, 'push', '-u', 'origin', 'main')
        return root

    def pending(self, root):
        (root/'evidence.csv').write_text('count\n1\n')
        self.git(root, 'add', '--', 'evidence.csv')
        self.git(root, 'commit', '-m', 'WK: measured evidence')
        commit = self.git(root, 'rev-parse', 'HEAD').decode().strip()
        state = dict(last=0, paths={}, notes=[], committed=dict(
            commit=commit, paths={'evidence.csv': publication.digest((root/'evidence.csv').read_bytes())}, notes=[]))
        path = root/'.build/wk-whole-kernel/publication.json'
        path.parent.mkdir(parents=True)
        publication.save(path, state)
        return path, state

    def test_dirty_foreign_work_survives_checked_fast_forward(self):
        with tempfile.TemporaryDirectory(prefix='wk-pull-dirty-') as directory:
            root = self.repository(directory)
            path, state = self.pending(root)
            (root/'foreign').write_text('staged foreign\n')
            self.git(root, 'add', '--', 'foreign')
            (root/'foreign').write_text('unstaged foreign\n')
            before_index = self.git(root, 'ls-files', '--stage', '-z')
            commit = publication._push(root, path, state, time.time())
            self.assertEqual(self.git(root, 'rev-parse', 'origin/main').decode().strip(), commit)
            self.assertEqual((root/'foreign').read_text(), 'unstaged foreign\n')
            self.assertEqual(self.git(root, 'show', ':foreign'), b'staged foreign\n')
            self.assertEqual(self.git(root, 'ls-files', '--stage', '-z'), before_index)
            self.assertNotIn('committed', json.loads(path.read_text()))

    def test_dirty_divergence_integrates_remote_and_preserves_drafts(self):
        with tempfile.TemporaryDirectory(prefix='wk-pull-diverged-') as directory:
            root = self.repository(directory)
            other = Path(directory)/'other'
            self.git(root, 'clone', '--branch', 'main', str(Path(directory)/'origin.git'), str(other))
            self.git(other, 'config', 'user.email', 'test@example.invalid')
            self.git(other, 'config', 'user.name', 'control')
            (other/'upstream').write_text('other lane\n')
            self.git(other, 'add', '--', 'upstream')
            self.git(other, 'commit', '-m', 'upstream change')
            self.git(other, 'push', 'origin', 'main')
            upstream = self.git(other, 'rev-parse', 'HEAD')
            path, state = self.pending(root)
            original = state['committed']['commit']
            (root/'foreign').write_text('staged foreign\n')
            self.git(root, 'add', '--', 'foreign')
            (root/'foreign').write_text('unstaged foreign\n')
            self.assertEqual(publication._push(root, path, state, time.time()), original)
            published = self.git(root, 'rev-parse', 'origin/main')
            self.assertEqual(self.git(root, 'rev-parse', 'HEAD'), published)
            self.git(root, 'merge-base', '--is-ancestor', upstream.decode().strip(), 'origin/main')
            self.git(root, 'merge-base', '--is-ancestor', original, 'origin/main')
            self.assertEqual((root/'upstream').read_text(), 'other lane\n')
            self.assertEqual((root/'foreign').read_text(), 'unstaged foreign\n')
            self.assertEqual(self.git(root, 'show', ':foreign'), b'staged foreign\n')
            self.assertEqual(self.git(root, 'show', 'origin/main:foreign'), b'original\n')
            self.assertEqual(self.git(root, 'show', 'origin/main:evidence.csv'), b'count\n1\n')
            self.assertNotIn('committed', json.loads(path.read_text()))

    def test_clean_rebase_updates_receipt_commit_before_push(self):
        with tempfile.TemporaryDirectory(prefix='wk-pull-rebased-') as directory:
            root = self.repository(directory)
            other = Path(directory)/'other'
            self.git(root, 'clone', '--branch', 'main', str(Path(directory)/'origin.git'), str(other))
            self.git(other, 'config', 'user.email', 'test@example.invalid')
            self.git(other, 'config', 'user.name', 'control')
            path, state = self.pending(root)
            old = state['committed']['commit']
            (other/'upstream').write_text('other lane\n')
            self.git(other, 'add', '--', 'upstream')
            self.git(other, 'commit', '-m', 'upstream change')
            self.git(other, 'push', 'origin', 'main')
            commit = publication._push(root, path, state, time.time())
            self.assertNotEqual(commit, old)
            self.assertEqual(self.git(root, 'rev-parse', 'origin/main').decode().strip(), commit)
            self.assertEqual(self.git(root, 'show', commit+':evidence.csv'), b'count\n1\n')
            self.assertEqual((root/'upstream').read_text(), 'other lane\n')

    def test_unchanged_flush_pulls_before_push_and_preserves_foreign_work(self):
        with tempfile.TemporaryDirectory(prefix='wk-pull-unchanged-') as directory:
            root = self.repository(directory)
            path = publication.state_path(root)
            path.parent.mkdir(parents=True)
            state = dict(last=0, notes=[], paths={
                'evidence.csv': publication.digest((root/'evidence.csv').read_bytes())})
            publication.save(path, state)
            (root/'foreign').write_text('foreign work\n')
            calls = []
            original = publication.git
            def recorded(root, *args):
                calls.append(args)
                return original(root, *args)
            with patch.object(publication, 'git', side_effect=recorded):
                self.assertTrue(publication._flush(root, path, state, time.time()))
            self.assertLess(next(i for i, args in enumerate(calls) if args[0] == 'pull'),
                            next(i for i, args in enumerate(calls) if args[0] == 'push'))
            self.assertEqual((root/'foreign').read_text(), 'foreign work\n')
            self.assertEqual(json.loads(path.read_text())['paths'], {})

    def test_stale_idle_lock_removed_but_fresh_or_live_git_preserved(self):
        with tempfile.TemporaryDirectory(prefix='wk-stale-index-') as directory:
            root = Path(directory)
            (root/'.git').mkdir()
            lock = root/'.git/index.lock'
            lock.write_bytes(b'')
            with patch.object(publication, 'git_running', return_value=False), self.assertRaises(RuntimeError):
                publication.index_ready(root)
            past = time.time()-601
            os.utime(lock, (past, past))
            with patch.object(publication, 'git_running', return_value=True), self.assertRaises(RuntimeError):
                publication.index_ready(root)
            self.assertTrue(lock.exists())
            with patch.object(publication, 'git_running', return_value=False):
                publication.index_ready(root)
            self.assertFalse(lock.exists())

    def test_real_running_git_keeps_an_old_lock(self):
        with tempfile.TemporaryDirectory(prefix='wk-live-git-index-') as directory:
            root = Path(directory)
            (root/'.git').mkdir()
            lock = root/'.git/index.lock'
            lock.write_bytes(b'')
            past = time.time()-601
            os.utime(lock, (past, past))
            process = subprocess.Popen(['git', 'hash-object', '--stdin'],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            try:
                comm = Path('/proc')/str(process.pid)/'comm'
                for _ in range(100):
                    if comm.read_text().strip() == 'git':
                        break
                    time.sleep(.01)
                self.assertIsNone(process.poll())
                with self.assertRaises(RuntimeError):
                    publication.index_ready(root)
                self.assertTrue(lock.exists())
            finally:
                process.communicate(input=b'', timeout=5)
            self.assertEqual(process.returncode, 0)
