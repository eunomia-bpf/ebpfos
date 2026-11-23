"""Read the kernel's normalized BPF listing, retaining its numeric opcodes.

The submitted stream can contain native-ABI markers that the frozen verifier
expands before logging. Printed PCs therefore belong to this observed listing,
not to the submitted buffer. Unsupported operands remain explicit gaps.
"""
import re
import struct

from verifier.tools.componentizer.effects.bytecode import decode


def integer(text):
    return int(text, 0)


def signed32(value):
    return (value + (1 << 31)) % (1 << 32) - (1 << 31)


def operand(code, text):
    text = text.split(' //', 1)[0].split(';', 1)[0].strip()
    cls, op = code & 7, code & 0xf0
    if code == 0x95 and text == 'exit':
        return (0, 0, 0, 0), None, None
    if code == 0x18:
        match = re.fullmatch(r'r(\d+) = (-?0x[0-9a-fA-F]+|-?\d+)', text)
        if match:
            value = integer(match[2]) & ((1 << 64) - 1)
            return (int(match[1]), 0, 0, signed32(value & 0xffffffff)), value >> 32, None
    if cls in (5, 6):
        if op == 0x80:
            match = re.fullmatch(r'call pc([+-]\d+)', text)
            if match and code == 0x85:
                return (0, 1, 0, int(match[1])), None, None
            match = re.fullmatch(r'callx r(\d+)', text)
            if match and code == 0x8d:
                # Frozen disasm.c prints the CALLX register from insn->imm.
                return (0, 0, 0, int(match[1])), None, None
            match = re.fullmatch(r'call ([\w.$]+)#(-?\d+)', text)
            if match:
                return (0, 0, 0, integer(match[2])), None, match[1]
        elif op == 0:
            match = re.fullmatch(r'goto pc([+-]\d+)', text)
            if match:
                return (0, 0, 0 if cls == 6 else int(match[1]), int(match[1]) if cls == 6 else 0), None, None
        else:
            match = re.fullmatch(r'if [rw](\d+) (?:==|!=|[su]?>=?|[su]?<=?|&) ([rw]\d+|-?0x[\da-fA-F]+|-?\d+) goto pc([+-]\d+)', text)
            if match:
                register = bool(code & 8)
                rhs = match[2]
                if register != rhs.startswith(('r', 'w')):
                    raise ValueError('branch register/immediate disagrees with numeric opcode')
                return (int(match[1]), int(rhs[1:]) if register else 0,
                        int(match[3]), 0 if register else signed32(integer(rhs))), None, None
    if cls == 1:
        match = re.fullmatch(r'[rw](\d+) = \*\([us](\d+) \*\)\(r(\d+) ([+-]\d+)\)', text)
        if match:
            return (int(match[1]), int(match[3]), int(match[4]), 0), None, None
    if cls in (2, 3) and code & 0xe0 == 0x60:
        match = re.fullmatch(r'\*\(u(\d+) \*\)\(r(\d+) ([+-]\d+)\) = (r\d+|-?0x[\da-fA-F]+|-?\d+)', text)
        if match:
            rhs = match[4]
            return (int(match[2]), int(rhs[1:]) if cls == 3 else 0, int(match[3]),
                    signed32(integer(rhs)) if cls == 2 else 0), None, None
    if cls == 3 and code & 0xe0 == 0xc0:
        match = re.fullmatch(r'lock \*\(u(32|64) \*\)\(r(\d+) ([+-]\d+)\) (\+=|&=|\|=|\^=) r(\d+)', text)
        if match:
            if (code & 0x18) != (0x18 if match[1] == '64' else 0):
                raise ValueError('atomic width disagrees with numeric opcode')
            return (int(match[2]), int(match[5]), int(match[3]),
                    {'+=':0,'&=':0x50,'|=':0x40,'^=':0xa0}[match[4]]), None, None
        match = re.fullmatch(r'r\d+ = atomic(?:64)?_(cmpxchg|xchg|fetch_add|fetch_and|fetch_or|fetch_xor)\(\(u\d+ \*\)\(r(\d+) ([+-]\d+)\), (?:r0, )?r(\d+)\)', text)
        if match:
            imm = dict(cmpxchg=0xf1, xchg=0xe1, fetch_add=1, fetch_and=0x51, fetch_or=0x41, fetch_xor=0xa1)[match[1]]
            return (int(match[2]), int(match[4]), int(match[3]), imm), None, None
    if cls in (4, 7):
        match = re.fullmatch(r'[rw](\d+) = \(s(8|16|32)\)[rw](\d+)', text)
        if match and op == 0xb0 and code & 8:
            return (int(match[1]), int(match[3]), int(match[2]), 0), None, None
        match = re.fullmatch(r'[rw](\d+) (?:=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<=|>>=|s>>=) ([rw]\d+|-?0x[\da-fA-F]+|-?\d+)', text)
        if match:
            rhs = match[2]
            register = bool(code & 8)
            if register != rhs.startswith(('r', 'w')):
                raise ValueError('ALU operand disagrees with numeric opcode')
            return (int(match[1]), int(rhs[1:]) if register else 0, 0,
                    0 if register else signed32(integer(rhs))), None, None
        match = re.fullmatch(r'[rw](\d+) = -[rw]\1', text)
        if match and op == 0x80:
            return (int(match[1]), 0, 0, 0), None, None
    raise ValueError('unsupported normalized operand: (%02x) %s' % (code, text))


