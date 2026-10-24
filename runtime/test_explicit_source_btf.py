"""The scoped compiler must consume the explicitly selected BTF, not its neighbour."""
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from runtime import source

class ExplicitSourceBTF(unittest.TestCase):
 def test_lowering_environment_keeps_the_selected_nonstandard_filename(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);chosen=root/'selected-types.elf';chosen.write_bytes(b'selected type table')
   (root/'vmlinux').write_bytes(b'neighbour with different operation IDs')
   native=root/'native.def';native.write_text('')
   args=SimpleNamespace(compiler_source=source.ROOT/'experiments/wk-whole-kernel',btf=chosen,
       compiler_tools=root/'compiler-tools',bpf_cpu=None,native_set=native,native_registry=None,native_units=None,
       callsite_types=None,image=root/'boot-image',native_inline_ir=None,native_build=None)
   compiler=source.configure(args)
   self.assertEqual(compiler.environment()['EBPFOS_TYPE_BTF'],str(chosen))

if __name__=='__main__':unittest.main()
