#!/usr/bin/env python3
"""Orchestrate C++ native cuts, typed entries and one BPF codegen per function.

No source, IR or ELF is generated or rewritten here. Execution and admission
are measured by the guest runner, never inferred from compiler outcomes.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import csv
import json
import os
from pathlib import Path
import resource
import subprocess

from completed_logs import compress_completed_logs
from resource_lock import shared_lock


def table(path):
    with Path(path).open(newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def write_table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('id', 'function', 'stage', 'reason', 'entry', 'object'),
                                delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def execute(argv, log, env=None, timeout=180, memory_heavy=False):
    with shared_lock('kernel-build') if memory_heavy else nullcontext():
        with log.open('w') as errors:
            result = subprocess.run(list(map(str, argv)), stdout=subprocess.PIPE, stderr=errors,
                                    text=True, env=env, timeout=timeout)
    log.with_suffix('.stdout').write_text(result.stdout)
    result.check_returncode()
    return result.stdout


def diagnostic(log, error):
    lines = log.read_text(errors='replace').splitlines() if log.exists() else []
    important = ('LLVM ERROR:', 'error:', 'Cannot select', 'unsupported', 'Not supported')
    return next((line.strip()[:500] for line in lines if any(word in line for word in important)),
                next((line.strip()[:500] for line in reversed(lines) if line.strip()), str(error)))


def compiler_environment(cfg):
    env = {**os.environ, **cfg.get('env', {})}
    if cfg.get('kop_ids'):
        # A frozen table is authoritative, including omitted descriptors.
        # Do not borrow optional IDs from another image's environment.
        env = {key: value for key, value in env.items()
               if not (key.startswith('P_X86_KOP_') and key.endswith('_BTF_ID'))}
        with Path(cfg['kop_ids']).open(newline='') as stream:
            for name, value in csv.reader(stream, delimiter='\t'):
                env['P_X86_KOP_' + name.upper() + '_BTF_ID'] = value
    return env


def prepare_koperation_data(cfg, out):
    """Ask the configured C++ lifter to emit its L1 data and MC manifests."""
    lifter = cfg.get('lowering', {}).get('lifter')
    if not lifter:
        return cfg
    data = out / 'koperation-data'
    env = compiler_environment(cfg)
    env.pop('P_X86_KOP_CANDIDATES', None)
    env['P_X86_KOP_DATA_OUT'] = str(data)
    execute([cfg.get('opt', 'opt'), '-load-pass-plugin=' + lifter,
             '-passes=p-x86-koperation-data,verify', '-disable-output', cfg['input']],
            out / 'koperation-data.log', env, cfg.get('extract_timeout', 900), memory_heavy=True)
    return {**cfg, 'koperation_data': str(data)}


def prepare_native_identities(cfg, out):
    """Resolve source-local callback identities using the live ELF in C++."""
    tool = cfg.get('native_identity_tool')
    if not tool:
        return cfg
    addresses = out / 'native-identities.tsv'
    execute([tool, cfg.get('runtime_btf', cfg['btf']), cfg['input'],
             cfg['native_addresses'], addresses], out / 'native-identities.log',
            timeout=cfg.get('extract_timeout', 900), memory_heavy=True)
    return {**cfg, 'native_addresses': str(addresses),
            'env': {**cfg.get('env', {}), 'EBPFOS_NATIVE_ADDRESSES': str(addresses)}}


def lowering_steps(cfg):
    """Run the retained census's C++ lowering sequence, before link/codegen."""
    if not cfg.get('lowering'):
        return cfg.get('steps', [])
    plugins = cfg['lowering']
    def step(plugin, passes, **extra):
        return dict(stage='lower', plugins=[plugins[plugin]], passes=passes, **extra)
    loops = []
    if plugins.get('loops'):
        loops.append(step('loops', 'p-loop-iterators,p-loop-steps,verify'))
    return [step('sections', 'u-section-conventions,verify', env={'U_SECTION_EARLY': '1'}),
            step('machine', 'u-machine-imports,verify'),
            *([step('context_pairs', 'u-context-pairs,verify',
                    env={'U_CONTEXT_PAIRS': cfg['context_pairs']})]
              if plugins.get('context_pairs') and cfg.get('context_pairs') else []),
            step('sections', 'u-section-conventions,verify'),
            step('lifter', 'p-x86-lower,p-x86-aggregate-imports,globaldce,verify'),
            *loops,
            *cfg.get('steps', [])]


