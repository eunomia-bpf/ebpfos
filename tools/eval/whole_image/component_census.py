"""Compile and measure the compiler's components in KVM.

The source-image compiler and production image loader own packaging and load
contracts. This module schedules them and reports their raw failures; it never
predicts loadability from another function's compilation result.
"""
from collections import Counter, defaultdict
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

from runtime.link.components import Components
from runtime.link.image import prepare
from runtime.link.image_source import compile_components
from tools.kvm_guest import guest, wait_for_guest_memory
from tools.eval.whole_image.subprograms import verdicts
from tools.eval.whole_image.verifier_diagnostics import classify, message, verifier_failure
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[3]
TIER_ORDER = {'verified': 0, 'trusted': 1, 'native': 2}


def packed(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(value, mtime=0))


def read(path):
    path = Path(path)
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == '.gz' else data


def failed_member(text, members):
    """Attribute only a compiler-named member, never an arbitrary group root."""
    patterns = [r'(?:missing source member|native entry needs physical ABI lowering|native import needs its original C register ABI): ([^\s]+)',
                r'(?m)^In function:\s*([^\s]+)',
                r'(?:in function|function|Function|func):? [\'\"]([^\'\"]+)[\'\"]']
    for pattern in patterns:
        for found in re.finditer(pattern, text):
            if found[1] in members:
                return found[1]
    return None


def compile_failure(component, refusal, output, ordinal):
    output = Path(refusal.get('census_compile_root', output))
    ordinal = refusal.get('census_local_index', ordinal)
    if refusal['reason'].startswith('component is not replaceable'):
        reason = 'boot_only' if component.get('boot_only') else (
            'native_only_holder' if component.get('native_only_holders') else
            'unbound_entry' if component.get('unbound_entries') else
            'incomplete_inline_ranges' if not component.get('inline_ranges_complete', True) else
            'component_not_replaceable')
        names = component.get('native_only_holders', []) or component.get('unbound_entries', [])
        return dict(stage='discovery', failure_class=reason,
                    failed_member=names[0] if len(names) == 1 and names[0] in component['members'] else None,
                    diagnostic=refusal['reason'])
    if refusal['reason'].startswith('source extraction'):
        text = (output/'extract.log').read_text(errors='replace')
        marker = 'COMPONENT '+str(ordinal)+' '
        text = text.split(marker, 1)[-1].split('\nCOMPONENT ', 1)[0]
        stage = 'extract'
    else:
        directory = output/f'component-{ordinal}'
        # compile_trusted retains the failed command and its full diagnostics.
        command = list(map(str, refusal.get('command', ())))
        candidates = []
        for record in directory.glob('*.json'):
            if record.name == 'component.json':
                continue
            try:
                if json.loads(record.read_text()) == command:
                    candidates.append(record.with_suffix('.log'))
            except (ValueError, OSError):
                continue
        log = next((p for p in candidates if p.is_file()), None)
        text = log.read_text(errors='replace') if log else refusal['reason']
        stage = log.stem.split('.')[-1] if log else 'compile'
    diagnostic = message(text)
    from tools.eval.whole_image.report import compiler_cause
    category, _ = compiler_cause(dict(compiled=False, compiler_stage=stage), text)
    # These extractor diagnostics name the unavailable symbol after a colon.
    # The symbol is attribution, not a separate failure class per callee.
    for prefix, common in [('missing source member:', 'missing_source_member'),
                           ('native entry needs physical ABI lowering:', 'native_entry_abi'),
                           ('native import needs its original C register ABI:', 'native_import_abi')]:
        if prefix in text:
            category = common
            break
    return dict(stage=stage, failure_class=category,
                failed_member=failed_member(text, component['members']), diagnostic=diagnostic)


