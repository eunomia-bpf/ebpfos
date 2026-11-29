"""Standalone site evidence for changed versions; never publication/admission.

Replay uses retained loader maps and the existing verbose normal-load method.
Missing site evidence is open, including function-deduplicated option notes.
"""
import argparse
import base64
import csv
from concurrent.futures import ProcessPoolExecutor
import gzip
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import struct
import sys
import tarfile

from tools.aot.prepare import combine_load_files
from tools.eval.whole_image.runtime_scopes import USE
from verifier.tools.componentizer.effects.bytecode import (
    analyze, captured_functions, guards, object_functions, prototype, value_path, value_term)


def read(path):
    path = Path(path)
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_text())


def notes(log):
    """Associate emitted notes with the last *printed* instruction, not all uses.

    A is emitted once per subprogram. Startup/native-context notes can precede
    instruction history. Both distinctions survive in the output.
    """
    pc, instruction, source = None, None, None
    result = []
    lines = log.splitlines()
    for line_number, line in enumerate(lines, 1):
        if re.match(r'^Validating .* func#\d+\.\.\.$', line):
            pc, instruction, source = None, None, None
        match = re.match(r'^\s*(\d+):\s*\(([0-9a-fA-F]{2})\)\s*(.*)', line)
        if match:
            pc, instruction = int(match[1]), line
        if line.startswith(';'):
            source = line[1:].strip()
        match = USE.fullmatch(line)
        generic = re.match(r"^(?:relies on verifier option ([A-F])\b|func '[^']+' relies on verifier option ([A-F])\b)", line)
        if match or generic:
            option = match[2] if match else generic[1] or generic[2]
            loop = (re.search(r'kernel protocol loop state covered at insn (\d+)', lines[line_number])
                    if option == 'E' and line_number < len(lines) else None)
            result.append(dict(option=option,
                function=match[3] if match else None, subprogram=int(match[1]) if match else None,
                instruction_index=int(loop[1]) if loop else pc, loop_index_explicit=bool(loop),
                printed_instruction=instruction, source_comment=source,
                log_line=line_number, note=line,
                attribution='last printed instruction; requires load/BTF correspondence' if pc is not None
                            else 'function/context note; instruction unrecorded',
                emitter_coverage='first use per subprogram' if match and match[2] == 'A'
                                 else 'emitted event; absence is not a per-site proof'))
    return result


def unique_input_names(plan):
    """Give the existing syscall logger distinct basenames, as loader data.

    Its open(2) attribution uses basename+program, so multiple object-0.o
    candidates need distinct logical names. Actual retained ELF paths/bytes
    and the producer's source_object references remain unchanged.
    """
    path = Path(plan['files'])
    files = read(path)
    renamed = {name: 'site-input-%06d%s' % (index, Path(name).suffix)
               for index, name in enumerate(files) if name not in ('image.tsv', 'field-authority.tsv')}
    lines = []
    image = Path(files['image.tsv'])
    for line in image.read_text().splitlines():
        row = line.split('\t')
        for column in (0, 4):
            row[column] = renamed.get(row[column], row[column])
        lines.append('\t'.join(row))
    origins = read(plan['origins'])
    for origin in origins:
        origin['object'] = renamed.get(origin['object'], origin['object'])
    image.write_text('\n'.join(lines) + '\n')
    path.write_text(json.dumps({renamed.get(key, key): value for key, value in files.items()}, indent=2) + '\n')
    Path(plan['origins']).write_text(json.dumps(origins, indent=2) + '\n')


def replay_requests(config, tree, image):
    requests = config.get('requests', [])
    selection = None
    if config.get('retained_plan'):
        path = Path(config['retained_plan'].replace('{tree}', str(tree)))
        selection = read(path)
        helper = Path(__file__).resolve().parents[4] / 'experiments/usecases/uc2-agent-self-change/real-bugs/recover.py'
        # Reuse only the existing data-selection function. Its main recovery,
        # projection and producer entry points are never invoked.
        requests = runpy.run_path(str(helper))['retained_load_requests'](selection)
        for request in requests:
            request.update(id='fix/%s/%s' % (request['pair'], request['variant']), family='real-fix')
        for request in requests:
            originals = [old for old in requests if old['version'] == 'old' and old['pair'] == request['pair']
                         and Path(old['variant']).parent == Path(request['variant']).parent]
            request['baseline'] = (request['id'] if request['version'] == 'old' else
                                   originals[0]['id'] if len(originals) == 1 else 'unresolved-original/' + str(request['pair']))
    return ([dict(item, files=item['files'].replace('{tree}', str(tree)).replace('{image}', image))
             for item in requests], selection)


