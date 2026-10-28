"""MC memory-effect controls shared by current compiler passes."""
import subprocess
from tests.toolchain import build

def test_machine_effects():
    subprocess.run([build('effects/test_asm_memory_effects.cpp')], check=True, capture_output=True)
