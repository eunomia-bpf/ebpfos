"""Export a focused source-function batch through the image's verifier and JIT."""
import argparse
from contextlib import ExitStack
from itertools import groupby
import shutil
import errno
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from tools.aot.elf import ELF
from tools.aot.outputs import publish, set_aside
from tools.aot.jit import config_values, finish
from tools.aot.sections import load_sections
from tools.kvm_guest import guest
from tools.common import write_csv_stream

# Verifier logs are CSV fields now; Python's small default is not their limit.
csv.field_size_limit(sys.maxsize)


def csv_rows(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream)


def source_layout(source_config, image_config):
    source, image = config_values(source_config), config_values(image_config)
    # This switch selects operation objects and native-result dispatch, with
    # no conditional data members. Keep it in config_values for JIT/cache
    # identity, but do not mistake it for a source member-layout change.
    changed = sorted(key for key in source.keys() | image.keys()
                     if key != 'CONFIG_EBPFOS_KOPERATION' and
                     source.get(key) != image.get(key))


def exported_tier(row, load_verdict):
    """The tier one exported object carries into the manifest.

    `row` is an objects.csv row, whose tier column is the KERNEL's answer
    (bpf_prog_info.tier). The image path loads every definition with
    BPF_F_TRUSTED_KERNEL to obtain its JIT image, which skips the verifier's
    proof entirely (prepare_trusted_kernel), so a successful load there is a
    label about the loan and not a verdict: loads.csv names it
    `trusted_load_ok`. A `verified` row comes from a verify-only load, the
    only load that asks the verifier, and it wins when present.

    Without this, one failed load left the manifest with no verified tier at
    all (04-isolation rebuild, 2026-11-15: 42,277 entries all "trusted,
    unrecorded", link count verified 0).

    A subprogram (index != 0) has no loads.csv row of its own and takes the
    kernel's answer for its object.
    """
    tier = {0: 'verified', 1: 'trusted'}.get(int(row['tier']), 'native')
    verdict = load_verdict.get(row['program'])
    if verdict is not None and verdict.get('tier') == 'verified':
        tier = 'verified'
    return tier


def collect(raw, output, native, tool, config, sites=None, constant_pools=None, sections=None,
            derived_sections=None, *, reuse_programs=None, labels=None):
    from runtime.link.pipeline import stage
    Path(output).mkdir(parents=True, exist_ok=True)
    previous = Path(output)/'manifest.json'
    retained = json.loads(previous.read_text()) if reuse_programs is not None and previous.is_file() else []
    # Until this collection finishes the batch has no manifest; the last one
    # moves aside and nothing is deleted.
    set_aside(previous)
    if labels:
        def relabel(values):
            return {labels[int(key.removeprefix('entry-'))]: value for key, value in (values or {}).items()}
        constant_pools, sections, derived_sections = map(relabel, (constant_pools, sections, derived_sections))
    with stage(output, "aot-export"):
        from runtime.link.pipeline import command_result
        export_rc = int(gzip.decompress((raw/'run/export.rc.gz').read_bytes()))
        partial = bool(export_rc) and (raw/'run/objects/loads.csv.gz').is_file()
        if not partial:
            command_result(export_rc, ['image_export'])
        manifest = _collect(raw, output, native, tool, config, sites, constant_pools, sections,
                            derived_sections, partial=partial, reuse_programs=reuse_programs, retained=retained)
        return manifest


