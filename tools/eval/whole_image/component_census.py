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
import time

from runtime.link.components import Components
from runtime.link.image import prepare
from runtime.link.image_source import compile_components
from tools.kvm_guest import guest, wait_for_guest_memory
from tools.eval.whole_image.subprograms import verdicts
from tools.eval.whole_image.verifier_diagnostics import classify, message, verifier_failure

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
                r'(?:in function|function|Function):? [\'\"]([^\'\"]+)[\'\"]',
                r'@([^\s(]+)\(']
    for pattern in patterns:
        for found in re.finditer(pattern, text):
            if found[1] in members:
                return found[1]
    return members[0] if len(members) == 1 else None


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
    from tools.eval.whole_image.report import cause
    category = cause(dict(compiled=False, compiler_stage=stage, compiler_message=diagnostic))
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
    tier = 'verified' if verified['rc'] == 0 else 'trusted' if trusted and trusted['rc'] == 0 else 'native'
    failure = None
    if verified['rc']:
        diagnostic, _ = verifier_failure(verified_log)
        failure = dict(stage='verifier' if failed else 'verified_load', failure_class=classify(diagnostic),
                       failed_member=failed['function'] if failed else failed_member(verified_log, component['members']),
                       diagnostic=diagnostic)
        if verified.get('verifier_log_full') and verified['rc'] == -28:
            failure.update(stage='diagnostic', failure_class='verifier_log_full')
    if tier == 'native' and trusted:
        diagnostic, _ = verifier_failure(trusted_log)
        # Preserve the proof failure separately from a later trusted fixup or
        # relocation failure. Neither is a host dependency-screen verdict.
        failure = dict(stage='trusted_load', failure_class=classify(diagnostic),
                       failed_member=failed_member(trusted_log, component['members']),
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
                   verifier_scope_options=None,
                   verifier_scope_status='unrecorded by the retained source-image recipe',
                   copy_tiers=dict(Counter(record['tier'] for _, record in instances)),
                   components=[identifier for identifier, _ in instances],
                   failures=[dict(component=identifier, **record['failure'])
                             for identifier, record in instances if record.get('failure')])


def build_loader(config, out):
    library = config.get('libbpf') or os.environ.get('EBPFOS_LIBBPF_ARCHIVE')
    if not library:
        raise ValueError('component census requires its image libbpf archive (--component-config libbpf or EBPFOS_LIBBPF_ARCHIVE)')
    binary = out/'component-load'
    command = ['clang-18', '-O2', '-static', '-ffunction-sections', '-Wl,--gc-sections',
               '-I'+str(ROOT/'kernel/tools/lib'),
               '-I'+str(ROOT/'kernel/tools/include/uapi'),
               ROOT/'tools/eval/whole_image/component_load.c', library,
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
            compiled, refusals = compile_components(Components(dict(components=selected)), source,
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


def measure_batch(components, entries, indices, loader, image, run, scratch, number):
    files = {'component-load': loader}
    commands = ['set -e', '/bin/busybox uname -a > /output/uname.txt']
    for index in indices:
        component = components[index]
        directory = scratch/f'plan-{index}'
        directory.mkdir()
        group = []
        bindings = defaultdict(list)
        for binding in component.get('entry_bindings', ()):
            bindings[binding['function']].append(binding['target'])
        for ordinal, entry in enumerate(entries[index]):
            target = next(iter(bindings[component['entry_points'][ordinal]]), entry['target'])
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
        commands += [f'/component-load {plan} {prefix}.verified verified > {prefix}.verified.libbpf 2>&1',
                     f'if ! /bin/busybox grep -q \'"rc":0,\' {prefix}.verified.json; then',
                     f' /component-load {plan} {prefix}.trusted trusted > {prefix}.trusted.libbpf 2>&1',
                     'fi']
    label = 'batch-'+str(number)
    guest(scratch/label, run/'kvm', image, files, '\n'.join(commands)+'\n', label,
          memory_mib=4096, timeout_seconds=1800, retire_staging=True)
    output = run/'kvm'/label
    if read(output/'launch.rc.gz').strip() != b'0':
        raise RuntimeError('component guest did not finish: '+str(output))
    measured = {}
    for index in indices:
        verified = json.loads(read(output/f'{index}.verified.json.gz'))
        path = output/f'{index}.trusted.json.gz'
        trusted = json.loads(read(path)) if path.exists() else None
        verified['resident_functions'] = json.loads(read(output/f'{index}.verified.functions.json.gz'))
        if trusted:
            trusted['resident_functions'] = json.loads(read(output/f'{index}.trusted.functions.json.gz'))
        def logs(tier):
            return '\n'.join(read(output/f'{index}.{tier}.{kind}.gz').decode(errors='replace')
                             for kind in ('verifier', 'libbpf'))
        measured[index] = load_verdict(components[index], verified, trusted, logs('verified'),
                                       logs('trusted') if trusted else '')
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
        identity = dict(image_sha256=digest(image), source_ir_sha256=digest(source),
                        catalog_sha256=digest(catalog_path),
                        compiler={name: dict(path=str(recipe[name]), sha256=digest(recipe[name]))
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
    functions = list(function_rows(components, records))
    packed(output/'per-function.jsonl.gz', b''.join((json.dumps(row)+'\n').encode() for row in functions))
    packed(output/'per-component.jsonl.gz', b''.join((json.dumps(row)+'\n').encode() for row in records))
    failures = Counter()
    affected = defaultdict(set)
    for record in records:
        if record.get('failure'):
            category = record['failure']['stage'], record['failure']['failure_class']
            failures[category] += 1
            affected[category].update(record['members'])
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
    if getattr(args, 'component_catalog', None):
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
