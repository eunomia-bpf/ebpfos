"""Unproved native versions cannot enter the protected route by default."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from runtime.native.native_link import main

class NativeMode(unittest.TestCase):
    def test_protected_refuses_before_build_or_guest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            arguments=[]
            for name in ['manifest','sdk','libbpf','image','work','out','workload']:
                arguments+=['--'+name,str(root/name)]
            for extra in [[], ['--mapped-control']]:
                with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()) as error:
                    with self.assertRaises(SystemExit) as result:
                        main(arguments+extra)
                self.assertEqual(result.exception.code,2)
                self.assertIn('no verifier proof',error.getvalue())
                self.assertEqual(list(root.iterdir()),[])

if __name__=='__main__':unittest.main()
