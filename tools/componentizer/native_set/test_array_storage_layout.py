"""Array constructor segments retain exact element boundaries and pointers."""
import subprocess
from tests.toolchain import build


def test_array_storage_segments():
    subprocess.run([build('native_set/test_array_storage_segments.cpp')], check=True)
