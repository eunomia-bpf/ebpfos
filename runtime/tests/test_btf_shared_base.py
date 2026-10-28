"""Regression for the resolver crash while cloning split BTF with a shared base."""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_split_btf_shared_base_copy(tmp_path):
    kernel = Path(os.environ.get('RT_COMPONENT_SDK', str(ROOT/'kernel')))
    output = tmp_path/'libbpf'
    output.mkdir()
    archive = output/'libbpf.a'
    subprocess.run(['make','-s','-C',kernel/'tools/lib/bpf','OUTPUT='+str(output)+'/',str(archive)],check=True)
    binary = tmp_path/'shared-base'
    subprocess.run(['clang-18','-O1','-g','-I'+str(kernel/'tools/include/uapi'),
        '-I'+str(kernel/'tools/lib'),ROOT/'runtime/tests/btf_shared_base.c',archive,
        '-lelf','-lz','-lzstd','-o',binary],check=True)
    result = subprocess.run([binary],capture_output=True,text=True,check=True)
    assert result.stdout.strip() == 'shared base clone passed'
