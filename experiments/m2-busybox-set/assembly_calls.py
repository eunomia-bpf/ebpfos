#!/usr/bin/env python3
"""Orchestrate/report MC dependency measurements; never produce kernel code."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
from canonical import digest, selection

ROOT = Path(__file__).resolve().parents[2]


def named_dependencies(site):
    return sorted({t['symbol'] for key in ['calls', 'branches'] for t in site[key]
                   if t['symbol'] and not t['local_label'] and not t['temporary_symbol']})


def assembly_graph(graph, measured):
    """Keep all assembly obligations open; add observed named transfers only."""
    nodes = {name:dict(node) for name,node in graph.items()}
    sites = Counter(s['function'] for s in measured['inline_sites'])
    for name, count in sites.items():
        if name not in nodes or nodes[name]['assembly_sites']!=count:
            raise ValueError(f'original assembly-site inventory differs: {name}')
    if any(node['assembly_sites']!=sites[name] for name,node in nodes.items()):
        raise ValueError('assembly census omitted original sites')
    for site in measured['inline_sites']:
        node = nodes[site['function']]
        node['callees'] = sorted(set(node['callees']) | set(named_dependencies(site)))
    return nodes


def run_assembly(raw, manifest):
    build = ROOT/'.build/m2-idiom-census'; build.mkdir(parents=True, exist_ok=True)
    tool = build/'assembly-calls'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader', 'mc', 'mcparser'], text=True))
    commands = [['clang++-18', '-O2', str(ROOT/'tools/componentizer/idioms/assembly_calls.cpp'), *flags, '-o', str(tool)],
                [str(tool), manifest['ir'], str(raw/'assembly-calls.json')]]
    (raw/'assembly-calls-commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    for command, label in zip(commands, ['build','census']):
        with (raw/f'assembly-calls-{label}.log').open('w') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)


def summarize(measured, graph):
    assembly_graph(graph,measured)
    sites = measured['inline_sites']
    kinds = Counter(t['kind'] for s in sites for k in ['calls','branches'] for t in s[k])
    named = [s for s in sites if named_dependencies(s)]
    targets = sorted({n for s in named for n in named_dependencies(s)})
    callers = {n:sorted({s['function'] for s in named if n in named_dependencies(s)}) for n in targets}
    status = lambda n: 'no_ir_symbol' if n not in graph else 'declaration_only' if graph[n]['declaration'] else 'ir_body'
    return {'inline_sites':len(sites), 'inline_functions':len({s['function'] for s in sites}),
        'mc_parse_failed_sites':sum(s['mc_parse_failed'] for s in sites),
        'unexpanded_template_sites':sum(s['unexpanded_template'] for s in sites),
        'data_emission_sites':sum(bool(s['data_emissions']) for s in sites),
        'transfer_kinds':dict(kinds), 'named_dependency_sites':len(named),
        'named_dependency_functions':len({s['function'] for s in named}),
        'unique_named_dependencies':len(targets),
        'target_status':dict(Counter(status(n) for n in targets)),
        'targets':[{'symbol':n,'status':status(n),'callers':callers[n]} for n in targets],
        'named_sites':[{'function':s['function'],'instruction':s['instruction'],
            'mc_parse_failed':s['mc_parse_failed'],'unexpanded_template':s['unexpanded_template'],
            'dependencies':named_dependencies(s),'calls':s['calls'],'branches':s['branches']} for s in named],
        'module_assembly':measured['module_assembly']}


def markdown(summary, manifest, raw):
    lines = ['# Assembly control-transfer dependency census', '',
        f"Original LLVM18.1.3 linked IR: `{manifest['cohort']}`; raw `results/{raw.name}.tar.gz`.", '',
        f"**{summary['named_dependency_sites']} inline sites in {summary['named_dependency_functions']} functions expose {summary['unique_named_dependencies']} named control-transfer dependencies.** These are additional static obligations, not admitted calls or exact dynamic closures.", '',
        'The read-only C++ tool parses assembly with LLVM MC and records instructions whose descriptors identify calls or branches. Named single-symbol expressions are retained, including alternative sections and PLT variants. Register/memory/immediate/arithmetic targets remain unresolved; labels local to the parsed block and temporary symbols do not add function edges. Module assembly is measured separately without assigning it a source caller. Embedded data is recorded, not disassembled; encoded instructions or directive-driven calls may remain hidden.', '',
        'LLVM operand templates are deliberately unexpanded: no fake register, CPU state, service binding or source substitution is introduced. The unexpanded_template flag conservatively marks any dollar-containing template, including escaped literal dollars; it does not count proven operand substitutions. A syntactically accepted raw template is not complete decoding. Literal targets observed while parsing a partial/unexpanded block are retained as possible dependencies with those flags. All original assembly obligations stay open; MC parsing does not prove source contexts, semantics, native instruction lifting, KOperations or stock admission. The headline and conditional idiom coverage retain their original conservative graph; the milestone supplement expands dependencies without granting coverage.', '',
        '| Measurement | Sites |', '| --- | ---: |',
        f"| Original inline assembly | {summary['inline_sites']} |",
        f"| MC parser did not finish | {summary['mc_parse_failed_sites']} |",
        f"| Dollar-containing template (potential operands) | {summary['unexpanded_template_sites']} |",
        f"| Embedded data emissions | {summary['data_emission_sites']} |"]
    lines += [f'| {kind} instruction | {count} |' for kind,count in sorted(summary['transfer_kinds'].items())]
    lines += ['', '## Named dependency hubs', '',
        'Caller counts overlap; handling one target does not admit any caller. Body status refers only to the original IR, never the replaced ELF. Full per-site opcodes/expressions/flags and every caller are in raw JSON.', '',
        '| Target | Original body | Distinct callers | Examples |', '| --- | --- | ---: | --- |']
    for target in sorted(summary['targets'],key=lambda t:(-len(t['callers']),t['symbol'])):
        lines.append(f"| `{target['symbol']}` | {target['status']} | {len(target['callers'])} | {', '.join(target['callers'][:6])} |")
    lines += ['', '## Module assembly', '',
        'Its transfer records and parser/data flags are retained in the raw report. They are not attributed to individual IR entries or omitted from a claimed complete decoded closure. No new KVM or switching result is claimed.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--reuse-assembly',action='store_true')
    parser.add_argument('--publish',action='store_true')
    parser.add_argument('--census-archive',type=Path,default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    args = parser.parse_args(); raw = args.out.resolve(); raw.mkdir(parents=True,exist_ok=True)
    manifest,_ = selection()
    if digest(Path(manifest['ir']))!=manifest['ir_sha256']:
        raise SystemExit('matching linked IR changed')
    if not args.reuse_assembly: run_assembly(raw,manifest)
    with tarfile.open(args.census_archive) as archive:
        member = next(m for m in archive.getmembers() if m.name.endswith('/census.json'))
        graph = {r['function']:r for r in json.load(archive.extractfile(member))['call_graph']}
    summary = summarize(json.loads((raw/'assembly-calls.json').read_text()),graph)
    (raw/'assembly-calls-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (raw/'canonical.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report = markdown(summary,manifest,raw); (raw/'ASSEMBLY-CALLS.md').write_text(report)
    if args.publish: Path(__file__).with_name('ASSEMBLY-CALLS.md').write_text(report)
    print(json.dumps({k:v for k,v in summary.items() if k not in ['targets','named_sites','module_assembly']}))


if __name__=='__main__': main()
