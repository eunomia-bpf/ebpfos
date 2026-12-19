"""Measure one AOT image; compiler and loading decisions belong to AOTALL.

The denominator is C function definitions in the configured ELF image.
Component copies and compiler-generated aliases never enlarge it.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import errno
import gzip
import io
import json
import os
import posixpath
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from tools.aot.link import read_tiers, write_tiers
from tools.aot.elf import ELF
from tools.eval.function_table import event_journal

ROOT = Path(__file__).resolve().parents[2]


def read(path, *, binary=False):
    path = Path(path)
    data = path.read_bytes()
    data = gzip.decompress(data) if path.suffix == '.gz' else data
    return data if binary else data.decode()


def table(path, delimiter=','):
    paths = path if isinstance(path, list) else [path]
    return [row for source in paths
            for row in csv.DictReader(io.StringIO(read(source)), delimiter=delimiter)]


def done_items(path):
    return sorted(re.findall(r'^\| ([^\s|]+) \| \*\*Done\b', read(path), re.M))


def command(module, options, *subcommands):
    argv = [sys.executable, '-m', module, *subcommands]
    for key, value in options.items():
        if value is False or value is None:
            continue
        argv.append('--'+key.replace('_', '-'))
        if value is not True:
            argv.append(str(value))
    return argv


def memory_record(raw, stage):
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw/(stage+'-memory.txt')).write_text(memory)


def run_step(raw, stage, argv, *, resume=False, heavy=True, env=None, minimum_memory=None,
             invocation=None):
    status_path = raw/(stage+'-status.json')
    command_path = raw/(stage+'-command.json')
    same_command = resume and command_path.exists() and json.loads(command_path.read_text()) == argv
    if resume and status_path.exists() and same_command:
        status = json.loads(status_path.read_text())
        if not status['returncode']:
            from tools.eval.function_table import observe
            observe('stage', stage=stage, raw=str(raw), input_use='retained')
            return
    if any((raw/(stage+suffix)).exists() for suffix in ('.log', '-status.json', '-command.json')):
        # Keep failed or interrupted attempts and replaced commands, including
        # their actual exit receipts, before an explicit retry.
        label = 'previous' if status_path.exists() else 'interrupted'
        index = 0
        while (raw/f'{stage}-{label}-{index:03d}').exists():
            index += 1
        previous = raw/f'{stage}-{label}-{index:03d}'
        previous.mkdir()
        for suffix in ('.log', '-command.json', '-memory.txt', '-status.json'):
            path = raw/(stage+suffix)
            if path.exists():
                path.rename(previous/path.name)
    if heavy:
        memory_record(raw, stage)
    command_path.write_text(json.dumps(argv, indent=2)+'\n')
    # Passive recording context can differ between receipts. Keep the
    # requested task for resume and retain its exact execution separately.
    executed = argv if invocation is None else invocation
    before = time.monotonic()
    print(stage+': '+ ' '.join(map(str, executed)), flush=True)
    with (raw/(stage+'.log')).open('w') as log:
        result = subprocess.run(executed, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
    status = dict(returncode=result.returncode, seconds=time.monotonic()-before)
    if executed != argv:
        status['invocation'] = executed
    (raw/(stage+'-status.json')).write_text(json.dumps(status)+'\n')
    from tools.eval.function_table import observe
    observe('stage', stage=stage, raw=str(raw), input_use='fresh', **status)
    if result.returncode:
        raise RuntimeError(f'{stage} exited {result.returncode}; see {raw / (stage+".log")}')


def compiler_rows(census):
    # The shared report still uses its library directory for sibling imports.
    # Reuse its cause list instead of creating another compiler taxonomy.
    prior_path = sys.path[:]
    try:
        sys.path.insert(0, str(Path(__file__).with_name('whole_image')))
        from tools.eval.whole_image.report import compiler_cause
    finally:
        sys.path[:] = prior_path
    compilation = Path(census)/'compilation.json'
    if compilation.is_file():
        # The current AOT source command records the actual backend attempt.
        # A pipeline failure before that attempt is unknown compilation.
        rows = {row['function']: dict(row, compiled=(row['stage'] == 'compiled'
                    if row['stage'] in {'compiled', 'codegen'} else None),
                    compiler_stage=row['stage'], compiler_message=row.get('error', ''))
                for row in json.loads(read(compilation))}
    else:
        rows = {row['function']: row for path in (Path(census)/'rows').glob('*.json.gz')
                for row in [json.loads(read(path))]}
    for row in rows.values():
        if not row['compiled']:
            row['measurement_compiler_cause'] = compiler_cause(row, row.get('compiler_message', ''))[0]
    return rows


def dwarf_definitions(lines):
    """Read LLVM's decoded C subprogram records, including abstract origins."""
    entries, current, language = {}, None, ''
    for line in lines:
        tag = re.match(r'^0x([0-9a-f]+):\s+(DW_TAG_\w+|NULL)', line)
        if tag:
            current = None
            if tag[2] == 'DW_TAG_compile_unit':
                language = ''
                current = dict(kind='unit')
            elif tag[2] == 'DW_TAG_subprogram':
                current = dict(kind='function', language=language)
                entries[int(tag[1], 16)] = current
            continue
        if current is None:
            continue
        if 'DW_AT_language' in line:
            language = line.partition('(')[2].partition(')')[0]
        for attr, key in [('name', 'name'), ('linkage_name', 'linkage'), ('decl_file', 'source')]:
            match = re.search(r'DW_AT_'+attr+r'\s+\("(.*)"\)', line)
            if match:
                current[key] = match[1]
        for attr, key in [('low_pc', 'address'), ('abstract_origin', 'origin'), ('specification', 'origin')]:
            match = re.search(r'DW_AT_'+attr+r'\s+\(0x([0-9a-f]+)', line)
            if match:
                current[key] = int(match[1], 16)
    result = []
    for entry in entries.values():
        if not entry.get('address') or entry['language'] not in {'DW_LANG_C', 'DW_LANG_C89', 'DW_LANG_C99', 'DW_LANG_C11', 'DW_LANG_C17'}:
            continue
        inherited, seen = {}, set()
        parent = entry
        while parent and id(parent) not in seen:
            seen.add(id(parent))
            inherited = dict(parent, **inherited)
            parent = entries.get(parent.get('origin'))
        if inherited.get('source') and not inherited['source'].endswith(('.S', '.s')):
            result.append(inherited)
    return result


def image_definitions(image_path, inventory, dwarf_path, *, source_root=None, inventory_root='kernel-src'):
    image = ELF(image_path, relocatable=False)
    symbols, addresses = {}, defaultdict(list)
    for _, name, section, address, _ in image.functions():
        if image.sections[section].header[2] & 4 and not name.startswith('__pfx_'):
            symbols[name] = address
            addresses[address].append(name)
    with Path(dwarf_path).open() as stream:
        debug = dwarf_definitions(stream)
    definitions = {}
    for entry in debug:
        candidates = addresses.get(entry['address'], [])
        name = entry.get('linkage', entry.get('name'))
        # A real C definition names its own symbol; other symbols at that
        # address are aliases. LTO can rename a local symbol while its single
        # concrete DWARF subprogram retains the original name.
        if name not in candidates:
            name = candidates[0] if len(candidates) == 1 else None
        if name:
            definitions[name] = dict(id=name, function=name, source=entry['source'])
    # AOT can restore original C bodies absent from the optimised native text.
    # The compiler's original definition inventory supplies those C origins.
    for row in inventory:
        name = row.get('native_entry') or row['function']
        if name in symbols and row.get('source') and not row['source'].endswith(('.S', '.s')):
            definitions.setdefault(name, dict(row, id=name, function=name))
            if row.get('native_entry'):
                definitions[name]['compiler_function'] = row['function']
            native_prefix = str(source_root).rstrip('/')+'/' if source_root else ''
            original_prefix = inventory_root.rstrip('/')+'/'
            observed = definitions[name]['source']
            if native_prefix and observed.startswith(native_prefix) and row['source'].startswith(original_prefix):
                # The observed header-stub/winning-definition bug makes a
                # same-name compiler receipt insufficient for this C body.
                definitions[name]['source_mismatch'] = (
                    posixpath.normpath(observed[len(native_prefix):]) !=
                    posixpath.normpath(row['source'][len(original_prefix):]))
    return [definitions[name] for name in sorted(definitions)]


def verdict_labels(verdicts, fallback=None):
    """The verifier's verdict per definition, joined later by name or section.

    Read from the exporter's own manifest: one entry per admitted definition,
    carrying `function`, `section` and `tier`. Nothing here is a byte of the
    image, so a verifier change recomputes these labels and relinks nothing
    (docs/design/changes.md, 2026-11-14).

    A census directory is the other record of the same fact: its `entries.csv`
    holds one row per definition with the verifier's own `status`, and it is
    the record that answered a definition rather than the export's label. The
    export manifest labels a body admitted without a verifier verdict
    `trusted`, so a row built from it alone shows no `verified` number even
    when the census verified 22,061 definitions of this image (2026-11-19).

    `fallback` is a second verdict record consulted only for the definitions
    the first never answered -- the export manifest beside a census, so a
    definition the census's loader lost keeps the label the export gave it
    instead of falling to `native`.
    """
    source = Path(verdicts)
    if source.is_dir() and (source/'entries.csv').is_file():
        # tools/aot/census_export.py writes one row per definition with the
        # status the verifier returned. Three of those statuses are verdicts:
        # `verified`, and `rejected` or `budget_exceeded`, where the verifier
        # was asked and the body runs trusted instead. `incomplete` and
        # `load_infrastructure` reached no verdict at all -- the census's
        # loader lost them (2026-11-19: 2,101 `incomplete`, 1,876 of them a
        # guest OOM). A definition the census never answered keeps the label
        # the image's own placement gives it, which is what a run from the
        # export manifest alone reports.
        verdicts_by_function = {'verified': 'verified', 'rejected': 'trusted',
                                'budget_exceeded': 'trusted'}
        entries = [dict(function=row['function'], tier=verdicts_by_function[row['status']])
                   for row in table(source/'entries.csv')
                   if row['status'] in verdicts_by_function]
    else:
        entries = json.loads(source.read_text()) if source.suffix == '.json' else \
            list(csv.DictReader(source.open()))
    by_function, by_section = {}, {}
    for entry in entries:
        if not entry.get('tier'):
            continue
        by_function[entry['function']] = entry['tier']
        if entry.get('section'):
            by_section.setdefault(entry['section'], set()).add(entry['tier'])
    if fallback:
        for function, tier in verdict_labels(fallback)[0].items():
            by_function.setdefault(function, tier)
    return by_function, by_section