def _collect(raw, output, native, tool, config, sites=None, constant_pools=None, sections=None,
             derived_sections=None, partial=False, reuse_programs=None, retained=()):
    output.mkdir(parents=True, exist_ok=True)
    failures = []
    rows = list(csv_rows(raw/'run/objects/objects.csv.gz'))
    # objects.csv's tier is the KERNEL's answer (bpf_prog_info.tier), and the
    # image path loads every definition with BPF_F_TRUSTED_KERNEL, so that
    # column says trusted for every program whatever the verifier said. The
    # verifier's verdict per program is in loads.csv beside it. One failed
    # load used to leave the manifest with no verified tier at all, which is
    # exactly what a reader of the six numbers cannot tell apart from "nothing
    # verified": reading the verdict from loads.csv keeps the 26,850 verdicts
    # and marks only the failed program.
    load_verdict = {row['program']: row for row in
                    csv_rows(raw/'run/objects/loads.csv.gz')}
    from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure
    rejections, native_records = {}, []
    for row in csv_rows(raw/'run/objects/loads.csv.gz'):
        if row['tier'] == 'pipeline_bug':
            # The function stays native in the image; its failed load is reported.
            failures.append(dict(function=row['function'], program=row.get('program', ''),
                                 load_error=int(row['load_error']), reason=row.get('rejection', '')))
            native_records.append(dict(function=row['function'], program='', index='',
                                       load_tier='native', export_errno='', object='',
                                       reason='pipeline_bug_'+row['load_error']))
            continue
        if row['tier'] == 'native':
            native_records.append(dict(function=row['function'], program='', index='',
                                       load_tier='native', export_errno='', object='',
                                       reason='jit_errno_'+row['load_error']))
        if row['tier'] != 'trusted':
            continue
        log = row.get('rejection', '')
        cause, instruction = verifier_failure(log) if log else ('unrecorded verifier rejection', None)
        rejections[row.get('program') or row['function']] = dict(
            function=row['function'], error=int(row['verified_error']),
            log_level=int(row['verifier_log_level']) if row.get('verifier_log_level') else None,
            instruction=instruction, cause=cause,
            **{'class': classify(cause) if log else 'unrecorded'})
    # Written beside the manifest, after the row loop appends each function's
    # export error: writing it here reported only the failed loads, so a
    # function whose object export failed vanished from both the manifest and
    # the failures file (03-filesystems batch-003: futex_unlock_pi, errno 14).
    # Only entries are linked by name. A subprogram is its program's own body:
    # LLVM may have specialized it there (constants, dropped arguments,
    # calling convention), so a same-named body of another program or of the
    # native image is not it (docs/design/linking.md, "Packaging and
    # verification"). Entries come first, so their programs are known.
    rows.sort(key=lambda row: (row['index'] != '0', row['error'] != '0', row['tier'] != '0'))
    image = ELF(native, load_data=False)
    sites = sites or {}
    constant_pools = constant_pools or {}
    functions = {}
    for index, name, section, offset, size in image.functions():
        functions.setdefault(name, []).append((index, section, offset, size))
    manifest, records, extra, retained_pools = [], native_records, {}, {}
    reuse_programs = reuse_programs or set()
    for entry in retained:
        program = Path(entry['object']).stem.rsplit('-', 1)[0]
        if entry.get('data') and program in constant_pools:
            retained_pools[Path(constant_pools[program]).resolve()] = entry['data']
    refreshed_pools = set()
    used_bodies, used_names = set(), set()
    # The exported objects of each program whose entry is in the image, the
    # private symbols of its subprograms and the entry's section family.
    programs, private, families, made_programs = {}, {}, {}, set()
    scope = Path(output).parent.name.replace('-', '_')
    for row in rows:
        name = row['function']
        subprogram = row['index'] != '0'
        symbol = f"{name}__{scope}_{row['program'].replace('-', '_')}" if subprogram else name
        choices = [] if subprogram else functions.get(name, [])
        if symbol in used_names:
            continue
        if subprogram and row['program'] not in programs:
            continue  # its entry is not in the image, so nothing calls it
        reason = ''
        selected = None
        if row.get('jit_error') == '1' and int(row['error']) == errno.EOPNOTSUPP:
            records.append(dict(function=name, program=row['program'], index=row['index'],
                                load_tier='native', export_errno=row['error'], object='',
                                reason='jit_export_errno_'+row['error']))
            continue
        if row['error'] != '0':
            # One function's export failure keeps that function native and
            # reports it; every other exported object of the batch stays.
            records.append(dict(function=name, program=row['program'], index=row['index'],
                                load_tier='native', export_errno=row['error'], object='',
                                reason='export_errno_'+row['error']))
            failures.append(dict(function=name, program=row['program'],
                                 load_error=-int(row['error']), reason='AOT export errno '+row['error']))
            continue
        elif not choices:
            if symbol in extra:
                continue
        elif len(choices) == 1:
            _, section, offset, _ = choices[0]
            if (section, offset) in used_bodies:
                continue  # another native alias already supplies this body
            selected = section
        # Export eligibility is independent of native-name counts and section
        # shape. Preserve the emitted object for the actual image link, which
        # resolves its displaced instructions and surviving references.
        tier = exported_tier(row, load_verdict)
        mapped = [] if subprogram else sites.get(name, [])
        # Original native patch records belong to displaced instructions.
        # The JIT object and objtool describe the generated instructions;
        # their metadata need not duplicate the native compiler's records.
        destination = output/(row['program']+'-'+row['index']+'.o')
        if not reason:
            source = output/('raw-'+destination.name)
            reuse = row['program'] in reuse_programs and destination.is_file()
            if not reuse:
                source.write_bytes(gzip.decompress((raw/'run/objects'/(row['file']+'.gz')).read_bytes()))
            native_section = image.sections[selected].name if selected is not None else '.text.'+symbol
            source_section = (sections or {}).get(row['program'], {}).get(name)
            from tools.aot.place_sections import body_section, section_family
            if source_section is not None:
                native_section = body_section(source_section, symbol)
            if subprogram:
                # Only its entry calls it. A compiler-created subprogram takes
                # the entry's family, as derived helpers take their callers';
                # a source copy keeps its own section (.ref.text may refer to
                # init data) unless its entry is init text, which bounds
                # every call.
                family = families[row['program']]
                if source_section is None or family.startswith('.init.text'):
                    native_section = body_section(family, symbol)
            else:
                families[row['program']] = section_family(native_section)
            if not reuse:
                finish(source, destination, mapped, section=native_section, owner=symbol)
                made_programs.add(row['program'])
            programs.setdefault(row['program'], []).append(destination)
            if subprogram:
                private.setdefault(row['program'], {})[name] = symbol
            if not reason:
                entry = dict(function=symbol, object=str(destination.resolve()), tier=tier)
                if tier == 'trusted':
                    entry['verifier_rejection'] = rejections.get(
                        row['program'], rejections.get(name, dict(
                            function=None, error=None, log_level=None, instruction=None,
                            cause='unrecorded verifier rejection', **{'class': 'unrecorded'})))
                if source_section is not None:
                    entry['section'] = native_section
                    entry['source_section'] = source_section
                    if name in (derived_sections or {}).get(row['program'], {}):
                        entry['derived_section'] = True
                if row['program'] in constant_pools:
                    pool = Path(constant_pools[row['program']]).resolve()
                    if pool not in retained_pools:
                        retained_pools[pool] = str((output/('constants-'+row['program']+'.o')).resolve())
                    retained_pool = Path(retained_pools[pool])
                    if pool not in refreshed_pools:
                        # A stable program label can now name another pool.
                        # Equal size and newer mtime do not preserve its data
                        # bindings. Reuse the shared atomic output publisher:
                        # equal bytes keep their time and producers stay intact.
                        publish(pool, retained_pool)
                        refreshed_pools.add(pool)
                    entry['data'] = retained_pools[pool]
                if choices:
                    manifest.append(entry)
                    if len(choices) == 1:
                        used_bodies.add((selected, choices[0][2]))
                else:
                    entry['new'] = True
                    extra[symbol] = entry
                used_names.add(symbol)
        records.append(dict(function=name, program=row['program'], index=row['index'],
                            load_tier=tier, export_errno=row['error'],
                            object=str(destination.resolve()) if not reason else '', reason=reason))
    # AOT contains every successfully exported census body, including roots
    # absent from the optimized native image. No live-entry selection or
    # reachability filter determines whether a compiled body enters the link.
    manifest.extend(extra.values())
    # Calls between a program's functions name its subprograms privately.
    for program, names in private.items():
        if program not in made_programs:
            continue
        flags = [f'--redefine-sym={old}={new}' for old, new in names.items()]
        for destination in programs[program]:
            subprocess.run(['llvm-objcopy-18', *flags, str(destination)], check=True)
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if partial:
        (output/'failures.json').write_text(json.dumps(failures, indent=2)+'\n')
    with (output/'functions.csv').open('w') as stream:
        fields = list(records[0]) if records else ['function', 'program', 'index', 'load_tier',
                                                   'export_errno', 'object', 'reason']
        write_csv_stream(stream, records, fields)
    return manifest


