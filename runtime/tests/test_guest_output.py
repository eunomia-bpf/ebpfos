"""The guest exporter must retain archive failures without corrupting its frame."""
import base64,gzip,io,subprocess,tarfile,tempfile,unittest
from pathlib import Path
from runtime.link.pipeline import guest_export
class GuestOutput(unittest.TestCase):
 def export(self,directory,archive):
  q=subprocess.run(['/bin/busybox','sh','-c',guest_export(directory,archive)],capture_output=True,check=True)
  frame=q.stdout.split(b'RT_COMPONENT_RESULTS_BEGIN\n',1)[1].split(b'RT_COMPONENT_RESULTS_END',1)[0]
  data=base64.b64decode(b''.join(frame.split()),validate=True)
  return q.stdout,data
 def test_binary_output_round_trip(self):
  with tempfile.TemporaryDirectory()as tmp:
   root=Path(tmp);output=root/'output';output.mkdir();(output/'bytes').write_bytes(b'zero\0\xfftail\n')
   transcript,data=self.export(output,root/'artifact.tar')
   with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz')as archive:self.assertEqual(archive.extractfile('./bytes').read(),b'zero\0\xfftail\n')
   self.assertNotIn(b'RT_COMPONENT_ARCHIVE_ERROR',transcript)
 def test_real_tar_error_is_outside_valid_frame(self):
  with tempfile.TemporaryDirectory()as tmp:
   root=Path(tmp);transcript,data=self.export(root/'missing',root/'artifact.tar')
   self.assertEqual(gzip.decompress(data),b'')
   prefix=transcript.split(b'RT_COMPONENT_RESULTS_BEGIN',1)[0]
   self.assertIn(b'tar:',prefix);self.assertIn(b'RT_COMPONENT_ARCHIVE_ERROR ',prefix)
if __name__=='__main__':unittest.main()