def image_tiers(image_path, verdicts=None, fallback=None):
    """Read placement from the final ELF and the verdicts from their own record.

    Placement (offset, size, replacement) is a property of the linked image.
    The tier is not: it joins the placement by function name, else by the
    section an alias shares with an admitted definition, and a definition
    nothing admitted for is native.
    """
    image = ELF(image_path, relocatable=False)
    bounds = {image.symbol_name(symbol): (image.symbol_sections[index], symbol[4])
              for index, symbol in enumerate(image.symbols)
              if image.symbol_name(symbol) in
              {'__ebpfos_aot_tiers_start', '__ebpfos_aot_tiers_end'}}
    try:
        section, begin = bounds['__ebpfos_aot_tiers_start']
        end_section, end = bounds['__ebpfos_aot_tiers_end']
    except KeyError as failure:
        raise ValueError('Final ELF has no embedded AOT tier table') from failure
    data = image.sections[section]
    offset = begin-data.header[3]
    if section != end_section or not 0 <= offset < offset+end-begin <= len(data.data):
        raise ValueError('Final ELF AOT tier table has invalid bounds')
    rows = list(csv.DictReader(io.StringIO(data.data[offset:offset+end-begin].decode())))
    if verdicts is None:
        # An image linked before 2026-11-16 carries its own tier column, which
        # was the verdict written into bytes. Without a verdict record that
        # column is all there is; a placement-only image has nothing admitted,
        # so every row is native.
        for row in rows:
            row['tier'] = row.get('tier') or 'native'
        return rows
    by_function, by_section = verdict_labels(verdicts, fallback)
    for row in rows:
        tier = by_function.get(row['function'])
        if tier is None and row['replacement'] == 'jit':
            shared = by_section.get(row['native_section'], set())
            tier = next(iter(shared)) if len(shared) == 1 else None
        row['tier'] = tier or 'native'
    return rows


def cause_rows(config):
    """Read actual preparation/export failures, without predicting admission."""
    causes = {}
    if config.get('preparation'):
        for row in read_tiers(config['preparation']):
            if row['status'] != 'prepared':
                causes[row['function']] = 'preparation:'+row['status']
    for source in config.get('export_records', []):
        for row in read_tiers(source):
            name = row['function']
            if row.get('reason'):
                causes[name] = row['reason']
            elif row.get('object'):
                causes.pop(name, None)
    return causes


def recovered_loads(original, retries, *, selected=None):
    """A retry answers a missing load, never a rejection or a budget stop."""
    def key(row):
        return row['object'], row['program'], row['function']
    # A load unit may contain other programs besides the requested one.
    wanted = {key(row) for row in selected} if selected is not None else None
    answers = {key(row): row for row in retries if wanted is None or key(row) in wanted}
    for row in original:
        answer = answers.get(key(row))
        if answer and row['status'] in ('incomplete', 'load_infrastructure'):
            # Combined rows refer to the original plan even for a one-unit retry.
            yield dict(answer, batch=row['batch'])
        else:
            yield row


def replay_inputs(out, batches, run, *, dry_run=False):
    """Reassemble the selected plan, including batch-local constant pool indices."""
    files, pools, lines = {}, {}, []
    options = {}
    for batch in batches:
        folder = out/batch
        argv = json.loads((folder/'command.json').read_text())
        if not options:
            # The primary run uses one loader and proof budget across all batches.
            options = dict(syscall_loader='--syscall-loader' in argv,
                           private_prototypes='--private-prototypes' in argv)
            for flag in ('--load-cpu-seconds', '--verifier-log-level', '--timeout-seconds', '--memory-mib'):
                if flag in argv:
                    options[flag[2:].replace('-', '_')] = argv[argv.index(flag)+1]
        files.update(json.loads((folder/'files.json').read_text()))
        if '--constant-pools' in argv:
            for label, path in json.loads((folder/'pools.json').read_text()).items():
                pools[f'entry-{len(lines) + int(label.removeprefix("entry-"))}'] = path
        lines.extend((folder/'image.tsv').read_text().splitlines(keepends=True))
    plan = run/'plan'
    if pools:
        options['constant_pools'] = plan/'pools.json'
    if not dry_run:
        plan.mkdir(parents=True, exist_ok=True)
        (plan/'image.tsv').write_text(''.join(lines))
        files['image.tsv'] = str(plan/'image.tsv')
        (plan/'files.json').write_text(json.dumps(files))
        if pools:
            (plan/'pools.json').write_text(json.dumps(pools))
    return dict(files=plan/'files.json', **options)


def retry_batches(out, run, *, dry_run=False):
    """Keep interrupted proofs isolated. Missing relocations can share a guest."""
    from tools.common import census_diagnostics
    try:
        rows = census_diagnostics(out)
    except FileNotFoundError:
        # A running census has only the incremental table for a preview.
        if not dry_run:
            raise
        rows = table(out/'entries.csv')
    pending = [r for r in rows if r['status'] in ('incomplete', 'load_infrastructure')]
    # A load unit may contain more than one program. Keep the entire unit
    # isolated if any of its unanswered loads could have exhausted the guest.
    isolated = {r['object'] for r in pending if r['status'] != 'load_infrastructure'
                or str(r.get('load_error')) != str(-errno.ENOENT)}
    missing = [r for r in pending if r['object'] not in isolated]
    if not missing or not isolated:
        return [(run, out, 2048 if missing else 1)]
    def selection(name, selected):
        folder = run/'plan'/name
        if not dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            (folder/'diagnostics.json').write_text(json.dumps(selected))
        return folder
    proofs = [r for r in pending if r['object'] in isolated]
    return [(run, selection('isolated', proofs), 1),
            (run/'missing', selection('missing', missing), 2048)]


def retry_census(out, *, log_space=False, checkpoint=False, jobs=None, dry_run=False):
    """Recover unanswered loads from the existing verified-census make target.

    For memory-heavy proofs use CENSUS_LOAD_JOBS=1 CENSUS_BATCH_SIZE=16 on
    that target. Keep the same CPU budget and reclaim the entire guest after
    each isolated retry. Parallelism is bounded by available guest memory.
    """
    from tools.common import census_diagnostics
    truncated = None
    if log_space:
        truncated = [r for r in census_diagnostics(out) if r['status'] == 'incomplete'
                     and r.get('load_error') == -errno.ENOSPC
                     and (r.get('diagnostic_scope') == 'normal' or
                          (r.get('diagnostic_scope') == 'normal_userspace_syscall'
                           and r.get('syscall_executed') and r.get('log_level')
                           and r.get('direct_load_ambiguous') is False))]
        if not truncated:
            print('No incomplete normal loads with ENOSPC')
            return 0
    progress = json.loads((out/'progress.json').read_text())
    kernel = Path(progress['kernel_image']['path'])
    inputs = kernel.parent
    tree = inputs.parent
    run = out/'retry' if checkpoint else out/datetime.now(timezone.utc).strftime('retry-%Y%m%dT%H%M%S.%fZ')
    options = replay_inputs(out, progress['completed_batches'], run, dry_run=dry_run)
    selection = out
    if log_space:
        # Even a statistics-only log can exhaust the larger syscall buffer.
        # Keep the original guest size and exporter control, and request the
        # same normal proof without a log buffer on the independent load.
        selection = run/'plan'
        if not dry_run:
            (selection/'diagnostics.json').write_text(json.dumps(truncated))
        options['verifier_log_level'] = 0
    else:
        options['memory_mib'] = 12288
    groups = retry_batches(out, run, dry_run=dry_run) if checkpoint else [(run, selection, 1)]
    invocations = [command('tools.aot.census_export', dict(
        verify_only=True, retry_census=selection, driver=inputs/'exporter/image_export',
        kernel_image=kernel, run=folder/'guests', output=folder,
        jobs=jobs, cpus=2, batch_size=size, load_jobs=1, **options,
        native=inputs/'native.o', objtool=tree/'build/tools/objtool/objtool',
        config=tree/'kernel.config', source_config=tree/'kernel.config'))
        for folder, selection, size in groups]
    if dry_run:
        print(json.dumps(invocations[0] if len(invocations) == 1 else invocations))
        return 0
    for invocation in invocations:
        rc = subprocess.call(invocation)
        if rc:
            return rc
    runs = [folder for folder, _, _ in groups]
    return combine_census(out, runs, (out if checkpoint else run)/'combined', selected=truncated,
                          private_prototypes=options.get('private_prototypes'))


def combine_census(out, runs, combined, *, selected=None, private_prototypes=False):
    """Join a completed retry to its original plan and preserve replay inputs."""
    from tools.aot.census_export import summarize_private_prototypes, summarize_verification
    from tools.common import census_diagnostics
    # Keep both raw runs intact. The denominator still comes from the entire
    # original plan, including any entries the retry could not load.
    answers = (row for run in runs for row in census_diagnostics(run))
    rows = list(recovered_loads(census_diagnostics(out), answers, selected=selected))
    progress = json.loads((out/'progress.json').read_text())
    combined.mkdir(exist_ok=True)
    for batch in progress['completed_batches']:
        folder = combined/batch
        folder.mkdir(exist_ok=True)
        # A second retry needs the same inputs if the first guest also failed.
        for name in ('image.tsv', 'files.json', 'command.json', 'pools.json'):
            if (out/batch/name).is_file():
                shutil.copyfile(out/batch/name, folder/name)
    shutil.copyfile(runs[0]/'kernel.config', combined/'kernel.config')
    # A focused census can share the kernel image without using the whole
    # image's exports. Retain only the comparisons made by the original run.
    receipt = out/'receipt.json'
    prior = json.loads(receipt.read_text()) if receipt.is_file() else {}
    def comparison(name):
        return Path(prior[name]) if prior.get(name) else None
    if private_prototypes:
        summarize_private_prototypes(combined, rows, comparison('control_census'))
    else:
        summarize_verification(combined, rows, previous=comparison('previous_census'),
                               baseline_manifest=comparison('target_export_manifest'))
    # Report the original batch count, retaining transport failures in either run.
    progress['complete'] = progress['complete'] and all(
        json.loads((run/'progress.json').read_text())['complete'] for run in runs)
    (combined/'progress.json').write_text(json.dumps(progress, indent=2)+'\n')
    print('census', combined)
    return 0


def emit_retained_object(original, folder, resolver, *, ir, **options):
    """Rebind a retained module and take its constants only from the new emission."""
    from tools.aot.bind_koperations import relocate
    from tools.aot.constant_pools import pool
    folder.mkdir(parents=True, exist_ok=True)
    bindings = resolver(ir, original['program'], folder/'target-bindings')
    bound, obj, constants = (folder/name for name in ('bound.o', 'program.o', 'constants.o'))
    relocate(original['object'], bound, bindings, ir=ir, **options)
    record = dict(object=str(obj))
    if pool(bound, obj, constants):
        record['constant_pool'] = str(constants)
    return record


