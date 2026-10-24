"""Changed-function mode selection uses the ordinary compiler and verifier."""
import unittest
from runtime.source_checks import checked_stages


class CheckedSourceTests(unittest.TestCase):
    def test_direct_keeps_source_proofs_and_removes_fallback_checks(self):
        planned=[('types',['types','null-checks'],
                  'ebpfos-btf-object-types,ebpfos-checked-null-uses,verify'),
                 ('loops',['loop-counts'],'ebpfos-checked-loop-backedges,verify'),
                 ('bounds',['global-bounds'],'ebpfos-checked-global-words,verify'),
                 ('cpu',['percpu-bounds'],'ebpfos-checked-percpu-arrays,verify')]
        result=checked_stages(planned,'direct','changed')
        self.assertEqual(result[0],('check-scope',['null-checks'],'ebpfos-check-scope<>,verify'))
        self.assertEqual(result[1][2],'ebpfos-btf-object-types,verify')
        self.assertEqual([r[2]for r in result[2:]],['verify']*3)
        self.assertIn('ebpfos-checked-null-uses',planned[0][2])

    def test_checked_preserves_pipeline_with_one_explicit_body(self):
        planned=[('types',['types'],'ebpfos-btf-object-types,verify')]
        result=checked_stages(planned,'checked','changed.isra.0')
        self.assertEqual(result[0][2],'ebpfos-check-scope<changed.isra.0>,verify')
        self.assertEqual(result[1:],planned)
        self.assertIs(checked_stages(planned,None,'changed'),planned)

    def test_pass_delimiters_cannot_add_another_function_or_pass(self):
        for value in ['', 'one,two', 'one>,verify', 'one\ntwo']:
            with self.subTest(value=value),self.assertRaises(ValueError):
                checked_stages([],'checked',value)


if __name__=='__main__':unittest.main()
