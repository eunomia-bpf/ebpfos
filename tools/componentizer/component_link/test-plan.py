#!/usr/bin/env python3
"""Compiled-export/type-version controls for the C++ linker; host diagnostics."""
import argparse
import copy
import gzip
import json
from pathlib import Path
import subprocess
import tempfile


def interface(symbol):
    return {"symbol": symbol, "btf": [{"prototype": '["fn","long",["long"]]',
                                     "type_versions": {"object": "v1"}}]}


def component(ident, symbol, imports=()):
    return {"id": ident, "member_functions": [symbol],
            "imports": [interface(name) for name in imports],
            "exports": [interface(symbol)], "read_type_versions": {"object": "v1"},
            "write_type_versions": {"object": "v1"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = {"components": [component('a', 'root', ('foo', 'outside')),
                               component('b', 'foo', ('bar',)),
                               component('c', 'bar', ('foo',))]}
    logs = []
    with tempfile.TemporaryDirectory(prefix='component-plan-') as directory:
        work = Path(directory)

        def resolve(value, compressed=False):
            source = work / ('manifest.json.gz' if compressed else 'manifest.json')
            data = json.dumps(value).encode()
            source.write_bytes(gzip.compress(data) if compressed else data)
            plan = work / 'plan.json'
            command = [str(args.linker.resolve()), '--manifest', str(source), '--plan-out', str(plan)]
            result = subprocess.run(command, text=True, capture_output=True)
            logs.append('COMMAND ' + ' '.join(command) + '\n' + result.stdout + result.stderr)
            (args.out / 'commands.log').write_text('\n'.join(logs))
            assert result.returncode == 0, logs[-1]
            return json.loads(plan.read_text())

        actual = resolve(manifest)
        assert actual == resolve(manifest, compressed=True)
        assert len(actual['bindings']) == 3
        assert actual['refused_bindings'] == [
            {'importer': 'a', 'symbol': 'outside', 'reason': 'missing or ambiguous compiled export'}]
        assert actual['dependency_order'] == [
            {'components': ['b', 'c'], 'publish_together': True},
            {'components': ['a'], 'publish_together': False}]
        for kind in ('prototype', 'interface-version', 'shared-version', 'ambiguous-export'):
            bad = copy.deepcopy(manifest)
            if kind == 'prototype':
                bad['components'][1]['exports'][0]['btf'][0]['prototype'] = 'different'
            elif kind == 'interface-version':
                bad['components'][1]['exports'][0]['btf'][0]['type_versions']['object'] = 'v2'
            elif kind == 'shared-version':
                bad['components'][1]['read_type_versions']['object'] = 'v2'
            else:
                bad['components'].append(component('d', 'foo'))
            refused = resolve(bad)['refused_bindings']
            assert any(row['importer'] == 'a' and row['symbol'] == 'foo' for row in refused), (kind, refused)
        (args.out / 'plan.json').write_text(json.dumps(actual, indent=2) + '\n')
    print('COMPONENT_PLAN_HOST_PASS compiled exports, missing/ambiguous refusal, SCCs and type versions; KVM unmeasured')


if __name__ == '__main__':
    main()
