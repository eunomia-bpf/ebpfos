#!/usr/bin/env python3
"""Orchestrate the read-only LLVM wait-operand census and report JSON."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
from switching_closures import archived_json
from wait_liveness import IR, IR_SHA, digest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'tools/componentizer/idioms/wait_effects.cpp'
PLUGIN = ROOT / '.build/m2-idiom-census/wait-effects.so'


def build(log):
    PLUGIN.parent.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'passes', 'analysis', 'support'], text=True))
    with Path(log).open('w') as stream:
        subprocess.run(['clang++-18', '-shared', '-fPIC', str(SOURCE), *flags,
                        '-std=c++17', '-o', str(PLUGIN)], stdout=stream,
                       stderr=subprocess.STDOUT, check=True)


def census(ir, output, log, bitcode=None):
    command = ['opt-18', '-load-pass-plugin=' + str(PLUGIN),
               '-passes=ebpfos-wait-effects', str(ir)]
    command += ['-o', str(bitcode)] if bitcode else ['-disable-output']
    env = dict(os.environ, EBPFOS_WAIT_EFFECTS_OUT=str(Path(output).resolve()))
    with Path(log).open('w') as stream:
        subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
    return json.loads(Path(output).read_text())


def summarize(functions):
    calls = [c for f in functions for c in f['calls']]
    registrations = [(f, c) for f in functions for c in f['calls'] if c['role'] == 'registration_candidate']
    matched = post = dominating = 0
    for f, call in registrations:
        pairs = [p for p in f['candidate_pairs']
                 if p['registration_instruction'] == call['instruction'] and p['same_operand_pair']]
        matched += bool(pairs)
        post += any(p['cleanup_cfg_postdominates'] for p in pairs)
        dominating += any(p['registration_dominates_cleanup'] for p in pairs)
    return {'functions': len(functions), 'registration_sites': len(registrations),
            'cleanup_sites': sum(c['role'] == 'cleanup' for c in calls),
            'registration_sites_with_nominal_pair': matched,
            'registration_sites_with_postdominant_nominal_pair': post,
            'registration_sites_dominating_nominal_cleanup': dominating,
            'registration_entry_alloca_base_hints': sum(c['entry']['base_hint_kind'] == 'alloca' for _, c in registrations),
            'unmatched_registration_sites': len(registrations) - matched,
            'unreachable_sites': sum(not c['reachable'] for c in calls),
            'callees': dict(sorted(Counter(c['callee'] for c in calls).items()))}


def report(data, candidates, traced):
    rows = []
    for candidate in candidates:
        if not candidate.get('configured'):
            rows.append({'name': candidate['name'], 'configured': False})
            continue
        members = set(candidate['assembly_dependency_expansion']['members'])
        rows.append({'name': candidate['name'], 'configured': True,
                     **summarize([f for f in data['functions'] if f['function'] in members])})
    return {'whole_ir': summarize(data['functions']),
            'traced_roots': summarize([f for f in data['functions'] if f['function'] in traced]),
            'candidates': rows}


def markdown(data, summary):
    whole = summary['whole_ir']
    lines = ['# Wait registration operands and cleanup paths — 2026-10-07', '',
        f"**{whole['registration_sites']} registration-candidate calls and {whole['cleanup_sites']} "
        f"cleanup calls in {whole['functions']} original IR functions.** "
        f"{whole['registration_sites_with_nominal_pair']} registration sites have a same-function "
        'cleanup with identical cast-stripped head and entry operands; '
        f"{whole['registration_sites_with_postdominant_nominal_pair']} have an individual matching "
        'cleanup that CFG-postdominates the registration site. Neither observation proves an '
        'inverse effect, complete retirement or a safe restart.', '',
        '## What is measured', '',
        'The read-only C++ LLVM18 pass `ebpfos-wait-effects` records thirteen declared '
        'wait/swait APIs on the saved canonical linked IR. The API prototypes '
        'take the head at argument0 and entry at argument1. Casts and aliases of called '
        'functions are resolved structurally; compiler suffixes stay in output. '
        'Registration APIs are candidates: `prepare_to_wait_event` can remove the entry '
        'and return an interruption error, rather than register it. The report never '
        'treats every call as one new runtime effect.', '',
        'Pairs are intraprocedural, from the same wait or swait family. Both pointer '
        'operands must be exactly the same LLVM Value after pointer-cast stripping. '
        'Equal base hints, distinct GEPs, loads or repeated runtime values are not '
        'substituted as identity. Base hints record LLVM underlying-object observations '
        'only; alloca bases are neither escaped-lifetime nor live-object proofs. '
        'Identical SSA operands reused across loop iterations can designate different '
        'runtime registrations; the report has no temporal operation identities.', '',
        'CFG postdominance uses LLVM PostDominatorTree plus instruction order for '
        'same-block pairs. Registration dominance is reported separately. These are '
        'normal CFG facts, not eventual cleanup, termination, atomicity or cancellation '
        'invariant proofs. Multiple alternative cleanups may jointly cover exits without '
        'any single one postdominating a registration. An interrupted/suspended prefix '
        'can still hold a live entry before its recorded cleanup.', '',
        'Inlined registration/unlink operations, callbacks, assembly, indirect calls, '
        'interprocedural matching, object publication, lock/IRQ state, wake races, '
        'wait predicates and pending output are outside this census. Missing nominal '
        'pairs are unresolved accounting obligations, not evidence of a Linux leak. '
        'No ledger, continuation, runtime/lowering or admission is generated.', '',
        '## Declared API call sites', '',
        '| API | Original IR call sites |', '| --- | ---: |']
    for name, count in whole['callees'].items():
        lines.append(f'| `{name}` | {count} |')
    lines += ['', '## Candidate dependency envelopes', '',
        'These are the published incomplete callback envelopes with known MC dependencies. '
        'Rows overlap, and counts are static sites rather than runtime events or admitted closures.', '',
        '| Candidate | Registration sites | Cleanup sites | With nominal pair | With individual postdominant pair | Alloca entry-base hints | Unmatched sites |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in summary['candidates']:
        if not row['configured']:
            lines.append('| ' + row['name'] + ' | N/A | N/A | N/A | N/A | N/A | N/A |')
        else:
            lines.append('| ' + row['name'] + ' | ' + ' | '.join(str(row[k]) for k in
                ['registration_sites', 'cleanup_sites', 'registration_sites_with_nominal_pair',
                 'registration_sites_with_postdominant_nominal_pair',
                 'registration_entry_alloca_base_hints', 'unmatched_registration_sites']) + ' |')
    lines += ['', '## Pipe and tty source examples', '',
        '| Function | Register / instruction | Head operand kind / entry base hint | Matching cleanup instructions | Individual postdominant cleanup |',
        '| --- | --- | --- | --- | --- |']
    for f in data['functions']:
        if f['function'] not in {'anon_pipe_read', 'anon_pipe_write', 'pipe_wait_readable',
                'pipe_wait_writable', 'n_tty_read', 'n_tty_write', 'do_wait', 'd_wait_lookup'}:
            continue
        for c in f['calls']:
            if c['role'] != 'registration_candidate': continue
            pairs = [p for p in f['candidate_pairs'] if p['same_operand_pair']
                     and p['registration_instruction'] == c['instruction']]
            cleanup = ', '.join(str(p['cleanup_instruction']) for p in pairs) or 'None in this census'
            lines.append(f"| `{f['function']}` | `{c['callee']}` / {c['instruction']} | "
                f"{c['head']['kind']} / {c['entry']['base_hint_kind']} | {cleanup} | " +
                str(any(p['cleanup_cfg_postdominates'] for p in pairs)) + ' |')
    traced = summary['traced_roots']
    lines += ['', f"Recorded traced roots contain {traced['registration_sites']} registration "
        f"and {traced['cleanup_sites']} cleanup sites; {traced['registration_sites_with_nominal_pair']} "
        'registration sites have a nominal pair. This is a source-site join against names '
        'in the prior BusyBox trace, not evidence that each registration executed.', '',
        '## Switching consequence and checks', '',
        'A same-operand cleanup is not sufficient to rebind or retire a callback. '
        'Restart state must retain the actual registration, head/entry lifetime, '
        'pending wake event and completed progress, including waiter stack state '
        'owned outside the replaced subsystem. The cleanup may restore task state '
        'or touch shared locks; an inverse needs those semantics and context proofs '
        'in a compiled closure. The original wait and caller SSA censuses remain '
        'complementary partial observations.', '',
        'Eight focused host controls check wrong heads/entries, cleanup order, '
        'branch exits, alternative cleanups, aliases, wait/swait separation, '
        'repeated static loop sites and byte-identical fixture IR. Canonical input '
        'digest is unchanged. These checks are analysis diagnostics; no KVM '
        'execution or concurrent switch is claimed. At census time admission is 67/21,462; '
        'this census adds no credit to idiom/milestone/partition counts. Complete subsystem '
        'admissions / concurrent KVM switches remain **0 / 0**.', '',
        '[STATUS.md](STATUS.md), [caller state](WAIT-CALLERS.md), '
        '[switching design](../../docs/idioms/component-switching.md), '
        '[effect catalog](../../docs/idioms/effect-ledger-catalog.md).', '',
        'Reproduction:', '', '```sh',
        'python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_effects.py -v',
        'python3 experiments/m2-busybox-set/wait_effects.py \\',
        '  --out results/m2-wait-effects-20261007', '```', '',
        'Evidence: [published wait-effect record](../../docs/history/data/m2-wait-effects-20261007.tar.gz.md). Original raw included per-site operand '
        'and pair records, source/fixture snapshots and logs. Archive payloads '
        'are read back and hash-checked before expanded own output is removed. '
        'Python only invokes C++ LLVM and reports JSON; no source/IR text parsing.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    assert digest(IR) == IR_SHA
    build(args.out / 'build.log')
    data = census(IR, args.out / 'wait-effects.json', args.out / 'opt.log')
    candidates = archived_json(Path('results/m2-range-dynptr-round-20261007.tar.gz'), 'milestone.json')
    with Path(__file__).with_name('canonical-executed.tsv').open() as stream:
        traced = {row['function'] for row in csv.DictReader(stream, delimiter='\t')}
    summary = report(data, candidates, traced)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    text = markdown(data, summary)
    (args.out / 'WAIT-EFFECTS.md').write_text(text)
    Path(__file__).with_name('WAIT-EFFECTS.md').write_text(text)
    assert digest(IR) == IR_SHA
    (args.out / 'input.json').write_text(json.dumps({
        'canonical_ir': str(IR), 'ir_sha256': IR_SHA, 'after_ir_sha256': digest(IR),
        'source_sha256': digest(SOURCE), 'plugin_sha256': digest(PLUGIN),
        'llvm_version': subprocess.check_output(['opt-18', '--version'], text=True),
        'scope': data['scope']}, indent=2) + '\n')
    print(json.dumps(summary['whole_ir'], indent=2))


if __name__ == '__main__':
    main()
