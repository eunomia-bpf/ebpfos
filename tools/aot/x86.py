"""Locate PC-relative fields with the upstream kernel x86 decoder."""
import ctypes
from pathlib import Path
import subprocess


def build_decoder(source, work, output):
    source, work = Path(source), Path(work)
    wrapper = Path(__file__).with_name('x86_length.c')
    subprocess.run(['clang-18', '-shared', '-fPIC', '-O2',
                    '-I'+str(source/'tools/arch/x86/include'), '-I'+str(source/'tools/include'),
                    '-I'+str(work/'tools/objtool/arch/x86/lib'), str(wrapper),
                    str(source/'tools/arch/x86/lib/insn.c'), str(source/'tools/arch/x86/lib/inat.c'),
                    '-o', str(output)], check=True)


def instruction_biases(tool, data, places):
    library = ctypes.CDLL(str(tool))
    length = library.aot_x86_length
    length.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    length.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(data)
    address = ctypes.addressof(buffer)
    result, start, end = {}, 0, 0
    for place in sorted(set(places)):
        while end <= place:
            start = end
            count = length(address+start, len(data)-start)
            if count <= 0:
                raise ValueError(f'Kernel x86 decoder cannot decode native offset {start}')
            end += count
        if place < start or place+4 > end:
            raise ValueError(f'PC-relative relocation crosses native instruction at {place}')
        result[place] = end-place
    return result
