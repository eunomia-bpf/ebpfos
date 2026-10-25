"""Continuous traffic must drain, and its failure cannot be hidden by the launcher."""
import gzip,subprocess,tempfile,unittest,os,signal
from pathlib import Path
from runtime.link.batch import named_launch,check_named
class BackgroundWorkload(unittest.TestCase):
 def test_timing_is_explicit_and_uses_the_same_named_controller(self):
  counted=named_launch(True,observed=True)
  timed=named_launch(True,observed=True,timed=True)
  self.assertNotIn('RT_LINK_SAMPLE_TIMING',counted)
  self.assertEqual(timed,counted.replace('RT_LINK_COUNT_OBJECT=/sample-observer.o ',
      'RT_LINK_COUNT_OBJECT=/sample-observer.o RT_LINK_SAMPLE_TIMING=1 '))
 def run_guest_shell_on_host(self,background):
  temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);root=Path(temporary.name);out=root/'native';out.mkdir();tmp=root/'tmp';tmp.mkdir();work=root/'workload';work.write_text('echo native-output\n');bg=root/'background';bg.write_text(background.replace('/tmp',str(tmp)))
  script=named_launch(False,background=True)
  script=script.replace('/bin/busybox --install -s /bin\n','').replace('/bin/busybox taskset -c 1 ','').replace('/bin/busybox taskset -c 0 ','')
  script=script.replace('/tmp',str(tmp)).replace('/output',str(out)).replace('/background-workload',str(bg)).replace(' /workload >',' /bin/busybox sh '+str(work)+' >')
  process=subprocess.Popen(['/bin/busybox','sh','-c',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
  try:stdout,stderr=process.communicate(timeout=5)
  except subprocess.TimeoutExpired:
   os.killpg(process.pid,signal.SIGKILL);process.communicate();raise
  self.assertEqual(process.returncode,0,stderr)
  for path in list(out.iterdir()):
   if path.is_file():path.with_name(path.name+'.gz').write_bytes(gzip.compress(path.read_bytes()))
  return root,out
 def test_cooperative_child_drains_before_checked_export(self):
  root,out=self.run_guest_shell_on_host('while [ ! -f /tmp/rt-background-stop ]; do /bin/busybox sleep 0.001; done\necho drained\n')
  self.assertEqual((out/'background.log').read_text().strip(),'drained');check_named(root,'native',[],background=True)
 def test_background_error_is_not_a_successful_runtime(self):
  root,out=self.run_guest_shell_on_host('exit 7\n');self.assertEqual((out/'background.rc').read_text().strip(),'7')
  with self.assertRaisesRegex(RuntimeError,'continuous workload failed'):check_named(root,'native',[],background=True)
if __name__=='__main__':unittest.main()
