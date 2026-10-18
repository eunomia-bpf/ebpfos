#!/usr/bin/env python3
"""Exercise native reservation selection, not admission or execution."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class EntryReportReservations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.work = Path(cls.temporary.name)
        cls.tool = Path(os.environ['RESERVE_ENTRY_TOOL'])
        cls.source = cls.work / 'native.ll'
        cls.source.write_text('''target triple = "x86_64-unknown-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
define i64 @old() { ret i64 1 }
define i64 @new() { ret i64 2 }
define i64 @second_obligation() { ret i64 3 }
define i64 @already_has_site() { ret i64 4 }
define i64 @outside() section ".init.text" { ret i64 5 }
''')

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def run_tool(self, previous, report=None):
        names = self.work / 'functions'
        names.write_text(previous)
        output = self.work / 'output.bc'
        output.unlink(missing_ok=True)
        arguments = [str(self.tool), str(self.source), str(names)]
        if report is not None:
            path = self.work / 'report.json'
            path.write_text(json.dumps(report))
            arguments += ['--entry-report', str(path)]
        result = subprocess.run(arguments + [str(output)], capture_output=True, text=True)
        return result, output

    def test_union_preserves_previous_and_independent_obligations(self):
        report = {'refused': [
            {'function': 'new', 'status': 'no_entry_trace_site'},
            {'function': 'old', 'status': 'no_entry_trace_site'},
            {'function': 'second_obligation', 'status': 'emitted_native_contract_argument',
             'obligations': ['emitted_native_contract_argument', 'no_entry_trace_site']},
            {'function': 'already_has_site', 'status': 'emitted_native_contract_argument'},
            {'function': 'outside', 'status': 'outside_live_core_text'},
        ]}
        result, output = self.run_tool('old\n', report)
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(result.stdout)
        self.assertEqual(audit['selected'], 3)
        self.assertEqual(audit['reserved'], 3)
        self.assertEqual(audit['bodies_changed'], 0)
        self.assertFalse(audit['publication_permission'])
        direct = self.work / 'direct.bc'
        direct.write_bytes(output.read_bytes())
        result, output = self.run_tool('new\nold\nsecond_obligation\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output.read_bytes(), direct.read_bytes())

    def test_native_context_refusal_survives_report_selection(self):
        result, output = self.run_tool('old\n', {'refused': [
            {'function': 'outside', 'status': 'no_entry_trace_site'}]})
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(result.stdout)
        self.assertEqual(audit['reserved'], 1)
        refusal = next(row for row in audit['functions'] if row['function'] == 'outside')
        self.assertEqual(refusal['status'], 'native_entry_context')

    def test_duplicate_legacy_input_still_refuses(self):
        result, output = self.run_tool('old\nold\n')
        self.assertEqual(result.returncode, 2)
        self.assertFalse(output.exists())

    def test_malformed_report_never_writes_output(self):
        for report in [[], {}, {'refused': [None]},
                       {'refused': [{'function': '', 'status': 'no_entry_trace_site'}]},
                       {'refused': [{'function': 'new'}]},
                       {'refused': [{'function': 'new', 'status': 'other', 'obligations': [3]}]}]:
            with self.subTest(report=report):
                result, output = self.run_tool('old\n', report)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
