"""Controls for replaying one fixed benchmark without losing prior evidence."""
import unittest
from tools.change_study_update import merge


def row(commit, compiled, admitted):
    return dict(commit=commit, parent='parent-'+commit, upstream='upstream-'+commit,
        functions='function-'+commit, patch_application='reverse', compiled=str(compiled),
        direct_admitted=str(admitted), checks_admitted='0', direct_verifier_attempted='1',
        direct_extern_binding_failures='0', effects_complete='1', effects_allowed='0')


class ReplayUpdateTest(unittest.TestCase):
    def test_reordered_replay_preserves_native_and_historical_evidence_and_reports_delta(self):
        old=[dict(row('one',1,0),native_version_loaded='1',historical_context_admitted='2'),
             dict(row('two',0,0),native_version_loaded='0',historical_context_admitted='0')]
        new=[row('two',1,1),row('one',1,0)]
        revised=merge(old,new,'revision','raw')
        by_commit={item['commit']:item for item in revised}
        self.assertEqual(by_commit['one']['native_version_loaded'],'1')
        self.assertEqual(by_commit['one']['historical_context_admitted'],'2')
        self.assertEqual(by_commit['two']['delta_compiled'],1)
        self.assertEqual(by_commit['two']['delta_direct_admitted'],1)
        self.assertEqual(by_commit['one']['delta_direct_admitted'],0)

    def test_missing_fix_refuses_to_replace_the_benchmark(self):
        with self.assertRaisesRegex(ValueError,'cohort'):
            merge([row('one',1,0),row('two',1,0)],[row('one',1,0)],'revision','raw')

    def test_different_changed_functions_refuse_a_misleading_compiler_delta(self):
        old=row('one',1,0);new=dict(old,functions='other')
        with self.assertRaisesRegex(ValueError,'source cut'):
            merge([old],[new],'revision','raw')

    def test_effects_delta_uses_the_latest_join_instead_of_the_initial_reader(self):
        old=dict(row('one',1,0),effects_complete='0',effects_replay_complete='1',effects_replay_allowed='0')
        new=row('one',1,0)
        self.assertEqual(merge([old],[new],'revision','raw')[0]['delta_effects_complete'],0)

    def test_explicit_footprint_refresh_allows_added_targets_but_never_drops_a_failure(self):
        old=row('one',1,0);new=dict(old,functions=old['functions']+';new')
        result=merge([old],[new],'revision','raw',True)[0]
        self.assertEqual(result['source_functions_added'],'new')
        self.assertEqual(result['footprint_refresh'],1)
        with self.assertRaisesRegex(ValueError,'source cut'):
            merge([new],[old],'revision','raw',True)


if __name__=='__main__':unittest.main()
