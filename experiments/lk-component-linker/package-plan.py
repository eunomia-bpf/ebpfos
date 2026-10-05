#!/usr/bin/env python3
"""Resolve selected package imports by symbol, BTF prototype and M3 versions."""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from member_abi import verify_member

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("lk_plan", ROOT / "tools/componentizer/component_link/plan.py")
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)


def plan(paths):
    components, owners, entries = {}, {}, {}
    for i, path in enumerate(paths):
        names = [r['symbol'] for r in csv.DictReader((path / 'entries.tsv').open(), delimiter='\t')]
        for name in names:
            if name in owners:
                raise ValueError(f"duplicate selected export: {name}")
            owners[name] = str(i)
        entries[str(i)] = names
        contract = path / 'interfaces.json'
        components[str(i)] = {"id": str(i), **(json.loads(contract.read_text())
                                              if contract.exists() else {"exports": [], "imports": []})}
        m3 = path / 'component-contract.json'
        if m3.exists():
            candidate = json.loads(m3.read_text())
            for key in ('read_type_versions', 'write_type_versions'):
                components[str(i)][key] = candidate[key]
    dependencies = {ident: set() for ident in components}
    bindings = []
    for ident, component in components.items():
        for item in component['imports']:
            exporter = owners.get(item['symbol'])
            if exporter is None:
                raise ValueError(f"unbound selected component import: {item['symbol']}")
            if exporter == ident:
                raise ValueError(f"component import is a local member: {item['symbol']}")
            bindings.append(planner.binding(component, item, components[exporter]))
            dependencies[ident].add(exporter)
    groups = planner.load_order(dependencies)
    return {"bindings": bindings, "dependency_order": groups,
            "load_order": [int(ident) for group in groups for ident in group['components']],
            "cycle_stubs": "stable native L1 entry stubs precede publication; load every object before binding export handles",
            "replacement": "rebind exporter handle; importer programs remain loaded"}


def verify_image(paths, image_btf, bpftool):
    """Check actual importer ELF and loading-image BTF, including bool encoding.

    Typedef aliases are transparent for function ABI. Layout hashes retain M3's
    exact spelling and fields; checking the image catches stale native layouts.
    """
    bridge_spec = importlib.util.spec_from_file_location(
        'lk_bridges', ROOT / 'experiments/lk-component-linker/import-bridges.py')
    bridges = importlib.util.module_from_spec(bridge_spec)
    bridge_spec.loader.exec_module(bridges)
    discovery_spec = importlib.util.spec_from_file_location(
        'lk_discovery', ROOT / 'tools/componentizer/discovery/generate.py')
    discovery = importlib.util.module_from_spec(discovery_spec)
    discovery_spec.loader.exec_module(discovery)

    def raw(path):
        return bridges.parse_btf(subprocess.check_output(
            [str(bpftool), 'btf', 'dump', 'file', str(path), 'format', 'raw'], text=True))

    native = raw(image_btf)
    _, image_functions, _ = discovery.load_btf(bpftool, image_btf)
    for path in paths:
        contract = path / 'interfaces.json'
        if not contract.exists():
            continue
        interfaces = json.loads(contract.read_text())
        imports = interfaces['imports']
        local = raw(path / 'component.o')
        for exported in interfaces.get('members', interfaces['exports']):
            symbol = exported['symbol']
            verify_member(bridges, local, native, symbol,
                          interfaces.get('member_lowerings', {}).get(symbol))
            if (planner.interface_versions(image_functions[symbol]) !=
                    planner.interface_versions(exported['btf'])):
                raise ValueError(f'{symbol}: actual export/image interface type version mismatch')
        for item in imports:
            symbol, bridge = item['symbol'], item['bridge']
            expected = bridges.function_type(native, symbol)
            if (bridges.function_type(native, bridge) != expected or
                    bridges.function_type(local, bridge) != expected):
                raise ValueError(f'{symbol}: actual importer/image BTF function type mismatch')
            versions = planner.interface_versions(item['btf'])
            # ELF BTF deliberately contains forward declarations and flavored
            # helper types. It cannot reproduce a full native layout hash.
            # The source contract carries M3's full versions; compare those
            # against the loading image, and the ELF's actual function ABI above.
            if planner.interface_versions(image_functions[bridge]) != versions:
                raise ValueError(f'{symbol}: actual image interface type version mismatch')
