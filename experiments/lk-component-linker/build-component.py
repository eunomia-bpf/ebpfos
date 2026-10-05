#!/usr/bin/env python3
"""Orchestrate R's C++ recipe around the C++ component linker; host only.

Membership, imports, entry selection and dependency order belong to link.cpp.
No source/IR/ELF generation, parsing or rewriting belongs in this driver.
"""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime'))
from unified_cohort import (compiler_environment, diagnostic, entry_command,
                            entry_environment, execute, lowering_steps, table)


def build(args):
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(args.config.read_text())
    cfg['native_abi'] = str(args.native_abi.resolve())
    if args.publication_plugin:
        cfg['entry_steps'] = [{'plugins': [str(args.publication_plugin.resolve())],
                               'passes': 'ebpfos-route-publish-entry,verify', 'report': True}]
    (out / 'compiler-config.json').write_text(json.dumps(cfg, indent=2) + '\n')
    env = entry_environment(cfg)
    linker = str(args.linker.resolve())
    common = [linker, '--manifest', args.manifest.resolve(), '--component', args.component,
              '--image-btf', cfg['btf'],
              '--native-addresses', cfg['native_addresses']]
    if args.provider_components:
        common += ['--provider-components', args.provider_components.resolve()]
    binding = ['--unit-pass-plugin', str(args.state_plugin.resolve()),
               '--unit-passes', 'ebpfos-native-globals,verify']
    source = work / 'linked.bc'
    log = out / 'inventory.log'
    stage = 'inventory'
    summary = dict(component=args.component, stage=stage, reason='', members=0,
                   programs=None, admitted=None, running=None, per_call_cost=None,
                   composed_count=None)
    temporary = [source]
    object_path = work / 'linked.o'
    object_path.unlink(missing_ok=True)
    try:
        # Get the exact member selection from C++, not Python manifest logic.
        execute([*common, '--units', args.units.resolve(), *binding,
                 '--inventory', out / 'inventory.tsv', '--out', source,
                 '--graph', out / 'inventory-calls.tsv'], log, env)
        selected = table(out / 'inventory.tsv')
        summary['members'] = len(selected)
        unit_roots = [row for row in selected if row['unit_root'] == '1']
        summary['unit_roots'] = len(unit_roots)
        summary['component_entries'] = sum(row['component_entry'] == '1' for row in selected)
        inputs = {row['function']: row for row in table(args.units)}
        prepared = []
        # C++ retained local bodies have no independent entry/unit requirement.
        # Prepare only the authoritative roots selected by the compiler.
        for index, member in enumerate(unit_roots):
            name = member['function']
            path = Path(inputs[name]['unit'])
            if not path.is_absolute():
                path = args.units.resolve().parent / path
            member_env = entry_environment(cfg, name)
            source_unit = path
            steps = list(cfg.get('pre_entry_steps', []))
            for number, step in enumerate(steps):
                stage = step.get('stage', 'lower')
                target = work / (str(index) + '-before-' + str(number) + '.bc')
                temporary.append(target)
                log = out / (str(index) + '-before-' + str(number) + '.log')
                execute([cfg.get('opt', 'opt'),
                         *['-load-pass-plugin=' + plugin for plugin in step['plugins']],
                         '-passes=' + step['passes'], *step.get('args', []), source_unit, '-o', target],
                        log, {**member_env, **step.get('env', {})})
                source_unit = target
            if member['component_entry'] == '0':
                prepared.append((name, source_unit))
                continue
            stage = 'entry'
            target = work / (str(index) + '-entry.bc')
            temporary.append(target)
            log = out / (str(index) + '-entry.log')
            report = json.loads(execute(entry_command(cfg, source_unit, target), log, member_env))
            (out / (str(index) + '-entry.json')).write_text(json.dumps(report, indent=2) + '\n')
            if 'error' in report[name]:
                raise ValueError(name + ': ' + report[name]['error'])
            source_unit = target
            for number, step in enumerate(cfg.get('entry_steps', [])):
                target = work / (str(index) + '-published-' + str(number) + '.bc')
                temporary.append(target)
                log = out / (str(index) + '-published-' + str(number) + '.log')
                stdout = execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step['plugins']],
                     '-passes=' + step['passes'], *step.get('args', []), source_unit, '-o', target],
                    log, {**member_env, **step.get('env', {})})
                if step.get('report'):
                    report = json.loads(stdout)
                    (out / (str(index) + '-program.json')).write_text(json.dumps(report, indent=2) + '\n')
                    if 'error' in report[name]:
                        raise ValueError(name + ': ' + report[name]['error'])
                source_unit = target
            prepared.append((name, source_unit))
        unit_table = work / 'prepared.tsv'
        with unit_table.open('w') as stream:
            writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
            writer.writerow(('function', 'unit'))
            writer.writerows(prepared)
        stage = 'component_link'
        log = out / 'link.log'
        execute([*common, '--units', unit_table, *binding, '--compiled-entries', '--out', source,
                 '--graph', out / 'calls.tsv', '--layout', out / 'layout.tsv',
                 '--entries-out', out / 'entries.tsv', '--entry-pairs-out', out / 'pairs.tsv',
                 '--public-api-out', out / 'public-api.tsv',
                 '--scope-joins', out / 'scope-joins.tsv'], log, env)
        member_names = {row['function'] for row in selected}
        member_layout = [row for row in table(out / 'layout.tsv') if row['function'] in member_names]
        summary['global_members'] = sum(row['policy'] == 'global' for row in member_layout)
        summary['static_members'] = sum(row['policy'] == 'static' for row in member_layout)
        summary['inlined_entry_members'] = sum(row['policy'] == 'inlined_entry' for row in member_layout)
        summary['planned_member_copies'] = sum(int(row['entry_programs']) for row in member_layout)
        summary['planned_duplication'] = summary['planned_member_copies'] / len(selected)
        summary['planned_reachability'] = ('candidate_upper_bound' if any(
            row.get('reachability') == 'candidate_upper_bound' for row in member_layout) else 'direct')
        summary['planned_scope_joins'] = len(table(out / 'scope-joins.tsv'))
        summary['pending_component_imports'] = sorted({row['callee'] for row in table(out / 'calls.tsv')
                                                       if row['kind'] == 'component_entry_pending'})
        # C++ selects public functions, libbpf maps and license data. I's
        # counted-native transition map can be introduced by later lowering.
        public = {'i_native_calls'}
        public.update(row['symbol'] for row in table(out / 'public-api.tsv'))
        for index, step in enumerate(lowering_steps(cfg)):
            stage = step['stage']
            target = work / ('lowered-' + str(index) + '.bc')
            temporary.append(target)
            arguments = [('-internalize-public-api-list=' + ','.join(sorted(public)))
                         if arg.startswith('-internalize-public-api-list=') else arg
                         for arg in step.get('args', [])]
            log = out / ('lowered-' + str(index) + '.log')
            execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step['plugins']],
                     '-passes=' + step['passes'], *arguments, source, '-o', target],
                    log, {**env, **step.get('env', {})})
            source = target
        # LLVM private helpers introduced during lowering must remain visible
        # as static ELF/BTF subprograms. C++ finalizes that identity and debug
        # signature without changing the helper body or source member policy.
        stage = 'component_subprograms'
        target = work / 'subprograms.bc'
        temporary.append(target)
        plugin = args.subprograms_plugin or args.linker.resolve().parent / 'subprograms.so'
        log = out / 'subprograms.log'
        execute([cfg.get('opt', 'opt'), '-load-pass-plugin=' + str(plugin.resolve()),
                 '-passes=ebpfos-component-subprograms,verify', source, '-o', target], log, env)
        source = target
        stage = 'entry_abi'
        log = out / 'entry-abi.log'
        execute([cfg.get('opt', 'opt'), '-load-pass-plugin=' + cfg['entry_plugin'],
                 '-passes=ebpfos-route-validate-entry,verify', source, '-disable-output'], log, env)
        stage = 'codegen'
        log = out / 'codegen.log'
        execute([cfg.get('llc', 'llc'), '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                 *cfg.get('llc_args', []), source, '-o', object_path], log, compiler_environment(cfg))
        stage = 'export_contract'
        log = out / 'export-contract.log'
        execute([*common, '--linked-object', object_path, '--entry-pairs', out / 'pairs.tsv',
                 '--plan-out', out / 'object-plan.json'], log, env)
        checked = json.loads((out / 'object-plan.json').read_text())
        contracts = checked['linked_object_check']
        summary['checked_native_context_exports'] = contracts['native_context_exports']
        summary['checked_typed_exports'] = contracts['exports'] - contracts['native_context_exports']
        stage = 'open'
        lib = ctypes.CDLL('libbpf.so.1')
        lib.libbpf_version_string.restype = ctypes.c_char_p
        summary['host_libbpf'] = lib.libbpf_version_string().decode()
        lib.bpf_object__open_file.argtypes, lib.bpf_object__open_file.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
        lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
        lib.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = lib.bpf_object__open_file(bytes(object_path), None)
        error = lib.libbpf_get_error(obj)
        if not obj or error:
            raise ValueError('libbpf open ' + str(error))
        lib.bpf_object__next_program.argtypes, lib.bpf_object__next_program.restype = [ctypes.c_void_p, ctypes.c_void_p], ctypes.c_void_p
        lib.bpf_program__name.argtypes, lib.bpf_program__name.restype = [ctypes.c_void_p], ctypes.c_char_p
        actual, program = set(), None
        try:
            while True:
                program = lib.bpf_object__next_program(obj, program)
                if not program:
                    break
                actual.add(lib.bpf_program__name(program).decode())
            if actual != {row['entry'] for row in table(out / 'entries.tsv')}:
                raise ValueError('compiler-selected admission roots differ from actual libbpf programs')
        finally:
            lib.bpf_object__close(obj)
        stage = 'opened'
        summary['programs'] = len(actual)
        summary['object'] = str(object_path)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        summary['reason'] = str(error) if isinstance(error, ValueError) else diagnostic(log, error)
    finally:
        summary['stage'] = stage
        if stage != 'opened':
            object_path.unlink(missing_ok=True)
        for path in temporary:
            if args.keep_final_ir and path == source:
                continue
            path.unlink(missing_ok=True)
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)
    return 0 if stage == 'opened' else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'native-abi', 'manifest', 'units', 'linker', 'state-plugin', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--publication-plugin', type=Path)
    parser.add_argument('--subprograms-plugin', type=Path, help='C++ finalizer; defaults to subprograms.so beside --linker')
    parser.add_argument('--provider-components', type=Path,
                        help='available component IDs; empty file preserves counted native imports')
    parser.add_argument('--component', required=True)
    parser.add_argument('--keep-final-ir', action='store_true', help='retain the last diagnostic bitcode in --work')
    raise SystemExit(build(parser.parse_args()))