def load_verdict(component, verified, trusted, verified_log='', trusted_log=''):
    """A successful body check alone never admits a failed component object."""
    checks = verdicts(verified_log, verified['rc'] != 0, verifier_failure)
    failed = next((c for c in checks if c['verdict'] == 'rejected'
                   and c['function'] in component['members']), None)
    if verified['rc'] != 0 and not (trusted and trusted['rc'] == 0):
        if not (trusted and trusted.get('native_error')):
            from runtime.link.pipeline import PipelineBug
            raise PipelineBug('component load failed without a JIT emission verdict: '+
                              json.dumps(dict(verified=verified, trusted=trusted)))
    tier = 'verified' if verified['rc'] == 0 else 'trusted' if trusted and trusted['rc'] == 0 else 'native'
    failure = None
    if verified.get('outcome') in {'timeout', 'kernel_fault'}:
        failure = dict(stage='measurement', failure_class='verified_load_'+verified['outcome'],
                       failed_member=None, diagnostic=verified['diagnostic'])
    elif verified['rc']:
        diagnostic, _ = verifier_failure(verified_log)
        failure = dict(stage='verifier' if failed else 'verified_load', failure_class=classify(diagnostic),
                       failed_member=failed['function'] if failed else failed_member(diagnostic, component['members']),
                       diagnostic=diagnostic)
        if verified.get('verifier_log_full') and verified['rc'] == -28:
            failure.update(stage='diagnostic', failure_class='verifier_log_full')
    if tier == 'native' and trusted and trusted.get('outcome') in {'timeout', 'kernel_fault'}:
        failure = dict(stage='measurement', failure_class='trusted_load_'+trusted['outcome'],
                       failed_member=None, diagnostic=trusted['diagnostic'], verified_failure=failure)
    elif tier == 'native' and trusted:
        diagnostic, _ = verifier_failure(trusted_log)
        # Preserve the proof failure separately from a later trusted fixup or
        # relocation failure. Neither is a host dependency-screen verdict.
        failure = dict(stage='trusted_load', failure_class=classify(diagnostic),
                       failed_member=failed_member(diagnostic, component['members']),
                       diagnostic=diagnostic, verified_failure=failure)
    return dict(tier=tier, failure=failure, body_checks=checks,
                verified_load=verified, trusted_load=trusted)


def function_rows(components, records):
    copies = defaultdict(list)
    for component, record in zip(components, records):
        for name in component['members']:
            copies[name].append((component['id'], record))
    for name, instances in sorted(copies.items()):
        # Shared private members may appear in several objects. The headline
        # uses the weakest resident copy, while keeping every copy's outcome.
        tier = max((record['tier'] for _, record in instances), key=TIER_ORDER.get)
        yield dict(function=name, tier=tier, component_copies=len(instances),
                   compiled=any(record.get('compiled', False) for _, record in instances),
                   compiled_component_copies=sum(bool(record.get('compiled')) for _, record in instances),
                   verifier_scope_options=None,
                   verifier_scope_status='unrecorded by the retained source-image recipe',
                   copy_tiers=dict(Counter(record['tier'] for _, record in instances)),
                   components=[identifier for identifier, _ in instances],
                   failures=[dict(component=identifier, **record['failure'])
                             for identifier, record in instances if record.get('failure')])


def refresh_attribution(component, failure):
    """Report saved diagnostics with the current reader, without new loads."""
    if not failure:
        return
    if failure['stage'] != 'measurement':
        if failure['stage'] in {'verified_load', 'trusted_load'} or not failure.get('failed_member'):
            failure['failed_member'] = failed_member(failure['diagnostic'], component['members'])
        if failure['stage'] in {'verifier', 'verified_load', 'trusted_load'}:
            failure['failure_class'] = classify(failure['diagnostic'])
    refresh_attribution(component, failure.get('verified_failure'))


def build_loader(config, out):
    library = config.get('libbpf') or os.environ.get('EBPFOS_LIBBPF_ARCHIVE')
    if not library:
        raise ValueError('component census requires its image libbpf archive (--component-config libbpf or EBPFOS_LIBBPF_ARCHIVE)')
    binary = out/'component-load'
    command = ['clang-18', '-O2', '-static', '-ffunction-sections', '-Wl,--gc-sections',
               '-I'+str(ROOT/'kernel/tools/lib'),
               '-I'+str(ROOT/'kernel/tools/include/uapi'),
               '-I'+str(ROOT/'kernel/include/uapi'),
               ROOT/'tools/eval/whole_image/component_load.c',
               ROOT/'runtime/link/entry_bpf.c', library,
               '-lelf', '-lz', '-lzstd', '-o', binary]
    (out/'loader-build.json').write_text(json.dumps(list(map(str, command)))+'\n')
    with (out/'loader-build.log').open('wb') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    return binary


