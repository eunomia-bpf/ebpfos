"""Replay actual C++ data selection, without silently omitting source data."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('collect_write',Path(__file__).with_name('collect-write-evidence.py'))
collect=importlib.util.module_from_spec(spec);spec.loader.exec_module(collect)


class DataReplay(unittest.TestCase):
    def pair(self):
        return [{'label':'source-data','argv':['tool','--input','canonical.bc',
            '--members','foreign-members','--out','selected.bc','--graph','foreign.tsv','--entry','root']},
            {'label':'extract-data','argv':['llvm-extract-18','--recursive','--func=root',
                '--func=leaf','--glob=actual_table','selected.bc','-o','foreign-source.bc']}]

    def test_recorded_selection_retains_source_data_and_does_not_infer_it(self):
        source,extract,members=collect.data_replay(self.pair(),'canonical.bc')
        self.assertEqual(members,['root','leaf'])
        self.assertIn('--glob=actual_table',extract)
        mapped=collect.replace_values(source,{'--members':'own-members','--out':'own.bc','--graph':'own.tsv'})
        self.assertNotIn('foreign-members',mapped)
        self.assertNotIn('foreign.tsv',mapped)
        self.assertEqual(source[self.pair()[0]['argv'].index('--input')+1],'canonical.bc')
        self.assertIsNone(collect.data_replay([],'canonical.bc'))

    def test_missing_pair_changed_input_or_duplicate_member_is_rejected(self):
        original=self.pair()
        variants=[original[:1],original[1:],original+original]
        for value in ['other.bc','different-selection.bc']:
            rows=self.pair()
            if value=='other.bc':rows[0]['argv'][2]=value
            else:rows[1]['argv'][-3]=value
            variants.append(rows)
        rows=self.pair();rows[1]['argv'].insert(2,'--func=root');variants.append(rows)
        for rows in variants:
            with self.assertRaises(ValueError):collect.data_replay(rows,'canonical.bc')


if __name__=='__main__':unittest.main()
