#!/usr/bin/env python3
"""Orchestrate the read-only C++ scheduling-call census; report JSON only."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'tools/componentizer/idioms/wait_liveness.cpp'
PLUGIN = ROOT / '.build/m2-idiom-census/wait-liveness.so'
IR = Path('/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc')
IR_SHA = 'd391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea'


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def build(log):
    PLUGIN.parent.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'passes', 'analysis', 'support'], text=True))
    with Path(log).open('w') as output:
        subprocess.run(['clang++-18', '-shared', '-fPIC', str(SOURCE), *flags,
                        '-std=c++17', '-o', str(PLUGIN)], stdout=output,
                       stderr=subprocess.STDOUT, check=True)


def census(ir, output, log, bitcode=None, callers=None):
    environment = dict(os.environ, EBPFOS_WAIT_LIVENESS_OUT=str(Path(output).resolve()))
    if callers:
        environment['EBPFOS_WAIT_CALLERS'] = str(Path(callers).resolve())
    pipeline = 'ebpfos-wait-caller-liveness' if callers else 'ebpfos-wait-liveness'
    command = ['opt-18', '-load-pass-plugin=' + str(PLUGIN),
               '-passes=' + pipeline, str(ir)]
    command += ['-o', str(bitcode)] if bitcode else ['-disable-output']
    with Path(log).open('w') as stream:
        subprocess.run(command, env=environment, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)
    return json.loads(Path(output).read_text())


def archive_json(path, suffix):
    with tarfile.open(path) as archive:
        members = [m for m in archive.getmembers() if m.name.endswith('/' + suffix)]
        if len(members) != 1:
            raise ValueError(f'expected one {suffix} in {path}')
        return json.load(archive.extractfile(members[0]))


def summarize(functions):
    calls = [call for function in functions for call in function['calls']]
    return {
        'functions': len(functions), 'sites': len(calls),
        'categories': dict(sorted(Counter(c['category'] for c in calls).items())),
        'callees': dict(sorted(Counter(c['callee'] for c in calls).items())),
        'live_values': sum(len(c['live_across']) for c in calls),
        'live_pointers': sum(v['pointer'] for c in calls for v in c['live_across']),
        'sites_with_live_values': sum(bool(c['live_across']) for c in calls),
        'sites_with_live_pointers': sum(any(v['pointer'] for v in c['live_across']) for c in calls),
        'sites_with_dominating_allocas': sum(bool(c['dominating_allocas']) for c in calls),
        'dominating_alloca_occurrences': sum(len(c['dominating_allocas']) for c in calls),
        'sites_with_live_result': sum(c['result_live_after_return'] for c in calls),
        'unreachable_sites': sum(not c['reachable'] for c in calls),
        'invoke_sites': sum(c['invoke'] for c in calls),
        'tail_sites': sum(c['tail_call'] for c in calls),
    }


def report(data, candidates, output):
    rows = []
    for candidate in candidates:
        if not candidate.get('configured'):
            rows.append({'name': candidate['name'], 'configured': False})
            continue
        # Keep each published envelope separate. Neither is a complete closure.
        ordinary = set(candidate['members'])
        expanded = set(candidate['assembly_dependency_expansion']['members'])
        def within(members):
            return [f for f in data['functions'] if f['function'] in members]
        roots = set(candidate['entries'])
        rows.append({'name': candidate['name'], 'configured': True,
                     'callback_envelope': summarize(within(ordinary)),
                     'mc_supplemented_envelope': summarize(within(expanded)),
                     'entry_functions': within(roots)})
    summary = {'scope': data['scope'], 'whole_ir': summarize(data['functions']),
               'candidates': rows}
    Path(output).write_text(json.dumps(summary, indent=2) + '\n')
    return summary


def markdown(data, summary):
    whole = summary['whole_ir']
    lines = ['# Scheduling-call continuation census — 2026-10-07', '',
        f"**{whole['sites']} selected direct-call sites in {whole['functions']} original IR functions; "
        f"{whole['live_values']} live-across SSA occurrences, including {whole['live_pointers']} pointers.** "
        'These are continuation obligations to investigate, not certified restart points. '
        'At census time closure admission was 63/21,462; see [STATUS.md](STATUS.md) for the current join. '
        'Complete subsystems and concurrent KVM switches remain zero.', '',
        '## Scope and algorithm', '',
        '`wait_liveness.cpp` is a read-only LLVM18 pass on the saved canonical '
        '`20261006-2d3e88d9f/linked-ir.bc`. It selects sixteen explicitly declared scheduling '
        'primitive names, resolving aliases/casts and retaining compiler suffixes in the output. '
        'Selection does not establish sleep permission, a wait predicate or actual suspension. '
        'Calls to `__schedule` and preemption paths are counted separately from task/timeout APIs.', '',
        'Backward SSA liveness reaches a finite fixed point over the CFG. Instruction results '
        'kill their prior definition; operands generate uses; PHI inputs belong to their '
        'predecessor edges. At a selected call, the report records live-after local SSA values '
        'except that call\'s result, which does not exist before it returns. Call arguments '
        'and a used return value are recorded separately. These sets include syntactic uses '
        'on every CFG path, without infeasible-path pruning or semantic dead-code reasoning.', '',
        'Constants/globals are not caller-local SSA values. Dominating allocas are listed '
        'separately: dominance does not establish live memory, lifetime, escape or an allocation '
        'that must be migrated. Debug names are partial location labels; an opaque pointer '
        'type is not a BTF object type, bounds, ownership or a relocatable handle. Tail-call '
        'markers are LLVM hints, not a guarantee that an old frame is gone.', '',
        'No transitive/indirect suspension proof, live object graph, stack-byte liveness, '
        'register-frame ABI, lock/IRQ permission, pending event/effect inventory, progress '
        'abstraction, migration, waiter release or drain certificate is inferred. Absence '
        'from this selected inventory cannot establish a nonblocking function. The pass '
        'produces no executable code and changes no lowering or runtime.', '',
        'The [selected-caller follow-up](WAIT-CALLERS.md) records local SSA at helper '
        'calls with known direct paths to these APIs, including caller frames above a '
        'scheduling function. Unknown paths and actual suspension remain unproven; the '
        'original direct-only canonical JSON is unchanged.', '',
        '## Whole canonical IR', '',
        '| Selected callee | Static call sites |', '| --- | ---: |']
    for name, count in whole['callees'].items():
        lines.append(f'| `{name}` | {count} |')
    lines += ['', f"{whole['sites_with_live_values']} sites have local values live across the call; "
        f"{whole['sites_with_live_pointers']} have live pointers. "
        f"{whole['sites_with_live_result']} use the scheduling call's result after return. "
        f"{whole['sites_with_dominating_allocas']} sites have {whole['dominating_alloca_occurrences']} "
        'dominating alloca occurrences. A value/allocation appearing at two sites counts twice; '
        'these are neither unique objects nor measured runtime waits. '
        f"Reachability/invoke/tail markers: {whole['unreachable_sites']}/"
        f"{whole['invoke_sites']}/{whole['tail_sites']}.", '',
        '## BusyBox candidate envelopes', '',
        'Membership comes from the published callback envelopes plus known MC-observed '
        'dependencies in the prior milestone archive. All seven configured candidates '
        'have the same selected-site membership before and after that MC supplement. '
        'These sets overlap heavily and remain incomplete; do not sum them or call them '
        'complete subsystem closures. Eventfd is not configured.', '',
        '| Candidate | Functions with selected calls | Sites | Live SSA occurrences | Pointer occurrences | Sites with dominating allocas |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in summary['candidates']:
        if not row['configured']:
            lines.append(f"| {row['name']} | N/A | N/A | N/A | N/A | N/A |")
            continue
        counts = row['mc_supplemented_envelope']
        lines.append('| ' + row['name'] + ' | ' + ' | '.join(str(counts[k]) for k in
            ['functions', 'sites', 'live_values', 'live_pointers', 'sites_with_dominating_allocas']) + ' |')
    lines += ['', '## Entry examples and progress obligations', '',
        '| Original function | Selected API / instruction ordinal | Live SSA / pointers | Dominating allocas | Partial debug labels on live values |',
        '| --- | --- | ---: | ---: | --- |']
    examples = {'anon_pipe_read', 'anon_pipe_write', 'pipe_wait_readable', 'pipe_wait_writable',
                'wait_for_common', 'tty_open', 'shmem_falloc_wait'}
    for function in data['functions']:
        if function['function'] not in examples:
            continue
        for call in function['calls']:
            labels = sorted({label for value in call['live_across'] for label in value['debug_names']})
            lines.append(f"| `{function['function']}` | `{call['callee']}` / {call['instruction']} | "
                f"{len(call['live_across'])} / {sum(v['pointer'] for v in call['live_across'])} | "
                f"{len(call['dominating_allocas'])} | " + ', '.join('`' + label + '`' for label in labels) + ' |')
    lines += ['', 'Per-value IDs, IR types, partial debug labels, call arguments, used results '
        'and alloca lists for all 183 observed functions remain in `wait-liveness.json`. '
        'A pipe restart design must retain already consumed/published progress and pending '
        'input, preserve pointed-to iterator and wait-registration state, and account for '
        'callers parked above these frames. Restarting the entry from zero is not justified '
        'by these sets. Likewise the timeout result is future state, not a value available '
        'before parking. No continuation has been generated or admitted here.', '',
        '## Checks and evidence', '',
        'Thirteen host regression controls check edge-specific PHIs, loop-carried progress, '
        'redefined dynamic loads, used call results, alias/clone selection, invoke paths, '
        'preemption classification, omitted indirect calls, and memory/SSA separation. '
        'The first canonical run exposed a null debug-location bug; the failure log is '
        'retained and the cleared-location control now passes. The fixture bitcode before '
        'and after the pass is byte-identical; the canonical input digest is unchanged. '
        'These checks are analysis diagnostics, not KVM execution or a switching proof.', '',
        'Canonical IR SHA-256: `' + IR_SHA + '`. Reproduction:', '', '```sh',
        'python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_liveness.py -v',
        'python3 experiments/m2-busybox-set/wait_liveness.py \\',
        '  --out results/m2-wait-liveness-20261007 \\',
        '  --milestone-archive results/m2-bitmap-write-round-20261007.tar.gz', '```', '',
        'Raw: `results/m2-wait-liveness-20261007.tar.gz`, including all site/value records, '
        'source/fixture snapshots, tests, failed attempt and successful census logs. '
        'The archive is read back byte-for-byte before expanded results are removed. '
        'Removed product Python generators: 0/82 reappeared.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--milestone-archive', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if digest(IR) != IR_SHA:
        raise ValueError('canonical linked IR changed; the cohort join would be invalid')
    build(args.out / 'build.log')
    data = census(IR, args.out / 'wait-liveness.json', args.out / 'opt.log')
    if digest(IR) != IR_SHA:
        raise ValueError('read-only pass modified input')
    candidates = archive_json(args.milestone_archive, 'milestone.json')
    summary = report(data, candidates, args.out / 'summary.json')
    (args.out / 'WAIT-CONTINUATIONS.md').write_text(markdown(data, summary))
    (args.out / 'input.json').write_text(json.dumps({
        'canonical_ir': str(IR), 'canonical_ir_sha256': IR_SHA,
        'milestone_archive': str(args.milestone_archive),
        'milestone_archive_sha256': digest(args.milestone_archive),
        'source_sha256': digest(SOURCE), 'plugin_sha256': digest(PLUGIN),
        'llvm_version': subprocess.check_output(['opt-18', '--version'], text=True),
        'after_input_sha256': digest(IR)}, indent=2) + '\n')
    print(json.dumps(summary['whole_ir'], indent=2))


if __name__ == '__main__':
    main()