def compile_catalog(catalog, source, output, *, jobs, resume=False, window=256, **config):
    """Release LLVM's clone metadata between bounded catalog windows.

    Components themselves are never cut. Each window calls the same shared
    source-image compiler and preserves its object, entry and private members.
    Completed windows can be reused only by an explicit same-run resume.
    """
    output.mkdir(parents=True, exist_ok=True)
    if not resume:
        catalog.write(output/'catalog.json')
    components = catalog.list()
    entries, native = [], []
    for number, start in enumerate(range(0, len(components), window)):
        part = output/f'part-{number}'
        selected = components[start:start+window]
        if resume and (part/'entries.json').is_file() and (part/'native.json').is_file():
            compiled = json.loads((part/'entries.json').read_text())
            refusals = json.loads((part/'native.json').read_text())
        else:
            if resume and part.exists():
                archive = output/'interrupted-groups'/part.name
                suffix = 0
                while archive.exists():
                    suffix += 1
                    archive = output/'interrupted-groups'/(part.name+'-'+str(suffix))
                archive.parent.mkdir(parents=True, exist_ok=True)
                part.rename(archive)
            wait_for_guest_memory()
            print('compile component group '+str(number), flush=True)
            # The root catalog retains the discovery data. Extractors consume
            # only these unmodified component records, never a new partition.
            compiled, refusals = compile_components(Components({**catalog.catalog, 'components': selected}), source,
                                                   part, jobs=jobs, **config)
        for entry in compiled:
            local = int(Path(entry['object']).parent.name.removeprefix('component-'))
            entries.append(dict(entry, census_component_index=start+local))
        local_indices = {component['id']: index for index, component in enumerate(selected)}
        native.extend(dict(refusal, census_compile_root=str(part),
                           census_local_index=local_indices[refusal['component']]) for refusal in refusals)
    (output/'entries.json').write_text(json.dumps(entries)+'\n')
    (output/'native.json').write_text(json.dumps(native)+'\n')
    return entries, native


