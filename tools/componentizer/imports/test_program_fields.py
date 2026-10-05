#!/usr/bin/env python3
"""Exact writer/source and single-component projection cases."""

import unittest
from collections import Counter

from program_fields import program_fields


class ProgramFieldsTest(unittest.TestCase):
    def test_exact_source_and_single_component(self):
        coverage = [{"id": "1", "function": "update", "source":
                     "kernel-src/drivers/a.c", "bpf_codegen": "pass"},
                    {"id": "2", "function": "update", "source":
                     "kernel-src/drivers/b.c", "bpf_codegen": "pass"},
                    {"id": "3", "function": "update", "source":
                     "kernel-src/drivers/a.c", "bpf_codegen": "fail"}]
        row = {"program_type": "SYSCALL", "component": "struct:a",
               "type_btf_id": "10", "type_version": "v1", "field": "count",
               "offset": "8", "size": "8", "writer_source": "drivers/a.c",
               "writer_functions": "update,other"}
        self.assertEqual(list(program_fields(coverage, [row])),
                         [("1", "update", "SYSCALL", "struct:a", "10",
                           "v1", "count", "8", "8")])

    def test_multiple_candidate_components_are_excluded(self):
        coverage = [{"id": "1", "function": "update", "source":
                     "kernel-src/drivers/a.c", "bpf_codegen": "pass"}]
        row = {"program_type": "SYSCALL", "component": "struct:a",
               "type_btf_id": "10", "type_version": "v1", "field": "count",
               "offset": "8", "size": "8", "writer_source": "drivers/a.c",
               "writer_functions": "update"}
        excluded = Counter()
        self.assertEqual(list(program_fields(coverage,
                         [row, {**row, "component": "struct:b"}], excluded)), [])
        self.assertEqual(excluded["multiple_components"], 1)


if __name__ == "__main__":
    unittest.main()