def replay(config, tree, out, image, *, dry_run=False, prepare_only=False):
    """Data-only plan selection followed by unchanged export --verify-only."""
    requests, selection = replay_requests(config, tree, image)
    unavailable = [dict(request, status='inputs_unavailable', missing_record=request['files'])
                   for request in requests if not Path(request['files']).is_file()]
    requests = [request for request in requests if Path(request['files']).is_file()]
    try:
        if config.get("requests_per_plan"):
            plans = []
            for start in range(0, len(requests), config["requests_per_plan"]):
                plans.extend(combine_load_files(requests[start:start + config['requests_per_plan']], out / image / 'inputs' / f'batch-{start:03d}', dry_run=dry_run))
        else:
            plans = combine_load_files(requests, out / image / 'inputs', dry_run=dry_run)
    except OSError as error:
        return dict(image=image, status='inputs_unavailable', reason=str(error), build=False,
                    producer=False, guest=False)
    commands = []
    for index, plan in enumerate(plans):
        if not dry_run:
            unique_input_names(plan)
        folder = out / image / ('load-%03d' % index)
        command = [sys.executable, '-m', 'verifier.tools.componentizer.effects.site_load', '--verify-only', '--syscall-loader',
            '--verifier-log-level', str(config.get('log_level', 15)), '--files', plan['files'],
            '--driver', str(tree / 'inputs/exporter/image_export'),
            '--kernel-image', str(tree / ('inputs/' + image + '.bzImage')),
            '--run', str(folder / 'guest'), '--output', str(folder / 'verdict'),
            '--native', str(tree / 'inputs/native.o'),
            '--objtool', str(tree / 'build/tools/objtool/objtool'),
            '--config', str(tree / 'kernel.config'), '--source-config', str(tree / 'kernel.config'),
            '--memory-mib', '6144', '--cpus', '4', '--load-jobs', '4', '--load-cpu-seconds', '60']
        if config.get('log_bytes') is not None:
            command.extend(['--log-bytes', str(config['log_bytes'])])
        if config.get('mount_bpffs'):
            command.append('--mount-bpffs')
        if config.get('retain_live_log'):
            command.append('--retain-live-log')
        record = dict(plan, argv=command, build=False, producer=False, attach=False, unique_loader_basenames=True)
        record['relative_origins'] = str(Path(plan['origins']).relative_to(out / image))
        record['relative_run'] = str((folder / 'guest').relative_to(out / image))
        record['relative_output'] = str((folder / 'verdict').relative_to(out / image))
        if not dry_run and not prepare_only:
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / 'worker.log').open('w') as log:
                record['returncode'] = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
        commands.append(record)
    result = dict(image=image, plans=commands, dry_run=dry_run, build=False, producer=False,
                  unavailable=unavailable, retained_selection=selection,
                  status='inputs_unavailable' if not requests else 'planned' if dry_run else 'prepared' if prepare_only else 'replayed',
                  guest=bool(commands) and not dry_run and not prepare_only,
                  boundary='same retained objects; normal verify-only requests, no program execution')
    if not dry_run:
        (out / image).mkdir(parents=True, exist_ok=True)
        (out / image / 'replay.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def native_provider_gap(diagnostic):
    match = re.search('cannot\\ find\\ address\\ for\\ kernel\\ function\\ ([A-Za-z_][A-Za-z0-9_]*)', diagnostic)
    return match.group(1) if match else ""


def refusal_scope(diagnostic, instruction):
    if isinstance(instruction, int):
        return "INSTRUCTION"
    if native_provider_gap(diagnostic) or re.search('recursive\\ call\\ from\\ .*?\\(\\)\\ to\\ .*?\\(\\)', diagnostic):
        return "PROGRAM"
    return "UNAVAILABLE"


def collect(out):
    reports = []
    for replay_path in sorted(Path(out).glob('*/replay.json')):
        replay_ = read(replay_path)
        for plan in replay_['plans']:
            origins = read(replay_path.parent / plan['relative_origins'] if plan.get('relative_origins') else plan['origins'])
            destination = (replay_path.parent / plan['relative_output'] if plan.get('relative_output')
                           else Path(plan['argv'][plan['argv'].index('--output') + 1]))
            try:
                verdicts = read(destination / 'verifications.json')
                error = None
            except (OSError, ValueError) as missing:
                verdicts, error = [], str(missing)
            by_key = {(r['object'], r['program'], r['function']): r for r in verdicts}
            run = (replay_path.parent / plan['relative_run'] if plan.get('relative_run')
                   else Path(plan['argv'][plan['argv'].index('--run') + 1]))
            captures, capture_errors = [], []
            for path in sorted((run / 'run/verbose').glob('site-inputs-*.json*')):
                try:
                    captures.append((path, read(path)))
                except (OSError, ValueError) as missing:
                    capture_errors.append(str(missing))
            for origin in origins:
                verdict = by_key.get((origin['object'], origin['program'], origin['function']), {})
                inputs = []
                for path, record in captures:
                    candidates = record.get('candidates') or []
                    if any((row['object'], row['program'], row['function']) ==
                           (origin['object'], origin['program'], origin['function']) for row in candidates):
                        inputs.append(str(path))
                reports.append(dict(id=origin['id'], baseline=origin.get('baseline', 'original'),
                    family=origin.get('family', 'case2'), image=replay_['image'], origin=origin,
                    verdict_file=str(destination / 'verifications.json'),
                    verdict=verdict.get('status', 'incomplete'), load_error=verdict.get('load_error'),
                    log_level=verdict.get('log_level'), log_truncated=verdict.get('log_truncated', True),
                    control_status=verdict.get('control_status'), submitted_inputs=inputs,
                    control_load_error=verdict.get('control_load_error'),
                    input_error=error or '; '.join(capture_errors),
                    notes=notes(verdict.get('diagnostic', '')),
                    site_coverage='emitted notes only; A notes are subprogram-deduplicated',
                                     native_provider=native_provider_gap(verdict.get("diagnostic", "")),
                                     refusal_scope=refusal_scope(verdict.get("diagnostic", ""), verdict.get("instruction"))))
    return dict(report_only=True, versions=reports)


def collect_delivered(deliveries, base):
    """Read committed evidence in its exported layout; original paths stay data."""
    reports = []
    for delivery in deliveries:
        origins = read(base / delivery['origins'])
        path = base / delivery['verdicts']
        verdicts = read(path)
        captures = [(p, read(p)) for p in sorted((base / delivery['captures']).glob('site-inputs-*.json*'))]
        for origin in origins:
            key = (origin['object'], origin['program'], origin['function'])
            matches = [row for row in verdicts if (row['object'], row['program'], row['function']) == key]
            verdict = matches[0] if len(matches) == 1 else {}
            inputs = [str(p) for p, record in captures if any(
                (row['object'], row['program'], row['function']) == key for row in record.get('candidates', []))]
            reports.append(dict(id=origin['id'], baseline=origin.get('baseline', 'original'),
                family=origin.get('family', 'case2'), image=delivery['image'], origin=origin,
                verdict_file=str(path), verdict=verdict.get('status', 'incomplete'),
                load_error=verdict.get('load_error'), control_status=verdict.get('control_status'),
                control_load_error=verdict.get('control_load_error'), log_level=verdict.get('log_level'),
                log_truncated=verdict.get('log_truncated', True), submitted_inputs=inputs,
                notes=notes(verdict.get('diagnostic', ''))))
    return dict(report_only=True, versions=reports)


def merge_replays(originals, replays):
    """Use a later observation only for the explicitly incomplete population.

    Loader basenames and entry numbers are local to a guest. Stable retained
    variant IDs, source-object references and function names join attempts;
    every earlier observation remains in the resulting record.
    """
    selected = {(row['image'],row['id'],row['origin'].get('function')):dict(row) for row in originals}
    for row in replays:
        key = (row['image'],row['id'],row['origin'].get('function'))
        prior = selected.get(key)
        identity = ('id','baseline','function','pair','commit','version','variant','source_object','source_entry')
        if prior is None or any(prior['origin'].get(k) != row['origin'].get(k) for k in identity):
            raise ValueError('replayed variant lacks one matching retained original: '+row['id'])
        if prior['verdict'] != 'incomplete':
            raise ValueError('replay selection includes an already observed direct load: '+row['id'])
        selected[key] = dict(row,prior_observations=prior.get('prior_observations',[])+[
            {k:prior.get(k) for k in ('verdict','verdict_file','origin','submitted_inputs','control_status','control_load_error')}])
    return list(selected.values())


def location(function, pc):
    previous = [line for line in function['lines'] if line['instruction'] <= pc]
    return previous[-1] if previous else None


def refusal_location(functions, instruction):
    if not isinstance(instruction, int):
        return None
    for function in functions:
        start = function.get("program_start", 0)
        if start <= instruction < start + len(function["code"]) // 8:
            return dict(function=function["function"], instruction=instruction,
                        source=location(function, instruction - start) or {})
    return None


def source_path(name, known):
    candidate = name.rsplit('/source/', 1)[-1]
    return candidate if candidate in known else name


def site_record(function, analysis, pc):
    insn = analysis['instructions'].get(pc)
    if insn is None or pc not in analysis['states']:
        return dict(instruction=pc, coverage='instruction is not in the captured reachable function')
    row = dict(function=function['function'], instruction=pc, source=location(function, pc),
               opcode=insn.code, access_width=None, field_path=None, operation_term=None)
    types, registers = function['types'], analysis['states'][pc][1]
    cls = insn.code & 7
    if cls in (1, 2, 3) and insn.code & 0xe0 in (0x60, 0xc0):
        base = registers[insn.src if cls == 1 else insn.dst]
        row['access_width'] = insn.width
        address = value_path(base,types,function['function'])
        if address:
            root, offset = list(address[0]), insn.off
            while root and root[-1][0] == 'address_offset':
                offset += root.pop()[1]
            row['memory_span'] = dict(root=root,start=offset,end=offset+insn.width)
        if base is not None and base[0] == 'stack':
            row['field_path'] = [('stack', base[1] + insn.off, insn.width)]
        else:
            path = value_path(('load', base, insn.off, insn.width), types, function['function'])
            row['field_path'] = path[0] if path else None
        if cls != 1:
            row['operation_term'] = value_term(registers[insn.src], types, function['function']) if cls == 3 else ('constant', insn.imm)
    elif cls in (5, 6) and insn.code & 0xf0 == 0x80:
        target = function['calls'].get(pc)
        proto = prototype(types, target) if target else None
        if proto and (len(proto['args']) > 5 or any(arg == 0 for arg in proto['args'])):
            proto = None  # Native-record and vararg ABIs need their boundary description.
        args = [value_term(value, types, function['function']) for value in registers[1:len(proto['args']) + 1]] if proto else []
        row['field_path'] = [('call', target, args)] if proto and all(value is not None for value in args) else None
    elif cls in (5, 6):
        row['field_path'] = [('control', insn.code & 0xf0)]
        row['operation_term'] = (value_term(registers[insn.dst], types, function['function']),
                                 value_term(registers[insn.src], types, function['function']) if insn.code & 8 else ('constant', insn.imm))
    row['guards'], row['guards_complete'] = guards(analysis, pc, types, function['function'])
    row['coverage'] = ('mapped' if row['source'] and row['field_path'] and row['guards_complete']
                       else 'source, BTF access path or controlling value is unresolved')
    if cls in (2, 3) and row['operation_term'] is None:
        row['coverage'] = 'stored-value provenance is unresolved'
    if cls in (5, 6) and insn.code & 0xf0 not in (0, 0x80, 0x90) and any(value is None for value in row['operation_term']):
        row['coverage'] = 'current branch predicate is unresolved'
    return row


def program_inputs(record):
    if not record.get("submitted_inputs"):
        return [], {}
    functions = captured_functions(read(record['submitted_inputs'][0]))
    verdicts = read(record['verdict_file'])
    raw = next(item for item in verdicts if (item['object'], item['program'], item['function']) ==
               (record['origin']['object'], record['origin']['program'], record['origin']['function']))
    from verifier.tools.componentizer.effects.trace import normalized_functions
    functions = normalized_functions(raw['diagnostic'], functions)
    return functions, raw


def program_report(record):
    """Map emitted notes into the observed normalized stream and retained BTF."""
    result = dict(record, sites=[], writes=[], stack_reads=[], calls=[], control_flow=[], coverage_gaps=[], return_views=[], protocol_witnesses=[], reached_sources=[])
    if record.get('input_error'):
        result['coverage_gaps'].append(record['input_error'])
    if len(record.get('submitted_inputs', [])) != 1:
        result['coverage_gaps'].append('exactly one unambiguous submitted-input capture is required')
        return result
    try:
        functions, raw = program_inputs(record)
        result["refusal_site"] = refusal_location(functions, raw.get("instruction"))
        table = record.get('boundary_table', {})
        original = table.get('original', {})
        root_path = original.get('path')
        original_lines = []
        known_sources = set()
        if record['origin'].get('family') == 'real-fix' and record['origin'].get('commit'):
            revision = record['origin']['commit'] + ('^' if record['origin'].get('version') == 'old' else '')
            sources = subprocess.run(['git', '--no-lazy-fetch', '-C', 'kernel', 'ls-tree', '-r', '--name-only', revision], capture_output=True, text=True)
            if sources.returncode:
                result['comparison_input_error'] = 'retained source namespace is unavailable at Git revision ' + revision
                result['coverage_gaps'].append(result['comparison_input_error'])
            else:
                known_sources = set(sources.stdout.splitlines())
        if record['id'] == record.get('baseline', 'original') and root_path and original.get('revision'):
            source = subprocess.run(['git', '--no-lazy-fetch', '-C', 'kernel', 'show', original['revision'] + ':' + root_path], capture_output=True, text=True)
            if source.returncode == 0:
                original_lines = source.stdout.splitlines()
        for function in functions:
            for line in function['lines']:
                canonical = source_path(line['file'], known_sources)
                if canonical != line['file']:
                    line.update(compiled_file=line['file'], file=canonical)
                if root_path and function['function'] == table.get('function') and line['file'].endswith('/' + root_path):
                    line['file'] = root_path
                    if (not line['source'] and original.get('start_line', 0) <= line['line'] <= original.get('end_line', 0)
                            and line['line'] <= len(original_lines)):
                        line['source'] = original_lines[line['line'] - 1]
                        line['source_origin'] = 'pinned original function body; compiled header coordinates stay separate'
        def call_origins(function):
            occurrences, result = {}, {}
            for pc in sorted(function['calls']):
                source = location(function, pc) or {}
                anchor = (source.get('file'), source.get('source', '').strip() or (source.get('line'), source.get('column')))
                index = occurrences.get(anchor, 0)
                result[pc] = (anchor, index)
                occurrences[anchor] = index + 1
            return result
        analyses = {f['index']: analyze(f['code'], call_names=f['calls'], call_origins=call_origins(f),
                    call_arity={name: len(proto['args']) for name in f['calls'].values()
                                if (proto := prototype(f['types'], name)) and len(proto['args']) <= 5}) for f in functions}
        result['instruction_stream'] = 'kernel normalized listing; submitted/native-ABI indices remain separate'
        schema_types = captured_functions(read(record['schema_input']))[0]['types'] if record.get('schema_input') else {}
        for function in functions:
            analysis = analyses[function['index']]
            result.setdefault('parameter_names',{})[function['function']] = function.get('parameter_names',[])
            result['reached_sources'].extend(dict(function=function['function'],instruction=pc,source=location(function,pc))
                                             for pc in function.get('executed',[]))
            from verifier.tools.componentizer.effects.bytecode import successors
            result['control_flow'].append(dict(function=function['function'],
                nodes=[dict(instruction=pc, successors=successors(insn), call=function['calls'].get(pc))
                       for pc, insn in analysis['instructions'].items() if pc in analysis['states']]))
            for write in analysis['writes']:
                if not write['stack']:
                    result['writes'].append(site_record(function, analysis, write['instruction']))
            for stack in analysis['reads']:
                result['stack_reads'].append(dict(site_record(function, analysis, stack['instruction']), stack=stack))
            for pc, target in function['calls'].items():
                result['calls'].append(dict(site_record(function, analysis, pc), target=target))
            result['coverage_gaps'].extend(function['function'] + ': ' + reason for reason in analysis['unknown'])
            from verifier.tools.componentizer.effects.boundary import observe, order_witness
            views, events = observe(function, analysis, table, schema_types)
            result['return_views'].extend(views)
            result.setdefault('protocol_events', []).extend(events)
            witness = order_witness(analysis, events)
            if witness:
                result['protocol_witnesses'].append(dict(function=function['function'], **witness))
            # Return-view attribution uses the original image's external BTF
            # schema; it does not add that schema to the candidate or kernel.
            for write in result['writes']:
                matching = [view for view in views if view['instruction'] == write['instruction'] and view['function'] == write['function']]
                if matching and matching[0]['status'] == 'conditional_view' and write.get('source'):
                    write.update(field_path=matching[0]['field_path'], coverage='mapped')
            for pc, insn in analysis['instructions'].items():
                if insn.code & 7 in (5, 6) and insn.code & 0xf0 == 0x80 and pc not in function['calls']:
                    result['coverage_gaps'].append(function['function'] + ': unresolved call target/effects at ' + str(pc))
                if insn.code & 7 in (1, 2, 3) and insn.code & 0xe0 in (0x60, 0xc0) and pc in analysis['states']:
                    memory = site_record(function, analysis, pc)
                    if memory['coverage'] != 'mapped':
                        result['coverage_gaps'].append(function['function'] + ': unresolved memory source/path/guards at ' + str(pc))
        result['write_inventory_recorded'] = True
        for note in record['notes']:
            function = next((f for f in functions if f['index'] == note['subprogram']), None)
            if function is None or note['instruction_index'] is None or note.get('function') != function['function']:
                result['sites'].append(dict(note, coverage='function/PC correspondence is unresolved'))
                continue
            pc = note['instruction_index'] - function['program_start']
            site = site_record(function, analyses[function['index']], pc)
            # The opcode in the trace must describe this exact saved stream.
            printed = re.search(r'\(([0-9a-fA-F]{2})\)', note['printed_instruction'] or '')
            if not note.get('loop_index_explicit') and (not printed or int(printed[1], 16) != site.get('opcode')):
                site['coverage'] = 'printed instruction and submitted stream differ'
            result['sites'].append(dict(site, option=note['option'], log_line=note['log_line'], note=note['note']))
        if any(note['option'] == 'A' for note in record['notes']):
            result['coverage_gaps'].append('A notes are first-use-per-subprogram; complete later A-site classification remains required')
        if record.get('log_level') != 15 or record.get('log_truncated'):
            result['coverage_gaps'].append('complete level15 history is required')
        if read(record['submitted_inputs'][0]).get('native_seqs'):
            result['coverage_gaps'].append('native-sequence shared writes require their decoded boundary contracts')
    except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration, struct.error, subprocess.SubprocessError) as error:
        result['comparison_input_error'] = str(error)
        result['coverage_gaps'].append('submitted bytecode/BTF evidence unavailable: ' + str(error))
    unique = {}
    for site in result['sites']:
        key = (site.get('function'), site.get('instruction'), site.get('option'))
        if key in unique:
            unique[key].setdefault('log_visits', [unique[key]['log_line']]).append(site['log_line'])
        else:
            unique[key] = site
    result['sites'] = list(unique.values())
    result.pop('boundary_table', None)
    return result