def collect_verification(raw, output, files, *, syscall_loader=False):
    """Join normal load verdicts to the complete plan; never finish JIT bodies."""
    from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure
    output.mkdir(parents=True, exist_ok=True)
    path = raw/'run/objects/loads.csv.gz'
    loads = {row['program']: row for row in csv_rows(path)} if path.is_file() else {}
    direct = {}
    if syscall_loader:
        for path in sorted((raw/'run/verbose').glob('attempt-*.json.gz')):
            if path.name.endswith('-control.json.gz'):
                continue
            record = json.loads(gzip.decompress(path.read_bytes()))
            candidates = record.get('candidates') or []
            for candidate in candidates:
                direct[candidate['object'],candidate['program'],candidate['function']] = dict(record,
                    ambiguous=len(candidates) != 1)
    rows = []
    for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
        object_name, program, function, *_ = line.split('\t')
        label = 'entry-'+str(index)
        load = loads.get(label, {})
        control = dict(load)
        replay = direct.get((object_name,program,function)) if syscall_loader else None
        if syscall_loader:
            replay = replay or dict(status='incomplete',load_error=None,diagnostic='direct userspace load not observed')
            load = dict(load,tier='incomplete' if replay.get('ambiguous') else replay['status'],
                load_error=replay.get('load_error'),verified_error=replay.get('load_error'),
                rejection=replay.get('diagnostic') or replay.get('error') or 'no direct-load diagnostic',
                verifier_log_level=replay.get('log_level'),log_truncated=str(int(bool(replay.get('log_truncated')))),
                bodies=replay.get('func_info_cnt') or load.get('bodies'),diagnostic_scope='normal_userspace_syscall')
        log = load.get('rejection', '')
        error = int(load.get('load_error') or 0)
        causal_log = '\n'.join(line for line in log.splitlines() if 'relies on verifier option ' not in line)
        cause, instruction = verifier_failure(causal_log) if causal_log else ('', None)
        status = load.get('tier', 'incomplete')
        kind = classify(cause) if cause else 'no_diagnostic'
        if status == 'budget_exceeded':
            cause = log.strip()
        if status == 'rejected' and error in (-errno.ENOMEM, -errno.EMFILE, -errno.ENFILE, -errno.EIO, -errno.ENOENT):
            status = 'load_infrastructure'
        if status in ('pipeline_bug', 'diagnostic_pass'):
            status = 'incomplete'
        if status == 'rejected' and (error == -errno.ENOSPC or not cause or
                                    kind.startswith('no_diagnostic') or cause.startswith('processed ')):
            status = 'incomplete'
        image = ELF(files[object_name], machine=247)
        markers = any(section.name == '.bpf.native'
                      and section.header[5] for section in image.sections)
        # Include retained ELF functions when libbpf failed before preparing
        # BPF_PROG_LOAD; mark that body count's origin rather than guessing zero.
        bodies = int(load.get('bodies') or 0)
        rows.append(dict(object=object_name, program=program, function=function,
                         status=status, first_error_class=kind if status == 'rejected' else status,
                         bodies=bodies or len(list(image.functions())),
                         body_count_source='load_func_info' if bodies else 'prepared_elf',
                         diagnostic_scope=load.get('diagnostic_scope') or 'normal',
                         prototype_functions=int(load.get('prototype_functions') or 0),
                         prototype_entry_changed=load.get('prototype_entry_changed') == '1',
                         source_invariant_metadata=any(section.name == '.BTF' and b'source:unchecked:' in section.data for section in image.sections),
                         native_sequence=bool(markers), load_error=error,
                         # Successful level-4 proof logs are reset by the kernel.
                         # Their absent call trace is unknown, never a zero count.
                         caller_context_calls=(log.count('in caller context:')
                                               or (None if status in ('verified', 'prototype_pass') else 0)),
                         verified_error=int(load.get('verified_error') or 0),
                         log_level=int(load.get('verifier_log_level') or 0),
                         instruction=instruction, first_diagnostic=cause,
                         log_truncated=error == -errno.ENOSPC or load.get('log_truncated') == '1', diagnostic=log))
        if syscall_loader:
            rows[-1].update(load_error=replay.get('load_error'),verified_error=replay.get('load_error'),
                syscall_executed=replay.get('syscall_executed'),control_status=control.get('tier'),
                control_load_error=control.get('load_error'),direct_load_scope=replay.get('scope'),
                direct_load_ambiguous=bool(replay.get('ambiguous')))
    (output/'verifications.json').write_text(json.dumps(rows, indent=2)+'\n')
    return rows


