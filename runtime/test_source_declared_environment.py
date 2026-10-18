"""The scoped source CLI must carry its explicit native set into lowering."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime import source


class DeclaredSourceEnvironmentTests(unittest.TestCase):
    def test_configured_native_set_reaches_every_lowering_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'run.py').write_text('NATIVE_UNITS=None\ndef environment():\n return {"keep":"configured"}\n')
            args=SimpleNamespace(compiler_source=root,btf=root/'vmlinux',image=root/'bzImage',
                compiler_tools=root/'tools',bpf_cpu='v4',native_set=root/'selected.def',
                callsite_types=None,native_units=None,native_inline_ir=None)
            with patch.dict("sys.modules",source_callsite_types=SimpleNamespace(SourceCallsiteTypes=lambda _:None)):
                wk=source.configure(args)
            self.assertEqual(wk.environment(),dict(keep='configured',
                             EBPFOS_NATIVE_SET=str(root/'selected.def')))


if __name__=='__main__':
    unittest.main()
