import unittest
from closure_evidence import loaded_symbols


GRAPH = 'caller\tkind\tcallee\nrefcount_inc.3570\tdefinition\t\nentry\tdefinition\t\nentry\tdirect\trefcount_inc.3570\n'
ROWS = [{'symbol': 'refcount_inc.3570', 'btf_name': 'refcount_inc'},
        {'symbol': 'entry', 'btf_name': 'entry'}]


class LoadedSymbolJoin(unittest.TestCase):
    def test_exact_final_module_table_recovers_lto_symbol(self):
        self.assertEqual(loaded_symbols(GRAPH, ROWS, {'entry': ['entry', 'refcount_inc']}),
                         {'entry': ['entry', 'refcount_inc.3570']})

    def test_suffix_matching_cannot_substitute_another_func_record(self):
        with self.assertRaisesRegex(ValueError, 'absent'):
            loaded_symbols(GRAPH, ROWS, {'entry': ['entry', 'refcount_inc.3571']})

    def test_ambiguous_debug_name_cannot_credit_two_source_roots(self):
        rows = [ROWS[0], {'symbol': 'entry', 'btf_name': 'refcount_inc'}]
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            loaded_symbols(GRAPH, rows, {'entry': ['refcount_inc']})

    def test_incomplete_or_unrelated_table_cannot_credit_a_loaded_body(self):
        for rows in [ROWS[:1], [*ROWS, {'symbol': 'other', 'btf_name': 'other'}]]:
            with self.assertRaisesRegex(ValueError, 'definitions'):
                loaded_symbols(GRAPH, rows, {'entry': ['entry', 'refcount_inc']})


if __name__ == '__main__':
    unittest.main()