def same_site(left, right):
    """Source line text is the anchor; changed source guards stay independent."""
    if left.get('coverage') != 'mapped' or right.get('coverage') != 'mapped':
        return False
    a, b = left.get('source') or {}, right.get('source') or {}
    text_a, text_b = a.get('source', '').strip(), b.get('source', '').strip()
    anchor = (text_a == text_b if text_a and text_b else
              bool(a.get('line')) and a.get('line') == b.get('line') and (not a.get('column') or not b.get('column') or a['column'] == b['column']))
    return (left.get('function') == right.get('function') and a.get('file') == b.get('file') and anchor
            and all(left.get(key) == right.get(key) for key in ('field_path', 'guards', 'opcode', 'access_width', 'operation_term')))


def source_shape(value):
    """Possible correspondence only: suppress nested return-site coordinates.

    This shape never grants inheritance. A changed debug coordinate inside a
    call result needs an actual source witness before the sites can match.
    """
    if not isinstance(value,(list,tuple)):
        return value
    if value and value[0]=='return' and len(value)==4:
        return tuple(source_shape(item) for item in value[:3])
    return tuple(source_shape(item) for item in value)


def unknown_write_may_overlap(old, new):
    a,b = old.get('memory_span'),new.get('memory_span')
    return not (a and b and old.get('function')==new.get('function') and a['root']==b['root']
                and (a['end']<=b['start'] or b['end']<=a['start']))


