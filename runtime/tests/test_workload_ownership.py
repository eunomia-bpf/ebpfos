"""A synchronous command cannot steal a ready job's descendants or channels."""
import shlex,subprocess,tempfile,unittest
from pathlib import Path
class WorkloadOwnership(unittest.TestCase):
 def test_separate_subreaper_ownership(self):
  root=Path(__file__).resolve().parents[2]
  with tempfile.TemporaryDirectory(prefix='rt-workload-ownership-')as temporary:
   work=Path(temporary);executable=work/'ownership'
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
   subprocess.run(['clang++-18','-O2','-std=c++17','-I/usr/lib/llvm-18/include',str(root/'runtime/tests/test_workload_ownership.cpp'),*flags,'-o',str(executable)],check=True,capture_output=True)
   subprocess.run([str(executable),str(work)],check=True,capture_output=True,timeout=15)
if __name__=='__main__':unittest.main()
