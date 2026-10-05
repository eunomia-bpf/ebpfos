#!/usr/bin/env python3
"""Regressions for causal diagnostics observed in pinned KVM cut loads."""
import unittest

from cut_decision_table import classify, terminal


class TerminalDiagnostics(unittest.TestCase):
    def test_missing_typed_attachment_keeps_cause(self):
        cause = ("libbpf: prog 'f_probe_entry': failed to find kernel BTF "
                 "type ID of '__x64_sys_getppid': -ESRCH")
        case = "\n".join((
            cause,
            "libbpf: prog 'f_probe_entry': failed to prepare load attributes: -ESRCH",
            "libbpf: prog 'f_probe_entry': failed to load: -ESRCH",
            "libbpf: failed to load object '/objects/3297__unit__closure.o'",
            "VERIFIER_LOG_BEGIN", "", "VERIFIER_LOG_END",
            "PROGRAM f_probe_entry FAIL fd=-2", "LOAD_RESULT -3",
        ))
        kind, message = terminal(case)
        self.assertEqual((kind, message), ("libbpf_load", cause))
        self.assertEqual(classify(kind, message, "")[:2],
                         ("c", "missing_entry_btf"))

    def test_verifier_decision_takes_precedence(self):
        case = "\n".join((
            "libbpf: prog 'old': failed to find kernel BTF type ID of 'old': -ESRCH",
            "R7 invalid mem access 'scalar'",
            "processed 4 insns (limit 1000000) max_states_per_insn 0",
            "libbpf: failed to load object '/objects/3503__unit__closure.o'",
        ))
        kind, message = terminal(case)
        self.assertEqual((kind, message),
                         ("verifier", "R7 invalid mem access 'scalar'"))
        self.assertEqual(classify(kind, message, "")[:2],
                         ("a", "scalar_dereference"))

    def test_open_failure_stays_an_open_failure(self):
        cause = "libbpf: failed to find BTF for extern 'file_systems': -2"
        self.assertEqual(terminal(cause + "\nOPEN_FAIL -2\n"),
                         ("libbpf_open", cause))


if __name__ == "__main__":
    unittest.main()
