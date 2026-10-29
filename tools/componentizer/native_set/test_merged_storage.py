"""ConstantMerge preserves one named declaration beside anonymous literals."""
import subprocess
from tests.toolchain import ROOT, build


def test_merged_storage(tmp_path):
    source = ROOT / 'tools/componentizer/native_set/named_alias_fixture.c'
    initial, merged, renamed = [tmp_path / name for name in ['source.bc', 'merged.bc', 'renamed.bc']]
    subprocess.run(['clang-18', '-O1', '-Xclang', '-disable-llvm-passes', '-g', '-gdwarf-5',
                    '-target', 'bpf', '-emit-llvm', '-c', str(source), '-o', str(initial)], check=True)
    subprocess.run(['opt-18', '-passes=constmerge,internalize,globaldce',
                    '-internalize-public-api-list=alias_step', str(initial), '-o', str(merged)], check=True)
    subprocess.run([build('native_set/test_merged_storage.cpp'), str(merged), str(renamed)], check=True)
