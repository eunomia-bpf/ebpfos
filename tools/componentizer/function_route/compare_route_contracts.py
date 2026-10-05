#!/usr/bin/env python3
"""Test-only comparison against removed generators extracted from git.

No oracle is imported on the product path. The LLVM pass report is generated
independently from binary IR/BTF; textual IR is consumed only by this legacy
regression oracle, as allowed for tests.
"""
import argparse
from collections import Counter
import importlib
import json
from pathlib import Path
import re
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('oracle', 'ir', 'btf', 'bpftool', 'report', 'output'):
        parser.add_argument('--' + arg, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.oracle.resolve()))
    generate = importlib.import_module('generate')
    output = importlib.import_module('output_contract')
    identity = importlib.import_module('identity_contract')
    field = importlib.import_module('field_contract')
    refinement = importlib.import_module('pointer_refinement')
    types = generate.parse_btf(subprocess.check_output([args.bpftool, 'btf', 'dump', 'file', args.btf,
                                                       'format', 'raw'], text=True))
    report = json.loads(args.report.read_text())
    # Stream LLVM's diagnostic text rather than retaining the whole module.
    process = subprocess.Popen(['llvm-dis', args.ir, '-o', '-'], stdout=subprocess.PIPE, text=True)
    bodies, lines, name = {}, [], None
    for line in process.stdout:
        if name is None and line.startswith('define '):
            match = re.search(r'@([^ (]+)\(', line)
            if match and match[1] in report:
                name, lines = match[1], [line]
        elif name is not None:
            lines.append(line)
            if line.startswith('}'):
                bodies[name], name = ''.join(lines), None
    if process.wait():
        raise RuntimeError('llvm-dis failed')
    def enum_correction(old, new, ident):
        if old == new:
            return True
        seen = set()
        while ident and ident not in seen:
            seen.add(ident)
            kind, _, attrs, _ = types[ident]
            if kind in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT'):
                ident = int(re.search(r'type_id=(\d+)', attrs)[1])
            elif kind == 'PTR' and old.endswith(' *') and new.endswith(' *'):
                return enum_correction(old[:-2], new[:-2], int(re.search(r'type_id=(\d+)', attrs)[1]))
            else:
                return kind in ('ENUM', 'ENUM64') and 'encoding=UNSIGNED' in attrs and old.startswith('s') and new == 'u' + old[1:]
        return False

    mismatches, corrections, counts = [], [], Counter()
    for symbol, found in report.items():
        if 'error' in found:
            try:
                generate.signature(types, symbol)
            except ValueError:
                counts['matching_signature_failure'] += 1
                continue
            mismatches.append({'function': symbol, 'field': 'signature', 'compiler': found})
            continue
        body = bodies[symbol]
        ret, params = generate.signature(types, symbol)
        out = output.contract(body, symbol, types) or output.scalar_inout_contract(body, symbol, types) or output.word_array_inout_contract(body, symbol, types)
        expected = {'signature': [ret, params], 'output': out,
                    'identity': identity.contract(body, symbol, types),
                    'field': None if out else field.contract(body, symbol, types),
                    'refinements': refinement.refinements(body, symbol, types),
                    'tagged': sorted(generate.tagged_pointer_args(types, symbol))}
        for key, value in expected.items():
            if key == 'signature' and found[key] != value:
                func = next(t for t in types.values() if t[0] == 'FUNC' and t[1] == symbol)
                proto = types[int(re.search(r'type_id=(\d+)', func[2])[1])]
                ret_id = int(re.search(r'ret_type_id=(\d+)', proto[2])[1])
                if (len(params) == len(proto[3]) and
                        enum_correction(ret, found[key][0], ret_id) and
                        all(enum_correction(old, new, ident) for old, new, (_, ident) in
                            zip(params, found[key][1], proto[3]))):
                    corrections.append({'function': symbol, 'compiler': found[key], 'oracle': value,
                        'reason': "legacy 'SIGNED' substring also matched 'UNSIGNED'; binary BTF preserves unsigned enums"})
                    counts['corrected_unsigned_enum_signature'] += 1
                    continue
            if found[key] != value:
                mismatches.append({'function': symbol, 'field': key,
                                   'compiler': found[key], 'oracle': value})
            else:
                counts['equal_' + key] += 1
            if value is not None and value != {} and key not in ('signature', 'tagged'):
                counts['recognized_' + key] += 1
    summary = {'cohort': len(report), 'counts': dict(counts), 'mismatches': mismatches, 'enum_sign_corrections': corrections}
    args.output.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'cohort': len(report), 'counts': dict(counts), 'mismatches': len(mismatches)}))
    return bool(mismatches)


if __name__ == '__main__':
    raise SystemExit(main())