def input_times(paths):
    return {str(path): Path(path).stat().st_mtime_ns for path in paths if Path(path).exists()}


def collection_modules():
    """The modules that finish an exported object: an edit to any of them
    finishes every object again, without loading it again."""
    here = Path(__file__).parent
    return [here/name for name in ('export.py', 'jit.py', 'native_sequence.py', 'elf.py',
                                   'place_sections.py')]


def reload_plan(files, args):
    """Object reload dependencies of the image path. A verifier edit reloads nothing:
    the image takes every definition through the trusted load and a verdict is a
    label in the measurement (docs/design/changes.md, 2026-11-14)."""
    from tools.aot.prepare import pool_labels
    rows = [line.split('\t') for line in Path(files['image.tsv']).read_text().splitlines()]
    state_path = args.run/'verdicts.json'
    old = json.loads(state_path.read_text()) if state_path.is_file() else {}
    raw = args.run/'run'
    loads = list(csv_rows(raw/'objects/loads.csv.gz')) if (raw/'objects/loads.csv.gz').is_file() else []
    tiers = {row.get('program'): row['tier'] for row in loads if row.get('program')}
    by_function = {}
    for row in loads:
        if row.get('program'):
            by_function.setdefault(row['function'], []).append(row['program'])
    prior = old.get('objects', {})
    legacy_rows = {line.split('\t')[0]: line.split('\t') for line in getattr(args, 'previous_plan', [])}
    legacy_labels = {line.split('\t')[0]: 'entry-'+str(index)
                     for index, line in enumerate(getattr(args, 'previous_plan', []))}
    labels_used = set(tiers) | {entry['program'] for entry in prior.values()}
    next_label = max((int(label.removeprefix('entry-')) for label in labels_used), default=-1)+1
    stamp = (raw/'export.rc.gz').stat().st_mtime_ns if (raw/'export.rc.gz').is_file() else 0
    pools = pool_labels({name: str(path) for name, path in files.items()},
                        json.loads(args.constant_pools.read_text()) if args.constant_pools else {})
    verifier = input_times(args.verifier_inputs)
    jit = input_times(getattr(args, 'jit_inputs', None) or [])
    collection = input_times([args.objtool, *collection_modules()])
    collection_changed = (collection != old['collection'] if old else
                          any(value > stamp for value in collection.values()))
    objects, labels, pending = {}, [], []
    for index, row in enumerate(rows):
        name = row[0]
        previous = prior.get(name)
        candidates = by_function.get(row[2], [])
        label = previous['program'] if previous else legacy_labels.get(name)
        if label is None and len(candidates) == 1:
            label = candidates[0]
        if label is None or label in labels:
            label, next_label = 'entry-'+str(next_label), next_label+1
        labels.append(label)
        sources = [files[name], args.driver, args.config, args.source_config]
        sources += [files[row[4]]] if row[4] != '-' else []
        sources += [files['field-authority.tsv']] if 'field-authority.tsv' in files else []
        sources += [pools['entry-'+str(index)]] if 'entry-'+str(index) in pools else []
        times = input_times(sources)
        tier = tiers.get(label, previous.get('tier') if previous else None)
        same = (previous['inputs'] == times and previous['plan'] == row if previous else
                not old and bool(tier) and legacy_rows.get(name) == row and
                all(value <= stamp for value in times.values()))
        # Old object receipts recorded the containing engine archives. Use
        # that object's epoch: another object's later export is no evidence
        # that this object's JIT body was refreshed.
        jit_stamp = max(previous.get('verifier', {}).values(), default=0) if previous else stamp
        changed_jit = (previous['jit'] != jit if previous and 'jit' in previous else
                       any(value > jit_stamp for value in jit.values()))
        # A stopped load stays recorded until its object or the JIT changes: the stalls seen so far repeat on the same objects, and
        # retrying them would add their full time limit to every run (audit
        # 2026-11-07 F26, decided).
        if not same or changed_jit:
            pending.append(index)
        objects[name] = dict(previous, jit=jit) if previous and index not in pending else dict(
            program=label, plan=row, inputs=times, verifier=verifier, jit=jit)
    reuse = [] if collection_changed else [label for i, label in enumerate(labels) if i not in pending]
    return dict(pending=pending, labels=labels, reuse=reuse,
                state=dict(objects=objects, collection=collection),
                changed=bool(pending) or collection_changed or
                (set(objects) != set(prior) if old else set(labels) != set(tiers)))


