"""Keep an observed L1 map-lease stop distinct from a body rejection."""
import unittest
import run
import report


RAW = ("func#0 @0\nfunc#1 @5\n"
       "map is exclusively owned by another BPF program\n"
       "processed 0 insns (limit 1000000) max_states_per_insn 0 "
       "total_states 0 peak_states 0 mark_read 0\n")


class LoadOwnership(unittest.TestCase):
    def test_map_lease_diagnostic_precedes_zero_work_statistics(self):
        message, instruction = run.verifier_failure(RAW)
        self.assertEqual(message, 'map is exclusively owned by another BPF program')
        self.assertIsNone(instruction)
        self.assertEqual(run.classify(message), 'map_ownership')

    def test_unchecked_bodies_cluster_by_map_lease_without_rejection(self):
        rows = []
        for index, name in [(150, 'in_gate_area'), (1677, 'topology_get_logical_id')]:
            row = dict(id=index, function=name, compiled=True, compiler_stage='compiled')
            run.apply_verdict(row, dict(rc=-16, errno=16, stage='load'), RAW,
                "libbpf: prog '__wk_load_test': BPF program load failed: -EBUSY\n")
            self.assertFalse(row['admitted'])
            self.assertEqual(row['own_body_verdict'], 'not_checked')
            self.assertEqual(row['verification'], 'not_checked')
            self.assertEqual(row['load_verifier_class'], 'map_ownership')
            self.assertEqual(row['verifier_message'],
                             'map is exclusively owned by another BPF program')
            self.assertEqual(row['subprogram_verdicts'], [])
            rows.append(row)
        clusters = report.failure_clusters(rows, [])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]['cause'],
                         'map_ownership: map is exclusively owned by another BPF program')
        self.assertEqual(clusters[0]['functions'], 2)
        self.assertEqual(clusters[0]['owner'], 'U')


if __name__ == '__main__':
    unittest.main()
