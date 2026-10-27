"""Positive body observations must cover every already known scope option."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope_context_inventory import candidate


class ContextCandidate(unittest.TestCase):
    def check(self,body,known=(),old_sources=(),new_sources=(),status='absent'):
        return candidate(dict(D_context_sources=list(old_sources),formatted_row=dict(scope_preparation_options=list(known))),
            dict(scope_closed_body_options=body,scope_record_status=status,scope_context_sources_observed=list(new_sources)))

    def test_positive_D_body(self):
        self.assertEqual(self.check(['D'],new_sources=['bpf_get_smp_processor_id']),['D'])
        self.assertEqual(self.check(['D'],known=['D'],status='recorded'),['D'])

    def test_unknown_body_or_metadata_cannot_complete(self):
        self.assertIsNone(self.check(None))
        self.assertIsNone(self.check(['D'],status='invalid'))
        self.assertIsNone(self.check(['A']))

    def test_candidate_must_cover_all_observations(self):
        self.assertIsNone(self.check(['D'],known=['A']))
        self.assertIsNone(self.check([],old_sources=['percpu_operation']))
        self.assertIsNone(self.check([],new_sources=['bpf_get_current_task']))
        self.assertEqual(self.check([]),[])


if __name__=='__main__':unittest.main()
