"""A failing launch cannot prevent the shared guest from exporting its result."""
from pathlib import Path
import subprocess,tempfile,unittest
from runtime.link.pipeline import isolated_launch
class LaunchIsolationTests(unittest.TestCase):
 def run_launch(self,body,expected,initial=None):
  with tempfile.TemporaryDirectory()as directory:
   status=Path(directory)/'launch status'
   if initial is not None:status.write_text(str(initial)+'\n')
   script=isolated_launch(body,status)+'\n/bin/busybox echo transport-continued\n'
   q=subprocess.run(['/bin/busybox','sh','-c',script],capture_output=True,text=True)
   self.assertEqual(q.returncode,0);self.assertIn('transport-continued',q.stdout)
   self.assertEqual(status.read_text().strip(),str(expected));return q
 def test_errexit_stops_child_and_retains_diagnostics(self):
  q=self.run_launch('set -eu\n/bin/busybox echo diagnostic\n/bin/busybox false\n/bin/busybox echo should-not-run',1)
  self.assertIn('diagnostic',q.stdout);self.assertNotIn('should-not-run',q.stdout)
 def test_explicit_exit_does_not_exit_transport(self):self.run_launch('exit 23',23)
 def test_exec_remains_a_child(self):self.run_launch('exec /bin/busybox sh -c "exit 17"',17)
 def test_recorded_inner_failure_survives_successful_shell(self):self.run_launch('/bin/busybox true',9,initial=9)
 def test_real_failure_overrides_stale_success(self):self.run_launch('exit 4',4,initial=0)
 def test_success_records_zero(self):self.run_launch('/bin/busybox true',0)
if __name__=='__main__':unittest.main()
