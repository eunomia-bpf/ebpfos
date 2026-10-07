#!/usr/bin/env python3
"""Orchestrate a read-only LLVM address-observation census and report its scope."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
from canonical import digest, selection

ROOT = Path(__file__).resolve().parents[2]
LANE = Path(__file__).resolve().parent


def summarize(census, traced):
    classes = defaultdict(set)
    counts = Counter()
    rows = []
    for function in census['functions']:
        local = Counter(site['category'] for site in function['sites'])
        counts.update(local)
        for category in local:
            classes[category].add(function['function'])
        rows.append({'function': function['function'], 'file': function['file'],
                     'traced': function['function'] in traced, 'site_counts': dict(local),
                     'constant_address_origins': len(function['constant_address_origins'])})
    if dict(counts) != census['site_counts']:
        raise ValueError('per-function sites disagree with pass totals')
    return {'ir_definitions': census['definitions'], 'functions_with_records': len(rows),
            'traced_functions_with_records': sum(r['traced'] for r in rows),
            'functions_with_non_null_records': sum(bool(set(r['site_counts'])-{'pointer_null_comparison'})
                                                      or bool(r['constant_address_origins']) for r in rows),
            'traced_functions_with_non_null_records': sum(r['traced'] and
                (bool(set(r['site_counts'])-{'pointer_null_comparison'}) or bool(r['constant_address_origins']))
                for r in rows),
            'classes': [{'category': key, 'sites': counts[key],
                         'functions': len(value), 'traced_functions': len(value & traced)}
                        for key, value in sorted(classes.items())], 'functions': rows}


def join_envelopes(summary, milestones):
    functions = {row['function']: row for row in summary['functions']}
    result = []
    for candidate in milestones:
        if not candidate.get('milestone_boundary') and candidate['name'] != 'eventfd':
            continue
        members = set(candidate['assembly_dependency_expansion']['members'])
        observed = [functions[name] for name in sorted(members & functions.keys())]
        encoded = lambda row: any(key.startswith('encoded_') or key == 'pointer_to_integer'
                                  for key in row['site_counts']) or bool(row['constant_address_origins'])
        result.append({'name': candidate['name'], 'configured': candidate['configured'],
            'envelope_functions': len(members), 'with_records': len(observed),
            'with_non_null_records': sum(bool(set(r['site_counts'])-{'pointer_null_comparison'})
                                        or bool(r['constant_address_origins']) for r in observed),
            'with_pointer_equality': sum('pointer_equality' in r['site_counts'] for r in observed),
            'with_pointer_order': sum('pointer_order' in r['site_counts'] for r in observed),
            'with_encoded_flow': sum(encoded(r) for r in observed),
            'recorded_functions': [r['function'] for r in observed]})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--reuse-census', action='store_true')
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--milestone-archive', type=Path,
                        default=ROOT/'results/m2-switch-references-round-20261007.tar.gz')
    args = parser.parse_args()
    raw = args.out.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    manifest, traced = selection()
    if digest(Path(manifest['ir'])) != manifest['ir_sha256']:
        raise ValueError('canonical IR changed')
    if not args.reuse_census:
        flags = shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core', 'passes', 'support'], text=True))
        source = ROOT/'tools/componentizer/idioms/pointer_observations.cpp'
        tool = ROOT/'.build/m2-idiom-census/pointer-observations.so'
        tool.parent.mkdir(parents=True, exist_ok=True)
        commands = [['clang++-18', '-O2', '-shared', '-fPIC', *flags, '-std=c++17', source, '-o', tool],
                    ['opt-18', '-load-pass-plugin', tool, '-passes=ebpfos-pointer-observations',
                     '-disable-output', manifest['ir']]]
        (raw/'commands.json').write_text(json.dumps(commands, default=str, indent=2)+'\n')
        for index, command in enumerate(commands):
            with (raw/f'command-{index}.log').open('w') as log:
                subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT,
                    env={**os.environ, 'EBPFOS_POINTER_OBSERVATIONS_OUT': str(raw/'census.json')}, check=True)
        shutil.copy2(source, raw/source.name)
        (raw/'canonical.json').write_text(json.dumps(manifest, indent=2)+'\n')
    saved = json.loads((raw/'canonical.json').read_text())
    if saved['ir_sha256'] != manifest['ir_sha256']:
        raise ValueError('census uses another source IR')
    summary = summarize(json.loads((raw/'census.json').read_text()), set(traced))
    with tarfile.open(args.milestone_archive) as archive:
        def read(name):
            members = [m for m in archive.getmembers() if m.isfile() and m.name.count('/') == 1
                       and m.name.endswith('/'+name)]
            if len(members) != 1:
                raise ValueError('one saved milestone member required: '+name)
            return json.load(archive.extractfile(members[0]))
        saved_milestone = read('canonical.json')
        if saved_milestone['ir_sha256'] != manifest['ir_sha256']:
            raise ValueError('milestone source IR differs')
        summary['candidate_envelopes'] = join_envelopes(summary, read('milestone.json'))
    (raw/'milestone-input.json').write_text(json.dumps({'archive': str(args.milestone_archive),
        'sha256': digest(args.milestone_archive)}, indent=2)+'\n')
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    lines = ['# Pointer observations and layout-migration contracts', '',
        f"Canonical `{manifest['cohort']}`, original LLVM18.1.3 IR. Read-only C++ LLVM pass; no compiler lowering, admission or switching execution.", '',
        f"**{summary['functions_with_records']:,}/{summary['ir_definitions']:,} IR definitions contain explicit pointer-observation/address-encoding records; {summary['traced_functions_with_records']:,} occur among the 1,012 traced BusyBox functions.** Counts below overlap across classes; they are potential semantic obligations, not verified blockers or inferred migration failures.", '',
        f"Excluding bodies with only syntactic NULL comparisons leaves {summary['functions_with_non_null_records']:,} functions ({summary['traced_functions_with_non_null_records']:,} traced) with other observations or constant address origins. This exclusion does not establish that a runtime operand is non-NULL.", '',
        '| IR observation | Sites | Functions | Traced functions |',
        '| --- | ---: | ---: | ---: |']
    for row in summary['classes']:
        lines.append(f"| `{row['category']}` | {row['sites']:,} | {row['functions']:,} | {row['traced_functions']:,} |")
    lines += ['', '## First-milestone dependency envelopes', '',
        'Joined by containing-function name to the recorded construction/lifecycle plus assembly dependency envelopes. Counts include shared core bodies and overlap across columns. They neither attribute an observation to a changed type nor complete an unresolved closure.', '',
        '| Candidate | Known envelope functions | Bodies with records beyond NULL-only | Pointer equality | Pointer order | Encoded flow |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in summary['candidate_envelopes']:
        if not row['configured']:
            lines.append(f"| {row['name']} | config disabled | — | — | — | — |")
        else:
            lines.append(f"| {row['name']} | {row['envelope_functions']:,} | {row['with_non_null_records']:,} | {row['with_pointer_equality']:,} | {row['with_pointer_order']:,} | {row['with_encoded_flow']:,} |")
    lines += ['', '## Interpretation and limits', '',
        'Pointer equality without a syntactic NULL constant and pointer ordering are explicit observations of addresses. NULL comparisons are reported separately: retaining NULL and valid non-NULL targets generally preserves that observation, but the census does not prove validity. Equal logical object/selector edges are insufficient to preserve comparisons between different selectors; moving a member to offset zero can change equality with its containing object.', '',
        'Every explicit `ptrtoint` instruction and constant-expression origin used in a function seeds syntactic integer data flow through casts, arithmetic, PHI/select values, freeze and vector operations. Comparisons, arithmetic, stored/atomic values, returned integers, call/assembly arguments, reconstructed pointers and direct encoded control conditions are reported. Bitwise arithmetic may encode tags or hashes; the pass does not assign either semantic meaning from opcode or callee names. Select conditions do not taint their selected values. A single site is counted once per category even when several origins reach it.', '',
        'Flow stops at memory writes/reads, call boundaries and integer-to-pointer reconstruction. No interprocedural or memory-based alias/encoding recovery is performed; a loaded address-bearing integer, opaque assembly result, global initializer, erased address computation or external device address can remain absent. Constant-expression origins are retained separately from instruction site counts. Inlined debug locations identify the containing IR body and the recorded source position, not a source caller proof. The pass preserves all analyses and produces no modified IR.', '',
        'These counts do not identify a complete holder inventory, the particular BTF type observed, a live object, ownership, synchronization or a safe layout edit. Before relocation, the migration contract must preserve every required address observation or establish that it is outside the interface abstraction. Persisted hashes/keys, exported numeric addresses and address-bearing registrations need their own current-state transformation and holder authority; silently keeping their bytes is insufficient. Ordinary execution gains no new handle, lookup, tag or per-call check from this analysis.', '',
        '## Largest traced observation bodies', '',
        '| Containing IR function | Recorded sites | Categories |',
        '| --- | ---: | --- |']
    for row in sorted((r for r in summary['functions'] if r['traced']),
                      key=lambda r: (-sum(r['site_counts'].values()), r['function']))[:20]:
        lines.append(f"| `{row['function']}` | {sum(row['site_counts'].values()):,} | {', '.join(sorted(row['site_counts']))} |")
    lines += ['', f"Raw:`results/{raw.name}.tar.gz` retains every recorded function, instruction ordinal, opcode, operands and source location. [Switching design](../../docs/idioms/component-switching.md#pointer-observations-arrivals-and-reverse-updates) states the semantic obligation. [STATUS.md](STATUS.md) retains the unchanged scoped source headline and zero complete subsystem/switch counts.", '']
    report = '\n'.join(lines)
    (raw/'POINTER-OBSERVATIONS.md').write_text(report)
    if args.publish:
        (LANE/'POINTER-OBSERVATIONS.md').write_text(report)
    print(json.dumps({key: value for key, value in summary.items() if key not in ('functions', 'candidate_envelopes')}))


if __name__ == '__main__':
    main()
