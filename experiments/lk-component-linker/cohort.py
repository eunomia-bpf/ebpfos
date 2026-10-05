#!/usr/bin/env python3
"""Plan the pinned cohort and incrementally measure real-argument component subsets.

Unroutable members remain explicit in the cohort table. Partial M3 candidates
and call-graph diagnostic groups are not exclusive ownership proofs.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import importlib.util

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('lk_retry', HERE / 'retry-policy.py')
retry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retry)


def plan(manifest, coverage, signatures, inventory):
    owners = defaultdict(list)
    components = {c['id']: c for c in manifest['components']}
    for ident, component in components.items():
        for member in component['member_functions']:
            owners[member].append(ident)
    ready = {r['function'] for r in coverage} & set(signatures)
    # Only uniquely assigned candidates get an M3 identity. Ambiguous and
    # unassigned functions use the induced cut graph as diagnostic membership.
    orphan = {f for f in ready if len(owners[f]) != 1}
    parent = {f: f for f in orphan}
    def find(f):
        while parent[f] != f:
            parent[f] = parent[parent[f]]
            f = parent[f]
        return f
    for f in sorted(orphan):
        for callee in inventory[f]['callees'].split(','):
            if callee in orphan:
                a, b = sorted((find(f), find(callee)))
                parent[b] = a
    groups = defaultdict(list)
    rows = []
    for row in coverage:
        f = row['function']
        identity = owners[f][0] if len(owners[f]) == 1 else None
        group = (identity or 'cut:' + find(f)) if f in ready else None
        if group: groups[group].append(f)
        rows.append({'function': f, 'component': group,
                     'candidate_owners': owners[f], 'real_argument_entry': f in ready,
                     'per_function_compiled': row['bpf_codegen'],
                     'per_function_admitted': row['verified']})
    selected = []
    for ident, names in sorted(groups.items()):
        candidate = components.get(ident)
        selected.append({'id': ident, 'members': sorted(names),
                         'm3_candidate': candidate['id'] if candidate else None,
                         'complete_candidate': bool(candidate and set(names) == set(candidate['member_functions'])),
                         'scope': 'partial M3 candidate' if candidate else 'cut-call-graph diagnostic'})
    return {'cohort_functions': len(rows), 'entry_ready': len(ready),
            'entry_unavailable': len(rows) - len(ready), 'groups': selected, 'functions': rows,
            'limit': 'plan and partial real-argument subsets; no full-cohort admission or ownership proof'}


def invoke(log, argv, env=None):
    with log.open('w') as output:
        return subprocess.run(list(map(str, argv)), cwd=ROOT, env=env,
                              stdout=output, stderr=subprocess.STDOUT).returncode


def admitted(console, stock_only=False):
    text = console.read_text() if console.exists() else ''
    result = re.search(r'^LK_ADMITTED programs=(\d+) members=(\d+)', text, re.M)
    if stock_only:
        result = re.search(r'^LK_OBJECT_ADMITTED programs=(\d+)', text, re.M)
    return {'pass': 'LK_GUEST_RC=0' in text and result is not None,
            'programs': int(result[1]) if result else 0,
            'members': int(result[2]) if result and not stock_only else 0,
            'verification_us': sum(map(int, re.findall(r'^verification time (\d+) usec', text, re.M)))}


def summarize(planned, out):
    measured = []
    for group in planned['groups']:
        path = out / group['id'].replace(':', '-') / 'summary.json'
        if path.exists(): measured.append(json.loads(path.read_text()))
    baseline = [row for group in measured for row in group['baseline']]
    rounds = [row for group in measured for row in group['admission_rounds']]
    return {
        'cohort_functions': planned['cohort_functions'],
        'entry_ready': planned['entry_ready'], 'entry_unavailable': planned['entry_unavailable'],
        'planned_groups': len(planned['groups']), 'measured_groups': len(measured),
        'measured_source_functions': sum(len(group['members']) for group in measured),
        'members_in_codegen_complete_objects': sum(len(group['members']) for group in measured
                                                   if group['build_rc'] == 0),
        'paired_individual_admitted': sum(row['pass'] for row in baseline),
        'linked_admitted': sum(group['linked_admitted'] for group in measured),
        'baseline_programs_in_admitted_objects': sum(row['programs'] for row in baseline if row['pass']),
        'linked_programs_in_admitted_objects': sum(row['programs'] for row in rounds if row['pass']),
        'admitted_global_members': sum(group.get('admitted_global_members', 0) for group in measured),
        'admitted_static_members': sum(group.get('admitted_static_members', 0) for group in measured),
        'baseline_verification_us_all_attempts': sum(row['verification_us'] for row in baseline),
        'linked_verification_us_all_attempts': sum(row['verification_us'] for row in rounds),
        'linked_verification_us_admitted_objects': sum(row['verification_us'] for row in rounds if row['pass']),
        'call_cost_ns': None, 'composed_count': None,
        'limit': 'incremental admission only; failed-object transient program counts unknown; no source workload executed',
    }


def measure(group, out, args):
    out.mkdir(parents=True, exist_ok=True)
    members = out / 'members.txt'
    members.write_text('\n'.join(group['members']) + '\n')
    baseline = []
    clean_env = {k: v for k, v in os.environ.items() if not k.startswith('LK_')}
    clean_env['LK_LIBBPF_STATIC'] = str(args.out.resolve() / 'libbpf.a')
    for symbol in group['members']:
        source = args.baseline / (symbol + '.o')
        if not source.exists(): source = args.other_baseline / (symbol + '.o')
        folder = out / ('baseline-' + symbol)
        folder.mkdir(exist_ok=True)
        shutil.copyfile(source, folder / 'component.o')
        (folder / 'entries.tsv').write_text('symbol\tentry\tpolicy\n' +
                                          symbol + '\tebpfos_function_entry\tstatic\n')
        invoke(folder / 'driver.log', ['sh', HERE / 'run-bundle-kvm.sh', args.image,
                                      folder, folder / 'kvm', 'load-only'], clean_env)
        baseline.append({'symbol': symbol, **admitted(folder / 'kvm/console.log', stock_only=True)})
        (folder / 'component.o').unlink()
    build = out / 'linked'
    command = ['python3', HERE / 'route.py', '--members', members, '--manifest', args.manifest,
               '--signatures', args.signatures,
               '--derive-exports', '--native-addresses', args.native_addresses,
               '--kop-ids', args.kop_ids, '--out', build]
    for option in ('shared_args', 'abi_plugin', 'abi_debug_plugin', 'section_plugin', 'section_features', 'x86_plugin',
                   'address_plugin', 'indirect_plugin', 'source_ir'):
        value = getattr(args, option)
        if value: command += ['--' + option.replace('_', '-'), value]
    if args.lower_wide_arithmetic: command += ['--lower-wide-arithmetic']
    if group['m3_candidate']: command += ['--component', group['m3_candidate']]
    rc = invoke(out / 'build.log', command)
    rounds = []
    if rc == 0:
        while True:
            folder = out / ('guest-' + str(len(rounds)))
            driver_rc = invoke(out / ('guest-' + str(len(rounds)) + '-driver.log'),
                               ['sh', HERE / 'run-bundle-kvm.sh', args.image, build, folder, 'admit-only'], clean_env)
            result = admitted(folder / 'console.log')
            result['driver_rc'] = driver_rc
            rounds.append(result)
            if result['pass']: break
            # A runner/build failure may happen before there is a guest console.
            # Keep its raw driver log and failed round rather than parsing an
            # absent file as a verifier rejection.
            if not (folder / 'console.log').exists(): break
            policies = list(csv.DictReader((build / 'members.tsv').open(), delimiter='\t'))
            try: member = retry.rejected_member((folder / 'console.log').read_text(), policies)
            except ValueError: break
            retry_command = ['python3', HERE / 'retry-policy.py',
                      '--console', folder / 'console.log', '--entries', build / 'entries.tsv',
                      '--input', ROOT / '.build/lk-component-linker/route/component.bc', '--out', build]
            if args.abi_debug_plugin:
                retry_command += ['--abi-debug-plugin', args.abi_debug_plugin]
            if invoke(out / ('retry-' + member + '.log'), retry_command):
                break
    result = {**group, 'baseline': baseline, 'build_rc': rc, 'admission_rounds': rounds,
              'linked_admitted': rounds[-1]['members'] if rounds and rounds[-1]['pass'] else 0,
              'programs_loaded_in_admitted_objects': sum(r['programs'] for r in rounds),
              'limit': 'failed object loads may have transient successful program loads; no composition executed',
              'call_cost_ns': None, 'composed_count': None}
    if (build / 'members.tsv').exists():
        policies = list(csv.DictReader((build / 'members.tsv').open(), delimiter='\t'))
        result['requested_global_members'] = sum(r['policy'] == 'global' for r in policies)
        result['requested_static_members'] = sum(r['policy'] == 'static' for r in policies)
        result['admitted_global_members'] = result['requested_global_members'] if result['linked_admitted'] else 0
        result['admitted_static_members'] = result['requested_static_members'] if result['linked_admitted'] else 0
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('id','build_rc','linked_admitted','admission_rounds')}), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, default=ROOT / '.build/lk-component-linker/cut/coverage.tsv')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'experiments/m3-components/manifest.json.gz')
    parser.add_argument('--signatures', type=Path, default=ROOT / '.build/r-f696-route/cut-signatures-129.json')
    parser.add_argument('--shared-args', type=Path)
    parser.add_argument('--abi-plugin', type=Path)
    parser.add_argument('--abi-debug-plugin', type=Path)
    parser.add_argument('--section-plugin', type=Path)
    parser.add_argument('--section-features', type=Path)
    parser.add_argument('--x86-plugin', type=Path)
    parser.add_argument('--address-plugin', type=Path)
    parser.add_argument('--indirect-plugin', type=Path)
    parser.add_argument('--source-ir', type=Path)
    parser.add_argument('--lower-wide-arithmetic', action='store_true')
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='append', default=[], help='component id to measure; repeat to extend the census')
    parser.add_argument('--image', type=Path, default=ROOT / '.build/r-f696-route/build/arch/x86/boot/bzImage')
    parser.add_argument('--native-addresses', type=Path, default=ROOT / '.build/lk-component-linker/r-native-addresses.tsv')
    parser.add_argument('--kop-ids', type=Path, default=ROOT / '.build/lk-component-linker/r-koperation-ids.tsv')
    parser.add_argument('--baseline', type=Path, default=ROOT / '.build/r-f696-route/shared-final25-objects')
    parser.add_argument('--other-baseline', type=Path, default=ROOT / '.build/r-f696-route/shared-all129-objects')
    args = parser.parse_args()
    coverage = list(csv.DictReader(args.coverage.open(), delimiter='\t'))
    inventory = {r['function']: r for r in csv.DictReader(args.inventory.open(), delimiter='\t')}
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / 'plan.json').exists():
        planned = json.loads((args.out / 'plan.json').read_text())
    else:
        planned = plan(json.load(gzip.open(args.manifest, 'rt')), coverage,
                       json.loads(args.signatures.read_text()), inventory)
        (args.out / 'plan.json').write_text(json.dumps(planned, indent=2) + '\n')
    if not (args.out / 'libbpf.a').exists():
        shutil.copyfile(ROOT / '.build/libbpf-syscall-probe/build/libbpf.a', args.out / 'libbpf.a')
    for ident in args.run:
        group = next((g for g in planned['groups'] if g['id'] == ident), None)
        if group is None:
            parser.error('component group absent from retained plan: ' + ident +
                         '; inspect ' + str(args.out / 'plan.json'))
        out = args.out / ident.replace(':', '-')
        if (out / 'summary.json').exists():
            print('retained completed component ' + ident, flush=True)
        else: measure(group, out, args)
        (args.out / 'summary.json').write_text(json.dumps(summarize(planned, args.out), indent=2) + '\n')
    summary = summarize(planned, args.out)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
