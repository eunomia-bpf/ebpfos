"""Native pointer-cell decoding retains every type and address-space tag."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]
def test_pointer_global_types(tmp_path):
    source=(ROOT/'kernel/kernel/bpf/btf.c').read_text()
    header=(ROOT/'kernel/kernel/bpf/btf_global_access.h').read_text()
    text=definition(source,'static void btf_pointer_flags(')
    text+=definition(source,'static int btf_pointer_walk(')
    text+=definition(header,'static bool btf_pointer_global(')
    (tmp_path/'pointer_types.h').write_text(text)
    library=libbpf();executable=tmp_path/'types'
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(tmp_path),
                    '-I'+str(ROOT/'kernel/tools/lib'),str(ROOT/'runtime/tests/pointer_globals_types.c'),
                    str(library),'-lelf','-lz','-lzstd','-o',str(executable)],check=True,capture_output=True,text=True)
    subprocess.run([executable],check=True)
