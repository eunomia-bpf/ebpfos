"""Keep native component interfaces distinct from compiler-private fault ABI.

The indirect pass returns a status aggregate; the ABI pass moves that aggregate
to an extra output pointer. For a void source result this is exactly one signed
32-bit status field. Record the executable LLVM shape before emission, then
check the actual ELF BTF at binding. Other ABI transformations remain refused.
"""
import re


def definition(ir, symbol):
    match = re.search(r'^define\s+.*?\b(void|i\d+|ptr)\s+@' + re.escape(symbol) + r'\(', ir, re.M)
    if not match:
        return None
    depth, start, params = 0, match.end(), []
    for offset in range(start, len(ir)):
        char = ir[offset]
        if char == '(':
            depth += 1
        elif char == ')':
            if not depth:
                params.append(ir[start:offset].strip())
                break
            depth -= 1
        elif char == ',' and not depth:
            params.append(ir[start:offset].strip())
            start = offset + 1
    else:
        raise ValueError(f'{symbol}: unterminated LLVM member prototype')
    if params == ['']:
        params = []
    types = []
    for param in params:
        kind = re.match(r'(ptr|i\d+)\b', param)
        if not kind:
            return None
        types.append(kind[1])
    return match[1], types


def lowered_members(ir, members, signatures):
    result = {}
    for symbol in members:
        source = signatures.get(symbol)
        actual = definition(ir, symbol)
        if not source or not actual or source[0] != 'void':
            continue
        expected = ['ptr' if '*' in arg else 'i' + arg[1:] for arg in source[1]]
        if actual == ('void', expected + ['ptr']):
            result[symbol] = 'indirect-void-status-output'
    return result


def verify_member(bridges, local, native, symbol, lowering=None):
    if lowering is None:
        if bridges.function_type(local, symbol) != bridges.function_type(native, symbol):
            raise ValueError(f'{symbol}: actual export/image BTF function type mismatch')
        return
    if lowering != 'indirect-void-status-output':
        raise ValueError(f'{symbol}: unsupported compiler-private member ABI: {lowering}')
    expected_ret, expected_args = bridges.function_type(native, symbol)
    actual_ret, actual_args = bridges.function_type(local, symbol)
    if (expected_ret != 'void' or actual_ret != 'void' or
            actual_args != expected_args + ['struct ebpfos_indirect_result *']):
        raise ValueError(f'{symbol}: actual lowered member/source BTF function type mismatch')
    function = next(t for t in local.values() if t[0] == 'FUNC' and t[1] == symbol)
    proto = local[int(re.search(r'type_id=(\d+)', function[2])[1])]
    pointer = local[proto[3][-1][1]]
    status = local[int(re.search(r'type_id=(\d+)', pointer[2])[1])]
    if (status[:2] != ['STRUCT', 'ebpfos_indirect_result'] or
            not re.search(r'\bsize=4\b', status[2]) or len(status[3]) != 1 or
            status[3][0][0] != 'status' or status[3][0][2] != 0):
        raise ValueError(f'{symbol}: compiler status-result layout mismatch')
    integer = local[status[3][0][1]]
    if (integer[0] != 'INT' or not re.search(r'\bsize=4\b', integer[2]) or
            not re.search(r'\bnr_bits=32\b', integer[2]) or
            not re.search(r'\bbits_offset=0\b', integer[2]) or
            not re.search(r'\bencoding=SIGNED\b', integer[2])):
        raise ValueError(f'{symbol}: compiler status-result integer mismatch')