def patch_lines(text, *, context=False):
    """Actual +/- source lines from a retained git unified diff, not keywords."""
    rows, file, old_file, old, new, active, hunk, scope = [], None, None, 0, 0, False, 0, ''
    for line in text.splitlines():
        if line.startswith('diff --git '):
            active = False
        if not active and line.startswith('--- a/'):
            old_file = line[6:]
        if not active and line.startswith('+++ b/'):
            file = line[6:]
        match = re.match(r'^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@', line)
        if match:
            old, new = int(match[1]), int(match[2])
            active = True
            hunk += 1
            scope = line[match.end():].strip()
        elif active and line.startswith('-'):
            rows.append(dict(side='before', file=old_file, line=old, source=line[1:],hunk=hunk,changed=True,scope=scope))
            old += 1
        elif active and line.startswith('+'):
            rows.append(dict(side='after', file=file, line=new, source=line[1:],hunk=hunk,changed=True,scope=scope))
            new += 1
        elif active and line.startswith(' '):
            if context:
                rows.extend([dict(side='before',file=old_file,line=old,source=line[1:],hunk=hunk,changed=False,scope=scope),
                             dict(side='after',file=file,line=new,source=line[1:],hunk=hunk,changed=False,scope=scope)])
            old, new = old + 1, new + 1
    return rows


def changed_notes(before, after, changes):
    """Emitted-note deltas on mapped fix lines; this is not bug discovery."""
    partial = any(report.get('log_truncated') for report in (before,after))
    if any(report.get('log_level') != 15 for report in (before,after)) or (partial and not all(report.get('fixed_lines_reached') for report in (before,after))):
        return dict(status='open', reason='level15 notes and fixed-line reach evidence on both halves are required')
    selected = []
    for side, report in (('before', before), ('after', after)):
        selected.append([site for site in report.get('sites', []) if site.get('fix_line_match', True) and any(
            row['side'] == side and (site.get('source') or {}).get('file') == row['file'] and
            (site.get('source') or {}).get('line') == row['line'] for row in changes)])
    removed, added = list(selected[0]), []
    for site in selected[1]:
        match = next((old for old in removed if old.get('option') == site.get('option') and same_site(old, site)), None)
        if match is not None:
            removed.remove(match)
        else:
            added.append(site)
    unknown = [site for report in (before, after) for site in report.get('sites', []) if site.get('fix_line_match',True) and not site.get('source')]
    return dict(status='open' if unknown else 'observed_prefix' if partial or any(report.get('verdict') == 'rejected' for report in (before,after)) else 'observed', added=added, removed=removed, unmapped=unknown,
                boundary='emitted notes on exact mapped diff lines; A deduplication and concrete bug causality remain separate')


def align_fix_notes(report, changes, sources, side):
    """Align projected debug locations only with unique complete source lines.

    Old projected objects may carry a different line numbering from the Linux
    fix commit. A coordinate alone cannot join them. A changed statement must
    be unique in that side's complete Git source file; ambiguous expressions
    and empty source text keep an explicit alignment gap.
    """
    result, gaps = dict(report, sites=[]), []
    files = {row['file'] for row in changes if row['side'] == side}
    for site in report.get('sites', []):
        source = site.get('source')
        if not source:
            gaps.append(dict(instruction=site.get('instruction'), reason='note source location is absent'))
            result['sites'].append(site)
            continue
        matching = [path for path in files if source['file'] == path or source['file'].endswith('/' + path)]
        if len(matching) != 1:
            result['sites'].append(site)
            continue
        path, text = matching[0], source.get('source', '').strip()
        candidates = [row for row in changes if row['side'] == side and row['file'] == path and row['source'].strip() == text]
        snapshot = sources.get(path, '').splitlines()
        if text and len(candidates) == 1 and sum(line.strip() == text for line in snapshot) == 1:
            aligned = dict(source, file=path, line=candidates[0]['line'],
                           fix_hunk=candidates[0].get('hunk'),
                           compiled_location=dict(source), fix_alignment='unique complete source line in retained Git revision')
            result['sites'].append(dict(site, source=aligned, fix_line_match=True))
        else:
            # A note outside a changed statement still needs a known source
            # line before a zero delta can be reported for this file.
            if not text or sum(line.strip() == text for line in snapshot) != 1:
                gaps.append(dict(instruction=site.get('instruction'), source=source,
                                 reason='unique source statement correspondence to the fix revision is unavailable'))
            result['sites'].append(dict(site, fix_line_match=False))
    return result, gaps


def projected_lines(anchors, snapshots):
    """Join retained patch hunks to their producer revision, entirely in memory.

    Reverse projection starts with the fixed producer source. Each complete
    new-side hunk must occur exactly once, including its context. Earlier
    reverse hunks shift the old-side coordinates. No source tree is created
    or modified, and patch offsets alone never establish correspondence.
    """
    mapped, shifts, ends = [], {}, {}
    for hunk in sorted({row['hunk'] for row in anchors}):
        rows = [row for row in anchors if row['hunk'] == hunk]
        new = [row for row in rows if row['side'] == 'after']
        old = [row for row in rows if row['side'] == 'before']
        if not new or not old or len({row['file'] for row in rows}) != 1:
            raise ValueError('both nonempty sides of one retained file hunk are required')
        path = new[0]['file']
        source = snapshots[path].splitlines()
        block = [row['source'] for row in new]
        starts = [i for i in range(len(source) - len(block) + 1) if source[i:i+len(block)] == block]
        if len(starts) != 1 or starts[0] < ends.get(path, 0):
            raise ValueError('complete new-side hunk has ambiguous, absent or overlapping producer context')
        start = starts[0] + 1
        for side, part, offset in (('after',new,0),('before',old,shifts.get(path,0))):
            mapped.extend(dict(row, compiled_line=start+offset+i) for i,row in enumerate(part))
        shifts[path] = shifts.get(path,0) + len(old) - len(new)
        ends[path] = starts[0] + len(block)
    return mapped


def projected_prefix(pair, before, after, kernel, directory):
    """Assess reached source prefixes using existing producer receipts only."""
    if directory is None or not (directory / pair['commit']).is_dir():
        return None
    root = directory / pair['commit']
    result = dict(record=str(root), boundary='visited fixed-line prefixes; emitted-note coverage and bug attribution remain separate')
    try:
        projection = read(root/'projection/projection.json')
        admission = read(root/'current-admission/result.json')
        if (projection.get('direction') != 'reverse' or projection.get('status') != 'projected' or
                admission.get('commit') != pair['commit'] or admission.get('projection') != projection or
                not any(a.get('applied') and a.get('returncode') == 0 for a in projection.get('attempts',[]))):
            raise ValueError('matching successful reverse projection and current-admission receipts are required')
        packaged = {row['version']+'/'+row['guest_label'] for row in admission['observations'] if row.get('stage') == 'packaged'}
        for side,report in (('old',before),('new',after)):
            variant = report['origin']['variant'].split('/current-admission/')[-1]
            if side+'/'+variant not in packaged or report['origin'].get('commit') != pair['commit']:
                raise ValueError('retained program variant does not match a packaged projection observation')
        patch = gzip.decompress((root/'change.patch.gz').read_bytes()).decode()
        anchors = patch_lines(patch,context=True)
        paths = {row['file'] for row in anchors}
        if not paths <= set(projection['files']):
            raise ValueError('patch paths are outside the recorded projection')
        sources = {path:subprocess.run(['git','--no-lazy-fetch','-C',str(kernel),'show',projection['kernel']+':'+path],
                    check=True,capture_output=True,text=True).stdout for path in paths}
        mapped = projected_lines(anchors,sources)
        halves = []
        for side,report in (('before',before),('after',after)):
            def locate(site):
                source = site.get('source') or {}
                return [dict(row,instruction=site['instruction'],function=site.get('function')) for row in mapped
                        if row['side']==side and source.get('file')==row['file'] and source.get('line')==row['compiled_line']]
            reached = [row for site in report.get('reached_sources',[]) for row in locate(site)]
            notes = [dict(instruction=site.get('instruction'),option=site.get('option'),source=site.get('source'),
                          fixed_lines=[row for row in locate(site) if row['changed']],
                          source_resolved=bool((site.get('source') or {}).get('line')))
                     for site in report.get('sites',[])]
            halves.append(dict(side=side,verdict=report.get('verdict'),instruction_stream=bool(report.get('instruction_stream')),
                reached_changed=[row for row in reached if row['changed']],
                reached_context=[row for row in reached if not row['changed']],notes=notes,
                missing_record=report.get('comparison_input_error')))
        paired = {row['hunk'] for row in mapped}
        for half in halves:
            paired &= {hunk for hunk in paired if any(row['hunk']==hunk for row in (
                half['reached_changed'] if any(row['side']==half['side'] and row['hunk']==hunk and row['changed'] for row in mapped)
                else half['reached_context']))}
        return dict(result,status='mapped',producer_kernel=projection['kernel'],direction='reverse',
            patch_lines=mapped,halves=halves,paired_prefix_hunks=sorted(paired),
            unresolved_note_sources=[dict(side=half['side'],**note) for half in halves for note in half['notes'] if not note['source_resolved']])
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
        return dict(result,status='open',reason=str(error))


