#!/usr/bin/env python3
"""BTF renumbering is harmless; annotations, offsets and targets are retained."""
import copy
import struct
import unittest

from scope_btf_compare import compare, extensions, types


class BtfComparisonTests(unittest.TestCase):
    def setUp(self):
        strings = b'\0node\0next\0trusted\0'
        records = (struct.pack('<III', 1, 4 << 24 | 1, 8) +
                   struct.pack('<III', 6, 2, 0) +
                   struct.pack('<III', 0, 2 << 24, 1) +
                   struct.pack('<III', 11, 18 << 24, 2))
        self.rows = types(struct.pack('<HBBIIIII', 0xeb9f, 1, 0, 24, 0,
                                      len(records), len(records), len(strings)) +
                          records + strings)

    def test_recursive_reordered_types(self):
        permutation = {0: 0, 1: 3, 2: 1, 3: 2}
        after = [None] * len(self.rows)
        for index, (label, edges) in enumerate(self.rows):
            after[permutation[index]] = (label, tuple(permutation[e] for e in edges))
        result = compare(self.rows, after)
        self.assertTrue(result['exact_bijection'])
        self.assertEqual(result['status'], 'equal_type_graph')

    def test_changed_type_tag(self):
        changed = copy.deepcopy(self.rows)
        label = list(changed[3][0])
        label[1] = b'nullable'.hex()
        changed[3] = (tuple(label), changed[3][1])
        self.assertEqual(compare(self.rows, changed)['status'], 'different')

    def test_changed_member_offset(self):
        changed = copy.deepcopy(self.rows)
        label = list(changed[1][0])
        payload = list(label[4])
        payload[-1] = 1
        label[4] = tuple(payload)
        changed[1] = (tuple(label), changed[1][1])
        self.assertEqual(compare(self.rows, changed)['status'], 'different')

    def test_changed_pointer_target(self):
        changed = copy.deepcopy(self.rows)
        changed[2] = (changed[2][0], (0,))
        self.assertEqual(compare(self.rows, changed)['status'], 'different')

    def test_partition_counts_are_insufficient(self):
        # Two 3-cycles versus one 6-cycle: same local refinement classes,
        # but no isomorphism. Partition equality must not claim equivalence.
        void = ((0,), ())
        label = (2,)
        before = [void] + [(label, (index % 3 + 1,)) for index in range(1, 4)]
        before += [(label, ((index - 3) % 3 + 4,)) for index in range(4, 7)]
        after = [void] + [(label, (index % 6 + 1,)) for index in range(1, 7)]
        result = compare(before, after)
        self.assertTrue(result['partition_counts_equal'])
        self.assertFalse(result['exact_bijection'])
        self.assertEqual(result['status'], 'unknown')


class BtfExtensionTests(unittest.TestCase):
    @staticmethod
    def fixture(shift=0, type_id=9, line_column=123, core_kind=2):
        strings = b'\0.text\0file.c\0value\0' + b'0:1\0'
        if shift:
            strings = b'\0' + b'x'*(shift-1) + b'\0' + strings[1:]
        btf = struct.pack('<HBBIIIII', 0xeb9f, 1, 0, 24, 0, 0, 0, len(strings)) + strings
        functions = struct.pack('<IIIII', 8, 1+shift, 1, 8, type_id)
        lines = struct.pack('<IIIIIII', 16, 1+shift, 1, 8, 7+shift, 14+shift, line_column)
        relocations = struct.pack('<IIIIIII', 16, 1+shift, 1, 8, type_id, 20+shift, core_kind)
        header = struct.pack('<HBBIIIIIII', 0xeb9f, 1, 0, 32, 0, len(functions),
                             len(functions), len(lines), len(functions)+len(lines), len(relocations))
        return header+functions+lines+relocations, btf

    def test_rebased_type_and_string_references(self):
        before, old_btf = self.fixture()
        after, new_btf = self.fixture(shift=7, type_id=17)
        self.assertEqual(extensions(before, old_btf, {9:17}), extensions(after, new_btf))

    def test_changed_line_column(self):
        before, btf = self.fixture()
        after, _ = self.fixture(line_column=124)
        self.assertNotEqual(extensions(before, btf), extensions(after, btf))

    def test_changed_core_relocation_kind(self):
        before, btf = self.fixture()
        after, _ = self.fixture(core_kind=3)
        self.assertNotEqual(extensions(before, btf), extensions(after, btf))


if __name__ == '__main__':
    unittest.main()
