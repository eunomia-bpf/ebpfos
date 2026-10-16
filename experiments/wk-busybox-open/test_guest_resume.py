"""A transport repair cannot replace a frozen compiler or loader protocol."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from scoped import resume_guest_runner

class GuestResume(unittest.TestCase):
    def test_only_guest_definition_is_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'transport.py'
            source.write_text("raise AssertionError('top level must not execute')\n"
                              "def lower(): raise AssertionError('compiler replacement')\n"
                              "def load_protocol(): raise AssertionError('protocol replacement')\n"
                              "def guest(): return SENTINEL\n")
            lower=object();protocol=object();sentinel=object()
            runner=SimpleNamespace(lower=lower,load_protocol=protocol,SENTINEL=sentinel,
                                   digest=lambda path:'actual transport bytes')
            receipt=resume_guest_runner(runner,source)
            self.assertIs(runner.guest(),sentinel)
            self.assertIs(runner.lower,lower)
            self.assertIs(runner.load_protocol,protocol)
            self.assertEqual(receipt['sha256'],'actual transport bytes')

if __name__=='__main__':unittest.main()