def projected_note_delta(before, after, prefix, changes):
    paired = set(prefix['paired_prefix_hunks'])
    mapped = []
    for report,half in zip((before,after),prefix['halves']):
        sites = []
        for site,note in zip(report.get('sites',[]),half['notes']):
            lines = [row for row in note['fixed_lines'] if row['hunk'] in paired]
            sites.append(dict(site,fix_line_match=bool(lines),source=(dict(site['source'],
                file=lines[0]['file'],line=lines[0]['line'],source=lines[0]['source'],
                compiled_location=site['source']) if lines else site.get('source'))))
        mapped.append(dict(report,sites=sites,fixed_lines_reached=half['reached_changed']+half['reached_context']))
    delta = changed_notes(*mapped,[line for line in changes if line['hunk'] in paired])
    delta['unpaired_hunks'] = sorted({line['hunk'] for line in changes}-paired)
    if prefix['unresolved_note_sources']:
        delta.update(status='open',reason='reached projected fix lines are mapped; emitted option notes with source line zero still require site correspondence',
                     source_alignment_gaps=prefix['unresolved_note_sources'])
    elif delta['unpaired_hunks'] and delta['status'] != 'open':
        delta['status'] = 'observed_prefix'
    return dict(delta,compared_hunks=sorted(paired),
        boundary='emitted events on visited projected diff lines; first-use option coverage and concrete bug causality remain separate')


def fix_note_task(task):
    pair, before, after, kernel, projections = task
    result = dict(pair=pair['pair'], commit=pair['commit'], function=pair['function'],
                  image=after['image'], variant=after['id'], baseline=before['id'],
                  normal_before=before.get('verdict'), normal_after=after.get('verdict'),
                  prefix_notes_before=before.get('notes',[]),prefix_notes_after=after.get('notes',[]))
    prefix = projected_prefix(pair,before,after,kernel,projections)
    if prefix is not None:
        result['projected_prefix'] = prefix
    if any(not report.get('instruction_stream') for report in (before, after)):
        return dict(result, status='open', reason='both retained normalized program listings are required', added=[], removed=[])
    try:
        def git(*args):
            return subprocess.run(['git', '--no-lazy-fetch', '-C', str(kernel), *args], check=True, capture_output=True, text=True).stdout
        patch = git('diff', '--no-ext-diff', '--unified=3', pair['commit'] + '^', pair['commit'])
        changes = patch_lines(patch)
        if not changes:
            return dict(result, status='open', reason='source diff contains no mapped changed lines', added=[], removed=[])
        anchors = patch_lines(patch,context=True)
        sources = [{path: git('show', rev + ':' + path) for path in {row['file'] for row in anchors if row['side'] == side}}
                   for side, rev in [('before', pair['commit'] + '^'), ('after', pair['commit'])]]
        from verifier.tools.componentizer.effects.boundary import source_store_witnesses
        store_witnesses = [source_store_witnesses(report,anchors,source,side)
                           for report,source,side in ((before,sources[0],'before'),(after,sources[1],'after'))]
        eligible = []
        for hunk in {line['hunk'] for line in changes}:
            covered = True
            for side,witnesses in zip(('before','after'),store_witnesses):
                needed = [line for line in changes if line['side']==side and line['hunk']==hunk]
                found = [w for w in witnesses if w['hunk']==hunk]
                covered &= (all(any(w['line']==line['line'] and w['changed'] for w in found) for line in needed)
                            if needed else bool(found))
            if covered:
                eligible.append(hunk)
        if eligible:
            selected = [line for line in changes if line['hunk'] in eligible]
            mapped = []
            for report,witnesses in zip((before,after),store_witnesses):
                by_pc = {(w['function'],w['instruction']):w for w in witnesses if w['hunk'] in eligible and w['changed']}
                mapped.append(dict(report,fixed_lines_reached=[w for w in witnesses if w['hunk'] in eligible],
                    sites=[dict(site,fix_line_match=(site.get('function'),site.get('instruction')) in by_pc,
                        source=by_pc.get((site.get('function'),site.get('instruction')),site.get('source')))
                        for site in report.get('sites',[])]))
            delta = changed_notes(*mapped,selected)
            if len(eligible) < len({line['hunk'] for line in changes}) and delta['status'] != 'open':
                delta['status'] = 'observed_prefix'
            return dict(result,**delta,source_store_witnesses=store_witnesses,compared_hunks=eligible,
                        unpaired_hunks=sorted({line['hunk'] for line in changes}-set(eligible)))
        if prefix and prefix.get('status') == 'mapped' and prefix['paired_prefix_hunks']:
            return dict(result,**projected_note_delta(before,after,prefix,changes))
        a, gaps_a = align_fix_notes(before, changes, sources[0], 'before')
        b, gaps_b = align_fix_notes(after, changes, sources[1], 'after')
        reach_a, reach_gaps_a = align_fix_notes(dict(before,sites=before.get('reached_sources',[])),changes,sources[0],'before')
        reach_b, reach_gaps_b = align_fix_notes(dict(after,sites=after.get('reached_sources',[])),changes,sources[1],'after')
        for report, reach in ((a,reach_a),(b,reach_b)):
            report['fixed_lines_reached'] = [site['source'] for site in reach['sites'] if site.get('fix_line_match')]
        paired = {s.get('fix_hunk') for s in a['fixed_lines_reached']} & {s.get('fix_hunk') for s in b['fixed_lines_reached']}
        paired.discard(None)
        if not paired:
            return dict(result,status='open',reason='the retained prefixes lack mapped fixed-line reach on both halves',
                        fixed_lines_before=a['fixed_lines_reached'],fixed_lines_after=b['fixed_lines_reached'],
                        source_alignment_gaps=reach_gaps_a+reach_gaps_b,added=[],removed=[])
        delta = changed_notes(a, b, [line for line in changes if line['hunk'] in paired])
        delta['unpaired_hunks'] = sorted({line['hunk'] for line in changes}-paired)
        if delta['unpaired_hunks'] and delta['status'] != 'open':
            delta['status'] = 'observed_prefix'
        delta.update(fixed_lines_before=a['fixed_lines_reached'],fixed_lines_after=b['fixed_lines_reached'])
        gaps = gaps_a + gaps_b
        if gaps:
            delta.update(status='open', source_alignment_gaps=gaps)
        return dict(result, **delta)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        return dict(result, status='open', reason='retained fix source/record unavailable: ' + str(error), added=[], removed=[])


def fix_note_deltas(result, pairs_path, kernel, projections=None):
    with Path(pairs_path).open() as stream:
        pairs = list(csv.DictReader(stream))
    programs = result.get('programs', [])
    tasks, missing = [], []
    for pair in pairs:
        candidates = [p for p in programs if str(p['origin'].get('pair')) == str(pair['pair'])
                      and p['origin'].get('version') == 'new']
        if not candidates:
            missing.append(dict(pair=pair['pair'], commit=pair['commit'], function=pair['function'],
                                status='open', reason='retained new-version program report is absent', added=[], removed=[]))
        for after in candidates:
            before = [p for p in programs if p['id'] == after.get('baseline') and p['image'] == after['image']]
            if len(before) == 1:
                tasks.append((pair, before[0], after, kernel, projections))
            else:
                missing.append(dict(pair=pair['pair'], commit=pair['commit'], function=pair['function'], image=after['image'],
                                    status='open', reason='one matching retained old-version report is required', added=[], removed=[]))
    with ProcessPoolExecutor(max_workers=min(len(tasks), os.cpu_count() or 1) or 1) as pool:
        deltas = list(pool.map(fix_note_task, tasks))
    return deltas + missing


