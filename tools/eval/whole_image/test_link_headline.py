"""Protect the observed headline confusion between trials and image coverage."""
import csv,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools/eval/whole_image'))
from tools.eval.whole_image import link_headline
import closed_status
class HeadlineTest(unittest.TestCase):
 def test_entry_refresh_keeps_binding_headline_first_and_source_below(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);status=root/'STATUS.md';report=root/'run';report.mkdir()
   source='Source census complete: 3318 independent bodies; 3070 source closures.'
   text=source+'\n\nWhole image: old bindings\n\nLatest completed census: stale.\n\nStudy retained.\n'
   counts=dict(total=20965,compiled=16539,source_admitted=3318,source_closure_complete=3070,verified_linked=1465)
   updated=link_headline.completed_status(text,'Whole image: current bindings',counts,report,status)
   self.assertEqual(updated.split('\n\n')[:2],['Whole image: current bindings',source])
   self.assertNotIn('old bindings',updated)
   self.assertEqual(updated.count('Latest completed census:'),1)
   self.assertTrue(updated.endswith('Study retained.\n'))

 def test_source_tier_remains_below_line_one_on_repeated_refresh(self):
  source='Source tier: 3318 independent bodies; 3070 source closures.'
  for blocks in [[source,'Whole image: old bindings'],['Whole image: old bindings',source],[source]]:
   with self.subTest(blocks=blocks):
    text='\n\n'.join([*blocks,'Baseline retained.'])+'\n'
    updated=link_headline.headline_blocks(text,'Whole image: current bindings')
    self.assertEqual(updated[:2],['Whole image: current bindings',source])
    self.assertEqual(updated[-1],'Baseline retained.')
    repeated=link_headline.headline_blocks('\n\n'.join(updated),'Whole image: next bindings')
    self.assertEqual(repeated[:2],['Whole image: next bindings',source])
    self.assertEqual(repeated.count(source),1)

 def test_native_coverage_uses_canonical_complete_entry_sets(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);current=root/'experiments/wk-whole-kernel/link-census/current.csv';current.parent.mkdir(parents=True)
   current.write_text('census_date,verified_ebpf_running,native_source\n2026-10-24,1465,V.csv\n')
   (root/'V.csv').write_text('section,cohort,metric,value\n'
    'execution,image,native_entries_switched,14398\n'
    'frozen_plans,canonical-20965,after_prepared,14637\n'
    'native_coverage,census-3707,complete_recorded_entry_sets,2921\n'
    'native_coverage,canonical-20965,complete_recorded_entry_sets,14360\n'
    'native_coverage,census-1465,complete_recorded_entry_sets,1160\n')
   text=link_headline.headline(root)
   self.assertIn('1465/20,965 functions',text)
   self.assertTrue(text.endswith('14360/20,965 relinkable with native versions (V)'))

 def test_completed_census_replaces_stale_summary_and_keeps_other_results(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);status=root/'STATUS.md';report=root/'link-census/run';(report/'tiers').mkdir(parents=True)
   (report/'tiers/frozen.csv').write_text('cohort,names\nold,3707\n')
   counts=dict(total=20965,compiled=16540,source_admitted=2247,source_closure_complete=1949,verified_linked=1465)
   text='old headline\n\nLatest completed census: stale values.\n\nLatest census progress (earlier): verdicts pending.\n\nChange study: retained.\n\nBaseline: retained.\n'
   updated=link_headline.completed_status(text,'current headline',counts,report,status)
   self.assertEqual(updated.count('Latest completed census:'),1)
   self.assertNotIn('stale values',updated)
   self.assertNotIn('verdicts pending',updated)
   self.assertIn('1,465 verified bindings',updated)
   self.assertIn('link-census/run/tiers/frozen.csv',updated)
   self.assertTrue(updated.endswith('Change study: retained.\n\nBaseline: retained.\n'))
   counts['verified_linked']=1500
   repeated=link_headline.completed_status(updated,'next headline',counts,report,status)
   self.assertEqual(repeated.count('Latest completed census:'),1)
   self.assertNotIn('1,465 verified bindings',repeated)
   self.assertIn('1,500 verified bindings',repeated)

 def test_an_unattributed_regression_survives_a_report_refresh(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);current=root/'experiments/wk-whole-kernel/link-census/current.csv';current.parent.mkdir(parents=True)
   current.write_text('census_date,verified_ebpf_running,native_source,regression_under_attribution\n2026-10-24,1465,V.csv,1\n')
   self.assertTrue(link_headline.headline(root).endswith('(regression under attribution)'))
   self.assertIn('1465/20,965',link_headline.headline(root))
 def test_trials_and_prepared_native_units_cannot_change_image_counts(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);current=root/'experiments/wk-whole-kernel/link-census/current.csv';current.parent.mkdir(parents=True);current.write_text('census_date,verified_ebpf_running,native_source\n2026-10-19,3707,V.csv\n');(root/'V.csv').write_text('metric,value\nsource_prepared,14918\nwhole_image_relinkable,\n');trial=root/'experiments/eval/CURRENT.csv';trial.parent.mkdir(parents=True);trial.write_text('source_functions_running_in_place\n2\n')
   expected='Whole image: 3707/20,965 functions running in place as verified eBPF (census 2026-10-19); unmeasured/20,965 relinkable with native versions (V)'
   self.assertEqual(link_headline.headline(root),expected)
   summary=dict(raw='results/wk-diagnostic',compiled=20965,admitted=19000,closure_complete=18000)
   with patch('tools.eval.whole_image.link_headline.headline',return_value=expected),patch('closed_status.evaluation_caption',return_value='native trial unchanged'):
    self.assertEqual(closed_status.page(summary,{}).splitlines()[0],expected)
   (root/'V.csv').write_text('metric,value\nsource_prepared,14918\nwhole_image_relinkable,23\n');self.assertTrue(link_headline.headline(root).endswith('23/20,965 relinkable with native versions (V)'))
if __name__=='__main__':unittest.main()