def measure_batch(components, entries, indices, loader, image, run, scratch, number,
                  *, mode='both', load_timeout=120):
    files = {'component-load': loader}
    commands = ['set -e', '/bin/busybox uname -a > /output/uname.txt']
    for index in indices:
        component = components[index]
        directory = scratch/f'plan-{index}'
        directory.mkdir(exist_ok=True)
        group = []
        bindings = defaultdict(list)
        for binding in component.get('entry_bindings', ()):
            bindings[binding['function']].append(binding['target'])
        for entry in entries[index]:
            target = entry['target']
            candidates = bindings[target]
            if candidates and target not in candidates:
                target = candidates[0]
            # Census attempts are explicit. The runtime's optional "auto"
            # publication mode must not turn a trusted retry into a recorded
            # successful proof attempt.
            group.append(dict(entry, target=target, tier='trusted'))
        prepare(group, directory)
        # Each plan contains one component object, regardless of entry count.
        for path in directory.iterdir():
            if path.is_file():
                files[f'plan-{index}/'+path.name] = path
        prefix = '/output/'+str(index)
        plan = '/plan-'+str(index)+'/image.tsv'
        def attempt(tier):
            return [f'echo CENSUS_LOAD {index} {tier}',
                    f'/component-load {plan} {prefix}.{tier} {tier} > {prefix}.{tier}.libbpf 2>&1']
        if mode != 'trusted':
            commands += attempt('verified')
        if mode == 'both':
            commands += [f'if ! /bin/busybox grep -q \'"rc":0,\' {prefix}.verified.json; then']
        if mode != 'verified':
            commands += attempt('trusted')
        if mode == 'both':
            commands += ['fi']
    commands += ['echo CENSUS_LOAD_DONE']
    label = 'batch-'+str(number)
    active, expired, timer, serial = None, None, None, b''
    def progress(process, data):
        nonlocal active, expired, timer, serial
        serial += data
        while b'\n' in serial:
            line, serial = serial.split(b'\n', 1)
            # Firmware may leave ANSI cursor bytes before the first marker.
            found = re.search(rb'CENSUS_LOAD (\d+) (verified|trusted)\r?$', line)
            if found or line.strip() == b'CENSUS_LOAD_DONE':
                if timer:
                    timer.cancel()
                active = (int(found[1]), found[2].decode()) if found else None
                if active:
                    def stop_load(expected=active):
                        nonlocal expired
                        if active == expected:
                            expired = expected
                            process.terminate()
                    timer = threading.Timer(load_timeout, stop_load)
                    timer.daemon = True
                    timer.start()
    try:
        guest(scratch/label, run/'kvm', image, files, '\n'.join(commands)+'\n', label,
              memory_mib=4096, timeout_seconds=180+len(indices)*2*load_timeout,
              retire_staging=True, on_serial=progress)
    except RuntimeError:
        transcript = run/'kvm'/(label+'-serial.log.gz')
        body = read(transcript).decode(errors='replace') if transcript.exists() else ''
        fault = 'Oops:' in body or 'Kernel panic' in body
        if expired is None and not (fault and active):
            raise
        index, tier = active if fault else expired
        outcome = 'kernel_fault' if fault else 'timeout'
        interrupted = dict(rc=None, outcome=outcome, raw_serial=str(transcript))
        if fault:
            interrupted['diagnostic'] = next(line for line in body.splitlines()
                                             if 'BUG:' in line or 'Oops:' in line or 'Kernel panic' in line)
        else:
            interrupted.update(seconds=load_timeout,
                diagnostic=f'{tier} load exceeded {load_timeout} seconds; guest terminated')
        (run/'kvm'/(label+'-'+outcome+'.json')).write_text(json.dumps(dict(index=index, tier=tier, **interrupted))+'\n')
        print(f'component {index} {tier} load {outcome}; continuing in fresh guests', flush=True)
        remaining = [i for i in indices if i != index]
        recovery = str(number).split('-recovery-', 1)[0]+'-recovery-'+str(index)+'-'
        measured = measure_batch(components, entries, remaining, loader, image, run, scratch,
                                 recovery+'remaining', mode=mode, load_timeout=load_timeout) if remaining else {}
        other = 'trusted' if tier == 'verified' else 'verified'
        if mode == 'both':
            saved = measure_batch(components, entries, [index], loader, image, run, scratch,
                                  recovery+other, mode=other, load_timeout=load_timeout)[index]
            verified = interrupted if tier == 'verified' else saved['verified_load']
            trusted = interrupted if tier == 'trusted' else saved['trusted_load']
            # The isolated successful attempt retains its complete raw logs.
            isolated = run/'kvm'/('batch-'+recovery+other)
            def retained_log(kind):
                path = isolated/f'{index}.{other}.{kind}.gz'
                return read(path).decode(errors='replace') if path.exists() else ''
            log = retained_log('verifier')+'\n'+retained_log('libbpf')
            measured[index] = load_verdict(components[index], verified, trusted,
                                          log if other == 'verified' else '',
                                          log if other == 'trusted' else '')
        else:
            measured[index] = dict(verified_load=interrupted if mode == 'verified' else None,
                                   trusted_load=interrupted if mode == 'trusted' else None)
        return measured
    finally:
        if timer:
            timer.cancel()
    output = run/'kvm'/label
    if read(output/'launch.rc.gz').strip() != b'0':
        raise RuntimeError('component guest did not finish: '+str(output))
    measured = {}
    for index in indices:
        path = output/f'{index}.verified.json.gz'
        verified = json.loads(read(path)) if path.exists() else None
        path = output/f'{index}.trusted.json.gz'
        trusted = json.loads(read(path)) if path.exists() else None
        # Older measurements also retained optional symbol diagnostics. They
        # never decide a component's load result or its private-member tier.
        for tier, attempt in [('verified', verified), ('trusted', trusted)]:
            path = output/f'{index}.{tier}.functions.json.gz'
            if attempt and path.exists():
                attempt['resident_functions'] = json.loads(read(path))
        def logs(tier):
            return '\n'.join(read(output/f'{index}.{tier}.{kind}.gz').decode(errors='replace')
                             for kind in ('verifier', 'libbpf'))
        measured[index] = (load_verdict(components[index], verified, trusted, logs('verified'),
                                        logs('trusted') if trusted else '') if mode == 'both' else
                           dict(verified_load=verified, trusted_load=trusted))
    return measured