def normalized_functions(log, submitted):
    blocks, current = {}, None
    for line in log.splitlines():
        header = re.match(r'^subprog#(\d+) ([\w.$]+):$', line)
        if header:
            current = int(header[1])
            blocks.setdefault(current, dict(name=header[2], rows={}))
            continue
        match = re.match(r'^\s*(\d+): \(([\da-fA-F]{2})\) (.*)$', line)
        if current is not None and match:
            # First full listing wins; later dataflow/liveness listings may
            # contain the same instruction with additional annotations.
            blocks[current]['rows'].setdefault(int(match[1]), (int(match[2], 16), match[3]))
        elif current is not None and blocks[current]['rows'] and line.strip():
            current = None
    observed, executed, active, context = {}, set(), False, None
    for line in log.splitlines():
        if re.match(r'^Validating .* func#\d+\.\.\.$', line):
            active, context = True, None
        if not active:
            continue
        source = re.match(r'^;\s*(.*?)\s*@ ([^:]+):(\d+)\s*$', line)
        if source:
            context = dict(short_file=source[2], line=int(source[3]), source=source[1].strip())
        match = re.match(r'^\s*(\d+): \(([\da-fA-F]{2})\)', line)
        if match:
            executed.add(int(match[1]))
        if match and context is not None:
            observed.setdefault(int(match[1]), context.copy())
    result = []
    for original in submitted:
        block = blocks.get(original['index'])
        if block is None or block['name'] != original['function'] or not block['rows']:
            raise ValueError('complete normalized function listing is unavailable')
        rows = block['rows']
        start = min(rows)
        end = max(rows) + (2 if rows[max(rows)][0] == 0x18 else 1)
        code, calls, occupied = bytearray((end - start) * 8), {}, set()
        for pc, (opcode, text) in rows.items():
            (dst, src, off, imm), upper, target = operand(opcode, text)
            struct.pack_into('<BBhi', code, (pc - start) * 8, opcode, dst | src << 4, off, imm)
            occupied.add(pc)
            if upper is not None:
                struct.pack_into('<BBhi', code, (pc + 1 - start) * 8, 0, 0, 0, signed32(upper))
                occupied.add(pc + 1)
            if target:
                calls[pc - start] = target
            elif opcode == 0x85 and src == 1:
                destination = pc + 1 + imm
                targets = [b['name'] for b in blocks.values() if b['rows'] and min(b['rows']) == destination]
                if len(targets) == 1:
                    calls[pc - start] = targets[0]
        if occupied != set(range(start, end)):
            raise ValueError('normalized listing has a gap')
        input_insns, output_insns = decode(original['code']), decode(code)
        lines = []
        for pc, insn in output_insns.items():
            context = observed.get(pc + start)
            if context:
                matches = [r for r in original['lines'] if r['file'].endswith('/' + context['short_file']) and r['line'] == context['line']]
                files = {r['file'] for r in matches}
                if len(files) == 1:
                    lines.append(dict(instruction=pc, file=next(iter(files)), line=context['line'], column=0,
                        source=context['source'], correspondence='kernel normalized linfo observation'))
                    continue
            key = (insn.code, insn.dst, insn.src, insn.off, insn.imm)
            matches = [p for p, old in input_insns.items() if (old.code, old.dst, old.src, old.off, old.imm) == key]
            if len(matches) == 1:
                prior = [r for r in original['lines'] if r['instruction'] <= matches[0]]
                if prior:
                    lines.append(dict(prior[-1], instruction=pc, correspondence='unique unchanged numeric instruction; normalization attribution'))
        result.append(dict(original, code=bytes(code), calls=calls, lines=lines, program_start=start,
                           executed=[pc-start for pc in executed if start <= pc < end],
                           stream='kernel normalized listing; pseudo-source fields are abstracted'))
    return result
