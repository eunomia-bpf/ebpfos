#!/usr/bin/env python3
"""Safety cases for generated field declaration inputs."""

import unittest

from field_declaration import declarations


class FieldDeclarationTest(unittest.TestCase):
    def test_only_exact_owned_scalar_fields(self):
        access = lambda: {"writers": ["write_state"],
                          "writer_sources": ["drivers/example/state.c"]}
        component = {"id": "struct:state", "object_type": "state",
                     "ownership": "single_source_candidate",
                     "field_accesses": {name: access() for name in
                                        ("count", "next", "bit", "shifted")}}
        manifest = {"components": [component,
                                   {**component, "id": "struct:shared",
                                    "ownership": "shared_or_unresolved"}],
                    "type_versions": {"state": [{"btf_id": 1, "version": "v1",
                                                "fields": [("count", "", 0, 0),
                                                           ("next", "", 64, 0),
                                                           ("bit", "", 128, 1),
                                                           ("shifted", "", 200, 0)]}]}}
        types = {1: {"kind": "STRUCT", "size": 32,
                     "members": [{"name": "count", "type_id": 2, "bits_offset": 0},
                                 {"name": "next", "type_id": 3, "bits_offset": 64},
                                 {"name": "bit", "type_id": 2, "bits_offset": 128,
                                  "bitfield_size": 1},
                                 {"name": "shifted", "type_id": 2,
                                  "bits_offset": 192}]},
                 2: {"kind": "INT", "size": 8},
                 3: {"kind": "PTR", "type_id": 2}}
        self.assertEqual(list(declarations(manifest, types)),
                         [("SYSCALL", "struct:state", 1, "v1", "count", 0, 8,
                           "drivers/example/state.c")])


if __name__ == "__main__":
    unittest.main()
