#!/usr/bin/env python3
"""Reuse a frozen canonical compiler pipeline for an indirect-dispatch round.

All canonical names are reported. Existing preflight exclusions are reused:
indirect dispatch adds declarations and ordinary BPF IR, not new asm bodies.
The original matching IR is annotated before its usual direct-call extraction.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/componentizer/whole_kernel'))


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def compile_configuration(compile_unit, inputs, table, kop_env, recorded=None):
    """Adapt saved driver APIs; classification is report metadata only."""
    fields = ('kind', 'asm_or_intrinsic_b64', 'constraints_b64',
              'signature_b64', 'side_effect', 'call_kind')
    table_rows = {tuple(row[name] for name in fields): row for row in rows(table)}
    reports = {row['form_id']: row for row in rows(recorded)} if recorded else {}
    def classify(row):
        # Older reporting callbacks omit side_effect/call_kind. Copy metadata
        # only when the fields they supply select one recorded table row.
        matches = [saved for key,saved in table_rows.items()
                   if all(name not in row or row[name] == value
                          for name,value in zip(fields, key))]
        saved = matches[0] if len(matches) == 1 else {}
        metadata = reports.get(saved.get('id'), saved)
        return (metadata.get('semantic_class', 'not_recorded'),
                metadata.get('status', 'not_recorded'))
    parameters = inspect.signature(compile_unit).parameters
    reserved = {'row', 'base', 'plugins', 'bound_pairs', 'p_table', 'runtime',
                'form_rules', 'classify', 'kop_env'}
    options = {key:value for key,value in inputs.items()
               if key in parameters and key not in reserved}
    options['kop_env'] = kop_env
    options['entry_mode'] = inputs.get('global_data_probe',
                                      inputs.get('entry_mode', 'syscall'))
    if 'form_rules' in parameters:
        options['form_rules'] = {key:row['lowering'] for key,row in table_rows.items()}
    if 'classify' in parameters:
        options['classify'] = classify
    return options


def emit_cpp_data(base, plugin, module, out):
    # The frozen header accompanies snapshots with the compiled C++ data pass.
    # Historical plugins still use their retained data; no generator is loaded.
    if not (base / 'koperation_data.h').is_file():
        return
    with (out / 'koperation-data.log').open('w') as log:
        subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
                        '-passes=p-x86-koperation-data,verify', '-disable-output',
                        str(module)], stdout=log, stderr=log,
                       env={**os.environ, 'P_X86_KOP_DATA_OUT': str(out / 'koperation-data')},
                       check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pipeline', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--abi-plugin', type=Path,
                        help='override the frozen ABI packer for a measured compiler fix')
    parser.add_argument('--addresses', type=Path, required=True)
    parser.add_argument('--kop-ids', type=Path, required=True)
    parser.add_argument('--recorded-koperations', type=Path,
                        help='saved candidates.tsv metadata; IDs refer to the frozen machine table')
    parser.add_argument('--pairs', type=Path, required=True)
    parser.add_argument('--component-exports', type=Path,
                        help='native-to-provider bindings with bodies supplied in extracted IR')
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--cache-dir', type=Path, default=ROOT / '.build/m2-busybox-canonical',
                        help='reuse the shared hash-checked canonical image and IR')
    parser.add_argument('--dispatch-stage', choices=('codegen', 'pre-abi'), default='pre-abi',
                        help='codegen runs after specialization; pre-abi uses source signatures')
    args = parser.parse_args()
    base, out = args.pipeline.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = ROOT / '.build/i-indirect'
    work.mkdir(parents=True, exist_ok=True)
    inputs = json.loads((base / 'inputs.json').read_text())
    cache = args.cache_dir.resolve()
    # Rebuilds can reuse the old temporary paths with different bytes. Prefer
    # the retained cohort; canonical.py still checks its original hashes.
    source_ir = cache / 'linked-ir.bc'
    source_image = cache / 'image.bzImage'
    subprocess.run([sys.executable, str(ROOT / 'experiments/m2-busybox-set/canonical.py'),
                    '--ir', str(source_ir) if source_ir.is_file() else inputs['ir'],
                    '--image', str(source_image) if source_image.is_file() else inputs['image'],
                    '--cache-dir', str(cache),
                    '--functions-out', str(out / 'functions.txt')], check=True)
    inputs['ir'] = str(source_ir)
    inputs['image'] = str(source_image)
    revision = (base / 'driver-revision.txt').read_text().strip()
    source = subprocess.check_output(['git', 'show', revision +
                                     ':tools/componentizer/whole_kernel/run.py'], cwd=ROOT)
    driver = type(sys)('indirect_census_driver')
    driver.__file__ = str(ROOT / 'tools/componentizer/whole_kernel/run.py')
    exec(compile(source, driver.__file__, 'exec'), driver.__dict__)
    plugins = {}
    for key in ('f', 'p', 'u', 'abi', 'machine', 'prune', 'root', 'context', 'inline', 'irq'):
        if key == 'abi' and args.abi_plugin:
            plugins[key] = args.abi_plugin.resolve()
            continue
        path = base / (key + '.so')
        if not path.exists(): continue
        frozen = work / (key + '.so')
        shutil.copyfile(path, frozen)
        plugins[key] = frozen
    if args.abi_plugin:
        plugins['abi'] = args.abi_plugin.resolve()
    for name in ('root-map.bc', 'arena.ll', 'machine-table.tsv'):
        shutil.copyfile(base / name, work / name)
    plugins['root_map'] = work / 'root-map.bc'
    table, runtime = work / 'machine-table.tsv', work / 'arena.ll'
    emit_cpp_data(base, plugins['p'], source_ir, out)
    kop = {}
    for line in args.kop_ids.read_text().splitlines():
        name, ident = line.split('\t')
        kop['P_X86_KOP_' + name.upper() + '_BTF_ID'] = ident
    kwargs = compile_configuration(driver.compile_unit, inputs, table, kop,
                                   args.recorded_koperations)
    command = driver.command
    dispatch_env = {'EBPFOS_NATIVE_ADDRESSES': str(args.addresses.resolve()),
                    'U_BOUND_PAIRS': str(args.pairs.resolve())}
    if args.component_exports:
        dispatch_env['EBPFOS_COMPONENT_EXPORTS'] = str(args.component_exports.resolve())
    lowered = set()
    def late_dispatch_command(argv, log, env=None, timeout=120):
        if str(argv[0]) == 'llc' and '-filetype=obj' in argv:
            current = Path(argv[-3])
            if current not in lowered and current.exists():
                revised = current.with_name(current.stem + '-dispatch.bc')
                rc = command(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                              '-load-pass-plugin=' + str(plugins['abi']),
                              '-passes=ebpfos-indirect-dispatch,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify', current, '-o', revised],
                             log.with_name('indirect-' + log.name),
                             {**(env or os.environ), **dispatch_env}, timeout)
                if rc:
                    log.write_text('indirect_dispatch_failed; see indirect-' + log.name + '\n')
                    return rc
                revised.replace(current)
                lowered.add(current)
        return command(argv, log, env, timeout)
    def dispatch_command(argv, log, env=None, timeout=120):
        argv = list(argv)
        for i, option in enumerate(argv):
            if str(option).startswith('-internalize-public-api-list=') and \
                    'i_native_calls' not in str(option).split('=', 1)[1].split(','):
                argv[i] = str(option) + ',i_native_calls'
        if args.dispatch_stage == 'codegen':
            return late_dispatch_command(argv, log, env, timeout)
        # Dispatch must see source signatures. The ordinary ABI pass then packs
        # its new direct edges, including the private fault-result ABI.
        passes = next((i for i, value in enumerate(argv)
                       if str(value).startswith('-passes=') and
                       'ebpfos-arena-abi' in str(value)), None)
        if str(argv[0]) != 'opt' or passes is None:
            return command(argv, log, env, timeout)
        argv = list(argv)
        argv[passes] = '-passes=ebpfos-indirect-dispatch,' + str(argv[passes])[8:]
        argv.insert(1, '-load-pass-plugin=' + str(args.plugin.resolve()))
        lowering_env = {**(env or os.environ), **dispatch_env}
        return command(argv, log, lowering_env, timeout)
    driver.command = dispatch_command
    names = set((out / 'functions.txt').read_text().splitlines())
    inventory = rows(base / 'inventory/functions.tsv')
    chosen = [row for row in inventory if row['function'] in names]
    if len(chosen) != len(names): raise RuntimeError('canonical inventory join changed')
    excluded = {row['id']: row for row in rows(base / 'preflight.tsv')}
    original = {row['id']: row for row in rows(base / 'coverage.tsv')}
    results = [dict(original[row['id']]) for row in chosen if row['id'] in excluded]
    driver.save_coverage(results, out)
    (out / 'objects').mkdir(exist_ok=True)
    selected = [row for row in chosen if row['id'] not in excluded]
    selection = work / 'indirect-selection.txt'
    selection.write_text(''.join(row['id'] + '\n' for row in selected))
    annotated = work / 'indirect-lto.bc'
    with (out / 'indirect-candidates.log').open('w') as log:
        subprocess.run(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-indirect-candidates,verify', inputs['ir'],
                        '-o', str(annotated)], stdout=log, stderr=log, check=True)
    (out / 'inputs.json').write_text(json.dumps(dict(inputs, indirect_plugin=str(args.plugin.resolve()),
        abi_plugin=str(plugins['abi']),
        native_addresses=str(args.addresses.resolve()), kop_ids=str(args.kop_ids.resolve()),
        component_exports=str(args.component_exports.resolve()) if args.component_exports else None,
        pipeline=str(base), dispatch_stage=args.dispatch_stage,
        recorded_koperations=str(args.recorded_koperations.resolve())
            if args.recorded_koperations else None), indent=2) + '\n')
    stream = work / 'stream'
    stream.mkdir(exist_ok=True)
    try:
        with (out / 'split.log').open('w') as log, ThreadPoolExecutor(max_workers=args.workers) as pool:
            process = subprocess.Popen([str(base / 'split'), '--input', str(annotated),
                '--out', str(stream), '--selection-file', str(selection), '--constant-callbacks'],
                stdout=subprocess.PIPE, stderr=log, text=True)
            iterator = None
            pending = []
            def finish():
                row, future, unit = pending.pop(0)
                result = future.result()
                result['link_unit'] = 'vmlinux'
                result.pop('unit', None); result.pop('constant_callback_args', None)
                results.append(result)
                driver.save_coverage(results, out)
                Path(unit).unlink(missing_ok=True)
                print(len(results), row['function'], result['first_failure'], flush=True)
            for line in process.stdout:
                if not line.startswith('READY\t'): continue
                _, ident, unit = line.rstrip().split('\t', 2)
                if iterator is None:
                    manifest = (stream / 'functions.tsv').open()
                    iterator = csv.DictReader(manifest, delimiter='\t')
                for row in iterator:
                    if row['id'] == ident: break
                else: raise RuntimeError('missing streamed unit ' + ident)
                row = dict(row, unit=unit)
                if row['function'] != original[ident]['function']:
                    raise RuntimeError('annotation changed splitter id ' + ident + ': ' +
                                       original[ident]['function'] + ' -> ' + row['function'])
                future = pool.submit(driver.compile_unit, row, out, plugins, args.pairs.resolve(),
                    table, runtime, **kwargs)
                pending.append((row, future, unit))
                if len(pending) >= args.workers: finish()
            while pending: finish()
            if process.wait(): raise RuntimeError('splitter failed')
            if iterator is not None: manifest.close()
        ready = [row for row in results if row['bpf_codegen'] == 'pass']
        for batch, offset in enumerate(range(0, len(ready), 100)):
            driver.load_batch(ready[offset:offset + 100], out, Path(inputs['image']), batch, 60,
                ROOT / '.build/libbpf-syscall-probe/build/libbpf.a', kwargs['entry_mode'])
            driver.save_coverage(results, out)
        print('DONE canonical=', len(results), 'compiled=', len(ready),
              'verified=', sum(row['verified'] == 'pass' for row in results), flush=True)
    finally:
        annotated.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
