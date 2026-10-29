"""Native imports keep the complete scalar C ABI, including hidden arguments."""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_native_call_types(tmp_path):
    kernel = Path(os.environ.get('RT_COMPONENT_SDK', ROOT/'kernel'))
    output = tmp_path/'libbpf'
    output.mkdir()
    archive = output/'libbpf.a'
    subprocess.run(['make', '-s', '-C', kernel/'tools/lib/bpf',
                    'OUTPUT='+str(output)+'/', str(archive)], check=True)
    binary = tmp_path/'native-call-types'
    subprocess.run(['clang-18', '-O2', '-I'+str(kernel/'tools/include/uapi'),
                    '-I'+str(kernel/'tools/lib'), ROOT/'runtime/tests/native_call_types.c',
                    archive, '-lelf', '-lz', '-lzstd', '-o', binary], check=True)
    subprocess.run([binary], check=True)
