"""Allocation spans must be disjoint before migration can write live objects."""
from pathlib import Path
import subprocess


def test_population_allocation_spans(tmp_path):
    root=Path(__file__).resolve().parents[2]
    program=tmp_path/'population-spans'
    subprocess.run(['clang-18','-std=gnu11','-O2','-Wall','-Wextra','-Werror',
                    root/'runtime/tests/population_spans_check.c','-o',program],check=True)
    result=subprocess.run([program],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert 'overlapping_span_admission,-17'in result.stdout
