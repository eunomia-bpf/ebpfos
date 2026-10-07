#!/usr/bin/env python3
"""Orchestrate and report a read-only LLVM indirect-target census."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import shlex
import subprocess
import tarfile
from canonical import digest, selection

ROOT = Path(__file__).resolve().parents[2]


def target_graph(census, targets):
    """Add every proven alternative; a partially known site stays open."""
    graph = {r['function']: dict(r) for r in census['call_graph']}
    records = {r['function']: r for r in targets['functions']}
    if graph.keys() != records.keys():
        raise ValueError('target and original censuses have different function inventories')
    for name, node in graph.items():
        sites = records[name]['sites']
        if len(sites) != node['indirect_sites']:
            raise ValueError(f'indirect site inventory changed: {name}')
        edges = set(node['callees'])
        for site in sites:
            if site['resolved']:
                if not site['targets'] or site['unknown_reasons']:
                    raise ValueError(f'incomplete resolved site: {name}')
                edges.update(site['targets'])
            elif site['targets']:
                raise ValueError(f'partial target set presented as complete: {name}')
        node['callees'] = sorted(edges)
        node['indirect_sites'] = sum(not s['resolved'] for s in sites)
    return graph


def summary(census, targets):
    graph = target_graph(census, targets)
    resolved = [(r['function'], s) for r in targets['functions'] for s in r['sites'] if s['resolved']]
    unresolved = [(r['function'], s) for r in targets['functions'] for s in r['sites'] if not s['resolved']]
    original = {r['function']: r for r in census['call_graph']}
    def closed_names(nodes):
        parents = defaultdict(set)
        open_names = {n for n, r in nodes.items() if r['declaration'] or
                      r['indirect_sites'] or r['assembly_sites']}
        for caller, record in nodes.items():
            for callee in record['callees']:
                parents[callee].add(caller)
                if callee not in nodes:
                    open_names.add(callee)
        work = list(open_names)
        while work:
            for caller in parents[work.pop()]:
                if caller not in open_names:
                    open_names.add(caller); work.append(caller)
        return nodes.keys() - open_names
    newly_closed = sorted(set(census['image_functions']) &
                          (closed_names(graph) - closed_names(original)))
    return {'resolved_sites': len(resolved), 'resolved_functions': len({n for n, _ in resolved}),
            'unresolved_sites': len(unresolved), 'unresolved_functions': len({n for n, _ in unresolved}),
            'resolved_forms': dict(Counter(f for _, s in resolved for f in s['forms'])),
            'unknown_reasons': dict(Counter(f for _, s in unresolved for f in s['unknown_reasons'])),
            'newly_structurally_closed': newly_closed,
            'resolved': [{'function': n, **s} for n, s in resolved]}


def run_targets(raw, manifest):
    build = ROOT/'.build/m2-idiom-census'; build.mkdir(parents=True, exist_ok=True)
    plugin = build/'call-targets.so'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core', 'analysis', 'passes'], text=True))
    commands = [['clang++-18', '-fPIC', '-shared', str(ROOT/'tools/componentizer/idioms/call_targets.cpp'),
                 '-o', str(plugin), *flags, '-Wl,-z,defs'],
                ['opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-call-target-census',
                 '-disable-output', manifest['ir']]]
    (raw/'call-targets-commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    for command, label in zip(commands, ['build', 'pass']):
        with (raw/f'call-targets-{label}.log').open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT,
                           env={**os.environ, 'EBPFOS_CALL_TARGETS_OUT': str(raw/'call-targets.json')})


def markdown(measured, manifest, raw):
    lines = ['# Read-only indirect-call target census', '',
        f"Source: `{manifest['cohort']}`, LLVM18.1.3 original linked IR. Raw: `results/{raw.name}.tar.gz`.", '',
        f"**{measured['resolved_sites']} formerly indirect sites in {measured['resolved_functions']} functions have complete statically known target sets.** {measured['unresolved_sites']} sites in {measured['unresolved_functions']} functions remain unresolved. {len(measured['newly_structurally_closed'])} configured-image roots gain a structurally closed graph (all known target alternatives, no unavailable body, unresolved target or inline assembly); none are inferred compiled or admitted.", '',
        'This C++ LLVM pass only measures. It does not generate dispatch, change instructions, classify a direct BPF call, bind native code, or prove call context/ABI/admission. Target sets contain **all** PHI/select alternatives; cyclic, partial, null/undefined, signature-mismatched and unknown inputs stay open. Loads resolve only from an immutable definitive initializer at a constant address/offset, through LLVM constant folding; atomic/volatile loads and mutable/interposable/externally initialized globals stay open. Analysis limits leave large flows unresolved. Mutable ops tables and runtime callback registrations are not inferred from initializers.', '',
        'The existing headline and conditional idiom coverage use the original conservative graph. This supplementary known-target graph expands candidate dependencies without assigning an unknown callee an empty idiom set or promoting a statically known target to a verified program. Every newly exposed callee still needs its own idiom census and same-program admission. Neither the conservative callback envelope nor this expansion is an exact dynamic closure.', '',
        '## Complete target-set sites', '',
        '| Function | IR instruction ordinal | Forms | Every possible target |',
        '| --- | ---: | --- | --- |']
    for site in measured['resolved']:
        lines.append(f"| `{site['function']}` | {site['instruction']} | {', '.join(site['forms'])} | {', '.join(site['targets'])} |")
    lines += ['', '## Remaining unknowns', '',
              'Reasons overlap when a merged value has several unknown alternatives.', '',
              '| Reason | Sites |', '| --- | ---: |']
    lines.extend(f'| {reason} | {count} |' for reason, count in
                 sorted(measured['unknown_reasons'].items(), key=lambda x: (-x[1], x[0])))
    lines += ['', '## Newly structurally closed configured roots', '',
              ', '.join(f'`{n}`' for n in measured['newly_structurally_closed']) or 'None.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--census-archive', type=Path, default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    parser.add_argument('--reuse-targets', action='store_true')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    if digest(Path(manifest['ir'])) != manifest['ir_sha256']:
        raise SystemExit('matching linked IR changed')
    if not args.reuse_targets:
        run_targets(raw, manifest)
    with tarfile.open(args.census_archive) as archive:
        member = next(m for m in archive.getmembers() if m.name.endswith('/census.json'))
        census = json.load(archive.extractfile(member))
    measured = summary(census, json.loads((raw/'call-targets.json').read_text()))
    (raw/'call-targets-summary.json').write_text(json.dumps(measured, indent=2)+'\n')
    (raw/'canonical.json').write_text(json.dumps(manifest, indent=2)+'\n')
    report = markdown(measured, manifest, raw)
    (raw/'CALL-TARGETS.md').write_text(report)
    if args.publish:
        Path(__file__).with_name('CALL-TARGETS.md').write_text(report)
    print(json.dumps({k:v for k,v in measured.items() if k not in ['resolved', 'newly_structurally_closed']}))


if __name__ == '__main__':
    main()
