"""The native reader and patch journal agree on both original NOP formats."""
from pathlib import Path
import subprocess


def test_native_and_jit_reservation_encodings(tmp_path):
    source = Path(__file__).resolve().parents[1]/'componentizer/component_link/test_native_entry_slots.cpp'
    binary = tmp_path/'slots'
    subprocess.run(['clang++-18', '-std=c++17', source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
