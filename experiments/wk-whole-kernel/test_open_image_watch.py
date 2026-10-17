import unittest
from unittest.mock import patch
from pathlib import Path
import open_image_watch as watch

class Cadence(unittest.TestCase):
 def test_changed_compiler_waits_twelve_hours(self):
  self.assertFalse(watch.refresh_ready(100,43299,43200,'old','new'))
  self.assertTrue(watch.refresh_ready(100,43300,43200,'old','new'))
 def test_unchanged_compiler_keeps_cached_census(self):
  self.assertFalse(watch.refresh_ready(100,90000,43200,'same','same'))
 def test_live_census_is_adopted_without_a_second_launch(self):
  record=dict(pid=123,raw='results/live')
  def read(path):
   return ('123 (python) S 1 0'if path.name=='stat'else'')
  with patch.object(Path,'read_bytes',return_value=b'python\0'+str(watch.ROOT/'results/live').encode()+b'\0'),patch.object(Path,'read_text',read):
   self.assertTrue(watch.adopted_alive(record))
 def test_reused_pid_is_not_adopted(self):
  with patch.object(Path,'read_bytes',return_value=b'python\0other\0'),patch.object(Path,'read_text',return_value='123 (python) S 1 0'):
   self.assertFalse(watch.adopted_alive(dict(pid=123,raw='results/live')))
 def test_completed_zombie_does_not_block_next_epoch(self):
  with patch.object(Path,'read_bytes',return_value=b'python\0'+str(watch.ROOT/'results/live').encode()+b'\0'),patch.object(Path,'read_text',return_value='123 (python) Z 1 0'):
   self.assertFalse(watch.adopted_alive(dict(pid=123,raw='results/live')))

if __name__=='__main__':unittest.main()