def cohort_rows(cfg, units):
    names = [row['function'] for row in table(cfg['cohort'])]
    if len(set(names)) != len(names):
        raise ValueError('duplicate function in cohort')
    inventory = {row['function']: row for row in table(units / 'functions.tsv')}
    return [dict(inventory.get(name, {'id': '', 'unit': ''}), function=name) for name in names]


def refresh_context_pairs(cfg, work, out):
    if cfg.get('program_type') == 'TRACING' and cfg.get('lowering', {}).get('context_pairs'):
        execute([cfg['cut_authority'], '--context-pairs',
                 cfg.get('runtime_btf', cfg['btf']), work / 'units/bindings.tsv',
                 work / 'context-defs.inc', work / 'context-ids.inc',
                 work / 'context-pairs.tsv',
                 *(['--effect-btf', cfg['btf']]
                   if cfg.get('runtime_btf', cfg['btf']) != cfg['btf'] else [])],
                out / 'context-pairs.log')


def extract(cfg, work, out):
    units = work / 'units'
    units.mkdir(exist_ok=True)
    temporary = []
    try:
        source = Path(cfg['input'])
        env = compiler_environment(cfg)
        for index, step in enumerate(cfg.get('whole_steps', [])):
            target = work / ('whole-' + str(index) + '.bc')
            temporary.append(target)
            execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step.get('plugins', [])],
                     '-passes=' + step['passes'], *step.get('args', []), source, '-o', target],
                    out / ('whole-' + str(index) + '.log'), {**env, **step.get('env', {})},
                    cfg.get('extract_timeout', 900), memory_heavy=True)
            source = target
        common = [cfg['splitter'], '--input', source, '--out', units]
        execute(common, out / 'inventory.log', timeout=cfg.get('extract_timeout', 900),
                memory_heavy=True)
        rows = cohort_rows(cfg, units)
        selection = work / 'selection.txt'
        selection.write_text(''.join(row['id'] + '\n' for row in rows if row['id']))
        cut = [*common, '--selection-file', selection, '--cut-native-callees',
               '--native-addresses', cfg['native_addresses'],
               '--native-btf-functions', cfg['native_btf_functions'],
               *cfg.get('split_args', [])]
        non_sleeping = work / 'non-sleeping-functions.txt'
        if cfg.get('cut_authority') and cfg['program_type'] == 'TRACING':
            cut.extend(['--non-sleeping-functions', non_sleeping])
        argument_writes = work / 'argument-writes.tsv'
        if cfg.get('argument_write_contracts'):
            cut.extend(['--argument-writes', argument_writes])
        execute(cut, out / 'extract.log', timeout=cfg.get('extract_timeout', 900),
                memory_heavy=True)
        def clear_units():
            for row in table(units / 'functions.tsv'):
                if row['unit']:
                    Path(row['unit']).unlink(missing_ok=True)
        if cfg.get('cut_authority'):
            program_type = cfg['program_type']
            authority = work / 'native-authority.tsv'
            command = [cfg['cut_authority'], cfg.get('runtime_btf', cfg['btf']), units / 'bindings.tsv',
                       work / 'native-imports.inc', authority,
                       str(cfg.get('cut_authority_max_entries', 256))]
            if cfg.get('cut_authority_priority'):
                command.append(cfg['cut_authority_priority'])
            command.extend(['--program-type', program_type])
            if program_type == 'TRACING':
                command.extend(['--non-sleeping-functions', non_sleeping])
            if cfg.get('argument_write_contracts'):
                command.extend(['--argument-writes', argument_writes])
            execute(command, out / 'cut-authority.log')
            if cfg.get('filter_native_authority', True):
                clear_units()
                cut.extend(['--native-authority-report', authority])
                execute(cut,
                        out / 'extract-authorized.log',
                        timeout=cfg.get('extract_timeout', 900), memory_heavy=True)
        if cfg.get('provider_coverage'):
            if not cfg.get('cut_authority'):
                raise ValueError('provider_coverage requires cut_authority')
            targets = work / 'provider-targets.tsv'
            execute([cfg['cut_authority'], '--provider-targets',
                     cfg['provider_coverage'], units / 'bindings.tsv',
                     units / 'functions.tsv', targets],
                    out / 'provider-targets.log')
            clear_units()
            cut.extend(['--provider-coverage', cfg['provider_coverage'],
                        '--provider-targets', targets])
            execute(cut, out / 'extract-provider.log',
                    timeout=cfg.get('extract_timeout', 900), memory_heavy=True)
        if cfg.get('cut_authority'):
            # The first table authorizes the provisional cut. Source fallbacks
            # and provider bindings remove some of those imports, so emit the
            # image registration table from the final binding manifest too.
            # The native-round driver compares this exact table with Kbuild.
            execute(command, out / 'cut-authority-final.log')
            refresh_context_pairs(cfg, work, out)
            if cfg.get('field_ownership'):
                execute([cfg['cut_authority'], '--field-declarations', cfg.get('runtime_btf', cfg['btf']),
                         units / 'functions.tsv', cfg['field_ownership'],
                         out / 'field-declarations.tsv', out / 'field-load',
                         program_type], out / 'field-declarations.log')
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)


