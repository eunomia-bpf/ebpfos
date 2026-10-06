#!/usr/bin/env python3
"""Guest-command orchestration diagnostics; no KVM or execution claims."""
import json
import fcntl
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import unified_cohort as pipeline


class GuestReportingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='r-guest-report-')
        self.work = Path(self.temp.name)
        self.out = self.work / 'results'
        self.out.mkdir()
        self.cfg = {
            'btf': str(self.work / 'matching-vmlinux'),
            'cohort': str(self.work / 'cohort.tsv'),
            'guest_command': [sys.executable, '-c',
                              'import sys; print("driver diagnostic", file=sys.stderr); sys.exit(7)'],
            'report_command': [sys.executable, '-c',
                'import json, os; from pathlib import Path; '
                'out = Path(os.environ["UNIFIED_OUT"]); '
                'assert "driver diagnostic" in (out / "guest-driver.log").read_text(); '
                '(out / "diagnostic-report.json").write_text(json.dumps({'
                '"btf": os.environ["UNIFIED_BTF"], "running": None}))'],
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_failed_guest_is_reported_with_matching_btf(self):
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            pipeline.run_guest(self.cfg, self.work, self.out)
        self.assertEqual(caught.exception.returncode, 7)
        report = json.loads((self.out / 'diagnostic-report.json').read_text())
        self.assertEqual(report, {'btf': self.cfg['btf'], 'running': None})

    def test_report_failure_keeps_original_guest_failure(self):
        self.cfg['report_command'] = [sys.executable, '-c',
            'import sys; print("incomplete evidence", file=sys.stderr); sys.exit(9)']
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            pipeline.run_guest(self.cfg, self.work, self.out)
        self.assertEqual(caught.exception.returncode, 7)
        self.assertIn('incomplete evidence', (self.out / 'report.log').read_text())
        self.assertIn('driver diagnostic', (self.out / 'guest-driver.log').read_text())

    def test_successful_driver_does_not_hide_report_failure(self):
        self.cfg['guest_command'] = [sys.executable, '-c', 'print("host diagnostic")']
        self.cfg['report_command'] = [sys.executable, '-c', 'import sys; sys.exit(9)']
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            pipeline.run_guest(self.cfg, self.work, self.out)
        self.assertEqual(caught.exception.returncode, 9)

    def test_admission_does_not_require_substitution_runner(self):
        self.cfg['load_command'] = self.cfg.pop('guest_command')
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            pipeline.run_guest(self.cfg, self.work, self.out, 'load_command')
        self.assertEqual(caught.exception.returncode, 7)
        self.assertIsNone(json.loads((self.out / 'diagnostic-report.json').read_text())['running'])

    def test_lock_wait_does_not_consume_guest_deadline(self):
        lock = self.work / 'kvm.lock'
        script = self.work / 'queued-driver.py'
        script.write_text('''import fcntl, os, sys
with open(sys.argv[1], 'a') as guard:
    fcntl.flock(guard, fcntl.LOCK_EX)
    print('guest deadline:', os.environ['UNIFIED_GUEST_TIMEOUT'])
''')
        self.cfg.pop('report_command')
        self.cfg['guest_timeout'] = 0.05
        self.cfg['load_command'] = [sys.executable, str(script), str(lock)]
        with lock.open('a') as guard:
            fcntl.flock(guard, fcntl.LOCK_EX)
            release = threading.Timer(0.2, fcntl.flock, args=(guard, fcntl.LOCK_UN))
            release.start()
            try:
                output = pipeline.run_guest(self.cfg, self.work, self.out, 'load_command')
            finally:
                release.join()
        self.assertEqual(output.strip(), 'guest deadline: 0.05')


class AuthorityImageTest(unittest.TestCase):
    def test_context_effect_tags_use_source_btf_and_prototypes_use_runtime_btf(self):
        with tempfile.TemporaryDirectory(prefix='r-context-images-') as directory:
            work = Path(directory)
            units = work / 'units'
            units.mkdir()
            (units / 'functions.tsv').write_text('id\tfunction\tunit\n0\texample\t\n')
            (work / 'cohort.tsv').write_text('function\nexample\n')
            cfg = dict(input='source.bc', btf='source-vmlinux',
                       runtime_btf='executed-vmlinux', cohort=work / 'cohort.tsv',
                       splitter='splitter', native_addresses='addresses.tsv',
                       native_btf_functions='functions.txt', cut_authority='authority',
                       program_type='TRACING', lowering=dict(context_pairs='context.so'))
            with patch.object(pipeline, 'execute') as execute:
                pipeline.extract(cfg, work, work)
            command = next(call.args[0] for call in execute.call_args_list
                           if '--context-pairs' in call.args[0])
            self.assertEqual(command[2], 'executed-vmlinux')
            self.assertEqual(command[-2:], ['--effect-btf', 'source-vmlinux'])

    def test_final_authority_and_fields_use_runtime_btf_but_bootstrap_uses_source(self):
        with tempfile.TemporaryDirectory(prefix='r-authority-image-') as directory:
            work = Path(directory)
            units = work / 'units'
            units.mkdir()
            (units / 'functions.tsv').write_text('id\tfunction\tunit\n0\texample\t\n')
            (work / 'cohort.tsv').write_text('function\nexample\n')
            cfg = dict(input='source.bc', btf='source-vmlinux',
                       runtime_btf='executed-vmlinux', cohort=work / 'cohort.tsv',
                       splitter='splitter', native_addresses='addresses.tsv',
                       native_btf_functions='functions.txt', cut_authority='authority',
                       program_type='TRACING', field_ownership='ownership.tsv')
            for expected in ('executed-vmlinux', 'source-vmlinux'):
                with self.subTest(expected=expected), patch.object(pipeline, 'execute') as execute:
                    pipeline.extract(cfg, work, work)
                    authority = [call.args[0] for call in execute.call_args_list
                                 if call.args[0][0] == 'authority']
                    self.assertEqual(len(authority), 3)
                    self.assertEqual(authority[0][1], expected)
                    self.assertEqual(authority[1][1], expected)
                    self.assertEqual(authority[2][1:3], ['--field-declarations', expected])
                    self.assertEqual(cfg['btf'], 'source-vmlinux')
                cfg.pop('runtime_btf', None)

    def test_full_cut_keeps_units_and_still_emits_authority(self):
        with tempfile.TemporaryDirectory(prefix='r-full-cut-authority-') as directory:
            work = Path(directory)
            units = work / 'units'
            units.mkdir()
            unit = units / 'example.bc'
            (units / 'functions.tsv').write_text('id\tfunction\tunit\n0\texample\t' + str(unit) + '\n')
            (work / 'cohort.tsv').write_text('function\nexample\n')
            cfg = dict(input='source.bc', btf='source-vmlinux',
                       runtime_btf='executed-vmlinux', cohort=work / 'cohort.tsv',
                       splitter='splitter', native_addresses='addresses.tsv',
                       native_btf_functions='functions.txt', cut_authority='authority',
                       program_type='TRACING')
            for filtered in (True, False):
                commands = []
                def capture(command, *args, **kwargs):
                    commands.append(list(command))
                    return ''
                with self.subTest(filtered=filtered), patch.object(pipeline, 'execute', side_effect=capture):
                    unit.write_bytes(b'diagnostic unit; mock tools do not parse it')
                    cfg['filter_native_authority'] = filtered
                    pipeline.extract(cfg, work, work)
                    self.assertEqual(sum(command[0] == 'authority' for command in commands), 2)
                    self.assertEqual(sum('--native-authority-report' in command for command in commands),
                                     int(filtered))
                    self.assertEqual(unit.exists(), not filtered)
                    self.assertEqual(commands[-1][0], 'authority')


if __name__ == '__main__':
    unittest.main()
