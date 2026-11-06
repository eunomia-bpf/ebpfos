"""Measure one AOT image; compiler and loading decisions belong to AOTALL.

The denominator is C function definitions in the configured ELF image.
Component copies and compiler-generated aliases never enlarge it.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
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
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('Less than 6 GB available; memory-heavy step was not started')
    (raw/(stage+'-memory.txt')).write_text(memory)


def run_step(raw, stage, argv, *, resume=False, heavy=True, env=None, minimum_memory=None):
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
    before = time.monotonic()
    print(stage+': '+ ' '.join(map(str, argv)), flush=True)
    with (raw/(stage+'.log')).open('w') as log:
        result = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
    status = dict(returncode=result.returncode, seconds=time.monotonic()-before)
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


def image_tiers(image_path):
    """Read placement from the final ELF, independently of external CSVs."""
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
    return list(csv.DictReader(io.StringIO(data.data[offset:offset+end-begin].decode())))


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
                   verified=int(tier == 'verified') if (booted or admitted) and tier != 'unknown' else '',
                   live_replaceable=replaceable, live_cause=live_cause)


def summary_rows(rows, status):
    def count(key):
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
    coverage_causes = []
    if len(coverage) != 1:
        coverage_causes.append('missing_unique_source_copy_coverage')
    else:
        witness = coverage[0]
        coverage_causes.extend(witness.get('gaps', []))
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
    if coverage_causes:
        published = restored = False
        causes.extend(coverage_causes)
    if retired and retired + candidates == len(copies) and not causes:
        return False, dict(value=0, cause='retired_init_text')
    if candidates == len(copies):
        published = restored = False
        causes.append('missing_running_source_copy')
    return published, dict(value=1 if restored else '', cause=';'.join(dict.fromkeys(causes)))


def replacement_rows(spec, raw, arm, boot_command, definitions):
    """Join LIVEAOT's per-copy publication/restore records and native outputs."""
    root = raw/'live'
    baseline = root/spec['native_arm']
    selected = root/arm
    expected = json.loads(read(boot_command))['image_sha256']
    if json.loads(read(selected/'run-command.json.gz'))['image_sha256'] != expected:
        raise ValueError('replacement guest differs from the measured image')
    native = json.loads(read(raw/'boot/00-native-command.json.gz'))['image_sha256']
    if json.loads(read(baseline/'run-command.json.gz'))['image_sha256'] != native:
        raise ValueError('replacement oracle differs from the measured native image')
    receipt = json.loads(read(selected/'run/transaction.json.gz'))
    transaction_error = ('replacement transaction failed: returncode='+str(receipt['returncode'])+
        ', publication_error='+str(receipt.get('publication_error', 'unrecorded'))+
        ', restoration_error='+str(receipt.get('restoration_error', 'unrecorded'))+'; see '+str(selected)
        if receipt['returncode'] else '')
    if transaction_error:
        # Binding can fail before publication after every program was loaded.
        # Preserve the failing copy's evidence and leave unattempted copies
        # unknown; an aborted atomic transaction proves no complete replacement.
        live = {}
        for row in receipt['functions']:
            _, outcome = publication_outcome(row)
            live[row['function']] = dict(value='', cause=';'.join(filter(None,
                (outcome['cause'], transaction_error))))
        tiers = [dict(function=row['function'], tier='unknown') for row in definitions]
        return tiers, live, transaction_error
    comparisons = []
    for folder in (baseline, selected):
        if read(folder/'run/launch.rc.gz').strip() != '0':
            raise RuntimeError('replacement workload failed; see '+str(folder))
    for sample in spec['outputs']:
        name, offset = sample['file'], sample.get('offset', 0)
        matched = (read(baseline/'run'/(name+'.gz'), binary=True)[offset:] ==
                   read(selected/'run'/(name+'.gz'), binary=True)[offset:])
        comparisons.append(dict(file=name, matched=int(matched)))
    write_tiers(selected/'measurement-comparison.csv', comparisons)
    if not comparisons or not all(row['matched'] for row in comparisons):
        raise RuntimeError('replacement/native output mismatch; see '+str(selected))
    tiers, live = {}, {}
    for row in receipt['functions']:
        published, outcome = publication_outcome(row)
        tiers[row['function']] = dict(row, tier=row['tier'] if published else 'unknown')
        live[row['function']] = outcome
    # The runtime baseline is native Linux: definitions outside the actual
    # transaction keep their native body, without a compiler rejection claim.
    runtime_tiers = [tiers.get(row['function'], dict(function=row['function'], tier='native'))
                     for row in definitions]
    return runtime_tiers, live, ''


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
    if not all(row['matched'] for row in rows):
        raise RuntimeError('AOT/native stderr mismatch; see '+str(raw/'stderr-comparison.csv'))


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


