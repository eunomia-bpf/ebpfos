"""Transient stack-audit refusals retry without accepting a live old frame."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from runtime.link.api import Session


class RetirementWait(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(dir='/var/tmp')
        cls.addClassCleanup(cls.directory.cleanup)
        work = Path(cls.directory.name)
        source = work/'check.cpp'; cls.binary = work/'check'
        source.write_text(r'''
#include "runtime/link/host/retirement_wait.h"
#include <cstdlib>
int main(int argc,char **argv){
 if(argc!=2)return 1;
 int mode=std::atoi(argv[1]);unsigned attempts=0,calls=0,pauses=0;uint64_t time=0;
 auto call=[&](){++calls;return mode==1?(calls<3?-EBUSY:0):mode==2?-EADDRINUSE:mode==3?-EOPNOTSUPP:-EBUSY;};
 int error=rt_retirement_wait(call,[&](){return time;},[&](){++pauses;time+=1000;},mode==0?0:3000,attempts);
 if(mode==0)return !(error==-EBUSY&&attempts==1&&calls==1&&!pauses);
 if(mode==1)return !(error==0&&attempts==3&&calls==3&&pauses==2);
 if(mode==2)return !(error==-EADDRINUSE&&attempts==1&&calls==1&&!pauses);
 if(mode==3)return !(error==-EOPNOTSUPP&&attempts==1&&calls==1&&!pauses);
 return !(error==-EBUSY&&attempts==4&&calls==4&&pauses==3);
}
''')
        subprocess.run(['clang++-18', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                        '-I'+str(Path(__file__).resolve().parents[2]), source, '-o', cls.binary], check=True)

    def case(self, number):
        subprocess.run([self.binary, str(number)], check=True)

    def test_default_keeps_busy_refusal(self): self.case(0)
    def test_busy_retries_repeat_the_audit(self): self.case(1)
    def test_live_old_frame_is_not_retried(self): self.case(2)
    def test_unsupported_audit_is_not_retried(self): self.case(3)
    def test_deadline_keeps_busy_refusal(self): self.case(4)

    def test_library_preserves_default_and_records_requested_wait(self):
        self.assertEqual(Session().unlink('a').commands, [dict(op='close_view', name='a')])
        self.assertEqual(Session().unlink('a', retirement_wait_ms=10000).commands,
                         [dict(op='close_view', name='a', retirement_wait_ms=10000)])
