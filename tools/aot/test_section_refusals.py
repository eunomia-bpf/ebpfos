"""An export placement failure must never publish a partial native fallback."""
import gzip
from pathlib import Path
import subprocess

import pytest

from tools.aot.export import collect


def test_export_format_failure_reaches_the_caller(tmp_path):
    source = tmp_path/'body.c'
    source.write_text('int body(void) {return 7;}')
    native, misplaced = tmp_path/'native.o', tmp_path/'misplaced.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    # A valid compiler ELF with the wrong architecture cannot be a finished
    # x86 JIT export. The real ELF reader reports the packaging defect.
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-c', source, '-o', misplaced], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'body.o.gz').write_bytes(gzip.compress(misplaced.read_bytes()))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        b'program,index,function,tier,error,file,bytes\nentry-0,0,body,1,0,body.o,0\n'))
    output = tmp_path/'output'
    with pytest.raises((ValueError, RuntimeError)):
        collect(tmp_path/'raw', output, native, None, None)
    assert not (output/'manifest.json').exists()