def prepare_abi(cfg, work, out):
    """Let libbpf and the native C frontend produce the ABI dictionary."""
    if cfg.get('native_abi'):
        return cfg
    names = work / 'names.txt'
    names.write_text('\n'.join(row['function'] for row in table(cfg['cohort'])) + '\n')
    declarations = work / 'native-abi.c'
    native = work / 'native-abi.bc'
    env = {**compiler_environment(cfg), 'EBPFOS_ROUTE_BTF': cfg['btf'],
           'EBPFOS_ROUTE_COHORT': str(names),
           'EBPFOS_ROUTE_NATIVE_DECLARATIONS': str(declarations)}
    report = execute([cfg.get('opt', 'opt'),
                      '-load-pass-plugin=' + cfg['native_abi_plugin'],
                      '-passes=ebpfos-route-native-abi', '-disable-output', cfg['input']],
                     out / 'native-declarations.log', env,
                     cfg.get('extract_timeout', 900), memory_heavy=True)
    (out / 'native-declarations.json').write_text(json.dumps(json.loads(report), indent=2) + '\n')
    execute([cfg.get('clang', 'clang'), '-O2', '-g', '-mno-sse', '-mno-sse2',
             '-mno-mmx', '-mno-red-zone', '-fno-pic', '-fno-pie', '-mcmodel=kernel',
             '-ffreestanding', '-fno-builtin', *cfg.get('native_cflags', []),
             '-emit-llvm', '-c', declarations, '-o', native],
            out / 'native-abi.log', timeout=cfg.get('compile_timeout', 180))
    return {**cfg, 'native_abi': str(native)}


def entry_command(cfg, source, output=None):
    return [cfg.get('opt', 'opt'), '-load-pass-plugin=' + cfg['entry_plugin'],
            '-passes=ebpfos-route-entry,verify', source,
            *(['-o', output] if output else ['-disable-output'])]


def entry_environment(cfg, name=None):
    env = {**compiler_environment(cfg), 'EBPFOS_ROUTE_BTF': cfg['btf'],
           'EBPFOS_ROUTE_NATIVE_ABI': cfg['native_abi']}
    env.pop('EBPFOS_ROUTE_SYMBOL', None)
    env.pop('EBPFOS_ROUTE_COHORT', None)
    if name:
        env['EBPFOS_ROUTE_SYMBOL'] = name
    return env


def inspect(cfg, work, out):
    """Whole-source entry coverage diagnostic; no object or execution count."""
    cfg = prepare_abi(cfg, work, out)
    names = [row['function'] for row in table(cfg['cohort'])]
    selection = work / 'names.txt'
    selection.write_text('\n'.join(names) + '\n')
    env = entry_environment(cfg)
    env['EBPFOS_ROUTE_COHORT'] = str(selection)
    report = json.loads(execute(entry_command(cfg, cfg['input']), out / 'entry.log', env,
                                timeout=cfg.get('extract_timeout', 900), memory_heavy=True))
    (out / 'entries.json').write_text(json.dumps(report, indent=2) + '\n')
    failures = Counter(report[name]['error'] for name in names if 'error' in report[name])
    summary = {'cohort': len(names), 'entry_ready': len(names) - sum(failures.values()),
               'entry_failures': dict(failures), 'built': None, 'accepted': None,
               'loaded': None, 'running': None, 'compiled_calls': None, 'fallbacks': None,
               'note': 'Host LLVM entry diagnostic only; no BPF codegen or guest run.'}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