def retire_build_outputs(rung, target):
    """Retain stage receipts before removing explicitly declared build outputs."""
    retired = []
    for name in rung.get('build_outputs', []):
        output = Path(name)
        if output == target:
            raise ValueError('build output cannot be the retained inventory directory')
        if output.is_dir() and not output.is_symlink():
            saved = target/'stage-receipts'/output.name
            for record in output.iterdir():
                if record.is_file() and record.suffix in {'.json', '.csv'}:
                    saved.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(record, saved/record.name)
            shutil.rmtree(output)
        elif output.exists() or output.is_symlink():
            output.unlink()
        retired.append(str(output))
    return retired


def prepare_ladder(path, *, inventory_only=False):
    """Prepare every configuration through the shared build/compiler tools."""
    spec = json.loads(Path(path).read_text())
    work, inputs = Path(spec['work']), Path(spec['inputs'])
    raw = ROOT/'results'/spec['raw']
    raw.mkdir(parents=True, exist_ok=True)
    inputs.mkdir(parents=True, exist_ok=True)
    source = Path(spec['source'])
    # Resolve all six configurations before starting any expensive build.
    for rung in spec['rungs']:
        target = inputs/rung['name']
        target.mkdir(exist_ok=True)
        if rung.get('native_config'):
            shutil.copyfile(rung['native_config'], target/'kernel.config')
            continue
        if (target/'kernel.config').exists():
            continue
        work.mkdir(parents=True, exist_ok=True)
        configure = rung.get('configure', [['make','-C',str(source),'O='+str(work),'LLVM=-18',
                     'KCONFIG_ALLCONFIG='+str(Path(rung['fragment']).resolve()), 'allnoconfig']])
        for index, argv in enumerate(configure):
            run_step(raw, rung['name']+'-config-'+str(index), argv, heavy=False)
        shutil.copyfile(work/'.config', target/'kernel.config')
    failed = False
    def prepare_native(rung):
        name = rung['name']
        target = inputs/name
        receipt = target/'preparation.json'
        image = Path(rung.get('native_vmlinux', rung.get('image', target/'vmlinux')))
        supplied = bool(rung.get('native_vmlinux'))
        inventory_path = rung.get('definitions', str(target/'inventory/functions-0.tsv'))
        if receipt.exists() and not supplied and not rung.get('source_modules'):
            previous = json.loads(receipt.read_text())
            if (previous['status'] in {'native_prepared', 'prepared'} and
                    previous.get('native_vmlinux', str(target/'vmlinux')) == str(image) and
                    previous['inventory'] == inventory_path):
                return previous
        result = dict(status='building',native_image=str(rung.get('native_image', target/'bzImage')),
                      native_vmlinux=str(image),
                      inventory=inventory_path,raw=str(raw))
        def record(stage):
            result['stage'] = stage
            receipt.write_text(json.dumps(result,indent=2)+'\n')
        try:
            for stage, argv in rung['commands'].items():
                if stage == 'compile':
                    continue
                # Preserve the active rung and stage even if the process is
                # interrupted before a command finishes or writes a status.
                record(stage)
                run_step(raw, name+'-'+stage, argv, resume=not supplied)
            modules = []
            if rung.get('source_modules'):
                record('source-modules')
                modules = json.loads(read(rung['source_modules']))
                inventory_path = [str(target/'source-inventory'/str(index)/'functions.tsv')
                                  for index in range(len(modules))]
                result['inventory'] = inventory_path
            for index, module in enumerate(modules):
                stage = 'source-inventory-'+str(index)
                record(stage)
                run_step(raw, name+'-'+stage, [rung['inventory_tool'], '--input', module,
                    '--out', str(Path(inventory_path[index]).parent),
                    '--selection-file', '/dev/null'], resume=False)
            dwarf = raw/(name+'-dwarf.log')
            record('dwarf')
            run_step(raw, name+'-dwarf', [spec.get('dwarfdump','llvm-dwarfdump-18'),
                '--debug-info','--recurse-depth=1',str(image)],resume=not supplied)
            inventory = table(inventory_path,'\t')
            definitions = image_definitions(image,inventory,dwarf)
            write_tiers(target/'definitions.csv',definitions)
            result.update(status='native_prepared',definitions=len(definitions))
            receipt.write_text(json.dumps(result,indent=2)+'\n')
            if spec.get('staged'):
                measurement = dict(staged=True, definitions=result['inventory'], census=rung['census'],
                                   native_vmlinux=result['native_vmlinux'], measurement_rung=name)
                if measure(measurement, ROOT/'experiments/measure/rungs'/name/'build-stages.csv', raw/(name+'-measurement')):
                    raise RuntimeError('stage publication failed; build outputs retained')
        except (OSError,ValueError,RuntimeError) as error:
            result.update(status='failed',error=str(error))
            print(str(error),file=sys.stderr,flush=True)
        receipt.write_text(json.dumps(result,indent=2)+'\n')
        return result
    # Build, compile, verify and retire one rung before preparing the next.
    for rung in spec['rungs']:
        receipt = inputs/rung['name']/'preparation.json'
        if receipt.exists() and json.loads(receipt.read_text()).get('retired_build_outputs'):
            continue
        result = prepare_native(rung)
        if inventory_only:
            failed |= result['status'] == 'failed'
            continue
        if result['status'] == 'prepared' and not rung.get('post_compile'):
            continue
        if result['status'] not in ('native_prepared', 'prepared'):
            failed = True
            continue
        completed = False
        try:
            if rung.get('compiler'):
                modules = json.loads(read(rung['source_modules']))
                argv = [sys.executable, 'tools/compiler.py', 'whole-kernel', 'compile-source',
                        '--compiler', rung['compiler'], '--native', result['native_vmlinux'],
                        '--output', rung['census'], '--jobs', str(rung.get('jobs', 2))]
                for module in modules:
                    argv += ['--source', module]
                result['stage'] = 'compile'
                receipt.write_text(json.dumps(result,indent=2)+'\n')
                source_inputs = Path(rung['census'])/'source-inputs'
                source_inputs.mkdir(parents=True, exist_ok=True)
                run_step(raw,rung['name']+'-compile',argv,resume=True,
                         env=dict(os.environ, TMPDIR=str(source_inputs)))
                measurement = dict(staged=True, definitions=result['inventory'], census=rung['census'],
                                   native_vmlinux=result['native_vmlinux'], measurement_rung=rung['name'])
                if measure(measurement, ROOT/'experiments/measure/rungs'/rung['name']/'build-stages.csv',
                           raw/(rung['name']+'-measurement')):
                    raise RuntimeError('stage publication failed; build outputs retained')
            if 'compile' in rung['commands']:
                result['stage'] = 'compile'
                receipt.write_text(json.dumps(result,indent=2)+'\n')
                run_step(raw,rung['name']+'-compile',rung['commands']['compile'],resume=True)
            if rung.get('post_compile'):
                for stage, argv in rung['post_compile'].items():
                    result['stage'] = stage
                    receipt.write_text(json.dumps(result,indent=2)+'\n')
                    run_step(raw,rung['name']+'-'+stage,argv,resume=True)
                measurement = dict(staged=True, definitions=result['inventory'], census=rung['census'],
                                   native_vmlinux=result['native_vmlinux'], measurement_rung=rung['name'],
                                   verification_records=rung['verification_records'], export_records=rung['verification_records'])
                if measure(measurement, ROOT/'experiments/measure/rungs'/rung['name']/'build-stages.csv', raw/(rung['name']+'-measurement')):
                    raise RuntimeError('stage publication failed; build outputs retained')
            result.update(status='prepared',stage='complete')
            result.pop('error',None)
            completed = True
        except (OSError,ValueError,RuntimeError) as error:
            failed = True
            # The native inventory remains usable even when compilation fails.
            result['error'] = str(error)
            print(str(error),file=sys.stderr,flush=True)
        receipt.write_text(json.dumps(result,indent=2)+'\n')
        if completed and rung.get('build_outputs'):
            result['retired_build_outputs'] = retire_build_outputs(rung, inputs/rung['name'])
            receipt.write_text(json.dumps(result,indent=2)+'\n')
    return int(failed)


