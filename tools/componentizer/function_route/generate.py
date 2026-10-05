#!/usr/bin/env python3
"""Generate ABI-matched L1 function stubs from the matching image's BTF."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


TYPE = re.compile(r"^\[(\d+)\] (\w+) '([^']*)' (.*)$")
PARAM = re.compile(r"^\s+'([^']*)' type_id=(\d+)$")
MEMBER = re.compile(r"^\s+'([^']*)' type_id=(\d+) bits_offset=(\d+)(?: bitfield_size=(\d+))?")


class BTFTypes(dict):
    def __init__(self):
        super().__init__()
        self.bitfields = {}


def parse_btf(text):
    types = BTFTypes()
    for line in text.splitlines():
        match = TYPE.match(line)
        if match:
            ident, kind, name, attrs = match.groups()
            types[int(ident)] = [kind, name, attrs, []]
        elif types and (match := PARAM.match(line)):
            types[int(ident)][3].append((match[1], int(match[2])))
        elif types and types[int(ident)][0] in ('STRUCT', 'UNION') and (
                match := MEMBER.match(line)):
            if match[4] is not None:
                types.bitfields[int(ident), len(types[int(ident)][3])] = int(match[4])
            types[int(ident)][3].append((match[1], int(match[2]), int(match[3])))
    return types


def singleton_member(types, ident):
    """Resolve a struct member's aliases and one-element array wrappers."""
    seen = set()
    while ident and ident not in seen:
        seen.add(ident)
        kind, _, attrs, _ = types[ident]
        if kind in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT') or (
                kind == 'ARRAY' and int(re.search(r'nr_elems=(\d+)', attrs)[1]) == 1):
            ident = int(re.search(r'type_id=(\d+)', attrs)[1])
        else:
            break
    return ident