def build_one(row, cfg, work, out):
    result = dict(id=row['id'], function=row['function'], stage='extract', reason='', entry='', object='')
    folder = work / 'functions' / row['id'] if row['id'] else work / 'missing' / row['function']
    folder.mkdir(parents=True, exist_ok=True)
    log = out / ((row['id'] or row['function']) + '.log')
    program_report = None
    program_metadata = out / (row['id'] + '-program-entry.json')
    try:
        if not row['unit'] or not Path(row['unit']).exists():
            result['reason'] = ('unavailable_native_import' if
                                int(row.get('unavailable_native_imports', '0')) else
                                'source unit missing from C++ cut')
            return result
        source = Path(row['unit'])
        env = entry_environment(cfg, row['function'])
        for index, step in enumerate(cfg.get('pre_entry_steps', [])):
            result['stage'] = step.get('stage', 'lower')
            target = folder / ('before-entry-' + str(index) + '.bc')
            log = out / (row['id'] + '-before-entry-' + str(index) + '.log')
            execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step.get('plugins', [])],
                     '-passes=' + step['passes'], *step.get('args', []), source, '-o', target],
                    log, {**env, **step.get('env', {})}, cfg.get('compile_timeout', 180))
            if index:
                source.unlink()
            source = target
        result['stage'] = 'entry'
        log = out / ((row['id'] or row['function']) + '.log')
        target = folder / 'entry.bc'
        report = json.loads(execute(entry_command(cfg, source, target), log, env))
        if source != Path(row['unit']):
            source.unlink()
        source = target
        (out / (row['id'] + '-entry.json')).write_text(json.dumps(report, indent=2) + '\n')
        record = report[row['function']]
        if 'error' in record:
            result['reason'] = record['error']
            return result
        result['entry'] = record['entry']
        for index, step in enumerate(cfg.get('entry_steps', [])):
            target = folder / ('entry-' + str(index) + '.bc')
            log = out / (row['id'] + '-entry-' + str(index) + '.log')
            output = execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step['plugins']],
                     '-passes=' + step['passes'], *step.get('args', []), source, '-o', target],
                    log, {**env, **step.get('env', {})}, cfg.get('compile_timeout', 180))
            if step.get('report'):
                program_report = json.loads(output)
                record = program_report[row['function']]
                if 'error' in record:
                    result['reason'] = record['error']
                    return result
                result['entry'] = record['entry']
            source.unlink()
            source = target
        # These are LLVM pass invocations, supplied by their owning lanes. No
        # synthetic probe entry, signature-dependent adapter or bytecode repair.
        for index, step in enumerate(lowering_steps(cfg)):
            result['stage'] = step['stage']
            target = folder / (str(index) + '.bc')
            step_log = out / (row['id'] + '-' + str(index) + '.log')
            log = step_log
            execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step.get('plugins', [])],
                     '-passes=' + step['passes'], *step.get('args', []), source, '-o', target],
                    log, {**env, **step.get('env', {})}, cfg.get('compile_timeout', 180))
            source.unlink()
            source = target
        # Private-call packing previously changed the published native ABI.
        # Validate the actual final export through I's C++ pass, then emit
        # that same bitcode once. Validation never rewrites the object.
        result['stage'] = 'entry_abi'
        log = out / (row['id'] + '-entry-abi.log')
        validator = cfg.get('entry_validation', {
            'plugin': cfg['entry_plugin'], 'passes': 'ebpfos-route-validate-entry,verify'})
        execute([cfg.get('opt', 'opt'), '-load-pass-plugin=' + validator['plugin'],
                 '-passes=' + validator['passes'], '-disable-output', source],
                log, env, cfg.get('compile_timeout', 180))
        result['stage'] = 'codegen'
        obj = work / 'objects' / (row['id'] + '.o')
        log = out / (row['id'] + '-codegen.log')
        execute([cfg.get('llc', 'llc'), '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                 *cfg.get('llc_args', []), source, '-o', obj], log, env,
                cfg.get('compile_timeout', 180))
        if program_report is not None:
            program_metadata.write_text(json.dumps(program_report, indent=2) + '\n')
        result.update(stage='built', object=str(obj))
    except (subprocess.SubprocessError, ValueError, KeyError, OSError) as error:
        result['reason'] = diagnostic(log, error)
    finally:
        if result['stage'] != 'built':
            (work / 'objects' / (row['id'] + '.o')).unlink(missing_ok=True)
        if result['stage'] != 'built' or program_report is None:
            program_metadata.unlink(missing_ok=True)
        for path in folder.glob('*.bc'):
            path.unlink()
        # The diagnostic has been recorded and every compiler log is closed.
        # Do this in the worker: ordered pool.map may still await an earlier
        # function while other workers finish large dumps. Retention errors
        # propagate out of finally instead of becoming compiler rejections.
        compress_completed_logs(out, row['id'] or row['function'])
    return result


def build(cfg, work, out):
    pairs = work / 'context-pairs.tsv'
    if pairs.exists() and cfg.get('lowering', {}).get('context_pairs'):
        cfg = {**cfg, 'context_pairs': str(pairs)}
    cfg = prepare_koperation_data(cfg, out)
    cfg = prepare_abi(cfg, work, out)
    # Native call-site compilation needs this same ABI dictionary and C++
    # recipe. Record effective compiler inputs, not a second code generator.
    (out / 'compiler-config.json').write_text(json.dumps(cfg, indent=2) + '\n')
    (work / 'objects').mkdir(exist_ok=True)
    rows = cohort_rows(cfg, work / 'units')
    results = []
    with ThreadPoolExecutor(max_workers=min(cfg.get('jobs', 4), 4)) as pool:
        for row in pool.map(lambda row: build_one(row, cfg, work, out), rows):
            results.append(row)
            write_table(out / 'build.tsv', results)
            print(row['function'], row['stage'], flush=True)
    with (out / 'outcomes.tsv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('function', 'first_failure_stage', 'first_failure', 'detail'),
                                delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for row in results:
            writer.writerow({'function': row['function'],
                             'first_failure_stage': '' if row['stage'] == 'built' else row['stage'],
                             'first_failure': '' if row['stage'] == 'built' else row['reason'],
                             'detail': row['reason']})
    summary = {'cohort': len(results), 'built': sum(r['stage'] == 'built' for r in results),
               'failures': dict(Counter(r['stage'] for r in results if r['stage'] != 'built')),
               'accepted': None, 'loaded': None, 'running': None,
               'compiled_calls': None, 'fallbacks': None}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


def require_guest(cfg, command_key='guest_command'):
    if cfg.get('entry_mode') == 'native':
        raise ValueError('native ABI objects are a compiler baseline, not L1 context programs; '
                         'execution remains unmeasured')
    if not cfg.get(command_key):
        raise ValueError(command_key + ' not configured; execution remains unmeasured')


def run_guest(cfg, work, out, command_key='guest_command'):
    # S's runner receives exactly these objects; it must not compile a second
    # signature-dependent route or prefilter using the retired census.
    require_guest(cfg, command_key)
    env = {**os.environ, **cfg.get('env', {}), 'UNIFIED_OBJECTS': str(work / 'objects'),
           'UNIFIED_BUILD_TABLE': str(out / 'build.tsv'), 'UNIFIED_OUT': str(out),
           'UNIFIED_COHORT': cfg['cohort'], 'UNIFIED_OUTCOMES': str(out / 'outcomes.tsv'),
           'UNIFIED_BTF': cfg['btf'], 'UNIFIED_ENTRY_REPORTS': str(out),
           'UNIFIED_COMPILER_CONFIG': str(out / 'compiler-config.json'),
           'UNIFIED_GUEST_TIMEOUT': str(cfg.get('guest_timeout', 900))}
    if (out / 'field-load').exists():
        env['UNIFIED_FIELD_DECLS'] = str(out / 'field-load')
    guest_error = None
    output = ''
    try:
        # The driver owns the guest deadline after acquiring kvm.lock. An
        # outer timeout would kill a queued driver, or orphan its running QEMU.
        output = execute(cfg[command_key], out / 'guest-driver.log', env, timeout=None)
    except (subprocess.SubprocessError, OSError) as error:
        guest_error = error
    if cfg.get('report_command'):
        try:
            print(execute(cfg['report_command'], out / 'report.log', env), end='')
        except (subprocess.SubprocessError, OSError):
            # Both diagnostics remain in their logs. Missing/incomplete guest
            # evidence may also reject reporting; retain the guest's first error.
            if guest_error is None:
                raise
    if guest_error is not None:
        raise guest_error
    return output


def round_run(cfg, work, out):
    require_guest(cfg)
    extract(cfg, work, out)
    build(cfg, work, out)
    run_guest(cfg, work, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--phase', choices=('extract', 'context', 'abi', 'inspect', 'build', 'admit', 'run', 'round'), required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    cfg = json.loads(args.config.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    if args.phase in ('extract', 'build', 'round'):
        cfg = prepare_native_identities(cfg, out)
    {'extract': extract, 'context': refresh_context_pairs, 'abi': prepare_abi, 'inspect': inspect, 'build': build,
     'admit': lambda c, w, o: run_guest(c, w, o, 'load_command'),
     'run': run_guest, 'round': round_run}[args.phase](cfg, work, out)


if __name__ == '__main__':
    main()