def fix_note_totals(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row['pair']), []).append(row)
    positive = {pair for pair, variants in grouped.items() if any(
        row['status'] in ('observed','observed_prefix') and (row.get('added') or row.get('removed')) for row in variants)}
    zero = {pair for pair, variants in grouped.items() if pair not in positive and all(
        row['status'] in ('observed','observed_prefix') and not row.get('unpaired_hunks') for row in variants)}
    return dict(requested_pairs=len(grouped), observed_delta_pairs=sorted(positive),
                observed_zero_pairs=sorted(zero), open_pairs=sorted(set(grouped) - positive - zero),
                prefix_only_pairs=sorted(pair for pair,variants in grouped.items() if any(row['status']=='observed_prefix' for row in variants)),
                pairs_with_unresolved_variants=sorted(pair for pair, variants in grouped.items() if any(row['status'] != 'observed' for row in variants)),
                boundary='one requested pair per primary category; unresolved-variant set can overlap observed witnesses; emitted notes, not discovered bugs')


def fix_pair_summary(result):
    grouped = {}
    for row in result.get('fix_note_deltas',[]):
        grouped.setdefault(str(row['pair']),[]).append(row)
    totals = fix_note_totals(result.get('fix_note_deltas',[]))
    summaries = []
    for pair,variants in grouped.items():
        missing = []
        for row in variants:
            for side,key in (('old','baseline'),('new','variant')):
                program = next((p for p in result['programs'] if p['id']==row.get(key) and p['image']==row.get('image')),None)
                if program and not program.get('instruction_stream'):
                    missing.append(dict(side=side,version=program['id'],record=program['verdict_file'],
                        source_files=program['origin'].get('files'),verdict=program['verdict'],
                        reason=program.get('comparison_input_error') or 'normalized listing was not captured'))
        if pair in totals['observed_zero_pairs']:
            category = 'observed_zero'
        elif pair in totals['observed_delta_pairs']:
            category = 'observed_delta'
        elif any(row.get('reason')=='retained new-version program report is absent' for row in variants):
            category = 'missing_new_inputs'
            missing.extend(half for half in result.get('retained_half_records',[]) if str(half['pair'])==pair and half['version']=='new')
        elif missing:
            category = 'missing_normalized_listing'
        elif any(row.get('projected_prefix',{}).get('unresolved_note_sources') for row in variants):
            category = 'source_zero_note'
        else:
            category = 'fixed_line_correspondence'
            source_roots = {p['origin']['files'].split('/current-admission/')[0] for p in result['programs']
                            if str(p['origin'].get('pair'))==pair and '/current-admission/' in p['origin'].get('files','')}
            missing.extend(dict(record=root+'/'+name,reason='producer source coordinates and reached fixed-line correspondence are required')
                           for root in sorted(source_roots) for name in ('projection/projection.json','current-admission/result.json','change.patch'))
        summaries.append(dict(pair=pair,commit=variants[0]['commit'],function=variants[0]['function'],
            category=category,variants=len(variants),reasons=list(dict.fromkeys(row.get('reason') or row['status'] for row in variants)),
            missing_records=missing))
    return summaries


def finding_causes(result, previous):
    """Keep every formerly rejected/open comparison, with its actual evidence."""
    rows = []
    for old in previous['versions']:
        if old['status'] == 'accepted':
            continue
        version = next(v for v in result['versions'] if (v['id'],v['image']) == (old['id'],old['image']))
        program = next(p for p in result['programs'] if (p['id'],p['image']) == (old['id'],old['image']))
        raw = next(v for v in read(program['verdict_file']) if (v['object'],v['program'],v['function']) ==
                   tuple(program['origin'][key] for key in ('object','program','function')))
        diagnostic, context, pc = raw.get('first_diagnostic'), None, None
        for line in raw.get('diagnostic','').splitlines():
            if line.startswith(';'):
                context = line[1:].strip()
            match = re.match(r'^\s*(\d+): \([\da-fA-F]{2}\)', line)
            if match:
                pc = int(match[1])
            if diagnostic and line.strip() == diagnostic:
                break
        stock = [f for f in version['failures'] if f['kind'].startswith('normal_verifier')]
        changed = [f for f in version['failures'] if not f['kind'].startswith('normal_verifier')]
        rows.append(dict(id=old['id'],image=old['image'],previous=old['status'],status=version['status'],
            cause_class='stock_refusal' if stock else 'changed_premise' if changed else
                        'matching_limit_fixed' if version['status']=='accepted' else 'unresolved_evidence_or_model',
            normal_verdict=program['verdict'],normal_instruction=raw.get('instruction',pc),
            normal_source=context,normal_rule=raw.get('first_error_class'),normal_reason=diagnostic,
            changed_premises=changed,remaining_open=version['pending'],
            input_error=program.get('comparison_input_error'),
            boundary='stock refusal, changed premise and unresolved matching/evidence are separate causes; source facts do not establish a new kernel defect'))
    return rows


def termination_evidence(specifications, base, destination):
    """Read retained guest archive framing; recover logs and worker receipts.

    The serial compatibility payload is the same gzip tar archive consumed
    by tools.kvm_guest. Selected data members are read, never executed.
    """
    findings = []
    for spec in specifications:
        guest = base / spec['guest']
        serial = gzip.decompress((guest / 'run-serial.log.gz').read_bytes())
        payload = serial.split(b'RT_COMPONENT_RESULTS_BEGIN',1)[1].split(b'RT_COMPONENT_RESULTS_END',1)[0]
        data = base64.b64decode(b''.join(payload.split()), validate=True)
        recovered = destination / 'retained-termination' / spec['id']
        recovered.mkdir(parents=True,exist_ok=True)
        controls = []
        recovered_members = {}
        with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
            for member in archive:
                name = member.name.removeprefix('./')
                if not member.isfile() or not (name in ('kernel.log','export.rc','launch.rc') or
                                               re.fullmatch(r'objects/\.loads-\d+\.csv',name)):
                    continue
                content = archive.extractfile(member).read()
                target = recovered / name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(content)
                recovered_members[name] = content
                if name.startswith('objects/'):
                    for row in csv.reader(io.StringIO(content.decode(errors='replace'))):
                        if len(row) >= 7:
                            controls.append(dict(function=row[0],status=row[1],load_error=row[2],
                                                 entry=row[4],diagnostic=row[6],member=name))
        kernel = (recovered/'kernel.log').read_text(errors='replace')
        oom = [line for line in kernel.splitlines() if 'Out of memory: Killed process ' in line]
        slabs = [int(value) for value in re.findall(r'slab_unreclaimable:(\d+)',kernel)]
        origins = read(base / spec['origins'])
        verdicts = read(base / spec['verdicts'])
        by_entry = {int(row['entry'].split('-')[1]):row for row in controls}
        begun = set(re.findall(rb'AOT load begin (\S+)',serial))
        exports = []
        if spec.get('exported_guest'):
            # Independently transported completion files must agree with the
            # serial payload, including the header-only aggregate loads.csv.
            for path in sorted((base/spec['exported_guest']).rglob('*.gz')):
                if path.name not in ('kernel.log.gz','export.rc.gz','launch.rc.gz','loads.csv.gz') and not re.fullmatch(r'\.loads-\d+\.csv\.gz',path.name):
                    continue
                member = 'objects/'+path.name[:-3] if path.parent.name == 'objects' else path.name[:-3]
                content = gzip.decompress(path.read_bytes())
                row = dict(path=str(path),member=member)
                if member in recovered_members:
                    row['matches_serial_member'] = content == recovered_members[member]
                if member == 'objects/loads.csv':
                    row['aggregate_data_rows'] = len(list(csv.DictReader(io.StringIO(content.decode()))))
                exports.append(row)
        outcomes = []
        for origin in origins:
            original = by_entry.get(origin['entry'])
            direct = next((v for v in verdicts if (v['object'],v['program'],v['function']) ==
                           tuple(origin[key] for key in ('object','program','function'))),{})
            started = origin['object'].encode() in begun
            outcomes.append(dict(id=origin['id'],object=origin['object'],function=origin['function'],
                                 original_control=original, direct_status=direct.get('status'),
                                 normal_started=started,
                                 normal_phase='completed' if original else 'started_uncompleted' if started else 'unstarted',
                                 cause='completed worker receipt' if original else 'worker completion receipt absent after guest OOM termination'))
        findings.append(dict(id=spec['id'],guest=str(guest),archive_source='retained serial RT_COMPONENT_RESULTS payload',
            exporter_returncode=int((recovered/'export.rc').read_text()),oom_kills=oom,
            launch_returncode=int((recovered/'launch.rc').read_text()),transported_records=exports,
            slab_unreclaimable_pages=slabs,normal_control_rows=controls,versions=outcomes,
            normal_phases={phase:sum(row['normal_phase']==phase for row in outcomes) for phase in ('completed','started_uncompleted','unstarted')},
            boundary='guest OOM kills and partial worker receipts are execution evidence, separate from queue success and verifier refusals'))
    return findings