def compile_inputs(path):
    """Run the existing whole-image compiler without starting verifier guests."""
    spec = json.loads(Path(path).read_text())
    sys.path.insert(0,str(Path(__file__).with_name('whole_image')))
    import run as compiler
    from single_pass_benchmark import restore
    inputs, tools, raw = (Path(spec[key]) for key in ('inputs','compiler','raw'))
    tools.mkdir(parents=True,exist_ok=True)
    raw.mkdir(parents=True,exist_ok=True)
    compiler.CACHE = None
    compiler.KERNEL_BUILD = inputs
    compiler.FROZEN_STAGES = restore(tools,Path(spec['snapshot']),{})
    compiler.BPF_CPU = 'v4'
    prepared = inputs/'prepared'
    run_step(raw,'prepare',[str(tools/'units'),'--input',str(inputs/'linked-ir.bc'),
        '--out',str(prepared),'--prepare','--preserve-source-bodies'],resume=True)
    run_step(raw,'inventory',[str(tools/'units'),'--input',str(prepared/'linked.bc'),
        '--out',str(inputs/'inventory'),'--inventory'],resume=True)
    rows = table(inputs/'inventory/functions-0.tsv','\t')
    memory_record(raw,'compile')
    compiler.compile_all(tools,raw,prepared/'linked.bc',rows,spec.get('jobs',2),0)
    return 0


