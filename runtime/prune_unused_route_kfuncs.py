#!/usr/bin/env python3
"""Keep only generated route kfuncs referenced by the selected BPF objects.

This trims the generated kernel-side registration table. It does not change
any provider bytecode or verifier rule.
"""

import argparse
from pathlib import Path
import re
import subprocess


KFUNC = re.compile(r'\b(bpf_ebpfos_function_\w+)\(')
BTF_ID = re.compile(r'^BTF_ID_FLAGS\(func, (bpf_ebpfos_function_\w+)')


def referenced(objects):
    output = subprocess.check_output(
        ['llvm-nm', '--undefined-only', *map(str, objects)], text=True)
    return set(re.findall(r'\bU\s+(bpf_ebpfos_function_\w+)', output))


def prune(source, used):
    lines = source.splitlines(keepends=True)
    registered = {match[1] for line in lines
                  if (match := BTF_ID.match(line))}
    missing = used - registered - {'bpf_ebpfos_function_output'}
    if missing:
        raise ValueError(f'object uses unregistered route kfuncs: {sorted(missing)}')
    output = []
    index = 0
    defined = set()
    removed_definitions = set()
    removed_ids = set()
    while index < len(lines):
        line = lines[index]
        if line.startswith('__bpf_kfunc '):
            match = KFUNC.search(line)
            if not match:
                raise ValueError(f'generated kfunc has no name: {line.strip()}')
            name = match[1]
            if name in defined:
                raise ValueError(f'duplicate generated kfunc: {name}')
            defined.add(name)
            start = index
            depth = 0
            opened = False
            while index < len(lines):
                depth += lines[index].count('{') - lines[index].count('}')
                opened |= '{' in lines[index]
                index += 1
                if opened and depth == 0:
                    break
            else:
                raise ValueError(f'unterminated generated kfunc: {name}')
            if name in used:
                output.extend(lines[start:index])
            else:
                removed_definitions.add(name)
            continue
        match = BTF_ID.match(line)
        if match and match[1] not in used:
            removed_ids.add(match[1])
        else:
            output.append(line)
        index += 1
    if defined != registered or removed_definitions != removed_ids:
        raise ValueError('generated definitions and registration table disagree')
    return ''.join(output), len(registered), len(registered - removed_ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', type=Path, required=True)
    parser.add_argument('--objects', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    objects = sorted(args.objects.glob('*.o'))
    if not objects:
        parser.error('no selected BPF objects')
    result, before, after = prune(args.generated.read_text(), referenced(objects))
    args.output.write_text(result)
    print(f'objects={len(objects)} kfuncs={before}->{after}')


if __name__ == '__main__':
    main()
