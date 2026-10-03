#!/usr/bin/env python3
"""Recognize complete, write-only struct outputs for a routed source function.

This deliberately accepts only a single pointer argument and a final block
that writes every 64-bit word before its sole return. Other effects continue
to use the native fallback.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature


def contract(ir, symbol, btf):
    ret, args = signature(btf, symbol)
    pointers = [i for i, arg in enumerate(args) if '*' in arg]
    if '*' in ret or len(pointers) != 1:
        return None
    index = pointers[0]
    match = re.search(rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not match:
        return None
    params = [part.strip() for part in match[1].split(',')]
    if len(params) != len(args) or not re.search(r'\bnocapture\b', params[index]) or not re.search(r'\bwriteonly\b', params[index]):
        return None
    name = re.search(r'%[\w.$-]+$', params[index])
    typename = re.fullmatch(r'struct (\w+) \*', args[index])
    scalar = args[index] in ('u64 *', 's64 *')
    if not name or not (typename or scalar):
        return None
    structs = [t for t in btf.values() if t[0] == 'STRUCT' and t[1] == typename[1]] if typename else []
    if typename and len(structs) != 1:
        return None
    size = int(re.search(r'size=(\d+)', structs[0][2])[1]) if typename else 8
    if not 8 <= size <= 32 or size % 8:
        return None
    body = ir[match.end():]
    body = body[:re.search(r'(?m)^}\s*$', body).start()]
    if len(re.findall(r'\bret\s+(?:void|i\d+\s+[^\n,]+)', body)) != 1:
        return None
    return_at = body.rfind('ret ')
    last = body[:return_at].split('\n\n')[-1]
    # LLVM labels are line based; use the block containing the sole return.
    labels = [label for label in re.finditer(r'(?m)^[\w.$-]+:\s', body)
              if label.start() < return_at]
    if labels:
        last = body[labels[-1].end():return_at]
    members = structs[0][3] if typename else []
    offsets = {name[0]: 0}
    if typename:
        for ptr, base, field in re.findall(
                rf'(?m)^\s*(%[\w.$-]+) = getelementptr inbounds '
                rf'%struct\.{re.escape(typename[1])}, ptr (%[\w.$-]+), i64 0, i32 (\d+)',
                last):
            if base == name[0]:
                field = int(field)
                if field >= len(members) or len(members[field]) != 3 or members[field][2] % 8:
                    return None
                offsets[ptr] = members[field][2] // 8
    stores = set()
    for dest in re.findall(r'(?m)^\s*store i64 [^\n]*?, ptr (%[\w.$-]+)(?:,|\s*$)', last):
        if dest in offsets:
            stores.add(offsets[dest])
    if stores != set(range(0, size, 8)):
        if not scalar or size != 8 or not labels:
            return None
        if re.search(r'\b(?:switch|indirectbr|invoke|callbr)\b', body):
            return None
        target = body[labels[-1].start():].split(':', 1)[0]
        blocks = re.split(r'(?m)^([\w.$-]+):[^\n]*\n', body)
        predecessors = []
        for label, block in zip(blocks[1::2], blocks[2::2]):
            if re.search(rf'\b(?:br|switch)\b[^\n]*\blabel %{re.escape(target)}\b', block):
                predecessors.append(block)
        if not predecessors or any(
                not re.search(rf'(?m)^\s*br label %{re.escape(target)}\b', block) or
                not re.search(rf'(?m)^\s*store i64 [^\n]*?, ptr {re.escape(name[0])}(?:,|\s*$)', block)
                for block in predecessors):
            return None
    # An entry bound leaves loop-heavy out-of-range calls on the native path.
    # The source loops stay intact and still pass the stock verifier or fail.
    steps = set(int(value) for value in re.findall(r'\badd i64 [^\n]*?, (-\d{4,})\b', body))
    positives = set(int(value) for value in re.findall(r'\badd i64 [^\n]*?, (\d{4,})\b', body))
    paired = sorted(-step for step in steps if -step in positives)
    return [index, size, 4 * paired[0]] if paired else [index, size]


def scalar_inout_contract(ir, symbol, btf):
    """Stage a directly accessed scalar argument; other pointer args may be read."""
    ret, args = signature(btf, symbol)
    if '*' in ret:
        return None
    match = re.search(rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not match:
        return None
    params = [part.strip() for part in match[1].split(',')]
    if len(params) != len(args):
        return None
    body = ir[match.end():]
    end = re.search(r'(?m)^}\s*$', body)
    if not end:
        return None
    body = '\n'.join(line for line in body[:end.start()].splitlines()
                     if '@llvm.dbg.' not in line)
    # Retrying natively after a changed input is safe only for a source body
    # without other stores or external effects.
    if (re.search(r'\b(?:call|invoke|callbr|atomicrmw|cmpxchg)\b', body) or
            len(re.findall(r'(?m)^\s*store\b', body)) != 1):
        return None
    for index, (arg, param) in enumerate(zip(args, params)):
        scalar = re.fullmatch(r'[us](8|16|32|64) \*', arg)
        name = re.search(r'%[\w.$-]+$', param)
        if not scalar or not name or 'nocapture' not in param:
            continue
        width = int(scalar[1])
        variable = re.escape(name[0]) + r'(?![\w.$-])'
        reads = re.findall(rf'(?m)^\s*%[\w.$-]+ = load i{width}, ptr {variable}(?:,|\s*$)', body)
        writes = re.findall(rf'(?m)^\s*store i{width} [^\n]*?, ptr {variable}(?:,|\s*$)', body)
        uses = re.findall(variable, body)
        if reads and len(writes) == 1 and len(uses) == len(reads) + len(writes):
            return [index, width // 8, 'copyin']
    return None


def word_array_inout_contract(ir, symbol, btf):
    """Copy a fixed 2..4-word array that the source reads and writes directly."""
    ret, args = signature(btf, symbol)
    if '*' in ret:
        return None
    match = re.search(rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not match:
        return None
    params = [part.strip() for part in match[1].split(',')]
    if len(params) != len(args):
        return None
    body = ir[match.end():]
    end = re.search(r'(?m)^}\s*$', body)
    if not end:
        return None
    lines = [line for line in body[:end.start()].splitlines()
             if '@llvm.dbg.' not in line]
    body = '\n'.join(lines)
    if re.search(r'\b(?:invoke|callbr|atomicrmw|cmpxchg|fence)\b', body):
        return None
    for line in lines:
        if re.search(r'\bcall\b', line) and not re.search(
                r'@llvm\.(?:fshl|fshr)\.i(?:8|16|32|64)\(', line):
            return None
    for index, (arg, param) in enumerate(zip(args, params)):
        if arg not in ('u64 *', 's64 *') or 'nocapture' not in param:
            continue
        if any('*' in other for other in args[:index] + args[index + 1:]):
            continue
        name = re.search(r'%[\w.$-]+$', param)
        if not name:
            continue
        offsets = {name[0]: 0}
        for line in lines:
            gep = re.match(r'\s*(%[\w.$-]+) = getelementptr(?: inbounds)? '
                           r'i64, ptr (%[\w.$-]+), i64 (\d+)(?:,|\s*$)', line)
            if gep and gep[2] == name[0] and int(gep[3]) < 4:
                offsets[gep[1]] = int(gep[3])
        reads, writes = set(), set()
        valid = True
        for line in lines:
            for pointer, word in offsets.items():
                use = re.escape(pointer) + r'(?![\w.$-])'
                without_definition = re.sub(r'^\s*' + use + r'\s*=\s*', '', line)
                if not re.search(use, without_definition):
                    continue
                if re.match(r'\s*%[\w.$-]+ = load i64, ptr ' + use + r'(?:,|\s*$)', line):
                    reads.add(word)
                elif re.match(r'\s*store i64 [^\n,]+, ptr ' + use + r'(?:,|\s*$)', line):
                    writes.add(word)
                elif re.match(r'\s*%[\w.$-]+ = getelementptr(?: inbounds)? '
                              r'i64, ptr ' + use + r', i64 [0-3](?:,|\s*$)', line):
                    pass
                else:
                    valid = False
            if re.match(r'\s*store\b', line):
                store = re.match(r'\s*store i64 [^\n,]+, ptr (%[\w.$-]+)(?:,|\s*$)', line)
                if not store or store[1] not in offsets:
                    valid = False
        size = max(offsets.values()) + 1
        if valid and 2 <= size <= 4 and reads == writes == set(range(size)):
            return [index, size * 8, 'copyin_words']
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--ir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    btf = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'], text=True))
    ir = subprocess.check_output(['llvm-dis', '-o', '-', str(args.ir)], text=True)
    found = {name: value for name in args.symbols
             if (value := contract(ir, name, btf) or
                 scalar_inout_contract(ir, name, btf) or
                 word_array_inout_contract(ir, name, btf))}
    args.output.write_text(json.dumps(found, indent=2) + '\n')


if __name__ == '__main__':
    main()
