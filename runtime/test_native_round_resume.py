#!/usr/bin/env python3
"""Host diagnostic: resume must rebuild changed C++ context registrations."""
import json
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest
from unittest.mock import patch

import run_native_round as driver


class NativeRoundResumeTest(unittest.TestCase):
    def test_completed_build_is_freshly_admitted_without_compiling_again(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / 'variant'
            work.mkdir()
            out = work / 'results'
            out.mkdir()
            compiler = work / 'compiler'
            compiler.mkdir()
            (compiler / 'revision.txt').write_text('host-diagnostic\n')
            cohort = work / 'cohort.tsv'
            cohort.write_text('function\nfirst\nsecond\n')
            cfg = dict(cohort=str(cohort), canonical_manifest='frozen-manifest',
                       compiler_revision='frozen-compiler',
                       entry_plugin=str(compiler / 'entry.so'),
                       load_command=['loader', '--image', 'frozen-image',
                                     '--libbpf', 'frozen-library', '--work', 'source-guest-work'])
            previous = work / 'previous'
            previous.mkdir()
            (previous / 'compiler-config.json').write_text(json.dumps(cfg))
            (previous / 'build.tsv').write_text('function\tstage\nfirst\tbuilt\nsecond\tcodegen\n')
            (previous / '1-program-entry.json').write_text('{"first":{"role":1}}')
            (previous / 'guest.log').write_text('previous failed guest diagnostic\n')
            commands = []

            def completed(command, **kwargs):
                commands.append(command)
                script = Path(command[4]).name
                if script == 'unified_cohort.py':
                    self.assertEqual(command[-1], 'admit')
                    self.assertEqual(command[command.index('--config') + 1],
                                     str(out / 'compiler-config.json'))
                    effective = json.loads((out / 'compiler-config.json').read_text())
                    load = effective['load_command']
                    self.assertEqual(load[load.index('--work') + 1],
                                     str(work.parent / 'reuse-results/admission'))
                    (out / 'load-summary.json').write_text('{"accepted": 1, "load_attempted": 1}')
                elif script == 'run_unified_load.py':
                    composed = out / 'composed'
                    composed.mkdir()
                    (composed / 'load-summary.json').write_text('{"running": 1}')
                    self.assertIn('--admitted', command)
                    self.assertEqual(command[command.index('--image') + 1], 'frozen-image')
                    self.assertEqual(command[command.index('--work') + 1],
                                     str(work.parent / 'reuse-results/composition'))
                elif script == 'record-unified-round.py':
                    self.assertEqual(command[command.index('--revision') + 1],
                                     'frozen-compiler')
                    report = out / 'report'
                    report.mkdir()
                    (report / 'summary.json').write_text(json.dumps(dict(
                        first_stage_counts=dict(running=1, codegen=1), first_divergence=-1,
                        trace_calls=None, native_imports=None)))
                else:
                    self.fail('reuse compiled again: ' + script)
                return subprocess.CompletedProcess(command, 0)

            argv = ['native-round', '--config', 'unused.json', '--work', str(work),
                    '--out', str(out), '--reuse-build', str(previous)]
            with patch('sys.argv', argv), patch.object(driver.subprocess, 'run',
                                                       side_effect=completed):
                driver.main()
            self.assertEqual(len(commands), 3)
            self.assertEqual((previous / 'guest.log').read_text(), 'previous failed guest diagnostic\n')
            self.assertEqual((out / '1-program-entry.json').read_bytes(),
                             (previous / '1-program-entry.json').read_bytes())
            # The source lane can retire its variant while we retain our
            # own guest diagnostics and initramfs.
            scratch = work.parent / 'reuse-results'
            scratch.mkdir()
            (scratch / 'initramfs').write_bytes(b'host diagnostic')
            shutil.rmtree(work)
            self.assertEqual((scratch / 'initramfs').read_bytes(), b'host diagnostic')

    def test_partial_build_cannot_be_reused_as_a_complete_round(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            cohort = out / 'cohort.tsv'
            cohort.write_text('function\nfirst\nsecond\n')
            for rows in ('first\tbuilt\n', 'first\tbuilt\nfirst\tbuilt\n'):
                (out / 'build.tsv').write_text('function\tstage\n' + rows)
                with self.assertRaisesRegex(ValueError, 'incomplete build'):
                    driver.require_completed_build(dict(cohort=cohort), out)

    def test_context_only_change_rebuilds_with_both_generated_includes(self):
        self.resume(False)

    def test_reuse_completed_cut_refreshes_context_without_extracting(self):
        self.resume(True)

    def resume(self, reuse_extraction):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            out = work / 'results'
            compiler = work / 'compiler'
            compiler.mkdir()
            (compiler / 'revision.txt').write_text('host-diagnostic\n')
            cfg = dict(entry_mode='typed-export', program_type='TRACING',
                       entry_plugin=str(compiler / 'entry.so'),
                       cut_authority='diagnostic-tool',
                       lowering=dict(context_pairs='context.so'),
                       canonical_manifest='diagnostic-manifest',
                       load_command=['loader', '--image', 'diagnostic-image',
                                     '--libbpf', 'diagnostic-library'])
            (work / 'source-config.json').write_text(json.dumps(cfg))
            (work / 'authority-bootstrap.inc').write_text('unchanged imports\n')
            (work / 'context-bootstrap-defs.inc').write_text('previous definitions\n')
            (work / 'context-bootstrap-ids.inc').write_text('previous IDs\n')
            builds = []
            phases = []

            def option(command, flag):
                return Path(command[command.index(flag) + 1])

            def completed(command, **kwargs):
                script = Path(command[4]).name
                if script == 'prepare_native_runtime.py':
                    option(command, '--output').write_text(json.dumps(cfg))
                elif script == 'unified_cohort.py':
                    phase = command[command.index('--phase') + 1]
                    phases.append(phase)
                    units = work / 'unified'
                    if phase in ('extract', 'context'):
                        (units / 'native-imports.inc').write_text('unchanged imports\n')
                        (units / 'context-defs.inc').write_text('current definitions\n')
                        (units / 'context-ids.inc').write_text('current IDs\n')
                    elif phase == 'admit':
                        (out / 'compiler-config.json').write_text(json.dumps(cfg))
                        (out / 'load-summary.json').write_text(
                            '{"accepted": 1, "load_attempted": 1}')
                elif script == 'build_native_cohort.py':
                    builds.append(command)
                    self.assertEqual(option(command, '--context-defs').read_text(),
                                     'current definitions\n')
                    self.assertEqual(option(command, '--context-ids').read_text(),
                                     'current IDs\n')
                elif script == 'run_unified_load.py':
                    composed = option(command, '--out')
                    composed.mkdir()
                    (composed / 'load-summary.json').write_text('{"running": 1}')
                elif script == 'record-unified-round.py':
                    report = option(command, '--out')
                    report.mkdir()
                    (report / 'summary.json').write_text(json.dumps(dict(
                        first_stage_counts=dict(running=1), first_divergence=-1,
                        trace_calls=None, native_imports=None)))
                else:
                    self.fail('unexpected subprocess: ' + script)
                return subprocess.CompletedProcess(command, 0)

            argv = ['native-round', '--config', 'unused.json', '--work', str(work),
                    '--out', str(out), '--reuse-native-build']
            if reuse_extraction:
                argv.append('--reuse-extraction')
            with patch('sys.argv', argv), patch.object(driver.subprocess, 'run',
                                                       side_effect=completed):
                driver.main()
            self.assertEqual(len(builds), 1)
            self.assertEqual(phases[:2], ['context' if reuse_extraction else 'extract'] * 2)


if __name__ == '__main__':
    unittest.main()
