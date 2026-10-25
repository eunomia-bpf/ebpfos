import unittest

from busybox_coverage import measure
from report import complete_functions


class BusyBoxCoverage(unittest.TestCase):
    def row(self, name, compiled=True, admitted=True, **more):
        return dict(function=name, compiled=compiled, admitted=admitted,
                    compiler_stage='types', compiler_message='unsupported ABI',
                    verification='not_checked', **more)

    def test_unique_trace_denominator_includes_unmatched_and_uncompiled(self):
        graph = {'good': dict(callees='', indirect='0'), 'bad': dict(callees='', indirect='0')}
        rows = [self.row('good', closure_complete=True),
                self.row('bad', False, False, closure_complete=False)]
        data = measure(rows, graph, ['good','good','bad','unmatched'])
        self.assertEqual((data['denominator'], data['matched'], data['closure_complete']), (3,2,1))
        self.assertEqual((data['target_minimum'], data['remaining']), (3,2))
        self.assertEqual(data['unmatched'], ['unmatched'])

    def test_native_edge_satisfies_only_lowered_caller_and_not_native_body(self):
        graph = {'lowered': dict(callees='native', native_callees='native', indirect='0'),
                 'ordinary': dict(callees='native', indirect='0'),
                 'native': dict(callees='', indirect='0', native_entry='native')}
        rows = [self.row('lowered'), self.row('ordinary'),
                self.row('native', False, False, native_entry='native')]
        closed = complete_functions(rows, graph)
        for row in rows: row['closure_complete'] = row['function'] in closed
        data = measure(rows, graph, graph.keys())
        self.assertEqual(data['closure_complete'], 1)
        self.assertEqual(data['target_minimum'], 3)
        self.assertFalse(next(r for r in rows if r['function']=='native')['admitted'])

    def test_overlap_counts_roots_once_and_does_not_invent_auxiliary_failure(self):
        graph = {'a': dict(callees='b,failed,aux', indirect='0'),
                 'b': dict(callees='failed,aux', indirect='0'),
                 'failed': dict(callees='', indirect='0'),
                 'aux': dict(callees='', indirect='0')}
        rows = [self.row('a', closure_complete=False), self.row('b', closure_complete=False),
                self.row('failed', False, False, closure_complete=False)]
        data = measure(rows, graph, ['a','b'])
        self.assertEqual(data['blocking_callees'][0]['callee'], 'failed')
        self.assertEqual(data['blocking_callees'][0]['functions'], 2)
        self.assertEqual(data['retained_auxiliary_verdicts_unavailable'], [dict(callee='aux',functions=2)])
        self.assertFalse(any(d['callee']=='aux' for d in data['blocking_callees']))


if __name__ == '__main__':
    unittest.main()
