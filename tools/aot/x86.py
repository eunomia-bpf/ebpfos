"""Locate PC-relative fields with the upstream kernel x86 decoder."""
import ctypes
from bisect import bisect_right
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


def relative_branches(tool, data, ranges, relocations):
    """Read resolved branches in native code extents, excluding data/padding."""
    library = ctypes.CDLL(str(tool))
    decode = library.aot_x86_relative
    decode.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_int),
                       ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint))
    decode.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(data)
    address, result, seen = ctypes.addressof(buffer), [], set()
    for start, end in sorted(ranges):
        while start < end:
            displacement, field, width = ctypes.c_int(), ctypes.c_uint(), ctypes.c_uint()
            count = decode(address+start, end-start, ctypes.byref(displacement),
                           ctypes.byref(field), ctypes.byref(width))
            if count <= 0:
                raise ValueError(f'Kernel x86 decoder cannot decode native offset {start}')
            if width.value and start not in seen and not any(
                    start <= at < start+count for at in relocations):
                result.append(dict(start=start, end=start+count, field=start+field.value,
                                   width=width.value, target=start+count+displacement.value))
                seen.add(start)
            start += count
    return result


def relax_branches(data, branches, external):
    """Widen native short branches before moving their targets to another section.

    Other resolved branches are adjusted too: widening one instruction can
    make another short branch need its ordinary long encoding. LOOP/J*CXZ
    keep their original counter/flags operation and use assembler jump glue.
    """
    widened = {}

    def encoding(branch):
        prefix = data[branch['start']:branch['field']]
        opcode = prefix[-1]
        if branch['width'] == 2:  # XBEGIN rel16 -> rel32
            prefix = bytes(b for b in prefix[:-2] if b != 0x66)+prefix[-2:]
            return prefix+b'\0'*4, len(prefix)
        if opcode == 0xeb:
            prefix = prefix[:-1]+b'\xe9'
        elif 0x70 <= opcode <= 0x7f:
            prefix = prefix[:-1]+bytes((0x0f, opcode+0x10))
        else:  # LOOP/LOOPE/LOOPNE/J*CXZ have only a short form.
            prefix += b'\x02\xeb\x05\xe9'
        return prefix+b'\0'*4, len(prefix)

    for branch in branches:
        if branch['start'] in external and branch['width'] < 4:
            widened[branch['start']] = encoding(branch)

    def layout():
        starts = sorted(widened)
        ends, deltas = [], [0]
        by_start = {b['start']: b for b in branches}
        for start in starts:
            branch = by_start[start]
            ends.append(branch['end'])
            deltas.append(deltas[-1]+len(widened[start][0])-(branch['end']-start))
        def position(offset):
            return offset+deltas[bisect_right(ends, offset)]
        return starts, by_start, position

    while True:
        starts, by_start, position = layout()
        more = [b for b in branches if b['width'] < 4 and b['start'] not in widened and
                not -(1 << (b['width']*8-1)) <= position(b['target'])-position(b['end']) < (1 << (b['width']*8-1))]
        if not more:
            break
        for branch in more:
            widened[branch['start']] = encoding(branch)
    output, at = bytearray(), 0
    for start in starts:
        output.extend(data[at:start]);output.extend(widened[start][0]);at = by_start[start]['end']
    output.extend(data[at:])
    fields = {}
    for branch in branches:
        start = branch['start']
        if start in widened:
            code, relative_field = widened[start]
            field, width, end = position(start)+relative_field, 4, position(start)+len(code)
        else:
            field, width, end = position(branch['field']), branch['width'], position(branch['end'])
        fields[start] = field, width, end
        if start not in external:
            output[field:field+width] = (position(branch['target'])-end).to_bytes(width, 'little', signed=True)
    return bytes(output), position, fields