def compare_sites(before, after, contracts=None, *, identical=False):
    """Report inheritance policy; a rejection is not a pipeline decision.

    Each old event can justify only one new event. Unknown provenance never
    becomes a proof of the stock counterfactual. Explicit grants are complete
    site records with their source and boundary-contract origin.
    """
    contracts = contracts or {}
    failures, pending, covered = [], [], []
    try:
        control_error = int(after.get('control_load_error'))
    except (TypeError, ValueError):
        control_error = None
    if after.get('verdict') == 'rejected':
        failures.append(dict(kind='normal_verifier', reason='retained normal verifier rejection', load_error=after.get('load_error')))
    elif after.get('control_status') == 'rejected' and control_error is not None and control_error < 0:
        failures.append(dict(kind='normal_verifier_control', reason='unchanged exporter normal-load control rejects; verbose terminal may be incomplete',
                             load_error=after['control_load_error']))
    failures.extend(dict(kind='return_view_precondition', **view) for view in after.get('return_views', []) if view['status'] == 'rejected')
    failures.extend(dict(kind='source_protocol_order', **witness) for witness in after.get('protocol_witnesses', []))
    if identical and not failures and (after.get('verdict') == 'verified' or after.get('control_status') == 'verified'):
        return dict(status='accepted', reason='identical original program and BTF; original-site inheritance is reflexive',
                    failures=failures, pending=[], covered=['identical original'], report_only=True)
    remaining = list(before.get('sites', []))
    for site in after.get('sites', []):
        if site.get('coverage') != 'mapped':
            pending.append(dict(kind='site', site=site, reason='source/BTF/guard correspondence unresolved'))
            continue
        match = next((old for old in remaining if old.get('option') == site.get('option') and same_site(old, site)), None)
        if match is not None:
            remaining.remove(match)
            covered.append(dict(kind='original_site', site=site))
        elif any(grant.get('option') == site.get('option') and grant.get('origin') and same_site(grant, site)
                 for grant in contracts.get('site_grants', [])):
            covered.append(dict(kind='explicit_boundary_contract', site=site,
                contracts=[grant for grant in contracts['site_grants'] if grant.get('option') == site.get('option') and grant.get('origin') and same_site(grant, site)]))
        elif (before.get('comparison_input_error') or before.get('input_error') or
              before.get('log_truncated') or before.get('log_level', 15) != 15 or
              (site.get('option') == 'A' and any('A notes are first-use' in reason for reason in before.get('coverage_gaps', [])))):
            pending.append(dict(kind='site', site=site, reason='original note coverage cannot establish that this is a new relaxation site'))
        elif any(old.get('option') == site.get('option') and old.get('coverage') != 'mapped'
                 and old.get('function') == site.get('function')
                 and (not old.get('source') or (old['source'].get('file') == (site.get('source') or {}).get('file')
                      and (old['source'].get('source', '').strip() == (site.get('source') or {}).get('source', '').strip()
                           or old['source'].get('line') == (site.get('source') or {}).get('line'))))
                 for old in remaining):
            pending.append(dict(kind='site', site=site, reason='a possible original site has unresolved BTF/guard correspondence'))
        elif any(old.get('option') == site.get('option') and old.get('function') == site.get('function')
                 and (old.get('source') or {}).get('file') == (site.get('source') or {}).get('file')
                 and not ((old.get('source') or {}).get('source','').strip() and (site.get('source') or {}).get('source','').strip())
                 and all(source_shape(old.get(key)) == source_shape(site.get(key)) for key in ('field_path','guards','opcode','access_width','operation_term'))
                 for old in remaining):
            pending.append(dict(kind='site',site=site,reason='same operation/path/guards has shifted or source-zero debug coordinates; retained source correspondence is required'))
        else:
            failures.append(dict(kind='new_relaxation_site', site=site,
                reason='original relaxation has no same-source/path/guard site; stock rule is required'))
    for row in after.get('stack_reads', []):
        status = row['stack']['status']
        if status == 'open':
            pending.append(dict(kind='stack', site=row, reason='escaped stack or instruction semantics unresolved'))
        elif status == 'uninitialized' and not any(old['stack']['status'] == 'uninitialized' and same_site(old, row)
                                                   for old in before.get('stack_reads', [])):
            failures.append(dict(kind='new_uninitialized_stack_read', site=row,
                                 reason='new stack bytes can be read before initialization'))
    for write in after.get('writes', []):
        if write.get('coverage') != 'mapped':
            pending.append(dict(kind='write_set', site=write, reason='write BTF path/guard unresolved'))
        elif 'submitted_inputs' in before and not before.get('write_inventory_recorded'):
            pending.append(dict(kind='write_set', site=write, reason='the original direct-write inventory is unavailable; absence of a recorded write is not authority evidence'))
        elif not any(old.get('field_path') == write['field_path'] for old in before.get('writes', [])) and not any(
                grant.get('field_path') == write['field_path'] and grant.get('origin') for grant in contracts.get('write_grants', [])):
            if any(not old.get('field_path') and unknown_write_may_overlap(old,write) for old in before.get('writes',[])):
                pending.append(dict(kind='write_set',site=write,reason='an original write address is unresolved; absence of authority for this field is unproved'))
            else:
                failures.append(dict(kind='new_shared_write', site=write, reason='field is outside original writes and explicit boundary grants'))
    # Removed sites need no inheritance witness. An original's unknown alias
    # cannot block a replacement with no calls, memory effects or relaxed use.
    original_gaps = before.get('coverage_gaps', []) if any(after.get(key) for key in ('sites','writes','stack_reads','calls')) else []
    pending.extend(dict(kind='coverage', reason=reason) for reason in original_gaps + after.get('coverage_gaps', []))
    if after.get('verdict') not in ('verified', 'rejected'):
        pending.append(dict(kind='normal_verifier', reason='complete normal verdict is unavailable'))
    if before.get('verdict') != 'verified' and before.get('control_status') != 'verified':
        pending.append(dict(kind='original_verifier', reason='original normal acceptance is unavailable'))
    for protocol in contracts.get('protocols', []):
        # Named-call protocols require actual target correspondence. Inlined
        # operations need their own source/native-sequence witness first.
        calls = after.get('calls', [])
        first = [r for r in calls if r['target'] == protocol.get('before')]
        last = [r for r in calls if r['target'] == protocol.get('after')]
        if protocol.get('kind') != 'call_order' or not first or not last:
            pending.append(dict(kind='boundary_protocol', contract=protocol.get('id'), reason='complete call/inlined-operation witness is required'))
        else:
            for flow in after.get('control_flow', []):
                if protocol.get('function') not in (None, flow['function']):
                    continue
                nodes = {node['instruction']: node for node in flow['nodes']}
                if not nodes:
                    continue
                todo, seen = [(min(nodes), False, [])], set()
                while todo:
                    pc, acquired, path = todo.pop()
                    if (pc, acquired) in seen or pc not in nodes:
                        continue
                    seen.add((pc, acquired))
                    target = nodes[pc]['call']
                    if target in protocol.get('reset', []):
                        acquired = False
                    if target == protocol['before']:
                        acquired = True
                    if target == protocol['after'] and not acquired:
                        failures.append(dict(kind='boundary_protocol_order', contract=protocol.get('id'),
                            function=flow['function'], path=path + [pc],
                            reason='abstract CFG reaches the later protocol event before acquisition; concrete path feasibility remains separate'))
                        break
                    todo.extend((child, acquired, path + [pc]) for child in nodes[pc]['successors'])
            # Numeric/control order alone does not establish successful
            # acquisition, same-object pairing or release on every exit.
            pending.append(dict(kind='boundary_protocol', contract=protocol.get('id'), reason='same-object success/release and all-path protocol proof is required'))
    for failure in failures:
        if not failure['kind'].startswith('normal_verifier'):
            failure['required_contract_update'] = dict(
                kind=failure['kind'], original_entry=failure.get('contract') or failure.get('event',{}).get('contract'),
                site=failure.get('site') or failure.get('source') or failure.get('event',{}).get('source'),
                reason='an explicit replacement premise with its source and witness is required; this report grants no exception')
    return dict(status='rejected' if failures else 'open' if pending else 'accepted', failures=failures,
                pending=pending, covered=covered, report_only=True,
                boundary='standalone original-site policy; stock counterfactual and functional safety remain separate')


