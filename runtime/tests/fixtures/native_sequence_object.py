"""Reproduce the small C6 wire-format fixture; no product code generation."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.aot.elf import ELF


def build(output):
    with tempfile.TemporaryDirectory(prefix='native-seq-', dir='/var/tmp') as scratch:
        x86 = Path(scratch) / 'sequence.o'
        subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                        str(Path(__file__).with_name('native_sequence_x86.s')),
                        '-o', str(x86)], check=True)
        payload = x86.read_bytes()
    binding = struct.pack('<HBBHH', 0, 1, 64, 1, 0)
    target = struct.pack('<Ii', 0, 1)  # marker at 0; goto is BPF slot 2
    elf_off = 64 + len(binding) + len(target)
    size = (elf_off + len(payload) + 7) & ~7
    header = struct.pack('<IIHH7I4H4I', 0x3151534e, size, 1, 64, 7,
                         elf_off, len(payload), 64, 1, 72, 1,
                         1 << 1, 1 << 0, 1 << 0, 0, 0, 0, 0, 0)
    assert len(header) == 64
    record = (header + binding + target + payload).ljust(size, b'\0')
    obj = ELF.empty()
    obj.header[2] = 247  # EM_BPF
    text = obj.add_section('socket', bytes.fromhex(
        '8550000000000000'  # native sequence record offset 0
        'b700000001000000'  # r0 = 1, fallthrough
        '9500000000000000'), flags=6, align=8)
    obj.add_global('native_sequence_fixture', text, size=24)
    obj.symbols[-1][1] = 0x12  # STB_GLOBAL | STT_FUNC
    obj.add_section('.bpf.native', record, align=8)
    obj.add_section('license', b'GPL\0', flags=3)
    obj.write(output)


if __name__ == '__main__':
    build(Path(sys.argv[1]))