def integer_record(types, ident):
    """One x86-64 INTEGER register, with BTF bitfield spans kept intact."""
    _, _, attrs, members = types[ident]
    size = int(re.search(r'size=(\d+)', attrs)[1])
    if size not in (1, 2, 4, 8) or not members:
        return None
    spans = []
    storage_end = 0
    for index, (_, member, offset) in enumerate(members):
        seen = set()
        while member and member not in seen:
            seen.add(member)
            kind, _, field_attrs, _ = types[member]
            if kind not in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT'):
                break
            member = int(re.search(r'type_id=(\d+)', field_attrs)[1])
        if not member or kind not in ('INT', 'ENUM', 'ENUM64'):
            return None
        width = int(re.search(r'size=(\d+)', field_attrs)[1]) * 8
        if width not in (8, 16, 32, 64):
            return None
        # Old BTF encodes bitfields in INT attributes. Without a complete
        # member span, refuse that form instead of treating it as a full INT.
        if kind == 'INT' and (int(re.search(r'bits_offset=(\d+)', field_attrs)[1]) or
                             int(re.search(r'nr_bits=(\d+)', field_attrs)[1]) != width):
            return None
        bits = getattr(types, 'bitfields', {}).get((ident, index))
        if bits is None:
            if offset % width:  # Unaligned ordinary fields use the MEMORY ABI.
                return None
            bits = width
        if not 0 < bits <= width or offset + bits > size * 8:
            return None
        if any(offset < end and start < offset + bits for start, end in spans):
            return None
        spans.append((offset, offset + bits))
        storage_end = max(storage_end, ((offset + bits + width - 1) // width) * width)
    if storage_end != size * 8:
        return None
    return f'u{size * 8}'


def type_name(types, ident, declarations, pointer=False):
    seen = set()
    while ident not in seen:
        if ident == 0:
            return 'void'
        seen.add(ident)
        kind, name, attrs, _ = types[ident]
        if kind == 'TYPE_TAG':
            target = int(re.search(r'type_id=(\d+)', attrs)[1])
            wrapped = type_name(types, target, declarations, pointer)
            # Tags such as user, percpu, and rcu affect pointer provenance.
            # Keep their register ABI, but never describe them to a BPF
            # argument kfunc as a trusted typed kernel object.
            return ('void' if pointer else 'void *') if (
                pointer or '*' in wrapped) else wrapped
        if kind in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT'):
            ident = int(re.search(r'type_id=(\d+)', attrs)[1])
            continue
        if kind == 'PTR':
            pointee = int(re.search(r'type_id=(\d+)', attrs)[1])
            return type_name(types, pointee, declarations, True) + ' *'
        if kind == 'FUNC_PROTO' and pointer:
            # A callback is an opaque address even through typedefs and
            # qualifiers, never a trusted kernel data object.
            return 'void'
        if kind == 'FWD' and pointer:
            return 'void'
        if kind in ('STRUCT', 'UNION') and pointer:
            if name and name != '(anon)' and re.fullmatch(r'[A-Za-z_]\w*', name):
                declarations.add(f'{kind.lower()} {name};')
                return f'{kind.lower()} {name}'
            return 'void'
        if kind == 'UNION':
            size = int(re.search(r'size=(\d+)', attrs)[1])
            members = types[ident][3]
            if (size == 8 and members and all(bits == 0 and
                    '*' in type_name(types, member, declarations)
                    for _, member, bits in members)):
                # SysV passes a one-register union of pointer alternatives
                # in the same register as a pointer. Keep its provenance
                # opaque to the BPF argument helper.
                return 'void *'
        if kind == 'STRUCT':
            # A one-integer-field struct occupies the same register as its
            # field in the x86-64 ABI. Check the complete BTF layout before
            # spelling that register as a scalar in the generated stub.
            size = int(re.search(r'size=(\d+)', attrs)[1])
            members = types[ident][3]
            if size in (1, 2, 4, 8) and len(members) == 1 and members[0][2] == 0:
                field = type_name(types, singleton_member(types, members[0][1]),
                                  declarations)
                if field in (f'u{size * 8}', f's{size * 8}'):
                    return field
                if size == 8 and '*' in field:
                    return 'void *'
            if size == 16 and len(members) == 2 and [m[2] for m in members] == [0, 64]:
                fields = [type_name(types, m[1], declarations) for m in members]
                if all(field in ('u64', 's64') for field in fields):
                    return 'struct ebpfos_route_pair64'
            scalar = integer_record(types, ident)
            if scalar:
                return scalar
        if kind in ('STRUCT', 'UNION'):
            raise ValueError(f'BTF type {ident} is a by-value {kind}')
        if kind not in ('INT', 'ENUM', 'ENUM64'):
            raise ValueError(f'unsupported BTF type {ident}: {kind}')
        size = int(re.search(r'size=(\d+)', attrs)[1])
        if size not in (1, 2, 4, 8):
            raise ValueError(f'unsupported integer size {size}')
        signed = 'SIGNED' in attrs or kind in ('ENUM', 'ENUM64') and 'UNSIGNED' not in attrs
        return ('s' if signed else 'u') + str(size * 8)
    raise ValueError(f'cyclic BTF type {ident}')


def signature(types, symbol, declarations=None):
    if declarations is None:
        declarations = set()
    funcs = [t for t in types.values() if t[0] == 'FUNC' and t[1] == symbol]
    if len(funcs) != 1:
        raise ValueError(f'{symbol}: expected one BTF FUNC, found {len(funcs)}')
    proto_id = int(re.search(r'type_id=(\d+)', funcs[0][2])[1])
    kind, _, attrs, params = types[proto_id]
    # The final frame word carries the invocation token; a pair result also
    # reserves frame word 10 for its temporary return buffer.
    if kind != 'FUNC_PROTO':
        raise ValueError(f'{symbol}: unsupported BTF prototype')
    ret = type_name(types, int(re.search(r'ret_type_id=(\d+)', attrs)[1]), declarations)
    args = []
    for _, ident in params:
        name = type_name(types, ident, declarations)
        args.extend(('u64', 'u64') if name == 'struct ebpfos_route_pair64' else (name,))
    if len(args) > (10 if ret == 'struct ebpfos_route_pair64' else 11):
        raise ValueError(f'{symbol}: unsupported BTF prototype')
    return ret, args


def tagged_pointer_args(types, symbol):
    """Expanded argument indexes whose BTF pointer carries a type tag."""
    funcs = [t for t in types.values() if t[0] == 'FUNC' and t[1] == symbol]
    if len(funcs) != 1:
        return set()
    proto = types[int(re.search(r'type_id=(\d+)', funcs[0][2])[1])]
    indexes = set()
    index = 0
    for _, ident in proto[3]:
        tagged = False
        seen = set()
        current = ident
        while current and current not in seen:
            seen.add(current)
            kind, _, attrs, _ = types[current]
            tagged |= kind == 'TYPE_TAG'
            if kind not in ('PTR', 'TYPEDEF', 'CONST', 'VOLATILE',
                            'RESTRICT', 'TYPE_TAG'):
                break
            current = int(re.search(r'type_id=(\d+)', attrs)[1])
        name = type_name(types, ident, set())
        if tagged and '*' in name:
            indexes.add(index)
        index += 2 if name == 'struct ebpfos_route_pair64' else 1
    return indexes


def arg_kfunc(symbol, index):
    digest = hashlib.sha256(symbol.encode()).hexdigest()[:12]
    return f'bpf_ebpfos_function_arg_{digest}_{index}'


def arg_word_kfunc(symbol, index, word):
    return f'{arg_kfunc(symbol, index)}_word{word}'


def result_kfunc(symbol):
    digest = hashlib.sha256(symbol.encode()).hexdigest()[:12]
    return f'bpf_ebpfos_function_result_{digest}'


def writeback_kfunc(symbol, word):
    digest = hashlib.sha256(symbol.encode()).hexdigest()[:12]
    return f'bpf_ebpfos_function_writeback_{digest}_{word}'


def field_kfunc(symbol):
    digest = hashlib.sha256(symbol.encode()).hexdigest()[:12]
    return f'bpf_ebpfos_function_field_{digest}'


def generate(types, symbols, saved_signatures=None, direct_ftrace=False,
             output_contracts=None, identity_contracts=None,
             pointer_refinements=None, field_contracts=None):
    output_contracts = output_contracts or {}
    identity_contracts = identity_contracts or {}
    pointer_refinements = pointer_refinements or {}
    field_contracts = field_contracts or {}
    declarations = set()
    if saved_signatures is None:
        signatures = [signature(types, symbol, declarations) for symbol in symbols]
    else:
        signatures = [saved_signatures[symbol] for symbol in symbols]
        for ret, args in signatures:
            for name in (ret, *args):
                declarations.update(f'struct {match};' for match in
                                    re.findall(r'\bstruct ([A-Za-z_]\w*)', name))
    for refinements in pointer_refinements.values():
        for refined in refinements.values():
            match = re.fullmatch(r'struct ([A-Za-z_]\w*) \*', refined)
            if not match:
                raise ValueError(f'invalid pointer refinement: {refined}')
            declarations.add(f'struct {match[1]};')
    out = [
        '// SPDX-License-Identifier: GPL-2.0-only',
        '/* Generated from this image\'s vmlinux BTF. Do not edit. */',
        '#include <linux/compiler.h>',
        '#include <linux/bpf.h>',
        '#include <linux/btf_ids.h>',
        '#include <linux/ebpfos_function_route.h>',
        '#include <linux/init.h>',
        '#include <linux/module.h>',
        '',
        *sorted(declarations),
        'struct ebpfos_route_pair64 { u64 word0; u64 word1; };',
        '',
    ]
    if direct_ftrace:
        from direct import HEADERS, trampoline, registration
        out += HEADERS
    accessors = []
    word_accessors = []
    pointer_results = []
    identity_results = []
    writebacks = []
    field_writebacks = []
    for number, (symbol, (ret, args)) in enumerate(zip(symbols, signatures)):
        output = output_contracts.get(symbol)
        pair_result = ret == 'struct ebpfos_route_pair64'
        identity = identity_contracts.get(symbol)
        refined = pointer_refinements.get(symbol, {})
        field = field_contracts.get(symbol)
        tagged = tagged_pointer_args(types, symbol) if types is not None else set()
        if ((output and output[0] in tagged) or
                (field and field[0] in tagged) or
                any(int(index) in tagged for index in refined)):
            raise ValueError(f'{symbol}: tagged pointer cannot use a typed access contract')
        if pair_result and (output or identity is not None or field or len(args) > 10):
            raise ValueError(f'{symbol}: pair result cannot share an output contract')
        if field and (output or len(field) != 3 or
                      not 0 <= field[0] < len(args) or '*' not in args[field[0]] or
                      field[1] < 0 or field[2] not in (1, 2, 4, 8)):
            raise ValueError(f'{symbol}: invalid field contract')
        for key, value in refined.items():
            index = int(key)
            typename = value.removeprefix('struct ').removesuffix(' *')
            if (not 0 <= index < len(args) or args[index] != 'void *' or
                    (types is not None and len([t for t in types.values()
                                                if t[0] == 'STRUCT' and
                                                t[1] == typename]) != 1)):
                raise ValueError(f'{symbol}: invalid pointer refinement at {key}')
        if output:
            mode = output[2] if len(output) == 3 else None
            if (len(output) not in (2, 3) or
                    not (isinstance(mode, int) or
                         mode in (None, 'copyin', 'copyin_words')) or
                    '*' in ret or not 0 <= output[0] < len(args) or
                    '*' not in args[output[0]] or
                    output[1] not in (1, 2, 4, 8, 16, 24, 32)):
                raise ValueError(f'{symbol}: invalid output contract')
        copyin = bool(output and len(output) == 3 and
                      output[2] in ('copyin', 'copyin_words'))
        words = bool(output and len(output) == 3 and output[2] == 'copyin_words')
        if output and output[2:] == ['copyin'] and output[1] not in (1, 2, 4, 8):
            raise ValueError(f'{symbol}: invalid scalar copy-in contract')
        if output and not copyin and output[1] not in (8, 16, 24, 32):
            raise ValueError(f'{symbol}: invalid write-only output contract')
        if words and (output[1] not in (16, 24, 32) or
                      args[output[0]] not in ('u64 *', 's64 *')):
            raise ValueError(f'{symbol}: invalid word-array copy-in contract')
        if identity is not None and ('*' not in ret or identity >= len(args) or
                                     args[identity] != 'void *'):
            raise ValueError(f'{symbol}: invalid identity result contract')
        declarations = ', '.join(f'{arg} a{i}' for i, arg in enumerate(args)) or 'void'
        values = ', '.join(f'a{i}' for i in range(len(args)))
        call = f'({values})'
        fnptr = f'{ret} (*)({", ".join(args) or "void"})'
        frame_words = [
            f'(u64)(unsigned long)a{i}' if '*' in arg else f'a{i}'
            for i, arg in enumerate(args)]
        if pair_result:
            frame_words += ['0'] * (10 - len(frame_words))
            frame_words.append('(u64)(unsigned long)&pair_result')
        frame_values = ', '.join(frame_words)
        require_full_output = any('*' in arg for arg in args) or (
            ret != 'void' and ('*' in ret or ret.endswith('64')))
        for index, arg in enumerate(args):
            if words and index == output[0]:
                word_accessors.extend((arg, arg_word_kfunc(symbol, index, word),
                                       number, index, word)
                                      for word in range(output[1] // 8))
            elif '*' in arg and (not output or index != output[0] or copyin):
                accessors.append((refined.get(str(index), arg),
                                  arg_kfunc(symbol, index), number, index))
        if '*' in ret:
            if identity is None:
                pointer_results.append((ret, result_kfunc(symbol), number))
            else:
                identity_results.append((result_kfunc(symbol), number, identity))
        if output:
            writebacks.extend((writeback_kfunc(symbol, word), number, output[0], word)
                              for word in range((output[1] + 7) // 8))
        if pair_result:
            writebacks.extend((writeback_kfunc(symbol, word), number, 10, word)
                              for word in range(2))
        if field:
            field_writebacks.append((field_kfunc(symbol), number))
        if direct_ftrace:
            out += trampoline(number)
        out += [
            f'static struct ebpfos_function_route *route_{number};',
            f'static noinline notrace __aligned(16) {ret} stub_{number}({declarations})',
            '{',
            *(['\tstruct ebpfos_route_pair64 pair_result = {};'] if pair_result else []),
            f'\tu64 args[12] = {{ {frame_values} }};',
            '\tu64 result;',
            (f'\tif (ebpfos_function_route_call_writeback'
             f'(route_{number}, args, 10, 16, &result))' if pair_result else
             f'\tif (ebpfos_function_route_call_{"inout" if copyin else "writeback"}'
             f'(route_{number}, args, {output[0]}, {output[1]}, &result))' if output else
             f'\tif (ebpfos_function_route_call_field(route_{number}, args, '
             f'{field[0]}, {field[1]}, {field[2]}, &result))' if field else
             f'\tif (ebpfos_function_route_call(route_{number}, args, '
             f'{str(require_full_output).lower()}, &result))'),
            ('\t\treturn pair_result;' if pair_result else '\t\treturn;' if ret == 'void' else
             f'\t\treturn ({ret})' + ('(unsigned long)' if '*' in ret else '') + 'result;'),
            (f'\t(({fnptr})ebpfos_function_route_native(route_{number})){call};'
             if ret == 'void' else
             f'\t{ret} native_result = (({fnptr})ebpfos_function_route_native(route_{number})){call};'),
            '\t/* Keep the fallback call site inside this stub for ftrace. */',
            '\tbarrier();',
            ('\treturn;' if ret == 'void' else '\treturn native_result;'),
            '}',
            f'static int __init register_{number}(void)',
            '{',
            (registration(symbol, number) if direct_ftrace else
             f'\treturn ebpfos_function_route_register("{symbol}", stub_{number}, &route_{number});'),
            '}',
            f'late_initcall(register_{number});',
            '',
        ]
    if accessors or word_accessors or pointer_results or identity_results or writebacks or field_writebacks:
        out += ['__bpf_kfunc_start_defs();']
        for arg, name, number, index in accessors:
            out += [
                f'__bpf_kfunc {arg} {name}(u64 token)',
                '{',
                f'\treturn ({arg})ebpfos_function_route_pointer_arg(route_{number}, token, {index});',
                '}',
            ]
        for arg, name, number, index, word in word_accessors:
            out += [
                f'__bpf_kfunc {arg} {name}(u64 token)',
                '{',
                f'\t{arg} base = ebpfos_function_route_pointer_arg(route_{number}, token, {index});',
                f'\treturn base ? base + {word} : NULL;',
                '}',
            ]
        for ret, name, number in pointer_results:
            out += [
                f'__bpf_kfunc void {name}(u64 token, {ret} value__nullable)',
                '{',
                f'\tebpfos_function_route_pointer_result(route_{number}, token, value__nullable);',
                '}',
            ]
        for name, number, index in identity_results:
            out += [
                f'__bpf_kfunc void {name}(u64 token, const void *value__ign)',
                '{',
                f'\tebpfos_function_route_identity_result(route_{number}, token, '
                f'{index}, value__ign);',
                '}',
            ]
        for name, number, index, word in writebacks:
            out += [
                f'__bpf_kfunc void {name}(u64 token, u64 value)',
                '{',
                f'\tebpfos_function_route_writeback_word(route_{number}, token, '
                f'{index}, {word}, value);',
                '}',
            ]
        for name, number in field_writebacks:
            out += [
                f'__bpf_kfunc void {name}(u64 value)',
                '{',
                f'\tebpfos_function_route_field_writeback(route_{number}, value);',
                '}',
            ]
        out += [
            '__bpf_kfunc_end_defs();',
            'BTF_KFUNCS_START(ebpfos_function_arg_ids)',
            *(f'BTF_ID_FLAGS(func, {name}, KF_RET_NULL)' for _, name, _, _ in accessors),
            *(f'BTF_ID_FLAGS(func, {name}, KF_RET_NULL)'
              for _, name, _, _, _ in word_accessors),
            *(f'BTF_ID_FLAGS(func, {name})' for _, name, _ in pointer_results),
            *(f'BTF_ID_FLAGS(func, {name})' for name, _, _ in identity_results),
            *(f'BTF_ID_FLAGS(func, {name})' for name, _, _, _ in writebacks),
            *(f'BTF_ID_FLAGS(func, {name})' for name, _ in field_writebacks),
            'BTF_KFUNCS_END(ebpfos_function_arg_ids)',
            'static int ebpfos_function_arg_filter(const struct bpf_prog *prog, u32 id)',
            '{',
            '\tif (!btf_id_set8_contains(&ebpfos_function_arg_ids, id))',
            '\t\treturn 0;',
            '\treturn !prog || !prog->aux || !prog->aux->ebpfos_component ||',
            '\t       prog->type != BPF_PROG_TYPE_RAW_TRACEPOINT || prog->sleepable;',
            '}',
            'static const struct btf_kfunc_id_set ebpfos_function_arg_set = {',
            '\t.owner = THIS_MODULE,',
            '\t.set = &ebpfos_function_arg_ids,',
            '\t.filter = ebpfos_function_arg_filter,',
            '};',
            'static int __init ebpfos_function_arg_init(void)',
            '{',
            '\treturn register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,',
            '\t\t\t\t\t &ebpfos_function_arg_set);',
            '}',
            'late_initcall(ebpfos_function_arg_init);',
        ]
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path)
    parser.add_argument('--bpftool', type=Path)
    parser.add_argument('--from-manifest', type=Path,
                        help='BTF signatures saved for this matching source image')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--manifest', type=Path,
                        help='write the BTF-derived signatures for the entry linker')
    parser.add_argument('--direct-ftrace', action='store_true',
                        help='emit x86-64 direct-ftrace entry trampolines')
    parser.add_argument('--output-contracts', type=Path,
                        help='write-only output contracts from output_contract.py')
    parser.add_argument('--identity-contracts', type=Path,
                        help='pointer identity results from identity_contract.py')
    parser.add_argument('--pointer-refinements', type=Path,
                        help='source-checked void pointer BTF types')
    parser.add_argument('--field-contracts', type=Path,
                        help='source-checked scalar struct field writebacks')
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    if args.from_manifest:
        types = None
        saved = json.loads(args.from_manifest.read_text())
    else:
        if not args.vmlinux or not args.bpftool:
            parser.error('--vmlinux and --bpftool are required without --from-manifest')
        raw = subprocess.check_output(
            [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'],
            text=True,
        )
        types = parse_btf(raw)
        saved = None
    contracts = json.loads(args.output_contracts.read_text()) if args.output_contracts else {}
    identities = json.loads(args.identity_contracts.read_text()) if args.identity_contracts else {}
    refinements = json.loads(args.pointer_refinements.read_text()) if args.pointer_refinements else {}
    fields = json.loads(args.field_contracts.read_text()) if args.field_contracts else {}
    args.output.write_text(generate(types, args.symbols, saved, args.direct_ftrace,
                                    contracts, identities, refinements, fields))
    if args.manifest:
        signatures = {symbol: (saved[symbol] if saved is not None else
                               signature(types, symbol)) for symbol in args.symbols}
        args.manifest.write_text(json.dumps(signatures, indent=2) + '\n')


if __name__ == '__main__':
    main()
