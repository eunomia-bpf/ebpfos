"""Actual verifier helper keeps ABI mappings and cached proof facts distinct."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf, kernel_headers
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]

def test_unused_argument_predicate(tmp_path):
    text=(ROOT/'kernel/kernel/bpf/btf.c').read_text()
    helper=definition(text,'static bool btf_type_is_modifier(')
    helper+=definition((ROOT/'kernel/include/linux/filter.h').read_text(),'static inline u32 bpf_arg_regno(')
    helper+=definition(text,'static bool btf_global_pointer_arg_unused(')
    (tmp_path/'unused_functions.h').write_text(helper)
    library=libbpf();executable=tmp_path/'unused'
    include=kernel_headers(tmp_path/'include', 'linux/bpf_native_abi.h')
    subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Werror',
        '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(include),'-I'+str(tmp_path),ROOT/'runtime/tests/unused_arguments_unit.c',library,
        '-lelf','-lz','-lzstd','-o',executable],check=True,capture_output=True,text=True)
    subprocess.run([executable],check=True)