def save_verdicts(args, plan):
    from tools.aot.census_export import write_if_changed
    loads = args.run/'run/objects/loads.csv.gz'
    tiers = {row.get('program'): row['tier'] for row in csv_rows(loads)} if loads.is_file() else {}
    for entry in plan['state']['objects'].values():
        if entry['program'] in tiers:
            entry['tier'] = tiers[entry['program']]
    write_if_changed(args.run/'verdicts.json', json.dumps(plan['state'], indent=2)+'\n')


def use_syscall_loader(args):
    """Only direct replay can set the log level of a verification load."""
    return getattr(args, 'syscall_loader', False) or (
        getattr(args, 'verify_only', False) and getattr(args, 'verifier_log_level', None) is not None)


def export_units(files, args):
    """Load every planned object in one guest; keep its verifier result and JIT exports."""
    plan = [line.split('\t') for line in files['image.tsv'].read_text().splitlines()]
    incremental = json.loads(args.reload_plan.read_text()) if getattr(args, 'reload_plan', None) else None
    pending = incremental['pending'] if incremental else list(range(len(plan)))
    labels = incremental['labels'] if incremental else ['entry-'+str(i) for i in range(len(plan))]
    # Collection may need refreshing even when the load itself is reusable.
    retained = set(labels) - {labels[i] for i in pending} if incremental else set()
    loader_rc = 0
    raw = args.run/'run'
    old_rows = {name: [row for row in csv_rows(raw/'objects'/(name+'.csv.gz'))
                       if row.get('program') in retained]
                for name in ('objects', 'loads')} if incremental and (raw/'objects/loads.csv.gz').exists() else {}
    if pending:
        supplied = dict(files, image_export=args.driver)
        load_option = ' '+str(args.load_jobs) if getattr(args, 'load_jobs', 1) != 1 else ''
        mode = (' --private-prototypes' if getattr(args, 'private_prototypes', False) else
                ' --dump-jited' if getattr(args, 'dump_jited', False) else
                ' --verify-only' if getattr(args, 'verify_only', False) else '')
        if mode:
            mode += ' --load-cpu-seconds '+str(getattr(args, 'load_cpu_seconds', 60))
        prefix = ''
        if use_syscall_loader(args):
            from tools.eval.workloads.applications import python_runtime_files
            level = getattr(args, 'verifier_log_level', None)
            supplied.update(python_runtime_files())
            supplied['census-load.py'] = Path(__file__).resolve().parents[2]/'runtime/measure/census_load.py'
            prefix = ('PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /census-load.py '
                      '--plan /image.tsv --out /output/verbose --level %d --cpu-seconds %d -- '
                      % (21 if level is None else level, getattr(args, 'load_cpu_seconds', 60)))
        launch = '/bin/busybox mkdir -p /sys/fs/bpf\n/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'+prefix+'/image_export'+mode+' /image.tsv /output/objects'+load_option+' > /output/export.stdout 2> /output/export.stderr\necho $? > /output/export.rc\n/bin/busybox dmesg > /output/kernel.log\n'
        with tempfile.TemporaryDirectory(prefix='aot-a1-guest-', dir=os.environ.get('TMPDIR','/var/tmp')) as temporary:
            scratch = Path(temporary)
            if incremental:
                subset = scratch/'image.tsv'
                subset.write_text(''.join('\t'.join(plan[index])+'\n' for index in pending))
                supplied = {name: path for name, path in supplied.items() if name in {
                    'field-authority.tsv', 'image_export', *[plan[i][0] for i in pending],
                    *[plan[i][4] for i in pending]}}
                supplied['image.tsv'] = subset
            capture = scratch/'capture'
            try:
                guest(scratch, capture, args.kernel_image, supplied, launch, 'run',
                      memory_mib=args.memory_mib, timeout_seconds=args.timeout_seconds,
                      retire_staging=True, cpus=getattr(args, 'cpus', 4))
            except BaseException:
                # Keep the failed guest's evidence without disturbing cached
                # raw verdicts or the JIT bodies that other objects still use.
                if capture.exists():
                    shutil.move(capture, args.run/('failed-load-'+str(time.time_ns())))
                raise
            # Keep this guest's own serial and output archives before any
            # alias below is refreshed: the scratch tree is removed when the
            # context exits, so the original evidence must move out of it.
            completed = args.run/('completed-load-'+str(time.time_ns()))
            shutil.move(capture, completed)
            capture, fresh_raw = completed, completed/'run'
            rc = int(gzip.decompress((fresh_raw/'export.rc.gz').read_bytes()))
            # The guest's rc is a fact about this batch, not only about the
            # objects it managed to load: a lost load leaves its object without
            # a verdict, so the batch is unfinished and its caller must know.
            loader_rc = rc
            fresh_rows = {name: list(csv_rows(fresh_raw/'objects'/(name+'.csv.gz')))
                          for name in ('objects', 'loads')}
            # Map guest-local labels to stable per-object labels before moving
            # any body: a changed object cannot overwrite a retained sibling.
            raw.joinpath('objects').mkdir(parents=True, exist_ok=True)
            for row in fresh_rows['objects']:
                local = int(row['program'].removeprefix('entry-'))
                row['program'] = labels[pending[local]]
                if row['file']:
                    source = fresh_raw/'objects'/(row['file']+'.gz')
                    row['file'] = row['program']+'-'+row['index']+'.o'
                    target = raw/'objects'/(row['file']+'.gz')
                    if source != target:
                        shutil.copyfile(source, target)
            for row in fresh_rows['loads']:
                if row.get('program'):
                    local = int(row['program'].removeprefix('entry-'))
                    row['program'] = labels[pending[local]]
            for source in capture.glob('*.gz'):
                shutil.copyfile(source, args.run/source.name)
            for source in fresh_raw.glob('*.gz'):
                if source.name != 'export.rc.gz':
                    shutil.copyfile(source, raw/source.name)
            if (fresh_raw/'verbose').is_dir():
                shutil.copytree(fresh_raw/'verbose',raw/'verbose',dirs_exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    folder = raw/'objects'
    folder.mkdir(exist_ok=True)
    fields = dict(objects=['program','index','function','tier','error','file','bytes','jit_error'],
                  loads=['function','tier','load_error','verified_error','program','verifier_log_level','rejection','bodies','log_truncated','diagnostic_scope','prototype_functions','prototype_entry_changed'])
    with ExitStack() as streams:
        tables = {}
        for name in fields:
            stream = streams.enter_context(gzip.open(folder/(name+'.csv.gz.new'), 'wt', encoding='utf-8', newline=''))
            write_csv_stream(stream, [], fields[name], extrasaction='ignore')
            tables[name] = stream
        for name in fields:
            rows = old_rows.get(name, []) + (fresh_rows[name] if pending else [])
            write_csv_stream(tables[name], rows, fields[name], extrasaction='ignore', header=False)
    # An object the batch never reached is not a refusal either: it has no
    # row of its own, and the guest's rc already says the batch is unfinished.
    for row in old_rows.get('loads', []) + (fresh_rows['loads'] if pending else []):
        if row['tier'] == 'pipeline_bug':
            loader_rc = loader_rc or 1
    for name in fields:
        (folder/(name+'.csv.gz.new')).replace(folder/(name+'.csv.gz'))
    (raw/'export.rc.gz').write_bytes(gzip.compress(f'{loader_rc}\n'.encode()))
    return loader_rc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--files', type=Path, required=True,
                        help='JSON map of guest input names to prepared source files; includes image.tsv')
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True,
                        help='Native vmlinux.o before its objtool pass')
    parser.add_argument('--objtool', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--source-config', type=Path, required=True,
                        help='configuration used to compile the source BPF inputs')
    parser.add_argument('--verifier-log-level', type=int,
                        help='set the log level via direct syscall replay in verify-only mode')
    parser.add_argument('--syscall-loader', action='store_true',
                        help='Python direct normal-load replay using the unchanged exporter for input preparation')
    parser.add_argument('--verify-only', action='store_true',
                        help='normal verification of every entry, without trusted retry or JIT exports')
    parser.add_argument('--private-prototypes', action='store_true',
                        help='diagnostic-only local private BTF prototype comparison; implies verify-only')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--reload-plan', type=Path, help='persistent object verdict dependencies')
    parser.add_argument('--memory-mib', type=int, default=2048)
    parser.add_argument('--dump-jited', action='store_true',
                        help='keep each verified body\'s rewritten instruction stream and JIT image; '
                             'implies verify-only, sets no other load option')
    parser.add_argument('--cpus', type=int, default=4)
    parser.add_argument('--load-jobs', type=int, default=1,
                        help='concurrent object loads inside each guest; 0 uses its online CPUs')
    parser.add_argument('--load-cpu-seconds', type=int, default=60,
                        help='verify-only CPU seconds per load; over-budget loads have no verdict; 0 disables')
    parser.add_argument('--timeout-seconds', type=int, default=600,
                        help='stop after this many seconds without console output')
    parser.add_argument('--constant-pools', type=Path,
                        help='build-only data sidecars by object path or exported program label')
    parser.add_argument('--sites', type=Path,
                        help='JSON map from original function names to rewritten-BPF patch sites')
    args = parser.parse_args()
    if args.private_prototypes or args.dump_jited or args.syscall_loader:
        args.verify_only = True
    source_layout(args.source_config, args.config)
    args.run.mkdir(parents=True, exist_ok=True)
    timing_file = args.run/'timing.json'
    timing = json.loads(timing_file.read_text()) if args.collect_only and timing_file.exists() else {}
    loader_rc = 0
    if not args.collect_only:
        before = time.monotonic()
        files = {name: Path(path) for name, path in json.loads(args.files.read_text()).items()}
        memory = subprocess.check_output(['free', '-g'], text=True)
        (args.run/'memory.txt').write_text(memory)
        try:
            loader_rc = export_units(files, args)
        except BaseException:
            set_aside(args.output/'manifest.json')
            raise
        timing['guest_seconds'] = time.monotonic() - before
    if args.verify_only:
        collect_verification(args.run, args.output, json.loads(args.files.read_text()),
                             syscall_loader=use_syscall_loader(args))
        (args.run/'timing.json').write_text(json.dumps(timing, indent=2)+'\n')
        # The guest's own rc decides whether this batch has verdicts for every
        # planned entry. A batch that lost loads must not read as complete:
        # census_export keys the batch's reuse on this receipt, so a silent
        # success left 7,688 planned entries with no row at all (2026-11-15).
        if loader_rc:
            raise SystemExit(loader_rc)
        return
    before = time.monotonic()
    from tools.aot.prepare import pool_labels
    pools = pool_labels(json.loads(args.files.read_text()),
                        json.loads(args.constant_pools.read_text()) if args.constant_pools else {})
    incremental = json.loads(args.reload_plan.read_text()) if args.reload_plan else None
    try:
        manifest = collect(args.run, args.output, args.native, args.objtool, args.config,
                           json.loads(args.sites.read_text()) if args.sites else None,
                           pools,
                           load_sections(json.loads(args.files.read_text())),
                           load_sections(json.loads(args.files.read_text()), '.BPF.derived_sections'),
                           reuse_programs=set(incremental['reuse']) if incremental else None,
                           labels=incremental['labels'] if incremental else None)
    finally:
        if incremental and (args.output/'manifest.json').is_file():
            save_verdicts(args, incremental)
    timing['finish_seconds'] = time.monotonic() - before
    (args.run/'timing.json').write_text(json.dumps(timing, indent=2)+'\n')
    print(json.dumps(dict(objects=len(manifest), manifest=str(args.output/'manifest.json'))))


if __name__ == '__main__':
    main()
