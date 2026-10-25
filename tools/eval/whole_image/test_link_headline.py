"""Protect the observed headline confusion between trials and image coverage."""
import csv,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools/eval/whole_image'))
from tools.eval.whole_image import link_headline
import closed_status
class HeadlineTest(unittest.TestCase):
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