def measure_ladder(path, output, *, raw=None, resume=False):
    """Measure all supplied rung recipes; unreached rungs do not block others."""
    spec = json.loads(Path(path).read_text())
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    if spec.get('staged'):
        prepare_ladder(path)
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


def measure(config, output, raw, *, completed=None, resume=False):
    output, raw = Path(output), Path(raw)
    raw.mkdir(parents=True, exist_ok=True)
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
        if config.get('compile'):
            stage = 'compile'
            run_step(raw, stage, config['compile'], resume=resume)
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
        if config.get('export'):
            run_step(raw, stage, command('tools.aot.census_export', config['export']), resume=resume)
        if config.get('verification_records'):
            tiers = [dict(row, tier=row.get('load_tier') or row.get('tier', 'unknown'))
                     for row in table(config['verification_records'])]
            admitted = True
            checkpoint('verification')
        if config.get('runtime'):
            stage = 'runtime'
            runtime = dict(config['runtime'])
            if runtime.get('files_manifest'):
                runtime['files'] = {**runtime.get('files', {}), **{'image/'+name: path for name, path in json.loads(read(runtime.pop('files_manifest'))).items()}}
            runtime_config = raw/'runtime.json'
            runtime_config.write_text(json.dumps(runtime, indent=2)+'\n')
            runtime_status, runtime_error, runtime_tiers = 'failed', '', []
            runtime_publications = []
            try:
                run_step(raw, stage, command('tools.eval', dict(config=runtime_config, out=raw/'runtime'), 'image-workloads'), resume=resume)
                compare_stderr(runtime, raw/'runtime', runtime=True)
                cycles = runtime.get('cycles', 1)
                for cycle in range(cycles):
                    label = f'c{cycle:02d}-linked' if cycles > 1 else 'linked'
                    receipt = json.loads(read(raw/'runtime'/label/'tiers.json.gz'))
                    if receipt['returncode']:
                        raise RuntimeError('runtime transaction failed; see '+str(raw/'runtime'/label))
                    cycle_live = {}
                    for row in receipt['functions']:
                        copies = [copy['load'] for copy in row['copies'] if 'load' in copy]
                        published = copies and all(copy.get('publication') and copy['publication']['published'] for copy in copies)
                        runtime_tiers.append(dict(row, tier=row['tier'] if published or row['tier'] == 'native' else 'unknown'))
                        cycle_live[row['function']] = publication_outcome(row)[1]
                    runtime_publications.append(cycle_live)
                runtime_status = 'passed'
            except (OSError, ValueError, RuntimeError) as failure:
                runtime_error = str(failure)
            runtime_live = {}
            for name in {name for cycle in runtime_publications for name in cycle}:
                outcomes = [cycle.get(name, dict(value='', cause='missing_cycle_transaction_receipt'))
                            for cycle in runtime_publications]
                runtime_live[name] = dict(value=1 if all(row['value'] == 1 for row in outcomes) else
                    0 if all(row['value'] == 0 for row in outcomes) else '',
                    cause=';'.join(dict.fromkeys(row['cause'] for row in outcomes if row['cause'])))
            runtime_rows = list(definition_rows(definitions, compiled, runtime_tiers, cause_rows(config),
                                booted=runtime_status == 'passed', live=runtime_live))
            publish_measurement(dict(config, measurement_path='runtime'), report/'stages/runtime.csv', raw,
                                runtime_rows, runtime_status, runtime_error, stage, definition_image, completed)
            if runtime_status != 'passed':
                print(runtime_error, file=sys.stderr, flush=True)
        if config.get('staged') and 'boot' not in config and 'link' not in config:
            status, stage = 'passed', 'verification' if admitted else ('compilation' if (Path(config['census'])/'compilation.json').exists() or compiled else 'definitions')
            rows = list(definition_rows(definitions, compiled, tiers, cause_rows(config), admitted=admitted))
            return publish_measurement(config, output, raw, rows, status, error, stage,
                                       definition_image, completed)
        stage = 'link'
        if 'link' in config:
            run_step(raw, stage, command('tools.aot.build', config['link']), resume=resume)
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
        boot_path.write_text(json.dumps(boot, indent=2)+'\n')
        boot_env = (dict(os.environ, KVM_EXPORT_TRANSPORT=boot['export_transport'])
                    if boot.get('export_transport') else None)
        run_step(raw, stage, command('tools.eval', dict(config=boot_path, out=raw/'boot'), 'image-workloads'),
                 resume=resume, env=boot_env)
        stage = 'comparison'
        compare_stderr(boot, raw/'boot')
        stage = 'image-tiers'
        tiers = image_tiers(definition_image)
        status = 'passed'
    except (OSError, ValueError, RuntimeError) as failure:
        error = str(failure)
        print(error, file=sys.stderr, flush=True)
    live = None
    if status == 'passed' and config.get('live'):
        spec = config['live']
        publish_measurement(config, report/'stages/aot-boot.csv', raw,
                            list(definition_rows(definitions, compiled, tiers, cause_rows(config), booted=True)),
                            status, '', stage, definition_image, completed)
        try:
            command_error = ''
            try:
                run_step(raw, 'live', [str(arg).replace('{raw}', str(raw/'live')) for arg in spec['command']],
                         resume=resume, env=dict(os.environ, **spec.get('env', {})))
            except (OSError, ValueError, RuntimeError) as failure:
                # A failed arm must not discard another arm's complete receipt,
                # or hide the actual atomic publication error behind exit 1.
                command_error = str(failure)
            for path, arm in spec['arms'].items():
                live_error, live_status, confirmed = '', 'passed', None
                runtime_tiers = []
                try:
                    evidence = dict(spec, outputs=spec.get(path+'_outputs', spec['outputs']))
                    runtime_tiers, confirmed, live_error = replacement_rows(evidence, raw, arm,
                        raw/'boot'/('00-native-command.json.gz' if path == 'runtime' else '00-aot-command.json.gz'),
                        native_definitions if path == 'runtime' else definitions)
                    if live_error:
                        live_status = 'failed'
                except (OSError, ValueError, RuntimeError, KeyError) as failure:
                    live_status, live_error = 'failed', str(failure)
                    if command_error:
                        live_error += '; live command: '+command_error
                    confirmed = {row['function']: dict(value='', cause=live_error)
                                 for row in (native_definitions if path == 'runtime' else definitions)}
                if path == 'runtime':
                    live_rows = list(definition_rows(native_definitions, compiled, runtime_tiers,
                        cause_rows(config), booted=live_status == 'passed', live=confirmed))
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
    rows = list(definition_rows(definitions, compiled, tiers, causes,
                                booted=status == 'passed', live=live, admitted=admitted))
    return publish_measurement(config, output, raw, rows, status, error, stage,
                               definition_image, completed)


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
    receipt = dict(status=status, stage=stage, error=error, raw=str(raw),
                   definition_image=definition_image,
                   step_seconds=seconds,
                   completed_items=completed or [], timestamp=datetime.now(timezone.utc).isoformat())
    from tools.eval.function_table import measurement_identity
    receipt.update(measurement_identity())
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
    (report/'result.json').write_text(json.dumps(receipt, indent=2)+'\n')
    lane_csv = output.parent/'runs.csv'
    runs = read_tiers(lane_csv) if lane_csv.exists() else []
    counts = {r['metric']: r['value'] for r in summary if not r['cause']}
    record = dict(run=output.stem, status=status, **counts, step_seconds=seconds, raw=str(raw))
    runs = [r for r in runs if r['raw'] != str(raw)]+[record]
    write_tiers(lane_csv, runs)
    diagnostic = compare_diagnostics(config['diagnostics'], report) if config.get('diagnostics') else None
    lines = ['# Kernel measurement', '', 'Path: '+path+'. Stage: '+stage+'.', '', 'Scope: '+config.get('input_scope', 'Configured C definitions; missing stage evidence remains unknown.') , '',
             'Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?', '',
             'Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `'+str(raw)+'`.', '',
             'Definition image: `'+str(definition_image)+'`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.', '',
             '| Measure | Definitions |', '|---|---:|']
    for row in summary:
        lines.append('| '+row['metric']+(' / '+row['cause'] if row['cause'] else '')+' | '+str(row['value'] if row['value'] != '' else 'unknown')+' |')
    lines += ['', 'Failure classes come from these same per-definition rows, using the shared cause labels. '
              'Each class counts original C definitions, not exported copies. Classes are sorted largest first. '
              '[Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; '
              'unattempted stages are not failures.']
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
                  'The paired AOT workloads match native Linux; this describes the supplied image only.' if stage == 'image-tiers' else
                  'The completed stages are published; unavailable later stages remain unknown.')
    lines += ['', 'Conclusion: '+conclusion, '']
    (report/'analysis.md').write_text('\n'.join(line.rstrip() for line in lines))
    return 0 if status == 'passed' and receipt.get('runtime_status') != 'failed' and receipt.get('live_status') != 'failed' else 1


