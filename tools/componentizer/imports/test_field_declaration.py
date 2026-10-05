#!/usr/bin/env python3
"""Check that field candidates survive only an exact BTF layout match."""

import unittest

from field_declaration import declarations


class FieldDeclarationTest(unittest.TestCase):
    def test_field_owner_on_shared_struct_and_layout_exclusions(self):
        manifest = {
            "components": [{"id": "struct:state", "object_type": "state",
                            "ownership": "shared_or_unresolved"}],
            "type_versions": {"state": [{"btf_id": 1, "version": "v1"}]},
        }
        types = {
            1: {"kind": "STRUCT", "size": 32, "members": [
                {"name": "count", "type_id": 2, "bits_offset": 0},
                {"name": "next", "type_id": 3, "bits_offset": 64},
                {"name": "bit", "type_id": 2, "bits_offset": 128,
                 "bitfield_size": 1}]},
            2: {"kind": "INT", "size": 8},
            3: {"kind": "PTR", "type_id": 2},
        }
        row = {"object_type": "state", "type_version": "v1",
               "owning_component": "struct:state",
               "candidate_component": "struct:state",
               "status": "single_source_candidate", "field": "count",
               "bits_offset": "0", "bitfield_size": "0",
               "btf_type_ids": "2", "writer_sources": "drivers/example/state.c",
               "writer_functions": "write_state"}
        candidates = [row, {**row, "field": "next", "bits_offset": "64",
                            "btf_type_ids": "3"},
                      {**row, "field": "bit", "bits_offset": "128",
                            "bitfield_size": "1"},
                      {**row, "bits_offset": "8"},
                      {**row, "btf_type_ids": "99"},
                      {**row, "status": "ambiguous"},
                      {**row, "owning_component": "struct:other"}]
        self.assertEqual(list(declarations(manifest, candidates, types)),
                         [("SYSCALL", "struct:state", 1, "v1", "count", 0, 8,
                           "drivers/example/state.c", "write_state")])


if __name__ == "__main__":
    unittest.main()
