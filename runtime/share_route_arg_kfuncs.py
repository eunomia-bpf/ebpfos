#!/usr/bin/env python3
"""Share generated route argument kfuncs with the same typed slot.

Each shared kfunc checks the active route and invocation token through the
existing L1 accessor. A route participates only when its BTF-derived return
type and argument slot exactly match the shared kfunc's signature.
"""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re


ARG = re.compile(
    r'__bpf_kfunc (?P<type>[^\n]+?\*)\s+'
    r'(?P<name>bpf_ebpfos_function_arg_[0-9a-f]+_(?P<slot>\d+))'
    r'\(u64 token\)\n\{\n'
    r'\s*return \((?P<cast>[^\n]+?\*)\)'
    r'ebpfos_function_route_pointer_arg\(route_(?P<route>\d+), '
    r'token, (?P<index>\d+)\);\n\}\n')
IDS = re.compile(
    r'^BTF_ID_FLAGS\(func, '
    r'(?P<name>bpf_ebpfos_function_arg_[0-9a-f]+_\d+), KF_RET_NULL\)\n',
    re.M)


def share(source):
    groups = defaultdict(list)
    names = {}
    shared_types = {}

    def remove_definition(match):
        pointer_type = match['type'].strip()
        slot = int(match['slot'])
        if (match['cast'].strip() != pointer_type or
                int(match['index']) != slot):
            raise ValueError(f"{match['name']}: generated type or slot changed")
        key = (pointer_type, slot)
        groups[key].append(int(match['route']))
        digest = hashlib.sha256(f'{pointer_type}:{slot}'.encode()).hexdigest()[:12]
        shared_name = f'bpf_ebpfos_function_arg_shared_{digest}_{slot}'
        if shared_name in shared_types and shared_types[shared_name] != key:
            raise ValueError(f'generated accessor name collision: {shared_name}')
        if match['name'] in names:
            raise ValueError(f"duplicate generated accessor: {match['name']}")
        shared_types[shared_name] = key
        names[match['name']] = shared_name
        return ''

    result = ARG.sub(remove_definition, source)
    if not names:
        raise ValueError('no generated typed argument accessors found')
    removed_ids = set()

    def remove_id(match):
        name = match['name']
        if name in names:
            removed_ids.add(name)
            return ''
        return match[0]

    result = IDS.sub(remove_id, result)
    if removed_ids != names.keys():
        raise ValueError('generated accessor definitions and BTF IDs disagree')

    definitions, ids = [], []
    for (pointer_type, slot), routes in sorted(groups.items()):
        if len(routes) != len(set(routes)):
            raise ValueError(f'duplicate route for {pointer_type} slot {slot}')
        digest = hashlib.sha256(f'{pointer_type}:{slot}'.encode()).hexdigest()[:12]
        name = f'bpf_ebpfos_function_arg_shared_{digest}_{slot}'
        body = [f'__bpf_kfunc {pointer_type} {name}(u64 token)', '{',
                '\tvoid *value;']
        for route in sorted(routes):
            body.extend([
                f'\tvalue = ebpfos_function_route_pointer_arg(route_{route}, '
                f'token, {slot});',
                '\tif (value)',
                f'\t\treturn ({pointer_type})value;',
            ])
        body.extend(['\treturn NULL;', '}', ''])
        definitions.extend(body)
        ids.append(f'BTF_ID_FLAGS(func, {name}, KF_RET_NULL)')
    end_defs = '__bpf_kfunc_end_defs();'
    start_ids = 'BTF_KFUNCS_START(ebpfos_function_arg_ids)'
    if result.count(end_defs) != 1 or result.count(start_ids) != 1:
        raise ValueError('generated kfunc section markers changed')
    result = result.replace(end_defs, '\n'.join(definitions) + end_defs)
    result = result.replace(start_ids, start_ids + '\n' + '\n'.join(ids))
    return result, names, len(groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mapping', type=Path, required=True)
    args = parser.parse_args()
    result, names, count = share(args.generated.read_text())
    args.output.write_text(result)
    args.mapping.write_text(json.dumps(names, indent=2, sort_keys=True) + '\n')
    print(f'argument_kfuncs={len(names)}->{count}')


if __name__ == '__main__':
    main()
