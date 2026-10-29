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


def instruction_edges(tool, data, relocations, *, fallthrough=True):
    """Return intra-section native edges, including resolved local branches."""
    library = ctypes.CDLL(str(tool))
    flow = library.aot_x86_flow
    flow.argtypes = (ctypes.c_void_p, ctypes.c_uint,
                     ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint))
    flow.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(data)
    address, start, edges = ctypes.addressof(buffer), 0, []
    while start < len(data):
        displacement, flags = ctypes.c_int(), ctypes.c_uint()
        count = flow(address+start, len(data)-start, ctypes.byref(displacement), ctypes.byref(flags))
        if count <= 0:
            raise ValueError(f'Kernel x86 decoder cannot decode native offset {start}')
        end = start+count
        if flags.value & 1 and not any(start <= at < end for at in relocations):
            target = end+displacement.value
            if 0 <= target < len(data):
                edges.append((start, target))
        if fallthrough and flags.value & 2 and end < len(data):
            edges.append((start, end))
        start = end
    return edges


def branch_relocations(tool, data, places):
    """Identify PC-relative control transfers, excluding address-taking LEAs."""
    library = ctypes.CDLL(str(tool))
    flow = library.aot_x86_flow
    flow.argtypes = (ctypes.c_void_p, ctypes.c_uint,
                     ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint))
    flow.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(data)
    address, start, end, flags = ctypes.addressof(buffer), 0, 0, ctypes.c_uint()
    result = set()
    for place in sorted(set(places)):
        while end <= place:
            start = end
            displacement = ctypes.c_int()
            count = flow(address+start, len(data)-start, ctypes.byref(displacement), ctypes.byref(flags))
            if count <= 0:
                raise ValueError(f'Kernel x86 decoder cannot decode native offset {start}')
            end += count
        if place+4 <= end and flags.value & 1:
            result.add(place)
    return result
