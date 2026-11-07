"""Committed source capture and real offline cache recipe reuse (host controls)."""
from pathlib import Path
import json
import fcntl
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

from unittest.mock import patch

from cache import Cache
from hub_sources import assembly_passes, Snapshot, build_all, build_sources, normalized_build_recipe, snapshot
import run




class JobSourceSnapshot(unittest.TestCase):
    def test_commit_patches_pins_outputs_and_reentry(self):
        from tools.eval.whole_image.rebuild_snapshot import snapshot as job_snapshot
        with tempfile.TemporaryDirectory(prefix='ebpfos-snapshot-test-') as temporary:
            base = Path(temporary)
            root = base/'repository'
            root.mkdir()
            for repository in (root, root/'kernel'):
                repository.mkdir(exist_ok=True)
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('init', '-q', '-b', 'main')], input=None)
                (repository/'source.c').write_text('committed\n')
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'source.c')], input=None)
                subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'source')], input=None)
            pinned = subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('rev-parse', 'HEAD')], input=None).decode().strip()
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('update-index', '--add', '--cacheinfo', '160000,' + pinned + ',kernel')], input=None)
            (root/'results').mkdir()
            (root/'results/input.txt').write_text('retained\n')
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'results')], input=None)
            subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'pin')], input=None)
            revision = subprocess.check_output(['git', '-C', str(root), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('rev-parse', 'HEAD')], input=None).decode().strip()
            patches = []
            for repository, label in ((root, 'parent'), (root/'kernel', 'kernel')):
                (repository/'source.c').write_text('patched '+label+'\n')
                patchfile = base/(label+'.patch')
                patchfile.write_bytes(subprocess.check_output(['git', '-C', str(repository), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('diff', '--binary', 'HEAD', '--', 'source.c')], input=None))
                patches.append(patchfile)
                (repository/'source.c').write_text('unrelated later edit\n')
            # A later submodule HEAD and dirty bytes must not replace the pin.
            subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('add', 'source.c')], input=None)
            subprocess.check_output(['git', '-C', str(root / 'kernel'), '-c', 'user.name=Snapshot test', '-c', 'user.email=snapshot@example.invalid', *('commit', '-qm', 'later')], input=None)
            payloads = [path.read_bytes() for path in patches]
            for path in patches:
                path.write_text('changed after submission\n')
            destination = base/'job'
            leftover = base/'.job.snapshot-interrupted'
            leftover.mkdir()
            (leftover/'partial').write_text('unpublished')
            source, state = job_snapshot(root, revision, destination,
                                         payloads[:1], payloads[1:])
            self.assertFalse(leftover.exists())
            self.assertEqual((source/'source.c').read_text(), 'patched parent\n')
            self.assertEqual((source/'kernel/source.c').read_text(), 'patched kernel\n')
            self.assertEqual(state['kernel']['commit'], pinned)
            from tools.eval.whole_image.rebuild_snapshot import kernel_source
            canonical = kernel_source(root/'kernel', state['kernel']['tree'], base/'store/kernel')
            self.assertEqual(canonical.name, state['kernel']['tree'])
            self.assertEqual((canonical/'source.c').read_text(), 'patched kernel\n')
            self.assertEqual((canonical/'source.c').stat().st_mode & 0o222, 0)
            self.assertEqual(kernel_source(root/'kernel', state['kernel']['tree'],
                                           base/'store/kernel'), canonical)
            self.assertFalse((source/'.git').exists())
            self.assertEqual((source/'source.c').stat().st_mode & 0o222, 0)
            self.assertEqual(source.stat().st_mode & 0o222, 0)
            self.assertEqual((source/'results/input.txt').read_text(), 'retained\n')
            (source/'.build/tool').write_text('generated')
            (source/'results/output').write_text('receipt')
            self.assertEqual(job_snapshot(root, revision, destination,
                                          payloads[:1], payloads[1:]), (source, state))
            with self.assertRaises(ValueError):
                job_snapshot(root, revision, destination)
            self.assertEqual((source/'.build/tool').read_text(), 'generated')
            # A failed patch publishes no source directory and a later retry works.
            bad = base/'bad.patch'
            bad.write_text('not a patch\n')
            with self.assertRaises(subprocess.CalledProcessError):
                job_snapshot(root, revision, base/'failed', [bad])
            self.assertFalse((base/'failed').exists())
            # A retained producer resumes at export without any Native/Source tool.
            from tools.aot import rung
            home = base/'queue'
            trial = home/'producer'/'trials'/'1'
            raw = trial/'raw'
            raw.mkdir(parents=True)
            inputs = trial.parents[1]/'work'
            inputs.mkdir()
            prior = dict(snapshot=str(source), argv=['--kernel-source', str(source/'kernel')])
            (trial/'request.json').write_text(json.dumps(prior))
            for stage in ('compile', 'prepare', 'pools'):
                (raw/(stage+'-status.json')).write_text('{"returncode":0}')
            args = SimpleNamespace(commit=revision, patch=[], kernel_patch=[],
                kernel_source=root/'kernel', rung='01-minimal', jobs=2, out=base/'out',
                raw=None, work=None, resume_from=trial, engine_image=base/'engine', after=[])
            with patch('tools.jobs.submit', return_value=('42',trial/'next/request.json')) as submit:
                rung.submit_rung(args, root=root, home=home)
                argv = submit.call_args.args[0]['argv']
                for name, expected in [('work',inputs),('raw',raw),('kernel-source',source/'kernel')]:
                    self.assertEqual(argv[argv.index('--'+name)+1], str(expected))
                self.assertEqual(submit.call_args.args[0]['group'], 'kvm')
            # A+B can be queued before its Source producer completes; Pueue
            # owns that dependency, while argv pins the producer's inputs.
            (raw/'compile-status.json').unlink()
            args.after = [41]
            with patch('tools.jobs.submit', return_value=('42',trial/'next/request.json')) as submit:
                rung.submit_rung(args, root=root, home=home)
                self.assertEqual(submit.call_args.kwargs['after'], [41])
            (raw/'compile-status.json').write_text('{"returncode":0}')
            (raw/'compile-status.json').write_text('{"returncode":1}')
            with patch('tools.jobs.submit', return_value=('42',trial/'next/request.json')) as submit:
                rung.submit_rung(args, root=root, home=home)
                spec = submit.call_args.args[0]
                self.assertEqual(spec['argv'][spec['argv'].index('--resume-at')+1], 'source')
                self.assertEqual(spec['group'], 'heavy')
            (raw/'compile-status.json').write_text('{"returncode":0}')
            args.to = 'source'
            (raw/'pools-status.json').unlink()
            with patch('tools.jobs.submit', return_value=('43',trial/'next/request.json')) as submit:
                rung.submit_rung(args, root=root, home=home)
                argv = submit.call_args.args[0]['argv']
                self.assertEqual(argv[argv.index('--to')+1], 'source')
                self.assertEqual(argv[argv.index('--resume-at')+1], 'corpus')
            (raw/'pools-status.json').write_text('{"returncode":0}')
            (raw/'native-command.json').write_text(json.dumps(['--pahole',str(source/'encoder')]))
            (inputs/'source-modules.json').write_text(json.dumps(['retained-input.bc']))
            with patch('tools.eval.measure.run_step') as step, patch.object(rung,'configure',
                    side_effect=AssertionError('producer must not rebuild')):
                recipe = rung.rebuild('01-minimal', inputs, raw, source=source/'kernel',
                    resume=True, resume_at='export', engine_image=base/'engine')
                self.assertEqual([call.args[1] for call in step.call_args_list], ['A', 'captures'])
                command = step.call_args_list[0].args[2]
                self.assertEqual(command[command.index('--kernel-image')+1],str(base/'engine'))
                self.assertIn('--resume',command)
                self.assertEqual(recipe['census'],str(inputs/'compiled'))
                self.assertEqual(recipe['export_engine_image'],str(base/'engine'))
                self.assertEqual(json.loads(Path(recipe['source_state']).read_text()),state)
            with patch('tools.eval.measure.run_step') as step, patch.object(rung,'configure',
                    side_effect=AssertionError('producer must not rebuild')):
                self.assertIsNone(rung.rebuild('01-minimal', inputs, raw, source=source/'kernel',
                    resume=True, resume_at='corpus', to='source'))
                step.assert_not_called()
                self.assertIsNone(rung.rebuild('01-minimal', inputs, raw, source=source/'kernel',
                    resume=True, resume_at='export', to='export'))
                self.assertEqual([call.args[1] for call in step.call_args_list], ['A'])
            # Immutable exports share file data, while generated results do not.
            # A resumed tool stage records success only after materialization.
            tool_raw = base/'tool-stage'
            tool_raw.mkdir()
            command = ['rung', '--prepare-tools', '--kernel-source', str(source/'kernel'),
                       '--work', str(inputs/'build'), '--inputs', str(inputs), '--out', str(tool_raw),
                       '--source-root', str(source), '--source-state', str(destination/'source-state.json')]
            with patch('sys.argv', command), patch.object(rung, 'prepare_tools',
                    side_effect=RuntimeError('actual tool failure')):
                with self.assertRaisesRegex(RuntimeError, 'actual tool failure'):
                    rung.main()
            self.assertFalse(list(tool_raw.glob('source-tools-built-*')))
            with patch('sys.argv', command), patch.object(rung, 'prepare_tools') as materialize:
                rung.main()
                self.assertEqual(materialize.call_args.kwargs['source_root'], source)
            completed = list(tool_raw.glob('source-tools-built-*/source-state.json'))
            self.assertEqual(len(completed), 1)
            self.assertEqual(json.loads(completed[0].read_text()), state)
            shared, _ = job_snapshot(root, revision, base/'snapshots'/'ended',payloads[:1],payloads[1:])
            active, _ = job_snapshot(root, revision, base/'snapshots'/'active')
            native_only, _ = job_snapshot(root, revision, base/'snapshots'/'native-only')
            self.assertEqual((source/'source.c').stat().st_ino,(shared/'source.c').stat().st_ino)
            self.assertNotEqual((source/'source.c').stat().st_ino,(active/'source.c').stat().st_ino)
            self.assertNotEqual((source/'results/input.txt').stat().st_ino,(shared/'results/input.txt').stat().st_ino)
            from tools.eval.whole_image.rebuild_snapshot import gc
            tasks = {}
            for identity, key_, snapshot_, status in [
                ('1','producer',source,{'Done':{'result':{'Failed':1}}}),
                ('2','ended',shared,{'Done':{'result':{'Failed':1}}}),
                ('3','active',active,{'Running':{}}),
                ('4','native-only',native_only,{'Done':{'result':{'Failed':1}}}),
                ('5','accepted',shared,{'Done':{'result':'Success'}}),
                ('6','removed',shared,None)]:
                saved = home/key_/'trials'/'1'/'request.json'
                saved.parent.mkdir(parents=True,exist_ok=True)
                cohort = home/key_/'work'
                cohort.mkdir(exist_ok=True)
                scratch = base/'scratch'/key_
                scratch.mkdir(parents=True)
                spec = dict(key=key_,snapshot=str(snapshot_),argv=['--rung','01-minimal'],scratch=str(scratch))
                if key_ == 'native-only':
                    spec['argv'] = ['--rung','02-network']
                    (saved.parent/'raw').mkdir()
                    (saved.parent/'raw/native-status.json').write_text('{"returncode":0}')
                if key_ == 'active':
                    spec['argv'] += ['--engine-image', str(home/'producer/work/native.o')]
                saved.write_text(json.dumps(spec))
                if status is None:
                    continue  # Pueue no longer lists this finished job.
                tasks[identity] = dict(label=key_,status=status,
                    command='python -m tools.jobs run '+str(saved))
            for label in ('active', 'ended', 'building'):
                build = base/'native'/label/'build'
                build.mkdir(parents=True)
                (build/'frontend.bc').write_bytes(b'regenerable Native build')
                kernel = base/'kernel'/label
                kernel.mkdir(parents=True)
                (kernel/'source.c').write_text('retained kernel source')
            building_raw = base/'native/building/raw'
            building_raw.mkdir()
            (building_raw/'native-command.json').write_text(json.dumps([
                '--kernel-source',str(base/'kernel/building')]))
            building_lock = (base/'native/building/lock').open('a')
            self.addCleanup(building_lock.close)
            fcntl.flock(building_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            live_kernel = base/'kernel'/json.loads((active.parent/'source-state.json').read_text())['kernel']['tree']
            live_kernel.mkdir()
            producer_raw = home/'producer/trials/1/raw'
            producer_raw.mkdir(exist_ok=True)
            (producer_raw/'shared-native.json').write_text(json.dumps(dict(
                work=str(base/'native/active/build'))))
            native_raw = base/'native/active/raw'
            native_raw.mkdir()
            (native_raw/'native-command.json').write_text(json.dumps([
                '--kernel-source',str(base/'kernel/active')]))
            pins = base/'pins'
            pins.mkdir()
            (pins/'cohort.json').write_text(json.dumps(dict(cohort=str(home/'native-only'))))
            with patch('tools.jobs.client',return_value=json.dumps(dict(tasks=tasks))):
                scratch = home/'producer/work/build/frontend.bc'
                scratch.parent.mkdir()
                scratch.write_bytes(b'regenerable frontend intermediate')
                product = home/'producer/work/native.o'
                product.write_bytes(b'retained Native product')
                candidates = gc(home,dry_run=True)
                self.assertNotIn(str(scratch), candidates)
                self.assertIn(str(home/'accepted/work'), candidates)
                self.assertIn(str(home/'removed/work'), candidates)
                self.assertIn(str(shared.parent),candidates)
                self.assertTrue(shared.exists())
                gc(home)
            self.assertTrue((base/'native/building/build').exists())
            self.assertTrue((base/'kernel/building').exists())
            self.assertTrue(live_kernel.exists())
            building_lock.close()
            self.assertTrue((base/'native/active/build').exists())
            self.assertTrue((base/'kernel/active').exists())
            self.assertFalse((base/'native/ended/build').exists())
            self.assertFalse((base/'kernel/ended').exists())
            self.assertTrue(source.exists())
            self.assertTrue(active.exists())
            self.assertTrue(native_only.exists())
            self.assertTrue((home/'native-only/work').exists())
            self.assertFalse(shared.parent.exists())
            self.assertFalse((home/'ended/work').exists())
            self.assertTrue((home/'producer/work').exists())
            self.assertTrue(product.exists())
            self.assertTrue(scratch.exists())
            for key_ in ('ended', 'accepted', 'removed'):
                self.assertFalse((home/key_/'work').exists())
                self.assertTrue((home/key_/'trials/1/request.json').exists())
            # Once its consumer drops the reference, even the latest producer
            # is rebuildable; the shared unit store and receipt remain.
            saved = home/'active/trials/1/request.json'
            spec = json.loads(saved.read_text())
            spec['argv'] = spec['argv'][:-2]
            saved.write_text(json.dumps(spec))
            with patch('tools.jobs.client', return_value=json.dumps(dict(tasks=tasks))):
                gc(home)
            self.assertFalse((home/'producer/work').exists())
            self.assertFalse((base/'native/building/build').exists())
            self.assertFalse((base/'kernel/building').exists())
            self.assertTrue(live_kernel.exists())
            self.assertFalse((base/'native/active/build').exists())
            self.assertFalse((base/'kernel/active').exists())
            self.assertTrue((home/'producer/trials/1/request.json').exists())
            self.assertTrue((home/'native-only/work').exists())
            self.assertFalse((base/'scratch/producer').exists())
            self.assertTrue((base/'scratch/active').exists())
            # A light job can run on a node with4GiB available and3GiB free
            # disk/scratch; the previous heavy-only admission delayed it.
            from tools import jobs
            from tools.jobs import __main__ as cli
            with patch.object(cli, 'ROOT', root), patch.object(cli, 'submit',
                    return_value=('44',home/'light/trials/1/request.json')) as queued, \
                 patch('sys.argv',['jobs','submit','--home',str(home),'--light',
                    '--lane','PIPELINE','--commit',revision,'--','true']):
                cli.main()
                frozen_spec = queued.call_args.args[0]
                self.assertEqual(frozen_spec['commit'], revision)
                queued_source = Path(frozen_spec['snapshot'])
                self.assertEqual(frozen_spec['cwd'], str(queued_source))
                self.assertFalse(queued_source.exists())
            request = home/'light/trials/1/request.json'
            request.parent.mkdir(parents=True)
            request.write_text(json.dumps(dict(frozen_spec,key='light',
                scratch=str(base/'light-scratch'))))
            check_output = jobs.subprocess.check_output
            def observed(argv, *args, **kwargs):
                if argv[0] == 'free':
                    return 'total used free shared cache available\nMem: 31 1 1 0 25 4\n'
                return check_output(argv, *args, **kwargs)
            with patch.object(jobs, 'ROOT', root), \
                 patch.object(jobs.subprocess, 'check_output', side_effect=observed), \
                 patch.object(jobs.os, 'statvfs', return_value=SimpleNamespace(
                    f_bavail=3*jobs.GIB, f_frsize=1)), \
                 patch.object(jobs.time, 'sleep', side_effect=AssertionError('light must start')), \
                 patch.object(jobs.subprocess, 'call', return_value=0) as execute:
                self.assertEqual(jobs.run(request, home), 0)
                execute.assert_called_once()
                self.assertEqual(execute.call_args.kwargs['cwd'], str(queued_source))
                self.assertEqual((queued_source/'source.c').read_text(), 'committed\n')
            # The production source is read-only; restore fixture permissions only
            # so TemporaryDirectory can delete its own ended test outputs.
            for captured in (source,active,native_only,queued_source):
                for directory, dirs, files in __import__('os').walk(captured):
                    Path(directory).chmod(0o700)