def self_records(rows, functions):
    """Identity-policy controls on retained original ELF/BTF, not safety proofs.

    The same existing artifact supplies both operands. Unchanged relaxed sites,
    unknown aliases and original stack reads are inherited by reflexivity;
    no source-equivalence claim or new relaxation grant follows from this.
    """
    results = []
    for row in rows:
        matches = [f for f in functions if f['function'] == row['function']]
        reasons = []
        if len(matches) != 1 or not matches[0]['code'] or not matches[0]['types']:
            reasons.append('one nonempty retained function body and its BTF are required')
        accepted = row.get('status') == 'verified' or row.get('control_status') == 'verified'
        if not accepted or row.get('status') == 'rejected':
            reasons.append('consistent recorded original normal acceptance is required')
        results.append(dict(id=row['function'], family='original-self', image='retained-census',
            object=row['object'], program=row['program'], batch=row.get('batch'),
            normal_verdict=row.get('status'), control_status=row.get('control_status'),
            log_truncated=row.get('log_truncated'), status='open' if reasons else 'accepted',
            failures=[], pending=reasons, report_only=True,
            reason='same retained ELF function and BTF on both sides; original-site inheritance is reflexive',
            boundary='original-self inheritance control; source, existing relaxed assumptions and functional safety stay premises'))
    return results


def self_object(task):
    path, rows = task
    try:
        functions = object_functions(Path(path))
        return self_records(rows, functions)
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error) as error:
        return [dict(item, status='open', pending=[str(error)]) for item in self_records(rows, [])]


def self_census(census):
    """Read existing census rows/maps and test each original against itself."""
    diagnostics = next((p for p in (census / 'diagnostics.json', census / 'diagnostics.json.gz') if p.is_file()), census / 'diagnostics.json')
    rows = read(diagnostics)
    objects, missing = {}, []
    for row in rows:
        batch = row.get('batch')
        candidates = [census / batch / 'files.json'] if batch else sorted(census.glob('batch-*/files.json'))
        paths = {str(read(p)[row['object']]) for p in candidates if p.is_file() and row['object'] in read(p)}
        if len(paths) != 1:
            missing.extend(self_records([row], []))
        else:
            objects.setdefault(next(iter(paths)), []).append(row)
    with ProcessPoolExecutor(max_workers=min(len(objects), os.cpu_count() or 1) or 1) as pool:
        results = [row for group in pool.map(self_object, objects.items()) for row in group]
    return dict(report_only=True, programs=[], versions=results + missing,
                census=str(census), requested=len(rows), boundary='same retained artifact on both sides; original-site inheritance only')


def matching_originals(records, record):
    """A version group can hold several functions in the same guest."""
    return [old for old in records if old['id'] == record.get('baseline', 'original')
            and old['image'] == record['image']
            and old['origin'].get('function') == record['origin'].get('function')]


def review(out, contracts, deliveries=None, replays=None):
    gathered = collect_delivered(deliveries, out) if deliveries else collect(out)
    records = gathered['versions']
    for replay in replays or []:
        records = merge_replays(records,collect_delivered(replay['deliveries'],replay['root'])['versions'])
    enriched = []
    for record in records:
        before = matching_originals(records, record)
        schema = before[0]['submitted_inputs'][0] if len(before) == 1 and len(before[0]['submitted_inputs']) == 1 else None
        table = contracts.get('functions', {}).get(record['origin']['function'], {}) if 'functions' in contracts else contracts
        enriched.append(dict(record, boundary_table=table, schema_input=schema))
    records = enriched
    with ProcessPoolExecutor(max_workers=min(len(records), os.cpu_count() or 1) or 1) as pool:
        programs = list(pool.map(program_report, records))
    results = []
    for after in programs:
        originals = matching_originals(programs, after)
        if len(originals) != 1:
            result = dict(status='open', reason='one matching original program is required', failures=[], pending=[])
        else:
            before = originals[0]
            identical = False
            if len(before['submitted_inputs']) == len(after['submitted_inputs']) == 1:
                old, new = (read(item['submitted_inputs'][0]) for item in (before, after))
                fields = ('insns', 'btf', 'func_info', 'line_info', 'native_seqs', 'trusted_stack_sizes', 'ebpfos_field_accesses', 'attach_btf_id', 'prog_flags')
                identical = (bool(old.get('insns')) and bool(old.get('btf')) and bool(old.get('func_info'))
                             and all(field in old and field in new and old[field] == new[field] for field in fields))
            table = contracts.get('functions', {}).get(after['origin']['function'], {}) if 'functions' in contracts else contracts
            result = compare_sites(before, after, table, identical=identical)
        results.append(dict(id=after['id'], family=after.get('family', 'case2'),
                            baseline=after.get('baseline', 'original'), image=after['image'], normal_verdict=after['verdict'], **result))
    return dict(report_only=True, programs=programs, versions=results,
                boundary='retained original-site policy, not kernel admission or a complete source-equivalence proof')


def write_review(destination, result):
    """Publish compact row tables alongside the complete evidence report."""
    (destination / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    for name, rows in [('versions', result['versions']), ('finding_causes', result.get('finding_causes', [])), ('fix_note_deltas', result.get('fix_note_deltas', [])),
            ('fix_pairs',fix_pair_summary(result)),
            ('termination_versions',[dict(guest=guest['id'],**row) for guest in result.get('termination_evidence',[]) for row in guest['versions']]),
            ('projection_prefixes',[dict(pair=delta['pair'],commit=delta['commit'],verdict=half['verdict'],**row)
                for delta in result.get('fix_note_deltas',[]) for half in delta.get('projected_prefix',{}).get('halves',[])
                for row in half['reached_changed']+half['reached_context']])] + [
            (name, [dict(image=p['image'], id=p['id'], **row) for p in result.get('programs', [])
                    for row in p.get(name, [])])
            for name in ('sites', 'writes', 'stack_reads', 'return_views', 'protocol_events', 'protocol_witnesses', 'reached_sources')]:
        keys = list(dict.fromkeys(key for row in rows for key in row))
        with (destination / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=keys or ['id', 'image'], lineterminator='\n')
            writer.writeheader()
            writer.writerows({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
                              for key, value in row.items()} for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['replay', 'collect', 'review', 'inspect'])
    parser.add_argument('--config', type=Path)
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', choices=['native', 'aot'], default='aot')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--prepare-only', action='store_true',
                        help='retain replay inputs without a guest; review reports missing normal captures as open')
    parser.add_argument('--contracts', type=Path)
    parser.add_argument('--object', type=Path)
    parser.add_argument('--function')
    args = parser.parse_args()
    if args.action == 'replay':
        result = replay(read(args.config), args.tree.resolve(), args.out.resolve(), args.image,
                        dry_run=args.dry_run, prepare_only=args.prepare_only)
    elif args.action == 'collect':
        result = collect(args.out)
        (args.out / 'notes.json').write_text(json.dumps(result, indent=2) + '\n')
    elif args.action == 'review':
        result = review(args.out, read(args.contracts) if args.contracts else {})
        (args.out / 'review.json').write_text(json.dumps(result, indent=2) + '\n')
    else:
        result = dict(report_only=True, versions=[], boundary='host retained-ELF diagnostic; no load or execution')
        args.out.mkdir(parents=True, exist_ok=True)
        for function in object_functions(args.object):
            if args.function and args.function != function['function']:
                continue
            analysis = analyze(function['code'], call_names=function['calls'])
            result['versions'].append(dict(id=function['function'], image='ELF-only', status='diagnostic',
                bytes=len(function['code']), lines=function['lines'], stack_reads=analysis['reads'],
                writes=analysis['writes'], unknown=analysis['unknown']))
        (args.out / 'inspect.json').write_text(json.dumps(result, indent=2) + '\n')
    # Detailed logs/streams stay in files, keeping the worker log small.
    print(json.dumps(dict(report_only=True, action=args.action, output=str(args.out),
                         result=result if args.action == 'replay' else [dict(id=r['id'], image=r['image'], status=r.get('status', r.get('verdict'))) for r in result['versions']])))


if __name__ == '__main__':
    main()
