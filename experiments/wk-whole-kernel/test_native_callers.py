import unittest

from native_callers import failures, line
from retention import comparison_table
import gzip
import json


class NativeCallers(unittest.TestCase):
    def test_own_body_failures_group_causes_across_idiom_sets(self):
        rows = [dict(function=name, compiled=True, admitted=False,
                     verification='verifier_failure', verifier_class='pointer_provenance',
                     verifier_message="R1 invalid mem access 'mem_or_null'",
                     idiom_candidates=idioms)
                for name, idioms in [('a', ['copy']), ('b', ['loop'])]]
        rows += [dict(rows[0], function='admitted', admitted=True, rc=-13,
                      closure_complete=False), dict(rows[0], function='ordinary')]
        graph = {r['function']: dict(native_callees='native' if r['function'] != 'ordinary' else '')
                 for r in rows}
        result = failures(rows, graph)
        self.assertEqual(result['failed_own_body_callers'], 2)
        self.assertEqual(len(result['failure_clusters']), 1)
        self.assertEqual(result['failure_clusters'][0]['functions'], 2)
        self.assertIn('(2)', line(result))
        self.assertIn('(V)', line(result))

    def test_retention_preserves_failure_feedback_for_later_rankings(self):
        row = dict(function='a', compiled=True, admitted=False, closure_complete=False,
                   failure_cause='dependency not compiled', failure_owner='SC',
                   own_body_verdict='not_checked', unrelated_large_field='discard')
        restored = json.loads(gzip.decompress(comparison_table(gzip.compress(json.dumps(row).encode()))))
        self.assertEqual(restored['failure_cause'], row['failure_cause'])
        self.assertEqual(restored['own_body_verdict'], 'not_checked')
        self.assertNotIn('unrelated_large_field', restored)


if __name__ == '__main__':
    unittest.main()
