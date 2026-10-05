#!/usr/bin/env python3
"""Field rights survive only an exact, unique layout match."""

import unittest

from rebase_program_fields import rebase


class RebaseTest(unittest.TestCase):
    def test_exact_layout_and_field(self):
        row = {"component": "struct:sample", "type_version": "v1",
               "field": "value", "offset": "4", "type_btf_id": "10"}
        layout = {"sample": [{"btf_id": 42, "version": "v1",
                              "fields": [["value", "u32", 32, 0]]}]}
        self.assertEqual(list(rebase([row], layout))[0]["type_btf_id"], 42)
        self.assertEqual(list(rebase([row], {"sample": [{**layout["sample"][0],
                             "version": "v2"}]})), [])
        self.assertEqual(list(rebase([row], {"sample": layout["sample"] * 2})), [])
        self.assertEqual(list(rebase([{**row, "offset": "8"}], layout)), [])


if __name__ == "__main__":
    unittest.main()