def prepare_census(argv):
    """Re-emit prepared units for normal verification without publishing live targets."""
    from contextlib import nullcontext
    import fcntl
    from runtime.link.image import prepare as prepare_image
    from tools import toolchain
    from tools.aot.bind_koperations import TargetBindings
    from tools.aot.prepare import prepare as prepare_export
    from tools.common import file_lock, run_logged, thread_map
    parser = argparse.ArgumentParser(prog='python3 -m tools.eval prepare-census',
                                     description=prepare_census.__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True, help='census output root')
    parser.add_argument('--entries', type=Path, help='subset of the prepared entries')
    parser.add_argument('--codegen', type=Path,
                        help='re-emit with this backend and its sibling binding programs')
    parser.add_argument('--rebind-globals', action='store_true',
                        help='refresh retained global relocations against the resident image')
    parser.add_argument('--lower-offsets', action='store_true',
                        help='apply current pointer offset lowering to retained modules')
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    tree, out = args.tree.resolve(), args.out.resolve()/'inputs'
    entries = json.loads((args.entries or tree/'inputs/prepared/entries.json').read_text())
    codegen = args.codegen.resolve() if args.codegen else tree/'compiler/bpf-codegen'
    compiler = codegen.parent
    # Resolve locals from an earlier native link before recovering bounds.
    # Retained inputs have already run the general optimization pipeline.
    passes = {}
    if args.rebind_globals:
        passes['kernel-globals.so'] = 'ebpfos-native-kernel-globals'
    if args.lower_offsets:
        passes['offsets.so'] = 'function(ebpfos-constant-pointer-offsets)'
    resolver = TargetBindings(tree/'inputs/native.vmlinux', census=compiler/'census-unit',
                              ids=compiler/'koperation-ids')
    # Roots sharing a load module share globals. A subset can also name
    # distinct modules retained beside one another in the same directory.
    units = defaultdict(list)
    for entry in entries:
        ir = entry.get('load_ir') or entry.get('ir') or Path(entry['object']).parent/'load.bc'
        units[Path(ir)].append(entry)
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries), units=len(units), codegen=str(codegen),
                              rebind_globals=args.rebind_globals, lower_offsets=args.lower_offsets,
                              export=str(out/'export'))))
        return 0

    # A packaged function address has lost its subprogram debug record.
    # Recover it from the defining entry in the same prepared image.
    prepared = tree/'inputs/prepared'
    definitions = {}
    if args.rebind_globals and (prepared/'entries.json').is_file():
        catalog = json.loads((prepared/'entries.json').read_text()) if args.entries else entries
        for entry in catalog:
            target = entry['target']
            scope = entry.get('scope_records', {}).get(target, {})
            origin = scope.get('source_origins', {}).get(target, {})
            if origin.get('definition') and not origin.get('compiler_generated'):
                symbol = '__ebpfos_native_address_' + target.encode().hex().upper()
                definitions[symbol] = None if symbol in definitions else origin['definition']

    names = [Path(group[0]['object']).parent.name for group in units.values()]
    if len(set(names)) != len(names) or not all(names):
        names = list(map(str, range(len(units))))

    def build(item):
        ir, name = item
        group = units[ir]
        folder = out/name
        if passes:
            folder.mkdir(parents=True, exist_ok=True)
            source, ir = ir, folder/'load.bc'
            origins = {}
            inputs = source.parent/'inputs.json'
            if definitions and source.parent.parent == prepared and inputs.is_file():
                bindings = json.loads(inputs.read_text())['bindings']
                origins = {key: definitions[key] for key in bindings if definitions.get(key)}
            run_logged(['opt-18', *('-load-pass-plugin='+str(compiler/plugin) for plugin in passes),
                        '-passes='+','.join([*passes.values(), 'verify']), source, '-o', ir],
                       folder/'lowering.log.gz', env={**os.environ,
                           'EBPFOS_RETAINED_ADDRESSES': json.dumps(origins),
                           'EBPFOS_NATIVE_IMAGE': str(resolver.image),
                           'EBPFOS_TYPE_BTF': str(resolver.image)})
        emitted = emit_retained_object(group[0], folder, resolver, ir=ir,
                                       codegen=codegen, pool_namespace=name,
                                       native_image=resolver.image)
        for entry in group:
            entry.pop('constant_pool', None)
            if passes:
                entry['load_ir'] = str(ir)
            entry.update(emitted)
        return group

    # The image plan groups roots by object. Keep pool ordinals in that order.
    # An in-place relink can replace a binding executable between units.
    # Share the build lock across readers until the last worker exits.
    work = toolchain.HOME/'llvm-bpf'
    guard = (file_lock(work/'build.lock', fcntl.LOCK_SH)
             if compiler.resolve() == (work/'bin').resolve() else nullcontext())
    with guard, thread_map(build, list(zip(units, names)), jobs=args.jobs) as built:
        entries = [entry for group in built for entry in group]
    # A verify-only load also covers inlined definitions with no live patch site.
    (out/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    prepare_image(entries, out)
    prepare_export(out, out/'export')
    return 0


def prepared_batch_span(plan):
    """Pack sparse selections without raising the guest's load count."""
    # Numbered batches cover half-open unit ranges. The shortest distance
    # from a unit to its 16th successor excludes that successor even when
    # the range starts at the first unit. Keep dense and ordinal plans as is.
    limit = 16
    if not plan.is_file():
        return limit  # A preview can precede preparation.
    numbers = []
    for line in plan.read_text().splitlines():
        match = re.fullmatch(r'object-\d+_(\d+)\.o', line.split('\t', 1)[0])
        if not match:
            return limit
        numbers.append(int(match[1]))
    numbers.sort()
    if not numbers or len(set(numbers)) != len(numbers):
        return limit
    if len(numbers) <= limit:
        return max(limit, numbers[-1]+1)
    return min(b-a for a, b in zip(numbers, numbers[limit:]))


def verified_census(argv):
    """Verify a prepared image in parallel guests with one active proof per guest."""
    parser = argparse.ArgumentParser(prog='python3 -m tools.eval verified-census',
                                     description=verified_census.__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=0, help='guest limit, zero sizes from available memory')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--prepared', type=Path, help='output root of prepare-census')
    source.add_argument('--retry', action='store_true',
                        help='retry unanswered loads using the original batches in --out, report in --out/combined')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    tree, out = args.tree.resolve(), args.out.resolve()
    if args.retry:
        return retry_census(out, checkpoint=True, jobs=args.jobs, dry_run=args.dry_run)
    inputs = tree/'inputs'
    export = args.prepared.resolve()/'inputs/export' if args.prepared else inputs/'prepared/export'
    span = prepared_batch_span(export/'image.tsv') if args.prepared else 16
    # Concurrent proofs compete for unreclaimable slab. Keep the supervisor
    # on a second vCPU and reclaim all guest state at each batch boundary.
    # The normal 60 CPU seconds per load still apply, including on retries.
    invocation = command('tools.aot.census_export', dict(
        verify_only=True, files=export/'files.json',
        constant_pools=export/'pools.json' if args.prepared else inputs/'prepared/pools.json',
        driver=inputs/'exporter/image_export',
        kernel_image=inputs/'native.bzImage', run=out/'guests', output=out,
        jobs=args.jobs, cpus=2, batch_size=span, memory_mib=6144, load_jobs=1,
        load_cpu_seconds=60, native=inputs/'native.o', objtool=tree/'build/tools/objtool/objtool',
        config=tree/'kernel.config', source_config=tree/'kernel.config',
        baseline_manifest=None if args.prepared else inputs/'export/manifest.json', timeout_seconds=3600))
    if args.dry_run:
        print(json.dumps(invocation))
        return 0
    return subprocess.call(invocation)


def verification_rows(config):
    """Read normal admission separately from successful trusted export/boot."""
    census = config.get('verification_census')
    if not census:
        return [dict(row, tier=row.get('load_tier') or row.get('tier', 'unknown'))
                for row in table(config['verification_records'])]
    return [dict(row, tier={'verified': 'verified', 'rejected': 'trusted'}.get(row['status'], 'unknown'),
                 normal_load_status=row['status'])
            for row in table(Path(census)/'entries.csv')]

def census_definitions(census):
    """The definitions a census measured, from its own prepared plan.

    A census states its plan in `<batch>/image.tsv`, one line per definition
    (`object`, `program`, `function`, mode, frames file, and for some a field
    authority and a scope column). Its verdicts describe exactly those
    definitions. The live image's own DWARF is not that set: relinking after a
    kernel fast-forward renumbers LTO's local-name copies (`audit_cb.23342`
    becomes `.23343`), so joining today's names to an earlier census silently
    loses every renamed definition's verdict (2026-11-17: 114 of 17,579
    verified definitions, `missing_image_tier_record`).
    """
    rows = {}
    for path in sorted(Path(census).glob('batch-*/image.tsv')):
        for line in path.read_text().splitlines():
            fields = line.split('\t')
            if len(fields) < 3:
                continue
            name = fields[2]
            rows.setdefault(name, dict(id=name, function=name, object=fields[0],
                                       source=fields[4] if len(fields) > 4 else ''))
    return [rows[name] for name in sorted(rows)]


def definition_rows(definitions, compiled, tiers, causes, *, booted=False, live=None, admitted=False):
    installed = defaultdict(list)
    for row in tiers:
        installed[row['function']].append(row)
    for definition in definitions:
        name = definition['function']
        source = compiled.get(definition.get('compiler_function', name))
        mismatch = definition.get('source_mismatch', False)
        emitted = (int(source['compiled']) if source is not None and
                   source['compiled'] is not None and not mismatch else '')
        # native_entry is an explicit producer mapping, never a guessed alias.
        copies = installed.get(definition.get('native_entry') or name, [])
        tier = (max((r['tier'] for r in copies),
                    key={'verified': 0, 'trusted': 1, 'native': 2}.__getitem__)
                if copies and all(r['tier'] in ('verified', 'trusted', 'native') for r in copies) else 'unknown')
        if booted and tier in ('verified', 'trusted') and not mismatch:
            # A linked eBPF body is positive compiler evidence, including
            # classes re-emitted since the retained compiler census.
            emitted = 1
        cause = ''
        if not (booted or admitted):
            cause = 'image_not_measured'
        elif not copies:
            if admitted and emitted == 0:
                tier, cause = 'native', source.get('measurement_compiler_cause', 'compiler:'+source['compiler_stage'])
            else:
                tier, cause = 'unknown', 'missing_image_tier_record'
        elif tier == 'native':
            if mismatch:
                cause = 'source definition binding mismatch'
            elif emitted == 0:
                cause = source.get('measurement_compiler_cause', 'compiler:'+source['compiler_stage'])
            else:
                cause = causes.get(name, 'no_prepared_source_body')
        elif tier == 'trusted':
            cause = 'missing_recorded_diagnostic'
        normal_load = admitted and copies and all(r.get('normal_load_status') for r in copies)
        if normal_load and tier != 'verified':
            cause = '; '.join(dict.fromkeys(r.get('first_diagnostic') or r['normal_load_status']
                                           for r in copies if r['normal_load_status'] != 'verified'))
        if booted and mismatch and tier in ('verified', 'trusted'):
            tier, cause = 'unknown', 'source definition binding mismatch'
        compiler_cause = ('' if emitted == 1 else
                          'source definition binding mismatch' if mismatch else
                          'missing_current_compile_receipt' if source is None else
                          source.get('measurement_compiler_cause', 'compiler:'+source.get('compiler_stage', 'unknown'))
                          if not source['compiled'] else '')
        outcome = live.get(name) if live is not None else None
        replaceable, live_cause = '', outcome['cause'] if outcome is not None else ''
        if live is not None and booted and tier != 'unknown':
            if outcome is not None:
                replaceable, live_cause = outcome['value'], outcome['cause']
            else:
                live_cause = 'missing_same_image_transaction_receipt'
        elif booted and tier != 'unknown':
            live_cause = 'missing_same_image_transaction_receipt'
        yield dict(id=definition['id'], function=name, source=definition.get('source', ''),
                   tier=tier if booted or admitted else 'unknown', cause=cause, compiler_cause=compiler_cause, compiled=emitted,
                   running_ebpf=int(tier in ('verified', 'trusted')) if booted and tier != 'unknown' else '',
                   # A retained failed/incomplete load establishes no accepted
                   # program. Count accepted programs while preserving unknown
                   # tier/native/run status; a missing record stays unknown.
                   verified=int(all(r['normal_load_status'] == 'verified' for r in copies)) if normal_load else
                            int(tier == 'verified') if (booted or admitted) and tier != 'unknown' else '',
                   # Whether the verifier answered at all for this body. The image
                   # path loads every body with BPF_F_TRUSTED_KERNEL to obtain its
                   # JIT image, so a trusted body there says nothing about the
                   # verifier; its 0 must not become a verified total of 0
                   # (adb50cbd57, 3c41e3499a). summary_rows reports the total only
                   # when some body carries the verifier's own answer.
                   verifier_evidence=bool(normal_load or ((booted or admitted) and tier == 'verified')),
                   live_replaceable=replaceable, live_cause=live_cause)


def summary_rows(rows, status):
    def count(key):
        if key == 'live_replaceable':
            # An unrestored copy is not live-replaceable; the row's cause says why.
            # Blank until some copy was actually run live; then an unrestored copy counts 0.
            return sum(r[key] or 0 for r in rows) if any(r[key] != '' for r in rows) else ''
        if key == 'verified' and not any(r.get('verifier_evidence') for r in rows):
            # The verifier answered for no body in this run, so a sum of the
            # per-body zeros would read as "the verifier refused all of them".
            # An image-path run is exactly that case: every body is loaded with
            # BPF_F_TRUSTED_KERNEL for its JIT image (adb50cbd57, 3c41e3499a).
            return ''
        if key == 'verified':
            # Count observed acceptances even when other definitions have no
            # verdict. Their blank cells and unknown tiers remain unchanged;
            # a failed batch cannot erase completed normal-load evidence.
            return sum(r[key] or 0 for r in rows)
        return sum(r[key] for r in rows) if rows and all(r[key] != '' for r in rows) else ''
    result = [dict(metric='definitions', cause='', value=len(rows) if rows else '', status=status)]
    for metric, column in [('compiled', 'compiled'), ('running_ebpf_from_boot', 'running_ebpf'),
                           ('verified', 'verified'), ('live_replaceable', 'live_replaceable')]:
        result.append(dict(metric=metric, cause='', value=count(column), status=status))
    complete = status in ('passed', 'verified') and all(r['tier'] in ('verified', 'trusted', 'native') for r in rows)
    result.append(dict(metric='native', cause='', value=sum(r['tier'] == 'native' for r in rows)
                       if complete else '', status=status))
    return result


def failure_classes(rows, *, include_live=False):
    """Group the existing per-definition causes without assigning new tiers."""
    groups = {}
    unavailable = {'missing_current_compile_receipt', 'source definition binding mismatch',
                   'no_prepared_source_body', 'missing_recorded_diagnostic'}
    for row in rows:
        entries = []
        compiler = row.get('compiler_cause', '')
        if compiler:
            entries.append(('compilation', compiler))
        cause = row.get('cause', '')
        if row.get('tier') in ('native', 'trusted') and cause and cause != compiler:
            entries.append(('loading', cause))
        if include_live and row.get('live_cause') and row['live_cause'] != 'retired_init_text':
            entries.append(('replacement', row['live_cause']))
        for phase, cause in set(entries):
            # Missing records describe the evidence, not a compiler/verifier
            # rejection. Unattempted boot/live stages are not body failures.
            evidence = ('unrecorded' if cause in unavailable or cause.startswith('missing_') else 'observed')
            key = (phase, cause, evidence)
            group = groups.setdefault(key, dict(phase=phase, failure_class=cause,
                                                evidence=evidence, definitions=0, examples=[]))
            group['definitions'] += 1
            if len(group['examples']) < 3:
                group['examples'].append(row['function'])
    return [dict(group, examples='; '.join(group['examples'])) for group in
            sorted(groups.values(), key=lambda group: (-group['definitions'], group['phase'], group['failure_class']))]


def publication_outcome(row):
    """Keep missing evidence distinct from an observed incomplete transaction."""
    causes = []
    copies = row.get('copies', [])
    published = bool(copies)
    restored = bool(copies)
    retired = 0
    candidates = 0
    if not copies:
        causes.append('missing_required_copy_records')
    for copy in copies:
        load = copy.get('load')
        publication = (load or {}).get('publication')
        if copy.get('reason') == 'retired_init_text' and load and load.get('program_id'):
            retired += 1
            continue
        cause = ''
        if not load:
            cause = copy.get('reason') or 'missing_load_record'
        elif load.get('native_error'):
            cause = 'native_load_error:'+str(load['native_error'])
        elif load.get('load_error'):
            # The loader carries on past a failed object and records its own
            # errno for that object's entries (33111e3a39), so a
            # sibling that loaded and restored keeps its evidence.
            cause = 'load_error:'+str(load['load_error'])
        elif not load.get('program_id'):
            cause = 'missing_loaded_program_id'
        elif (copy.get('scope_record') or {}).get('source_copy', {}).get('candidate_only'):
            candidates += 1
            continue
        elif (load.get('target_binding') or {}).get('error'):
            cause = 'target_binding_error:'+str(load['target_binding']['error'])
        elif not publication:
            cause = 'missing_publication_record'
        elif publication.get('mechanism') not in ('entry_link', 'kernel_rule'):
            cause = 'unrecognized_publication_mechanism'
        elif not load.get('target_btf_id'):
            cause = 'missing_publication_target_btf_id'
        elif not publication.get('published'):
            cause = 'publication_not_completed'
        if cause:
            published = restored = False
            causes.append(cause)
        elif not publication.get('restored'):
            restored = False
            causes.append('restoration_not_completed')
    coverage = [(copy.get('scope_record') or {}).get('source_copy_coverage') for copy in copies]
    coverage = [record for record in coverage if record is not None]
    coverage_causes, notes = [], []
    if len(coverage) != 1:
        coverage_causes.append('missing_unique_source_copy_coverage')
    else:
        witness = coverage[0]
        # Source-copy gaps are reported facts; they do not gate the number.
        notes.extend(witness.get('gaps', []))
        required = {(item['holder'], item['target']) for item in witness.get('required', [])}
        observed = set()
        for copy in copies:
            source = (copy.get('scope_record') or {}).get('source_copy')
            if source is None:
                coverage_causes.append('missing_source_copy_binding')
            elif source.get('target') != (copy.get('load') or {}).get('target'):
                coverage_causes.append('source_copy_target_mismatch')
            elif not source.get('candidate_only'):
                if not source.get('observed'):
                    coverage_causes.append('missing_emitted_source_copy')
                else:
                    observed.add((source['holder'], source['target']))
        if required != observed:
            coverage_causes.append('required_holder_copy_mismatch')
    # A holder copy the transaction did not reach is a reported fact of this
    # function's result (components.md), not a refusal of its own replacement.
    notes.extend(coverage_causes)
    if retired and retired + candidates == len(copies) and not causes:
        return False, dict(value=0, cause='retired_init_text')
    if candidates == len(copies):
        published = restored = False
        causes.append('missing_running_source_copy')
    return published, dict(value=1 if restored else '', cause=';'.join(dict.fromkeys(causes + notes)))


def replacement_rows(spec, raw, arm, boot_command, definitions, live_root=None):
    """Join LIVEAOT's per-copy publication/restore records and native outputs."""
    root = Path(live_root) if live_root else raw/'live'
    baseline = root/spec['native_arm']
    selected = root/arm
    receipt = json.loads(read(selected/'run/transaction.json.gz'))
    transaction_error = ('replacement transaction reported failures: returncode='+str(receipt['returncode'])+
        ', publication_error='+str(receipt.get('publication_error', 'unrecorded'))+
        ', restoration_error='+str(receipt.get('restoration_error', 'unrecorded'))+'; see '+str(selected)
        if receipt['returncode'] else '')
    # The loader now carries on past an object that fails to load: that
    # object's entries name its own load error, and every healthy sibling in
    # the same receipt keeps the publication and restoration it actually
    # completed (33111e3a39). So a nonzero returncode is not proof
    # that the whole transaction is unknown; each definition's copies say
    # what happened to it, and only a definition the receipt does not name is
    # unknown. The workload still ran, so its output is compared either way.
    comparisons = []
    for sample in spec['outputs']:
        name, offset = sample['file'], sample.get('offset', 0)
        matched = (read(baseline/'run'/(name+'.gz'), binary=True)[offset:] ==
                   read(selected/'run'/(name+'.gz'), binary=True)[offset:])
        comparisons.append(dict(file=name, matched=int(matched)))
    write_tiers(selected/'measurement-comparison.csv', comparisons)
    tiers, live = {}, {}
    for row in receipt['functions']:
        published, outcome = publication_outcome(row)
        tiers[row['function']] = dict(row, tier=row['tier'] if published else 'unknown')
        # The batch-level failure belongs on the rows it actually cost: a
        # definition that published and restored keeps its own verdict.
        live[row['function']] = dict(outcome, cause=';'.join(filter(None,
            (outcome['cause'], '' if outcome['value'] == 1 else transaction_error))))
    # The runtime baseline is native Linux: definitions outside the actual
    # transaction keep their native body, without a compiler rejection claim.
    runtime_tiers = [tiers.get(row['function'], dict(function=row['function'], tier='native'))
                     for row in definitions]
    return runtime_tiers, live, transaction_error


def compare_stderr(config, raw, *, runtime=False):
    """The shared boot command compares stable stdout; also retain stderr parity."""
    rows = []
    for cycle in range(config.get('cycles', 3)):
        for case in config['workloads']:
            name = case['name']
            prefix = ('c'+str(cycle).zfill(2)+'-' if config.get('cycles', 1) > 1 else '') if runtime else f'{cycle:02d}-'
            native = read(raw/(prefix+'native')/(name+'.stderr.gz'))
            aot = read(raw/(prefix+('linked' if runtime else 'aot'))/(name+'.stderr.gz'))
            rows.append(dict(cycle=cycle, workload=name, matched=int(native == aot)))
    write_tiers(raw/'stderr-comparison.csv', rows)


def compare_diagnostics(spec, output):
    """Join saved outcomes, including proof failures nested under trusted failures."""
    old = {row['function'] for row in table(spec['old_bindings'])}
    functions = {row['function']: row for line in read(spec['component_functions']).splitlines()
                 for row in [json.loads(line)]}
    w2 = ({r['function']: r for r in json.loads(read(spec['w2']))['functions']}
          if spec.get('w2') else {})
    contexts, diagnostics = set(), Counter()
    for line in read(spec['components']).splitlines():
        row = json.loads(line)
        failure = row.get('failure')
        while failure:
            if failure['failure_class'] == 'program_context':
                contexts.update(row['members'])
                diagnostics[failure['diagnostic']] += 1
            failure = failure.get('verified_failure')
    rows = []
    for name in sorted(old | contexts):
        row = functions.get(name)
        rows.append(dict(function=name, old_checked_binding=int(name in old),
                         component_tier=row['tier'] if row else 'absent',
                         w2_tier=w2[name]['tier'] if name in w2 else 'unrecorded',
                         program_context=int(name in contexts)))
    write_tiers(output/'diagnostic-functions.csv', rows)
    counts = Counter(r['component_tier'] for r in rows if r['old_checked_binding'])
    context_counts = Counter(functions[name]['tier'] for name in contexts)
    joined = Counter(functions[name]['tier'] for name in contexts & old)
    result = dict(old_bindings=len(old), old_component_tiers=dict(counts),
                  program_context_functions=len(contexts), program_context_tiers=dict(context_counts),
                  old_program_context_tiers=dict(joined),
                  context_diagnostic_examples=diagnostics.most_common(5))
    if w2:
        result['old_w2_tiers'] = dict(Counter(w2[n]['tier'] if n in w2 else 'absent' for n in old))
    (output/'diagnostics.json').write_text(json.dumps(result, indent=2)+'\n')
    return result








def measure_ladder(path, output, *, raw=None, resume=False):
    """Measure all supplied rung recipes; unreached rungs do not block others."""
    spec = json.loads(Path(path).read_text())
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for rung in spec['rungs']:
        name = rung['name']
        recipe = Path(rung.get('measurement', str(Path(spec['inputs'])/name/'measurement.json')))
        result = dict(rung=name, config=str(recipe), status='awaiting_inputs')
        receipt = Path(spec['inputs'])/name/'preparation.json'
        prepared = json.loads(receipt.read_text()) if receipt.exists() else {}
        if prepared.get('retired_build_outputs'):
            result.update(status='failed' if prepared.get('error') else 'build_stages_published',
                          stage=prepared['stage'], error=prepared.get('error', ''))
            print(name+': '+result['status'], flush=True)
            results.append(result)
            continue
        if recipe.is_file():
            argv = ['--config', str(recipe), '--out', str(output), '--rung', name]
            if raw:
                argv += ['--raw', str(Path(raw)/name)]
            if resume and any((output/'rungs'/name).glob('????-??-??*/result.json')):
                argv += ['--resume']
            try:
                result['status'] = 'passed' if main(argv) == 0 else 'failed'
            except (OSError, ValueError) as failure:
                result.update(status='failed',error=str(failure))
        print(name+': '+result['status'], flush=True)
        results.append(result)
    return int(any(result['status'] not in {'passed', 'build_stages_published'} for result in results))


def image_inputs(config):
    """Observe the files this attempt reads as kernels or linked images.

    The persistent tree replaces these paths in place. Command equality
    therefore does not establish that a retained stage used today's image.
    Size and make's timestamps detect that observed replacement; these are
    file observations, not a content digest or an execution certificate.
    """
    paths = [config.get('native_vmlinux')]
    for spec in (config.get('boot') or {}, config.get('runtime') or {}):
        paths.extend(spec.get(key) for key in
                     ('native_image', 'aot_image', 'kernel_image', 'aot_vmlinux'))
        paths.extend((spec.get('aot_images') or {}).values())
    observations = {}
    for path in sorted({str(Path(path).resolve()) for path in paths if path}):
        try:
            info = Path(path).stat()
        except FileNotFoundError:
            observations[path] = None
        else:
            observations[path] = dict(bytes=info.st_size, mtime_ns=info.st_mtime_ns)
    return observations


def image_identity(raw):
    """Display the attempt's saved file observations, never today's files.

    Size and mtime are observations at attempt start, not a content identity
    or proof that a guest executed an image. Legacy missing records stay empty.
    """
    from tools.eval.function_table import load
    observed = load(Path(raw)/'image-inputs.json') or {}
    named = []
    for path, facts in observed.items():
        if facts is None:
            named.append(dict(path=path, bytes=None, mtime=None, mtime_ns=None,
                              state='recorded absent at attempt start'))
            continue
        named.append(dict(path=path, bytes=facts['bytes'],
                          mtime_ns=facts['mtime_ns'],
                          mtime=datetime.fromtimestamp(facts['mtime_ns']//10**9, timezone.utc)
                              .isoformat(timespec='seconds'),
                          state='recorded at attempt start; execution unestablished'))
    return named


def retain_image_inputs(raw, observed, *, resume=False):
    """Retain file observations without making them a resume precondition."""
    raw = Path(raw)
    raw.mkdir(parents=True, exist_ok=True)
    inputs_path = raw/'image-inputs.json'
    if not resume:
        if inputs_path.exists() and json.loads(inputs_path.read_text()) != observed:
            index = 0
            while (raw/f'image-inputs-previous-{index:03d}.json').exists():
                index += 1
            inputs_path.rename(raw/f'image-inputs-previous-{index:03d}.json')
        if not inputs_path.exists():
            inputs_path.write_text(json.dumps(observed, indent=2)+'\n')
    return True


def measure(config, output, raw, *, completed=None, resume=False, live_raw=None):
    if live_raw:
        from tools.eval.live_transaction import join_arms
        join_arms(Path(live_raw)/'live', [])
        # The transaction is joined from a raw folder that already holds it: the
        # live stage reruns nothing, and the boot stage still measures this image.
        config = dict(config, live=dict(config['live'], retained_raw=str(Path(live_raw).resolve())))
    output, raw = Path(output), Path(raw)
    retain_image_inputs(raw, image_inputs(config), resume=resume)
    from tools.eval.function_table import load
    if resume:
        # Only this attempt's saved observation describes its source record.
        # Today's mutable tree must not fill a legacy attempt's missing field.
        source_observation = (load(raw/'config.json') or {}).get('source_state_observation')
    else:
        source = config.get('source_state')
        source_observation = dict(path=source, record=load(source) if source else None,
            scope='configuration-time source record; image producer unestablished')
    config = dict(config, source_state_observation=source_observation)
    output.parent.mkdir(parents=True, exist_ok=True)
    report = output.with_suffix('')
    report.mkdir(parents=True, exist_ok=True)
    snapshot = dict(config, completed_items=completed or [])
    (report/'config.json').write_text(json.dumps(snapshot, indent=2)+'\n')
    (raw/'config.json').write_text(json.dumps(snapshot, indent=2)+'\n')
    # An interrupted build is still today's attempt. Record it before reading
    # inputs so resume cannot silently select yesterday's finished report.
    (report/'result.json').write_text(json.dumps(dict(status='running', stage='inputs',
        error='', raw=str(raw), completed_items=completed or [],
        timestamp=datetime.now(timezone.utc).isoformat()), indent=2)+'\n')
    definition_image = config.get('native_vmlinux', '')
    status, error, stage, tiers, definitions, compiled = 'failed', '', 'inputs', [], [], {}
    native_definitions = []
    admitted = False
    def checkpoint(name):
        rows = list(definition_rows(definitions, compiled, tiers, cause_rows(config), admitted=admitted))
        publish_measurement(config, report/'stages'/(name+'.csv'), raw, rows,
                            'verified' if admitted else ('definitions' if name == 'definitions' else 'compiled'), '', name, definition_image, completed)
    try:
        definitions_path = (json.loads(read(config['definitions_manifest']))['inventory']
                            if config.get('definitions_manifest') else config['definitions'])
        inventory = table(definitions_path, '\t')
        compiled = compiler_rows(config['census'])
        stage = 'native-definitions'
        run_step(raw, stage, [config.get('dwarfdump', 'llvm-dwarfdump-18'), '--debug-info',
                             '--recurse-depth=1', config['native_vmlinux']], resume=resume)
        origins = dict(source_root=config.get('native_source_root'),
                       inventory_root=config.get('inventory_source_root', 'kernel-src'))
        definitions = image_definitions(config['native_vmlinux'], inventory, raw/(stage+'.log'), **origins)
        native_definitions = definitions
        if config.get('staged'):
            checkpoint('compilation' if (Path(config['census'])/'compilation.json').exists() or compiled else 'definitions')
        stage = 'export'
        if config.get('verification_records') or config.get('verification_census'):
            tiers = verification_rows(config)
            admitted = True
            if config.get('verification_census'):
                # These verdicts describe the census's own plan, not the image
                # a later relink produced; a supplied image's rows would join
                # renamed copies to nothing and report them unknown.
                measured = census_definitions(config['verification_census'])
                if measured:
                    definitions = measured
            checkpoint('verification')
        if config.get('runtime'):
            stage = 'runtime'
            runtime = dict(config['runtime'])
            if journal := event_journal():
                runtime.setdefault('function_events', str(journal))
            if runtime.get('files_manifest'):
                runtime['files'] = {**runtime.get('files', {}), **{'image/'+name: path for name, path in json.loads(read(runtime.pop('files_manifest'))).items()}}
            runtime_config = raw/'runtime.json'
            runtime_config.write_text(json.dumps(runtime, indent=2)+'\n')
            runtime_status, runtime_error = 'failed', ''
            runtime_read, failures = False, []
            runtime_tiers = []
            runtime_publications = []
            try:
                run_step(raw, stage, command('tools.eval', dict(config=runtime_config, out=raw/'runtime'), 'image-workloads'), resume=resume)
                compare_stderr(runtime, raw/'runtime', runtime=True)
                cycles = runtime.get('cycles', 1)
                for cycle in range(cycles):
                    label = f'c{cycle:02d}-linked' if cycles > 1 else 'linked'
                    receipt = json.loads(read(raw/'runtime'/label/'tiers.json.gz'))
                    # A loader that carries on past a failed object reports the
                    # healthy entries' publication and restoration in the same
                    # receipt; a nonzero aggregate returncode is a fact about
                    # part of the transaction, not proof that all of it is
                    # unknown (33111e3a39).
                    transaction = ('' if not receipt['returncode'] else
                        'runtime transaction reported failures: returncode='+str(receipt['returncode'])+
                        ', publication_error='+str(receipt.get('publication_error', 'unrecorded'))+
                        ', restoration_error='+str(receipt.get('restoration_error', 'unrecorded'))+
                        '; see '+str(raw/'runtime'/label))
                    if transaction:
                        failures.append(transaction)
                    cycle_live = {}
                    for row in receipt['functions']:
                        copies = [copy['load'] for copy in row['copies'] if 'load' in copy]
                        published = copies and all(copy.get('publication') and copy['publication']['published'] for copy in copies)
                        runtime_tiers.append(dict(row, tier=row['tier'] if published or row['tier'] == 'native' else 'unknown'))
                        outcome = publication_outcome(row)[1]
                        cycle_live[row['function']] = dict(outcome, cause=';'.join(filter(None,
                            (outcome['cause'], '' if outcome['value'] == 1 else transaction))))
                    runtime_publications.append(cycle_live)
                    runtime_read = True
            except (OSError, ValueError, RuntimeError, KeyError) as failure:
                runtime_error = str(failure)
            runtime_live = {}
            for name in {name for cycle in runtime_publications for name in cycle}:
                outcomes = [cycle.get(name, dict(value='', cause='missing_cycle_transaction_receipt'))
                            for cycle in runtime_publications]
                runtime_live[name] = dict(value=1 if all(row['value'] == 1 for row in outcomes) else
                    0 if all(row['value'] == 0 for row in outcomes) else '',
                    cause=';'.join(dict.fromkeys(row['cause'] for row in outcomes if row['cause'])))
            # The workload ran and the receipts were read, so each row keeps
            # the evidence its own receipt holds; the stage status names the
            # failures instead of blanking every row's evidence.
            runtime_rows = list(definition_rows(definitions, compiled, runtime_tiers, cause_rows(config),
                                booted=runtime_read, live=runtime_live))
            runtime_status = 'failed' if runtime_error or failures else 'passed'
            runtime_error = '; '.join(filter(None, [runtime_error, *failures]))
            publish_measurement(dict(config, measurement_path='runtime'), report/'stages/runtime.csv', raw,
                                runtime_rows, runtime_status, runtime_error, stage, definition_image, completed)
            if runtime_status != 'passed':
                print(runtime_error, file=sys.stderr, flush=True)
        if config.get('staged') and 'boot' not in config:
            status, stage = 'passed', 'verification' if admitted else ('compilation' if (Path(config['census'])/'compilation.json').exists() or compiled else 'definitions')
            rows = list(definition_rows(definitions, compiled, tiers, cause_rows(config), admitted=admitted))
            return publish_measurement(config, output, raw, rows, status, error, stage,
                                       definition_image, completed)
        stage = 'final-definitions'
        run_step(raw, stage, [config.get('dwarfdump', 'llvm-dwarfdump-18'), '--debug-info',
                             '--recurse-depth=1', config['boot']['aot_vmlinux']], resume=resume)
        definition_image = config['boot']['aot_vmlinux']
        definitions = image_definitions(definition_image, inventory, raw/'final-definitions.log', **origins)
        stage = 'boot'
        boot = config['boot']
        # The shared boot tool compares separate real KVM boots. Counting
        # belongs here and reads the linked image's embedded placement table.
        boot_path = raw/'boot.json'
        boot_launch = dict(boot)
        if journal := event_journal():
            boot_launch.setdefault('function_events', str(journal))
        # The passive journal belongs in launch config, not the command's
        # resume identity: a new receipt must not force a workload replay.
        boot_path.write_text(json.dumps(boot_launch, indent=2)+'\n')
        run_step(raw, stage, command('tools.eval', dict(config=boot_path, out=raw/'boot'), 'image-workloads'),
                 resume=resume)
        stage = 'comparison'
        compare_stderr(boot, raw/'boot')
        stage = 'image-tiers'
        tiers = image_tiers(definition_image, config.get('verdicts'),
                            config.get('verdict_fallback'))
        status = 'passed'
    except (OSError, ValueError, RuntimeError) as failure:
        error = str(failure)
        print(error, file=sys.stderr, flush=True)
    live = runtime_live = None
    live_notes = []
    if status == 'passed' and config.get('live'):
        spec = config['live']
        publish_measurement(config, report/'stages/aot-boot.csv', raw,
                            list(definition_rows(definitions, compiled, tiers, cause_rows(config), booted=True)),
                            status, '', stage, definition_image, completed)
        try:
            command_error = ''
            # A retained transaction is joined from its own raw folder: the
            # receipts, the oracle and the image are the ones it actually ran.
            retained = spec.get('retained_raw')
            live_root = Path(retained)/'live' if retained else None
            if not retained:
                requested = [str(arg).replace('{raw}', str(raw/'live')) for arg in spec['command']]
                environment = spec.get('env', {})
                child_env = dict(os.environ, **environment)
                journal = environment.get('EBPFOS_FUNCTION_EVENTS', event_journal())
                invocation = requested
                if journal:
                    position = spec.get('function_events_position')
                    if position is None:
                        # Saved arbitrary commands keep their existing ABI;
                        # only this child receives its legacy journal value.
                        child_env['EBPFOS_FUNCTION_EVENTS'] = str(journal)
                    else:
                        invocation = [*requested[:position], '--function-events', str(journal),
                                      *requested[position:]]
                run_step(raw, 'live', requested, resume=resume, env=child_env,
                         invocation=invocation)
        except (OSError, ValueError, RuntimeError) as failure:
            # A failed arm must not discard another arm's complete receipt,
            # or hide the actual atomic publication error behind exit 1.
            command_error, live_root = str(failure), None
        # An arm the image could not carry is named where the live transaction
        # left it, so its rows stay unknown instead of being read as refusals.
        skipped_arms = {}
        for notes in (raw/'live/arm-notes.json', Path(spec.get('retained_raw') or raw)/'live/arm-notes.json'):
            if notes.is_file():
                skipped_arms = json.loads(notes.read_text()).get('skipped_arms', {})
                break
        live_notes = [skipped_arms[arm] for arm in spec['arms'].values() if arm in skipped_arms]
        try:
            for path, arm in spec['arms'].items():
                if arm in skipped_arms:
                    skipped = skipped_arms[arm]
                    publish_measurement(dict(config, measurement_path=path),
                        report/'stages'/('runtime.csv' if path == 'runtime' else 'aot-live.csv'), raw,
                        list(definition_rows(native_definitions if path == 'runtime' else definitions,
                                             compiled, [] if path == 'runtime' else tiers,
                                             cause_rows(config), booted=path != 'runtime',
                                             live={row['function']: dict(value='', cause=skipped)
                                                   for row in (native_definitions if path == 'runtime' else definitions)})),
                        'skipped', skipped, 'live', config['native_vmlinux'] if path == 'runtime' else definition_image, completed)
                    print(skipped, file=sys.stderr, flush=True)
                    continue
                live_error, live_status, confirmed = '', 'passed', None
                runtime_tiers, receipt_read = [], False
                try:
                    evidence = dict(spec, outputs=spec.get(path+'_outputs', spec['outputs']))
                    runtime_tiers, confirmed, live_error = replacement_rows(evidence, raw, arm,
                        raw/'boot'/('00-native-command.json.gz' if path == 'runtime' else '00-aot-command.json.gz'),
                        native_definitions if path == 'runtime' else definitions, live_root)
                    receipt_read = True
                    if live_error:
                        live_status = 'failed'
                except (OSError, ValueError, RuntimeError, KeyError) as failure:
                    live_status, live_error = 'failed', str(failure)
                    if command_error:
                        live_error += '; live command: '+command_error
                    confirmed = {row['function']: dict(value='', cause=live_error)
                                 for row in (native_definitions if path == 'runtime' else definitions)}
                if path == 'runtime':
                    # The runtime path's own answer stands even where the aot
                    # arm cannot run: an image without cgroups publishes
                    # through the runtime path only, and that arm's receipt is
                    # then what number 5 rests on.
                    runtime_live = confirmed
                    live_rows = list(definition_rows(native_definitions, compiled, runtime_tiers,
                        cause_rows(config), booted=receipt_read, live=confirmed))
                else:
                    live = confirmed
                    live_rows = list(definition_rows(definitions, compiled, tiers,
                        cause_rows(config), booted=True, live=confirmed))
                publish_measurement(dict(config, measurement_path=path), report/'stages'/('runtime.csv' if path == 'runtime' else 'aot-live.csv'),
                                    raw, live_rows, live_status, live_error, 'live', config['native_vmlinux'] if path == 'runtime' else definition_image, completed)
        except (OSError, ValueError, RuntimeError) as failure:
            for path in spec['arms']:
                selected_definitions = native_definitions if path == 'runtime' else definitions
                failed_live = {row['function']: dict(value='', cause=str(failure)) for row in selected_definitions}
                if path != 'runtime':
                    live = failed_live
                publish_measurement(dict(config, measurement_path=path),
                    report/'stages'/('runtime.csv' if path == 'runtime' else 'aot-live.csv'), raw,
                    list(definition_rows(selected_definitions, compiled, [] if path == 'runtime' else tiers,
                                         cause_rows(config), booted=path != 'runtime', live=failed_live)),
                    'failed', str(failure), 'live', definition_image, completed)
    # An unavailable inventory still produces a failed attempt with six
    # unknown values. Do not read secondary export diagnostics in that case.
    causes = cause_rows(config) if definitions else {}
    # An aot arm the image cannot carry leaves number 5 to the runtime path,
    # which measured the same image's bodies through the entry-replacement
    # link; the report names the path it used and keeps the aot arm's own
    # reason. A definition the runtime receipt does not name stays unknown.
    live_path = 'aot'
    if live is None and runtime_live is not None:
        live, live_path = runtime_live, 'runtime'
        live_notes = list(live_notes) + ['number 5 comes from the runtime path: ' +
                                          'the aot live arm did not run on this image']
    rows = list(definition_rows(definitions, compiled, tiers, causes,
                                booted=status == 'passed', live=live, admitted=admitted))
    return publish_measurement(dict(config, live_path=live_path, live_notes=live_notes), output, raw, rows,
                               status, error, stage, definition_image, completed)


def cells(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


def kernel_pin(config):
    """The kernel commit the attempt's own configuration-time record names.

    It is what the tree held when the attempt was configured, not a claim
    about which commit produced the image (the record says so itself). A row
    that names no pin cannot be placed against the kernel its numbers came
    from, so the pin is printed beside them.
    """
    record = (config.get('source_state_observation') or {}).get('record') or {}
    return (record.get('kernel') or {}).get('commit') or ''


def comparison_rows(raw):
    """Each recorded workload beside the output comparison it was timed with.

    A paired number is a paired number only when both arms produced the same
    output, so `matched` is published next to the timing and the paper selects
    the `matched=1` rows. This adds no gate: a mismatch is reported, and the
    stage still publishes every number it measured.
    """
    raw = Path(raw)

    def rows(folder, name):
        path = raw/folder/name
        return table(path) if path.is_file() else []

    compared = []
    for stage in ('boot', 'runtime'):
        matched = {(row.get('cycle'), row.get('workload')): row.get('matched')
                   for row in rows(stage, 'comparison.csv')}
        stderr = {(row.get('cycle'), row.get('workload')): row.get('matched')
                  for row in rows(stage, 'stderr-comparison.csv')}
        for row in rows(stage, 'timings.csv'):
            key = (row.get('cycle'), row.get('workload'))
            compared.append(dict(stage=stage, arm=row.get('arm', ''),
                                 workload=row.get('workload', ''),
                                 matched=matched.get(key, ''), stderr=stderr.get(key, ''),
                                 operations=row.get('operations', ''),
                                 nanoseconds=row.get('nanoseconds', ''),
                                 per_operation=row.get('ns_per_operation', '')))
    # The live arms compare the workload output they ran under the transaction
    # rather than a timing, so their row carries the comparison alone.
    for folder, arm in (('runtime', 'runtime'), ('aot-view', 'aot')):
        for row in rows('live/'+folder, 'measurement-comparison.csv'):
            compared.append(dict(stage='live', arm=arm, workload=row.get('file', ''),
                                 matched=row.get('matched', ''), stderr='', operations='',
                                 nanoseconds='', per_operation=''))
    return compared


def record_image_observations(config, raw, stage):
    """Append what the image paths hold at each publish; never compare them.

    A resumed attempt keeps its attempt-start `image-inputs.json`, so a pass
    that publishes later gives no record of what was on disk when it read.
    Each publish therefore appends its own observation, which is a record and
    no precondition: a swapped image is visible in the table and still
    publishes.
    """
    path = Path(raw)/'image-observations.csv'
    try:
        observed = image_inputs(config)
    except (OSError, ValueError):
        return
    rows = {}
    for row in table(path) if path.is_file() else []:
        rows[(row['observed_at'], row['path'])] = row
    moment = datetime.now(timezone.utc).isoformat()
    for name, facts in observed.items():
        rows[(moment, name)] = dict(
            stage=stage, observed_at=moment, path=name,
            bytes='' if facts is None else facts['bytes'],
            mtime='' if facts is None else
            datetime.fromtimestamp(facts['mtime_ns']//10**9, timezone.utc).isoformat(timespec='seconds'),
            state='observed at publish time; no comparison' if facts is not None
            else 'recorded absent at publish time')
    write_tiers(path, list(rows.values()))
    return path


def live_exclusions(config, raw):
    """What the live transaction left out and why, largest cause first.

    live_transaction.py writes exclusions.json beside its arms: the definitions
    each arm leaves out, by cause (an export failure, retired init text, a
    function that hangs the kernel when replaced, or text outside the core
    section the per-view rule resolves). These explain the gap between the
    running and the replaceable numbers; they are never that gap's count.
    """
    spec = config.get('live') or {}
    root = Path(spec.get('retained_raw') or raw)/'live'
    path = root/'exclusions.json'
    if not path.is_file():
        return []
    try:
        record = json.loads(path.read_text())
    except ValueError:
        return []
    rows = [(cause, len(names)) for cause, names in record.items()
            if isinstance(names, list) and cause != 'planned' and names]
    return sorted(rows, key=lambda row: -row[1])


def publish_measurement(config, output, raw, rows, status, error, stage, definition_image, completed):
    """Write the existing six-field report at each completed measurement stage."""
    report = output.with_suffix('')
    report.mkdir(parents=True, exist_ok=True)
    (report/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    timings = [json.loads(path.read_text())['seconds'] for path in raw.glob('*-status.json')
               if 'seconds' in json.loads(path.read_text())]
    seconds = sum(timings) if timings else ''
    path = config.get('measurement_path', 'aot' if stage == 'image-tiers' else 'build')
    fields = ['path', 'record', 'metric', 'value', 'status', 'id', 'function', 'source', 'tier',
              'cause', 'compiler_cause', 'compiled', 'running_ebpf', 'verified', 'live_replaceable', 'live_cause', 'step_seconds']
    summary = summary_rows(rows, status)
    if config.get('measurement_path') == 'runtime':
        for row in summary:
            if row['metric'] == 'running_ebpf_from_boot':
                row['metric'] = 'running_ebpf_runtime'
    combined = [dict(path=path, record='summary', step_seconds=seconds, **r) for r in summary]
    combined += [dict(path=path, record='function', status=status, **r) for r in rows]
    write_tiers(output, [{key: r.get(key, '') for key in fields} for r in combined])
    failures = failure_classes(rows, include_live=bool(config.get('live') or config.get('runtime')))
    write_tiers(report/'failure-classes.csv', [dict(row, raw=str(raw)) for row in failures],
                fieldnames=['phase', 'failure_class', 'evidence', 'definitions', 'examples', 'raw'])
    # The verifier's own classes over the whole image: every refused definition,
    # largest class first, so a lowering fix starts from the largest. A tree
    # measurement names its export records; a supplied-image measurement has none.
    tree = config.get('tree')
    refusals = histogram = None
    if tree and Path(tree).is_dir():
        from tools.eval.refusals import histogram_table, refusal_histogram
        refusals, entries = refusal_histogram(Path(tree), report/'refusal-histogram.csv',
                                             {row['function'] for row in rows
                                              if row['tier'] == 'trusted'},
                                             census=config.get('verification_census'))
        histogram = (refusals, entries)
    receipt = dict(status=status, stage=stage, error=error, raw=str(raw),
                   definition_image=definition_image,
                   step_seconds=seconds,
                   completed_items=completed or [], timestamp=datetime.now(timezone.utc).isoformat())
    if (raw/'image-inputs.json').is_file():
        receipt['image_inputs'] = str(raw/'image-inputs.json')
    from tools.eval.function_table import measurement_identity
    receipt.update(measurement_identity())
    identity = image_identity(raw)
    receipt['image_identity'] = identity
    receipt['source_state_observation'] = config.get('source_state_observation')
    receipt['kernel_pin'] = kernel_pin(config)
    # Running a fresh metadata command does not rebuild its supplied image,
    # compiler census or compiled bodies. Cohort freshness is explicit input
    # metadata; command reuse is recorded separately as stage_use.
    receipt['input_use'] = config.get('input_use', 'unrecorded')
    runtime_receipt = report/'stages/runtime/result.json'
    if (config.get('runtime') or config.get('live')) and runtime_receipt.exists():
        receipt['runtime_status'] = json.loads(runtime_receipt.read_text())['status']
    live_receipt = report/'stages/aot-live/result.json'
    if config.get('live') and live_receipt.exists():
        receipt['live_status'] = json.loads(live_receipt.read_text())['status']
    observations = record_image_observations(config, raw, stage)
    if observations:
        receipt['image_observations'] = str(observations)
        shutil.copyfile(observations, report/'image-observations.csv')
    (report/'result.json').write_text(json.dumps(receipt, indent=2)+'\n')
    task_csv = output.parent/'runs.csv'
    runs = read_tiers(task_csv) if task_csv.exists() else []
    counts = {r['metric']: r['value'] for r in summary if not r['cause']}
    record = dict(run=output.stem, status=status, **counts, step_seconds=seconds, raw=str(raw))
    runs = [r for r in runs if r['raw'] != str(raw)]+[record]
    write_tiers(task_csv, runs)
    diagnostic = compare_diagnostics(config['diagnostics'], report) if config.get('diagnostics') else None
    lines = ['# Kernel measurement', '', 'Path: '+path+'. Stage: '+stage+'.', '', 'Scope: '+config.get('input_scope', 'Configured C definitions; missing stage evidence remains unknown.') , '',
             'Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?', '',
             'Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `'+str(raw)+'`.', '',
             'Definition image: `'+str(definition_image)+'`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.',
             'Kernel: `'+(kernel_pin(config) or 'unrecorded')+'`, the commit the attempt\'s configuration-time record names. '
             'What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); '
             'it is a record, and no pass was refused on it.', '']
    if identity:
        lines += ['Image file observations recorded at attempt start (execution is separate evidence):', '']
        for fact in identity:
            lines.append('- `'+fact['path']+'` — '+(str(fact['bytes'])+' B, '+fact['mtime']
                          if fact['bytes'] is not None else 'recorded absent')+'; '+fact['state']+'')
        lines.append('')
    lines += ['| Measure | Definitions |', '|---|---:|']
    for row in summary:
        lines.append('| '+row['metric']+(' / '+row['cause'] if row['cause'] else '')+' | '+str(row['value'] if row['value'] != '' else 'unknown')+' |')
    compared = comparison_rows(raw)
    if compared:
        lines += ['', 'Each timed workload beside the output comparison it ran with. A mismatch is '
                  'reported here and refuses nothing; the paper takes the `matched` rows:',
                  '', '| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |',
                  '|---|---|---|---:|---:|---:|---:|---:|']
        for row in compared:
            lines.append('| '+' | '.join(cells(value) for value in
                (row['stage'], row['arm'], row['workload'], row['matched'], row['stderr'],
                 row['operations'], row['nanoseconds'], row['per_operation']))+' |')

    # Number 5 split by body tier: a trusted body never met the verifier, so its
    # replacement is a different claim from a verified body's. Reported beside
    # the six numbers; the six themselves are unchanged (measurement.md).
    tier_live = []
    for tier in ('verified', 'trusted', 'native'):
        selected = [row for row in rows if row.get('tier') == tier]
        live = [row for row in selected if row.get('live_replaceable') != '']
        if not live:
            continue
        tier_live.append((tier, len(selected), sum(row['live_replaceable'] or 0 for row in live), len(live)))
    for note in config.get('live_notes') or []:
        lines += ['', 'Live transaction: '+cells(note)+'.']
    if tier_live:
        lines += ['', 'Live-replaceable by body tier (a trusted body met no verifier):', '',
                  '| Tier | Definitions | Live-replaceable | With a transaction |', '|---|---:|---:|---:|']
        for tier, definitions, replaceable, measured in tier_live:
            lines.append('| '+tier+' | '+str(definitions)+' | '+str(replaceable)+' | '+str(measured)+' |')
    lines += ['', 'Failure classes come from these same per-definition rows, using the shared cause labels. '
              'Each class counts original C definitions, not exported copies. Classes are sorted largest first. '
              '[Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; '
              'unattempted stages are not failures.']

    if histogram:
        from tools.eval.refusals import histogram_table
        lines += ['', 'Refused definitions by verifier class, over the whole image '
                  '(every refused definition once, largest class first; the export\'s own '
                  'terminating diagnostic and the shared classifier name each one; '
                  '[full table](refusal-histogram.csv)). A fix starts from the largest class:'] + \
                 [''] + histogram_table(*histogram)

    # What the live transaction left out, and why, from the run's own record.
    # A definition the run never reached keeps its unknown value; never 0.
    counters = live_exclusions(config, raw)
    if counters:
        lines += ['', 'Left out of the live transaction, by cause (the run\'s own record):', '',
                  '| Cause | Definitions |', '|---|---:|']
        for cause, count in counters:
            lines.append('| '+cells(cause)+' | '+str(count)+' |')
    for evidence, title in [('observed', 'Observed failures'), ('unrecorded', 'Unavailable per-definition evidence')]:
        selected = [row for row in failures if row['evidence'] == evidence]
        lines += ['', title+':', '', '| Phase | Class | Definitions | Examples |', '|---|---|---:|---|']
        for row in selected:
            values = [row['phase'], row['failure_class'], row['definitions'], row['examples']]
            lines.append('| '+' | '.join(str(value).replace('|', '\\|').replace('\n', ' ') for value in values)+' |')
        if not selected:
            lines.append('| — | None recorded at this stage | — | — |')
    lines += ['', ('Result: '+status+'. '+error).rstrip(), '',
              'Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.']
    if diagnostic:
        lines += ['', 'The saved diagnostic join is in [diagnostics.json](diagnostics.json) and the bounded diagnostic CSV parts. It reruns no compiler or guest and establishes no causal delta.']
    conclusion = ('This stage failed; earlier completed snapshots remain available.' if error else
                  'The runtime transaction workloads match native Linux.' if path == 'runtime' else
                  'The workload comparison observations are retained; output equality is not a measurement precondition.' if stage == 'image-tiers' else
                  'The completed stages are published; unavailable later stages remain unknown.')
    lines += ['', 'Conclusion: '+conclusion, '']
    (report/'analysis.md').write_text('\n'.join(line.rstrip() for line in lines))
    return 0 if status == 'passed' and receipt.get('runtime_status') != 'failed' and receipt.get('live_status') != 'failed' else 1


def main(argv=None):
    from tools.eval.function_table import ACTIVE, git_state, refresh_after_receipt
    journal = event_journal()
    try:
        repository = git_state(ROOT)
    except Exception:
        repository = {}
    state = dict(repository=repository, observations=[])
    if journal:
        state['event_journal'] = str(journal)
    token = ACTIVE.set(state)
    try:
        return measurement_main(argv)
    finally:
        ACTIVE.reset(token)
        if ACTIVE.get() is None and not event_journal():
            refresh_after_receipt(ROOT)


def configured_measurement_rung(config):
    """A live tree's selected configuration takes precedence over saved labels."""
    from tools.aot.tree import configuration_rung
    selected = configuration_rung(Path(config['tree'])) if config.get('tree') else None
    return selected or config.get('measurement_rung')


def next_measurement_output(folder, date):
    index = 1
    while True:
        name = date if index == 1 else date+'-'+str(index).zfill(2)
        output = folder/(name+'.csv')
        if not output.exists() and not output.with_suffix('').exists():
            return output
        index += 1


def republish_measurement(source, output, *, rung=None):
    """Reclassify retained results without executing or reading today's image."""
    source = Path(source)
    if source.suffix == '.csv':
        source = source.with_suffix('')
    config = json.loads((source/'config.json').read_text())
    receipt = json.loads((source/'result.json').read_text())
    # Today's tree may hold a different configuration. Retained publication
    # uses the saved label; an explicit correction names a known misfiling.
    rung = rung or config.get('measurement_rung')
    folder = Path(output)/'rungs'/rung
    folder.mkdir(parents=True, exist_ok=True)
    runs_path = folder/'runs.csv'
    runs = read_tiers(runs_path) if runs_path.exists() else []
    for old in runs:
        if old['raw'] == receipt['raw']:
            print('Already published retained attempt '+receipt['raw']+' as '+old['run'])
            return folder/(old['run']+'.csv')
    date = source.name[:10] if re.match(r'^\d{4}-\d\d-\d\d', source.name) else source.name
    target = next_measurement_output(folder, date)
    source_table = source.with_suffix('.csv')
    saved_rows = read_tiers(source_table)
    # Retain the complete historical stages, timestamp, compiler identity and
    # function rows. The raw attempt and the archived misfiled copy stay intact.
    shutil.copytree(source, target.with_suffix(''))
    for page in [source_table, *sorted(source.parent.glob(source.name+'-[0-9][0-9][0-9].csv'))]:
        suffix = page.name[len(source.name):]
        shutil.copy2(page, target.with_name(target.stem+suffix))
    (target.with_suffix('')/'config.json').write_text(
        json.dumps(dict(config, measurement_rung=rung), indent=2)+'\n')
    # A stage copy keeps the label its own attempt carried, which after a
    # correction names the wrong configuration: republishing four misfiled
    # attempts into 04-isolation left eight stage configs saying 01-minimal.
    # The attempt's label decides, so its stage copies follow it.
    for stage_config in sorted(target.with_suffix('').glob('stages/*/config.json')):
        stage = json.loads(stage_config.read_text())
        if stage.get('measurement_rung') != rung:
            stage_config.write_text(json.dumps(dict(stage, measurement_rung=rung), indent=2)+'\n')
    counts = {row['metric']: row['value'] for row in saved_rows
              if row['record'] == 'summary' and not row.get('cause')}
    row = dict(run=target.stem, status=receipt['status'], **counts,
               step_seconds=receipt['step_seconds'], raw=receipt['raw'])
    write_tiers(runs_path, [old for old in runs if old['raw'] != row['raw']]+[row])
    print('Republished '+str(source)+' -> '+str(target)+'; raw '+receipt['raw'])
    return target


def measurement_main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT/'experiments/measure')
    parser.add_argument('--raw', type=Path)
    parser.add_argument('--resume', action='store_true', help='finish the latest attempt when its recorded image size/mtime matches; use --republish for legacy retained rows')
    parser.add_argument('--republish', type=Path, action='extend', nargs='+', default=[],
                        help='publish a retained report under its tree configuration; rerun no stages')
    parser.add_argument('--rung', help='label for the supplied make-tree measurement recipe')
    retry = parser.add_mutually_exclusive_group()
    retry.add_argument('--retry-census', type=Path,
                        help='retry unanswered loads of a retained make verified-census on its original '
                             'prepared image in fresh guests and write retry-*/combined')
    retry.add_argument('--retry-log-space', type=Path,
                       help='retry normal census loads interrupted by ENOSPC without a verifier log buffer')
    parser.add_argument('--verification-census', type=Path,
                        help='publish retained normal-load results as the build-time verification stage')
    parser.add_argument('--verdicts', type=Path,
                        help='the exporter manifest whose per-definition verdicts label the '
                             'linked placement; the image itself carries none')
    parser.add_argument('--verdict-fallback', type=Path,
                        help='a second verdict record, consulted only for the definitions '
                             'the --verdicts record never answered (the export manifest '
                             'beside a census)')
    parser.add_argument('--live-raw', type=Path,
                        help='join the live transaction already retained in this raw folder instead of running it again')
    parser.add_argument('--ladder', type=Path,
                        help='measure every available rung recipe, retaining each daily schedule')
    args = parser.parse_args(argv)
    if args.retry_census:
        return retry_census(args.retry_census.resolve())
    if args.retry_log_space:
        return retry_census(args.retry_log_space.resolve(), log_space=True)
    if args.republish:
        for report in args.republish:
            republish_measurement(report, args.out, rung=args.rung)
        return 0
    if args.ladder:
        return measure_ladder(args.ladder, args.out, raw=args.raw, resume=args.resume)
    args.config = args.config or ROOT/'experiments/measure/ladder/config.json'
    config = json.loads(args.config.read_text())
    if args.verification_census:
        config = {key: value for key, value in config.items()
                  if key not in ('boot', 'runtime', 'live', 'verification_records', 'export_records', 'export_failures')}
        config.update(staged=True, verification_census=str(args.verification_census.resolve()),
                      input_scope='Retained normal BPF_PROG_LOAD results; accepted definitions only. '
                                  'Failed/incomplete loads retain unknown execution/native status; no boot or live claim.')
    if args.verdicts:
        config = dict(config, verdicts=str(args.verdicts.resolve()))
    if args.verdict_fallback:
        config = dict(config, verdict_fallback=str(args.verdict_fallback.resolve()))
    if 'rungs' in config:
        return measure_ladder(args.config, args.out, raw=args.raw, resume=args.resume)
    # The tree records the configuration it holds (`tools/aot/tree.py recipe`),
    # and that record decides where the numbers are published. A caller's
    # --rung only names one when the recipe carries none, so a command run
    # without RUNG cannot write the isolation tree's numbers into another
    # configuration's record.
    recorded = configured_measurement_rung(config)
    # A resume names the attempt it continues, and the tree may have switched
    # configuration since that attempt was published: on 2026-11-19 the tree
    # held 02-network while 01-minimal's boot was still being published, and
    # the tree's record sent the resume into 02-network's folder. An explicit
    # --rung therefore wins on a resume; a fresh run still takes the tree's
    # record, so an unlabelled command cannot write one tree's numbers into
    # another configuration.
    rung = (args.rung if args.resume and args.rung else None) or recorded or args.rung
    if recorded and args.rung and args.rung != recorded and not (args.resume and args.rung):
        print('measure: tree records '+recorded+'; ignoring --rung '+args.rung, file=sys.stderr)
    if rung:
        args.out = args.out/'rungs'/rung
        config = dict(config, measurement_rung=rung)
    completed = done_items(ROOT/'docs/implementation.md')
    date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    args.out.mkdir(parents=True, exist_ok=True)
    pattern = '????-??-??*/result.json' if args.resume else date+'*/result.json'
    previous = sorted(args.out.glob(pattern))
    if previous:
        last = max((json.loads(path.read_text()) for path in previous), key=lambda r: r['timestamp'])
        if args.resume:
            receipt = next(p for p in previous if json.loads(p.read_text()) == last)
            saved_config = json.loads((receipt.parent/'config.json').read_text())
            # A resume reuses the stages the earlier attempt recorded, but the
            # recipe it was given can name a stage that attempt did not have:
            # the isolation boot was published before its live transaction
            # existed, so the saved config has no `live` and the live number
            # could never be published from the same raw (2026-11-18). The
            # supplied recipe wins for a stage the saved config lacks, and
            # --live-raw reaches it like it does on a fresh attempt.
            for key in ('live', 'verification_census'):
                if key in config and key not in saved_config:
                    saved_config[key] = config[key]
            # A verdict record named on the command line wins, because it is a
            # statement about this publication rather than a stage the attempt
            # recorded. Taking the saved record first is what made a rung's live
            # publish keep the export manifest the boot wrote -- which labels
            # every admitted body `trusted` -- instead of the census measured on
            # the same image, leaving number 4 blank (02-network and
            # 04-isolation, 2026-11-19/20). Nothing supplied keeps the saved
            # record, so a bare `--resume` republishes what the attempt held.
            for key in ('verdicts', 'verdict_fallback'):
                if key in config:
                    saved_config[key] = config[key]
            # The attempt's own record names what it measured: the tree may
            # have switched rung since (2026-11-19: the tree held 02-network
            # while 01-minimal's boot was still being published, and the tree's
            # record would have written its numbers into another rung's file).
            resume_rung = saved_config.get('measurement_rung') or rung
            return measure(dict(saved_config, measurement_rung=resume_rung), receipt.parent.with_suffix('.csv'), Path(last['raw']),
                           completed=last['completed_items'], resume=True, live_raw=args.live_raw)
        if not config.get('staged') and not set(completed)-set(last['completed_items']):
            print('Already measured today; no newly completed milestone.')
            return 0 if last['status'] == 'passed' and last.get('runtime_status') != 'failed' and last.get('live_status') != 'failed' else 1
    output = next_measurement_output(args.out, date)
    name = output.stem
    raw = args.raw or ROOT/'results'/('measure-'+(rung+'-' if rung else '')+name)
    return measure(config, output, raw, completed=completed, live_raw=args.live_raw)


if __name__ == '__main__':
    raise SystemExit(main())