def main(argv=None):
    from tools.eval.function_table import ACTIVE, git_state, refresh_after_receipt
    try:
        repository = git_state(ROOT)
    except Exception:
        repository = {}
    state = dict(repository=repository, observations=[])
    token = ACTIVE.set(state)
    try:
        return measurement_main(argv)
    finally:
        ACTIVE.reset(token)
        if ACTIVE.get() is None and not os.environ.get('EBPFOS_FUNCTION_EVENTS'):
            refresh_after_receipt(ROOT)


def measurement_main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT/'experiments/measure')
    parser.add_argument('--raw', type=Path)
    parser.add_argument('--resume', action='store_true', help='finish reporting the latest attempt; reuse recorded stage outcomes')
    parser.add_argument('--rung', help='configuration ladder rung; rebuild from source unless --config is supplied')
    parser.add_argument('--resume-from', type=Path, help='resume export and measurement from a completed producer trial')
    parser.add_argument('--resume-at', choices=['source', 'corpus', 'export'], help=argparse.SUPPRESS)
    parser.add_argument('--to', choices=['native', 'source', 'export'], help='stop after a stored build stage')
    parser.add_argument('--engine-image', type=Path, help='explicit export engine for a retained producer cohort')
    parser.add_argument('--after', type=int, action='append', default=[], help='Pueue task that must succeed before this build')
    parser.add_argument('--commit', default='HEAD', help='commit exported for a queued rung build')
    parser.add_argument('--patch', type=Path, action='append', default=[], help='source patch applied to the frozen commit')
    parser.add_argument('--kernel-patch', type=Path, action='append', default=[], help='patch applied to the pinned kernel')
    parser.add_argument('--queue-job', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--work', type=Path, help='persistent rebuild inputs (default: /workspaces/measure-inputs/RUNG)')
    parser.add_argument('--jobs', type=int, default=2, help='parallel rebuild workers')
    parser.add_argument('--kernel-source', type=Path, default=ROOT/'kernel')
    parser.add_argument('--ladder', type=Path,
                        help='measure every available rung recipe, retaining each daily schedule')
    parser.add_argument('--prepare-ladder', type=Path,
                        help='prepare each configured rung through shared build and compiler commands')
    parser.add_argument('--inventory-only', action='store_true',
                        help='prepare all ladder inventories and denominators without compiling')
    parser.add_argument('--compile-inputs', type=Path,
                        help='run the shared compile pass on a configured rung source image')
    args = parser.parse_args(argv)
    if args.compile_inputs:
        return compile_inputs(args.compile_inputs)
    if args.prepare_ladder:
        return prepare_ladder(args.prepare_ladder, inventory_only=args.inventory_only)
    if args.inventory_only:
        parser.error('--inventory-only requires --prepare-ladder')
    if args.ladder:
        return measure_ladder(args.ladder, args.out, raw=args.raw, resume=args.resume)
    if args.rung and args.config is None:
        if args.queue_job is None:
            from tools.aot.rung import submit_rung
            return submit_rung(args)
        from tools.aot.rung import rebuild
        source_state = json.loads((Path(__file__).resolve().parents[2].parent/'source-state.json').read_text())
        raw = args.raw or ROOT/'results'/('repro-'+args.rung)
        config = rebuild(args.rung, args.work or Path('/workspaces/measure-inputs')/args.rung,
                         raw, jobs=args.jobs, source=args.kernel_source,
                         resume=True, source_state=source_state, resume_at=args.resume_at,
                         engine_image=args.engine_image, to=args.to)
        if args.to:
            return 0
        status = measure(config, args.out/'rungs'/args.rung/'rebuild.csv', raw)
        if config.get('export_failures'):
            print('A failed; B ran on the exported part. See '+config['export_failures'], flush=True)
            return status or 1
        return status
    args.config = args.config or ROOT/'experiments/measure/ladder/config.json'
    config = json.loads(args.config.read_text())
    if 'rungs' in config:
        return measure_ladder(args.config, args.out, raw=args.raw, resume=args.resume)
    rung = args.rung or config.get('measurement_rung')
    if rung:
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', rung):
            parser.error('rung must be a simple configuration name')
        args.out = args.out/'rungs'/rung
        config = dict(config, measurement_rung=rung)
    completed = done_items(ROOT/'docs/implementation.md')
    date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    args.out.mkdir(parents=True, exist_ok=True)
    pattern = '????-??-??*/result.json' if args.resume else date+'*/result.json'
    previous = sorted(args.out.glob(pattern))
    if args.resume and not previous:
        parser.error('no existing measurement attempt to resume')
    if previous:
        last = max((json.loads(path.read_text()) for path in previous), key=lambda r: r['timestamp'])
        if args.resume:
            receipt = next(p for p in previous if json.loads(p.read_text()) == last)
            saved_config = json.loads((receipt.parent/'config.json').read_text())
            return measure(saved_config, receipt.parent.with_suffix('.csv'), Path(last['raw']),
                           completed=last['completed_items'], resume=True)
        if not config.get('staged') and not set(completed)-set(last['completed_items']):
            print('Already measured today; no newly completed milestone.')
            return 0 if last['status'] == 'passed' and last.get('runtime_status') != 'failed' and last.get('live_status') != 'failed' else 1
    suffix = '' if not previous else '-'+str(len(previous)+1).zfill(2)
    name = date+suffix
    raw = args.raw or ROOT/'results'/('measure-'+(rung+'-' if rung else '')+name)
    return measure(config, args.out/(name+'.csv'), raw, completed=completed)


if __name__ == '__main__':
    raise SystemExit(main())
