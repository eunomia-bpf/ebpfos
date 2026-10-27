"""Configured L1 builds must keep Linux's architecture and CFI conditions."""
import importlib.util,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('rt_image',ROOT/'experiments/rt-live/build_image.py')
image=importlib.util.module_from_spec(spec);spec.loader.exec_module(image)

class SupportUnits(unittest.TestCase):
 def units(self,**changes):
  config=dict(EBPFOS='y',EBPFOS_ENTRY_LINK='y',X86_64='y',EBPFOS_KOPERATION='y',DYNAMIC_FTRACE_WITH_JMP='y',DYNAMIC_FTRACE_WITH_DIRECT_CALLS='y',CFI='')
  config.update(changes)
  with tempfile.TemporaryDirectory()as directory:
   base=Path(directory);(base/'include/config').mkdir(parents=True)
   (base/'include/config/auto.conf').write_text(''.join(f'CONFIG_{k}={v}\n'for k,v in config.items()))
   return image.configured_support_units(base,ROOT/'kernel')
 def test_new_units_are_selected_without_archive_members(self):
  units=self.units()
  self.assertTrue({'kernel/ebpfos/'+n for n in ['checked_dispatch','function_entries','views']}<=units)
 def test_disabled_entry_link_is_not_selected(self):
  self.assertNotIn('kernel/ebpfos/function_entries',self.units(EBPFOS_ENTRY_LINK=''))
 def test_architecture_and_koperation_selection(self):
  units=self.units(X86_64='',EBPFOS_KOPERATION='',EBPFOS_ENTRY_LINK='')
  self.assertIn('kernel/ebpfos/views',units)
  self.assertNotIn('kernel/ebpfos/function_entries',units)
  self.assertNotIn('kernel/ebpfos/koperation',units)
  self.assertIn('kernel/ebpfos/checked_dispatch',units)