def run(config, output, *, image, jobs=2, batch_size=32, resume=False):
    """Use the source-image recipe and catalog without altering the compiler."""
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('component census requires at least 6 GiB available')
    started = time.monotonic()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    prior_elapsed = 0
    if resume and (output/'summary.json').is_file():
        prior_elapsed = json.loads((output/'summary.json').read_text()).get('elapsed_seconds', 0)
    elif resume and (output/'controller-attempts.json').is_file():
        prior_elapsed = sum(attempt['elapsed_seconds'] for attempt in
                            json.loads((output/'controller-attempts.json').read_text()))
    (output/'memory.txt').write_text(memory)
    recipe = dict(config)
    config = dict(config)
    catalog_path = config.pop('catalog')
    catalog = Components.open(catalog_path)
    components = catalog.list()
    source = config.pop('source_ir')
    config.pop('jobs', None)
    config.pop('target_resolver', None)
    config.pop('image_btf', None)
    loader_config = dict(config)
    config.pop('libbpf', None)
    if not resume:
        (output/'config.json').write_text(json.dumps(dict(recipe,
            image=str(image), jobs=jobs, batch_size=batch_size), indent=2)+'\n')
    def digest(path):
        result = hashlib.sha256()
        with Path(path).open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                result.update(block)
        return result.hexdigest()
    if not resume:
        with ExitStack() as hash_inputs:
            identity = dict(image_sha256=hashlib.file_digest(hash_inputs.enter_context(Path(image).open('rb')), 'sha256').hexdigest(), source_ir_sha256=hashlib.file_digest(hash_inputs.enter_context(Path(source).open('rb')), 'sha256').hexdigest(),
                            catalog_sha256=hashlib.file_digest(hash_inputs.enter_context(Path(catalog_path).open('rb')), 'sha256').hexdigest(),
                            compiler={name: dict(path=str(recipe[name]), sha256=hashlib.file_digest(hash_inputs.enter_context(Path(recipe[name]).open('rb')), 'sha256').hexdigest())
                                      for name in ('extractor', 'driver', 'packager', 'codegen') if name in recipe},
                            llvm=subprocess.check_output(['llc-18', '--version'], text=True))
        (output/'identity.json').write_text(json.dumps(identity, indent=2)+'\n')
        compiled, native = compile_catalog(catalog, source, output/'compile', jobs=jobs, **config)
    else:
        if (output/'compile/entries.json').exists() and (output/'compile/native.json').exists():
            compiled = json.loads((output/'compile/entries.json').read_text())
            native = json.loads((output/'compile/native.json').read_text())
        else:
            compiled, native = compile_catalog(catalog, source, output/'compile', jobs=jobs, resume=True, **config)
    by_component = defaultdict(list)
    for entry in compiled:
        # The shared compiler emits entries in catalog order, grouped by its
        # component-N directory; private member copies remain inside that ELF.
        ordinal = entry.get('census_component_index', int(Path(entry['object']).parent.name.removeprefix('component-')))
        by_component[ordinal].append(entry)
    refusals = {record['component']: record for record in native}
    records = []
    for index, component in enumerate(components):
        refusal = refusals.get(component['id'])
        records.append(dict(component=component['id'], tier='native' if refusal else 'pending',
            compiled=not bool(refusal), members=component['members'], entry_points=component['entry_points'],
            failure=compile_failure(component, refusal, output/'compile', index) if refusal else None))
    packed(output/'compilation.json.gz', json.dumps(records).encode())
    loader = output/'component-load' if resume and (output/'component-load').is_file() else build_loader(loader_config, output)
    for index, record in enumerate(records):
        prior = output/'components'/f'{index}.json.gz'
        if resume and prior.exists():
            record.update(json.loads(read(prior)))
    indices = sorted(index for index in by_component if records[index]['tier'] == 'pending')
    with tempfile.TemporaryDirectory(prefix='component-census-', dir='/var/tmp') as work:
        scratch = Path(work)
        for number, start in enumerate(range(0, len(indices), batch_size)):
            print('component census KVM batch '+str(number), flush=True)
            batch = str(number)
            attempt = 0
            while (output/'kvm'/('batch-'+batch+'-command.json.gz')).exists():
                attempt += 1
                batch = str(number)+'-retry-'+str(attempt)
            measured = measure_batch(components, by_component, indices[start:start+batch_size],
                                     loader, image, output, scratch, batch)
            for index, measurement in measured.items():
                records[index].update(measurement)
                packed(output/'components'/f'{index}.json.gz', json.dumps(records[index]).encode())
    for component, record in zip(components, records):
        refresh_attribution(component, record.get('failure'))
    functions = list(function_rows(components, records))
    packed(output/'per-function.jsonl.gz', b''.join((json.dumps(row)+'\n').encode() for row in functions))
    packed(output/'per-component.jsonl.gz', b''.join((json.dumps(row)+'\n').encode() for row in records))
    failures = Counter()
    affected = defaultdict(set)
    for record in records:
        failure = record.get('failure')
        while failure:
            category = failure['stage'], failure['failure_class']
            failures[category] += 1
            affected[category].update(record['members'])
            failure = failure.get('verified_failure')
    with (output/'failure-classes.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['stage', 'failure_class', 'components', 'functions'])
        writer.writerows((stage, category, count, len(affected[stage, category]))
                         for (stage, category), count in failures.most_common())
    summary = dict(components=len(components), functions=len(functions),
                   component_tiers=dict(Counter(record['tier'] for record in records)),
                   function_tiers=dict(Counter(row['tier'] for row in functions)),
                   emitted_functions=len({member for record in records if record['compiled'] for member in record['members']}),
                   loaded_compiled_functions=sum(row['tier'] != 'native' for row in functions),
                   kvm_components=sum(record['compiled'] for record in records),
                   elapsed_seconds=prior_elapsed+time.monotonic()-started,
                   tier_rule='weakest copy across all catalog components', complete=True)
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


def run_from_args(args):
    resumed = getattr(args, 'resume_components', None)
    kernel = getattr(args, 'kernel_build', None)
    config_path = getattr(args, 'component_config', None)
    if config_path is None and kernel:
        config_path = next((p for p in (kernel/'recipe.json', kernel.parent/'recipe.json') if p.is_file()), None)
    if config_path is None and not resumed:
        raise ValueError('whole-image component census needs --component-config with matching source_ir, catalog and compiler recipe')
    config = json.loads((Path(resumed)/'config.json').read_text() if resumed else Path(config_path).read_text())
    if resumed:
        config['catalog'] = str(Path(resumed)/'compile/catalog.json')
        config.pop('jobs', None)
        config.pop('batch_size', None)
    if not resumed and getattr(args, 'component_catalog', None):
        config['catalog'] = str(args.component_catalog.resolve())
    recorded_image = config.pop('image', None)
    if resumed:
        image = Path(recorded_image)
    elif kernel:
        image = kernel/'arch/x86/boot/bzImage'
    else:
        if recorded_image is None:
            raise ValueError('component census needs --kernel-build or an image in its recipe')
        image = Path(recorded_image)
    output = resumed or getattr(args, 'component_output', None)
    if output is None:
        from datetime import datetime, timezone
        output = ROOT/'results'/('wk-components-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    summary = run(config, output, image=image, jobs=args.jobs, batch_size=args.batch_size, resume=bool(resumed))
    print(json.dumps(dict(raw=str(output), **summary)), flush=True)
    return summary


def main():
    # Match the evaluation dispatcher for the retained report helpers, whose
    # older sibling imports still use their script-local module names.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component-config', type=Path)
    parser.add_argument('--component-catalog', type=Path)
    parser.add_argument('--component-output', type=Path)
    parser.add_argument('--resume-components', type=Path)
    parser.add_argument('--kernel-build', type=Path)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--batch-size', type=int, default=32)
    args = parser.parse_args()
    if args.jobs < 1 or args.batch_size < 1:
        parser.error('positive jobs and batch size required')
    run_from_args(args)


if __name__ == '__main__':
    main()
