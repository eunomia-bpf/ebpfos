"""Admit and export a census in bounded build guests, then join its manifests."""
import argparse
import io
import os
from collections import defaultdict
from types import SimpleNamespace
from concurrent.futures import CancelledError, ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import subprocess
import shutil
import sys
from threading import Lock
import gzip
import re
import resource
import time

from tools.kvm_guest import available_memory_gib
from tools.aot.elf import ELF
from tools.aot.prepare import plan_inputs, pool_labels
from tools.aot.outputs import set_aside
from tools.common import write_csv_stream


# The guest's own vCPU count (tools/aot/export.py --cpus default): the width
# divides cores by this, so a census never runs more vCPUs than the host has.
GUEST_CPUS = 4


def census_selection(census, statuses, interval=1):
    rows = json.loads((Path(census)/'diagnostics.json').read_text())
    eligible = sorted((row for row in rows if row['status'] in statuses),
                      key=lambda row: (row['object'], row['function'], row['program']))
    selected = eligible[::interval]
    return selected, dict(eligible_entries=len(eligible), statuses=sorted(statuses), sample_interval=interval,
        sample_offset=0, selected_entries=len(selected), order='object,function,program')


def accepted_selection(census, interval=1):
    selected,summary=census_selection(census,{'verified'},interval)
    summary['accepted_entries']=summary.pop('eligible_entries');summary.pop('statuses')
    return selected,summary


def guest_capacity(memory_mib, *, available_bytes=None, budget_bytes=None, cpus=None):
    if available_bytes is None:
        available_bytes = available_memory_gib() << 30
        group = Path('/sys/fs/cgroup')
        limit = group/'memory.max'
        if limit.is_file() and (value := limit.read_text().strip()) != 'max':
            available_bytes = min(available_bytes, int(value)-int((group/'memory.current').read_text()))
    # The queue inherits its declared job budget as RLIMIT_AS even when the
    # cgroup memory controller cannot be delegated. The reserve covers the
    # host Python/exporter tree and QEMU metadata; measured on this host
    # (census 2026-11-16), that tree holds 863 MiB with 16 workers and two
    # guests, and a guest's RAM is charged as it faults. Guests are the
    # census's parallelism: in-guest verification takes one bpf_verifier_lock,
    # and each guest used 1.07 cores of 16 with four loads queued behind it.
    available = available_bytes-(4 << 30)
    if budget_bytes is None:
        budget_bytes = resource.getrlimit(resource.RLIMIT_AS)[0]
    if budget_bytes != resource.RLIM_INFINITY:
        available = min(available, budget_bytes-(2 << 30))
    # Guests are the census's parallelism, and each boots `-smp 4`: a width
    # that only divides memory over-subscribes the cores. Measured on
    # 2026-11-20 (census 1799): six 6,144 MiB guests on 24 cores, 24-28
    # runnable vCPUs, and the first wave's seven batches each loaded 553-1,107
    # of ~2,000 objects before the 600 s idle bound cut them, while the
    # narrower second wave finished every plan (1,765-1,821 objects). One
    # guest per four cores is the width its own `-smp 4` needs.
    cores = (os.cpu_count() or GUEST_CPUS)
    return min(max(0, available//((memory_mib+512) << 20)),
               max(1, cores//(cpus or GUEST_CPUS)))


def run(args):
    try:
        failures = _run(args)
    except BaseException:
        # A failed orchestration did not produce a current joined result:
        # the earlier manifest moves aside, so the make caller finds none.
        set_aside(args.output/'manifest.json')
        raise
    # A function the verifier refused is a verdict, not a failure of the
    # export: it carries a load error and its own reason, and the design says
    # such a function runs from the trusted tier (docs/design/staged-plan.md).
    # A failure with no per-function verdict is infrastructure and still
    # aborts, because the manifest then lacks rows it should have.
    # A worker that died mid-load is infrastructure even though it is recorded
    # as a load error, so it is separated from the verifier's own verdicts.
    def infrastructure(row):
        reason = row.get('reason') or ''
        return row.get('load_error') is None or 'load worker ended' in reason

    verdicts = [row for row in failures if not infrastructure(row)]
    broken = [row for row in failures if infrastructure(row)]
    if verdicts:
        print('export verdicts: %d function(s) refused by the verifier: %s'
              % (len(verdicts), ', '.join(sorted({row.get('function') or row.get('object') or '?'
                                                  for row in verdicts}))[:200]), flush=True)
    if broken:
        print('export batch failures retained; see '+str(args.output/'receipt.json'),flush=True)


def _run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    # Keep unchanged verdicts and their times, including the joined manifest.
    manifest = args.output/'manifest.json'
    args.run.mkdir(parents=True, exist_ok=True)
    files = json.loads(args.files.read_text())
    pools = json.loads(args.constant_pools.read_text()) if args.constant_pools else {}
    pools = pool_labels(files, pools)
    plan = Path(files['image.tsv']).read_text().splitlines()
    if getattr(args, 'accepted_census', None) or getattr(args,'retry_census',None):
        if getattr(args,'retry_census',None):
            selected,selection=census_selection(args.retry_census,
                {'incomplete','load_infrastructure'})
            selection['source_census']=str(args.retry_census)
        else:
            selected, selection = accepted_selection(args.accepted_census, args.sample_interval)
        wanted = {(row['object'], row['function']) for row in selected}
        indices = [index for index, line in enumerate(plan)
                   if (line.split('\t')[0], line.split('\t')[2]) in wanted]
        selection['matched_plan_entries'] = len(indices)
        selection['missing_selected_entries'] = [dict(object=obj, function=function)
            for obj, function in sorted(wanted - {
                (plan[index].split('\t')[0], plan[index].split('\t')[2]) for index in indices})]
        pools = pool_labels(pools, indices)
        plan = [plan[index] for index in indices]
        write_if_changed(args.output/'selection.json', json.dumps(selection, indent=2)+'\n')
    verify_only = getattr(args, 'verify_only', False)
    kernel = args.kernel_image.stat()
    kernel_input = dict(path=str(args.kernel_image), mtime_ns=kernel.st_mtime_ns, size=kernel.st_size)
    if verify_only:
        write_if_changed(args.output/'kernel.config', args.config.read_text())
        for name in ('receipt.json', 'accepted.json', 'entries.csv', 'progress.json'):
            set_aside(args.output/name)
    native = None if verify_only else ELF(args.native, load_data=False)
    bodies = {}
    census_rows = []
    for _, name, section, offset, _ in (() if native is None else native.functions()):
        bodies.setdefault(name, set()).add((section, offset))
    manifests, failures = {}, []
    children, lock = set(), Lock()
    stopping = False
    def batch(label, indices):
        folder = args.output/label
        folder.mkdir(exist_ok=True)
        lines = [plan[index] for index in indices]
        old_lines = (folder/'image.tsv').read_text().splitlines() if (folder/'image.tsv').is_file() else []
        inputs = ({'field-authority.tsv': files['field-authority.tsv']}
                  if 'field-authority.tsv' in files else {})
        for name in plan_inputs(lines):
            inputs[name] = files[name]
        write_if_changed(folder/'image.tsv', '\n'.join(lines)+'\n')
        inputs['image.tsv'] = str((folder/'image.tsv').resolve())
        batch_pools = pool_labels(pools, indices)
        write_if_changed(folder/'files.json', json.dumps(inputs, indent=2)+'\n')
        command = [sys.executable, '-m', 'tools.aot.export', '--files', str(folder/'files.json'),
                   '--driver', str(args.driver), '--kernel-image', str(args.kernel_image),
                   '--run', str(args.run/label), '--output', str(folder/'objects'),
                   '--native', str(args.native), '--objtool', str(args.objtool),
                   '--config', str(args.config), '--source-config', str(args.source_config),
                   '--memory-mib', str(args.memory_mib), '--timeout-seconds', str(args.timeout_seconds)]
        if getattr(args, 'load_jobs', 1) != 1:
            command.extend(['--load-jobs', str(args.load_jobs)])
        if getattr(args, 'cpus', 4) != 4:
            command.extend(['--cpus', str(args.cpus)])
        if batch_pools:
            write_if_changed(folder/'pools.json', json.dumps(batch_pools)+'\n')
            command.extend(['--constant-pools', str(folder/'pools.json')])
        if verify_only:
            command.append('--verify-only')
            if getattr(args, 'syscall_loader', False):
                command.append('--syscall-loader')
            if getattr(args, 'verifier_log_level', None) is not None:
                command.extend(['--verifier-log-level', str(args.verifier_log_level)])
            command.extend(['--load-cpu-seconds', str(getattr(args, 'load_cpu_seconds', 60))])
            if getattr(args, 'private_prototypes', False):
                command.append('--private-prototypes')
        persistent = not verify_only and getattr(args, 'verifier_inputs', None) is not None and not args.collect_only
        incremental = None
        if persistent:
            from tools.aot.export import reload_plan, save_verdicts
            options = SimpleNamespace(**vars(args))
            options.run, options.output = args.run/label, folder/'objects'
            options.previous_plan = old_lines
            options.constant_pools = folder/'pools.json' if batch_pools else None
            incremental = reload_plan(inputs, options)
            if not incremental['changed'] and (folder/'objects/manifest.json').is_file():
                save_verdicts(options, incremental)
                previous = json.loads((folder/'receipt.json').read_text()) if (folder/'receipt.json').exists() else {}
                return label, folder, previous.get('returncode', 0), label+'.log'
            write_if_changed(folder/'reload.json', json.dumps(incremental, indent=2)+'\n')
            command.extend(['--reload-plan', str(folder/'reload.json')])
        receipt_path = folder/'receipt.json'
        identity = dict(command=list(command), kernel_image=kernel_input)
        previous = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
        recorded = (folder/'objects/manifest.json').is_file() and (previous.get('returncode') == 0 or (
            # In a persistent tree, refused or stopped loads are the batch's
            # verdicts (objects/failures.json), kept like any made target.
            getattr(args, 'verifier_inputs', None) is not None and (folder/'objects/failures.json').is_file()))
        if verify_only:
            # A verify-only batch's verdicts are the guest's own rows. Rerun
            # it only when its guest did not return: a transport failure that
            # lost six batches then costs six batches, not the whole census
            # (2026-11-13). A verifier edit still invalidates every batch,
            # because its inputs are in `sources` below.
            completed = (not persistent and previous.get('returncode') == 0 and
                         {key: value for key, value in previous.items()
                          if key != 'returncode'} == identity and
                         (folder/'objects/verifications.json').is_file())
        else:
            completed = not persistent and {key: value for key, value in previous.items() if key != 'returncode'} == identity and recorded
        if completed:
            stamp = receipt_path.stat().st_mtime
            # The plan and pools are inputs too: they change when the batch's
            # members change.
            sources = [Path(path) for path in inputs.values()] + [folder/'pools.json', folder/'files.json']
            # The image path (every definition loaded through the one trusted load)
            # does not depend on the verifier: its verdict is a label in the
            # measurement, so a verifier edit must not invalidate the batches
            # (coordinator, 2026-11-14). A verify-only run keeps them, because
            # its verdicts ARE the verifier's answer.
            sources += [args.kernel_image, args.driver]
            if verify_only:
                sources += list(getattr(args, 'verifier_inputs', None) or [])
            completed = all(path.stat().st_mtime <= stamp for path in sources if path.exists())
        if completed and not args.collect_only and (verify_only or args.resume or getattr(args, 'verifier_inputs', None) is not None):
            # Collection runs objtool/objcopy and rewrites every JIT object.
            # A made batch already has those outputs: do not recollect it.
            from tools.aot.export import collection_modules
            collection_sources = [args.native, args.objtool, args.config, args.source_config,
                                  *collection_modules()]
            if all(path.stat().st_mtime <= stamp for path in collection_sources if path.exists()):
                return label, folder, previous['returncode'], label+'.log'
        collect = not verify_only and (args.collect_only or ((args.resume or getattr(args, 'verifier_inputs', None) is not None) and completed))
        if (verify_only or args.resume or getattr(args, 'verifier_inputs', None) is not None) and not collect and not persistent and (args.run/label).exists():
            # A cancelled extraction can contain export.rc before the object
            # files have arrived. Preserve it and run the unfinished guest.
            suffix = 0
            while (args.run/(label+f'.incomplete-{suffix:03d}')).exists():
                suffix += 1
            shutil.move(args.run/label, args.run/(label+f'.incomplete-{suffix:03d}'))
        if verify_only and not collect:
            set_aside(folder/'objects/verifications.json')
        if collect:
            command.append('--collect-only')
        (folder/('collect-command.json' if collect else 'command.json')).write_text(json.dumps(command)+'\n')
        log_name = label+('-collect.log' if collect else '.log')
        with (args.run/log_name).open('w') as stream:
            with lock:
                if stopping:
                    raise CancelledError()
                process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
                children.add(process)
            try:
                rc = process.wait()
            finally:
                with lock:
                    children.discard(process)
        temporary = receipt_path.with_suffix('.json.new')
        temporary.write_text(json.dumps(dict(identity, returncode=rc))+'\n')
        temporary.replace(receipt_path)
        return label, folder, rc, log_name

    capacity = max(1,guest_capacity(args.memory_mib, cpus=getattr(args, 'cpus', None)))
    workers = min(getattr(args, 'jobs', 1) or capacity, capacity)
    print('export batch workers:', workers, flush=True)
    executor = ThreadPoolExecutor(max_workers=workers)
    try:
        # A tree's units keep their numbers (tools/aot/extract_units.py) and
        # a batch holds a range of them, so a unit added or removed changes
        # only its own batch. Other plans are cut in order.
        numbers = [re.fullmatch(r'object-\d+_(\d+)\.o', line.split('\t')[0]) for line in plan]
        numbered = all(numbers)
        groups = {}
        for index, number in enumerate(numbers):
            groups.setdefault((int(number[1]) if numbered else index) // args.batch_size, []).append(index)
        # The active batches; folders of batches that no longer exist stay
        # untouched and out of the evidence (audit 2026-11-07 F25).
        write_if_changed(args.output/'batches.json',
                         json.dumps([f'batch-{key:03d}' for key in sorted(groups)])+'\n')
        futures = {executor.submit(batch, f'batch-{key:03d}', indices): f'batch-{key:03d}'
                   for key, indices in sorted(groups.items())}
        results = []
        for future in as_completed(futures):
            label = futures[future]
            try:
                results.append(future.result())
            except Exception as error:
                log_name = label+'.log'
                with (args.run/log_name).open('a') as stream:
                    stream.write(str(error)+'\n')
                results.append((label, args.output/label, 1, log_name))
            if verify_only:
                _, folder, rc, log_name = results[-1]
                path = folder/'objects/verifications.json'
                if not path.is_file():
                    from tools.aot.export import collect_verification
                    inputs = json.loads((folder/'files.json').read_text())
                    collect_verification(args.run/label, folder/'objects', inputs,
                                         **({'syscall_loader':True} if getattr(args,'syscall_loader',False) else {}))
                landed = json.loads(path.read_text())
                census_rows.extend(dict(row, batch=label) for row in landed)
                if rc:
                    # A batch's return code is not its coverage. The guest sets
                    # it when any load is stopped at the CPU budget or its worker
                    # is killed, and a stopped load is a verdict the batch still
                    # wrote (`budget_exceeded`, or a lost load whose row reads
                    # "load never attempted"). Only a batch that wrote fewer
                    # rows than its plan, or never attempted a planned entry,
                    # lacks rows the census needs (2026-11-16: 18 batches, all
                    # complete, aborted a 31,747-entry census).
                    planned = len((folder/'image.tsv').read_text().splitlines())
                    lost = [row for row in landed if row['status'] == 'incomplete'
                            and 'load never attempted' in (row.get('first_diagnostic') or '')]
                    if len(landed) < planned or lost:
                        failures.append(dict(batch=label, rc=rc, log=str(args.run/log_name),
                                             planned=planned, rows=len(landed),
                                             never_attempted=len(lost)))
                # Checkpoint only actual rows, without a final measurement
                # receipt. Per-batch diagnostics already live beside them.
                checkpoint = io.StringIO()
                fields = [key for key in census_rows[0] if key != 'diagnostic'] if census_rows else ['object', 'status']
                write_csv_stream(checkpoint, sorted(
                    ({key: value for key, value in row.items() if key != 'diagnostic'} for row in census_rows),
                    key=lambda row: (row['batch'], row['object'], row['program'])), fields, extrasaction='ignore')
                write_if_changed(args.output/'entries.csv', checkpoint.getvalue())
                write_if_changed(args.output/'progress.json', json.dumps(dict(
                    complete=False, completed_batches=sorted(result[0] for result in results),
                    planned_batches=len(futures), rows=len(census_rows), kernel_image=kernel_input), indent=2)+'\n')
            # Report each batch as it lands: collection above prints only
            # after every batch has finished, so a long export read like a
            # hang for twenty minutes (2026-11-13).
            print(f'{label} finished {len(results)} of {len(futures)}', flush=True)
        results.sort(key=lambda result: result[0])
        # Ordered collection retains deterministic native-alias selection.
        for label, folder, rc, log_name in results:
            if verify_only:
                print(label, 'census collected', flush=True)
                continue
            partial = rc and all((folder/'objects'/name).is_file()
                                 for name in ('manifest.json', 'failures.json'))
            if partial:
                recorded_failures = json.loads((folder/'objects/failures.json').read_text())
                failures.extend(dict(batch=label, rc=rc, function=item['function'],
                                     program=item['program'], load_error=item['load_error'],
                                     reason=item['reason'], log=str(args.run/log_name))
                                for item in recorded_failures)
                # Export can fail after a successful load (for example in
                # the JIT object writer), leaving no failed-load rows.
                failures.extend([] if recorded_failures else [
                    dict(batch=label, rc=rc, log=str(args.run/log_name))])
            if rc and not partial:
                active = set()
                serial = args.run/label/'run-serial.log.gz'
                if serial.exists():
                    for line in gzip.decompress(serial.read_bytes()).decode(errors='replace').splitlines():
                        if line.startswith('AOT load begin '):
                            active.add(line.split()[3])
                        elif line.startswith('AOT load complete '):
                            active.discard(line.split()[3])
                lines = (folder/'image.tsv').read_text().splitlines()
                failed_objects = active or {line.split('\t')[0] for line in lines}
                failures.extend(dict(batch=label, rc=rc, object=obj,
                    functions=[line.split('\t')[2] for line in lines if line.split('\t')[0] == obj],
                    log=str(args.run/log_name), serial=str(serial)) for obj in sorted(failed_objects))
            else:
                for entry in json.loads((folder/'objects/manifest.json').read_text()):
                    # Only aliases at the same native address share a body. A
                    # text section can contain several independent functions.
                    choices = bodies.get(entry['function'], set())
                    key = (next(iter(choices)) if not entry.get('new') and len(choices) == 1
                           else ('name', entry['function']))
                    old = manifests.get(key)
                    if old is None or (old['tier'] == 'trusted' and entry['tier'] == 'verified'):
                        manifests[key] = entry
            print(label, 'complete' if not rc else 'failed; see '+str(args.run/log_name), flush=True)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
        with lock:
            stopping = True
            active = list(children)
            for process in active:
                process.terminate()
        for process in active:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
        executor.shutdown(wait=True)
    if verify_only:
        if getattr(args, 'private_prototypes', False):
            summarize_private_prototypes(args.output, census_rows, getattr(args, 'previous_census', None))
        else:
            summarize_verification(args.output, census_rows, getattr(args, 'previous_census', None),
                                   getattr(args, 'baseline_manifest', None))
        write_if_changed(args.output/'transport-failures.json', json.dumps(failures, indent=2)+'\n')
        write_if_changed(args.output/'progress.json', json.dumps(dict(
            complete=not failures, completed_batches=sorted(result[0] for result in results),
            planned_batches=len(futures), rows=len(census_rows), kernel_image=kernel_input), indent=2)+'\n')
        return failures
    write_if_changed(args.output/'transport-failures.json', json.dumps(failures, indent=2)+'\n')
    write_if_changed(manifest, json.dumps(list(manifests.values()), indent=2)+'\n')
    write_if_changed(args.output/'receipt.json', json.dumps(dict(
        status='failed' if failures else 'passed', failures=failures), indent=2)+'\n')
    return failures


def target_function_rows(rows, baseline):
    """Report paper-selected functions without changing admission or pairing names."""
    document = Path(__file__).resolve().parents[2]/'docs/paper/experiments.md'
    section = document.read_text().split('## Target functions\n', 1)[1].split('\n## ', 1)[0]
    names = dict.fromkeys(re.findall(r'`([A-Za-z_][A-Za-z0-9_]*)`', section))
    entries, exported = defaultdict(list), defaultdict(set)
    for row in rows:
        entries[row['function']].append(row)
    for row in baseline:
        exported[row['function']].add(row['tier'])
    result = []
    for name in names:
        tiers = '|'.join(sorted(exported[name]))
        for row in entries[name] or [dict(function=name, status='absent')]:
            accepted = row['status'] == 'verified'
            result.append(dict(function=name,
                tier='verified' if accepted else tiers or 'unobserved',
                tier_source='normal census' if accepted else 'retained export' if tiers else 'unobserved',
                export_tier=tiers, census_status=row['status'],
                **{key: row.get(key, '') for key in ('object', 'program', 'bodies', 'native_sequence', 'source_invariant_metadata', 'first_error_class')},
                first_diagnostic='' if accepted else row.get('first_diagnostic', 'absent from prepared entry programs')))
    return result


def summarize_verification(output, rows, previous=None, baseline_manifest=None):
    """Keep refusal classes, uncertain diagnostics and infrastructure distinct."""
    rows.sort(key=lambda row: (row['batch'], row['object'], row['program']))
    classes = defaultdict(lambda: dict(entry_programs=0, bodies=0))
    for row in rows:
        key = row['status'], row['first_error_class'], row['native_sequence']
        classes[key]['entry_programs'] += 1
        classes[key]['bodies'] += row['bodies']
    table = [dict(status=status, first_error_class=kind, native_sequence=marker, **counts)
             for (status, kind, marker), counts in sorted(classes.items(),
                     key=lambda item: -item[1]['entry_programs'])]
    def write_csv(name, values, fields):
        with (output/name).open('w', newline='') as stream:
            write_csv_stream(stream, values, fields, extrasaction='ignore')
    write_csv('classes.csv', table,
              ['status', 'first_error_class', 'native_sequence', 'entry_programs', 'bodies'])
    write_csv('entries.csv', rows, [key for key in rows[0] if key != 'diagnostic'] if rows else
              ['object', 'program', 'function', 'status', 'bodies'])
    accepted = [row for row in rows if row['status'] == 'verified']
    (output/'accepted.json').write_text(json.dumps([
        {key: row[key] for key in ('object', 'program', 'function', 'bodies')} for row in accepted], indent=2)+'\n')
    (output/'diagnostics.json').write_text(json.dumps(rows, indent=2)+'\n')
    for status in ('incomplete', 'load_infrastructure', 'budget_exceeded'):
        (output/(status+'.json')).write_text(json.dumps(
            [row for row in rows if row['status'] == status], indent=2)+'\n')
    old = json.loads((previous/'accepted.json').read_text()) if previous else []
    current = {(row['object'], row['program']): row for row in rows}
    regressions = [dict(row, current_status=current.get((row['object'],row['program']), {}).get('status', 'absent'))
                   for row in old if current.get((row['object'],row['program']), {}).get('status') != 'verified']
    baseline = json.loads(baseline_manifest.read_text()) if baseline_manifest else []
    prior_verified = [row['function'] for row in baseline
                      if row['tier'] == 'verified' and Path(row['object']).name.endswith('-0.o')]
    targets = target_function_rows(rows, baseline)
    from tools.eval.whole_image.verifier_diagnostics import exported_code_bytes
    code, missing_code = exported_code_bytes(baseline) if baseline_manifest else (None, [])
    target_names = {row['function'] for row in targets}
    write_csv('target-functions.csv', targets,
              ['function', 'tier', 'tier_source', 'export_tier', 'census_status', 'object',
               'program', 'bodies', 'native_sequence', 'source_invariant_metadata', 'first_error_class', 'first_diagnostic'])
    by_function = {row['function']: row for row in rows}
    baseline_regressions = [dict(function=name, current_status=by_function.get(name, {}).get('status', 'absent'))
                            for name in prior_verified if by_function.get(name, {}).get('status') != 'verified']
    summary = dict(verified_target_functions=len({row['function'] for row in accepted if row['function'] in target_names}),
                   target_functions=len(target_names), entry_programs=len(rows),
                   bodies=sum(row['bodies'] for row in rows), bodies_note='includes private subprogram copies',
                   source_invariant_metadata_entries=sum(bool(row.get('source_invariant_metadata')) for row in rows),
                   source_invariant_metadata_verified_entries=sum(bool(row.get('source_invariant_metadata')) for row in accepted),
                   source_invariant_guarantee='option B is conditional on declared source-use invariants; metadata presence is not a visited-use count',
                   code_bytes=code, missing_exported_objects=missing_code,
                   code_definition='retained AOT x86 ELF executable sections; entry bodies and all copies separately',
                   verified_entry_programs=len(accepted), verified_bodies=sum(row['bodies'] for row in accepted),
                   caller_context_verified_entries=(sum(bool(row.get('caller_context_calls')) for row in accepted)
                       if all(row.get('caller_context_calls') is not None for row in accepted) else None),
                   configuration_file='kernel.config' if (output/'kernel.config').is_file() else None,
                   target_function_report='target-functions.csv',
                   target_function_source='docs/paper/experiments.md#target-functions',
                   target_export_manifest=str(baseline_manifest) if baseline_manifest else None,
                   classes=table, previous_census=str(previous) if previous else None,
                   regressions=regressions, baseline_verified_entry_programs=len(prior_verified),
                   baseline_manifest_regressions=baseline_regressions,
                   body_definition='libbpf func_info submitted to normal load; prepared ELF functions if load preparation failed',
                   scope='normal BPF_PROG_LOAD; JIT invoked by kernel; no trusted retry, JIT object export, AOT link or workload boot')
    (output/'receipt.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: value for key, value in summary.items() if key not in ('classes', 'regressions')}), flush=True)


def prototype_body_status(row):
    """A later independent callee failure follows a successful entry proof."""
    if row.get('prototype_entry_changed'):
        return 'entry_metadata_changed_incomplete'
    if row['status'] == 'prototype_pass':
        return 'conditionally_passed'
    if row['status'] != 'rejected':
        return 'incomplete'
    validations = re.findall(r'Validating (.*?)\(\) func#(\d+)\.\.\.', row.get('diagnostic', ''))
    if validations and int(validations[-1][1]) > 0:
        return 'conditionally_passed_copy_rejected'
    if row.get('caller_context_calls'):
        return 'not_isolated_caller_context'
    if row.get('instruction') is None or row.get('log_truncated') or row['first_error_class'].startswith('btf_') or row['first_diagnostic'] == 'callback function not static':
        return 'prototype_or_diagnostic_incomplete'
    return 'own_body_rejected'


def summarize_private_prototypes(output, rows, control=None):
    from collections import Counter
    prior = json.loads((control/'diagnostics.json').read_text()) if control else []
    before = {(row['object'], row['program']): row for row in prior}
    for row in rows:
        row['own_body_status'] = prototype_body_status(row)
        old = before.get((row['object'], row['program']))
        row['control_status'] = old['status'] if old else 'unobserved'
    targets = {row['function'] for row in target_function_rows(rows, [])}
    for name, values in [('entries.csv', rows), ('target-functions.csv', [row for row in rows if row['function'] in targets])]:
        fields = sorted({key for row in values for key in row if key != 'diagnostic'})
        with (output/name).open('w', newline='') as stream:
            write_csv_stream(stream, values, fields, extrasaction='ignore')
    (output/'diagnostics.json').write_text(json.dumps(rows, indent=2)+'\n')
    # This arm has no normal-verifier accepted set, even when BPF_PROG_LOAD succeeds.
    (output/'accepted.json').write_text('[]\n')
    current = {(row['object'], row['program']) for row in rows}
    summary = dict(mode='private_prototypes', accepted_set_published=False,
        entry_programs=len(rows), bodies_including_private_copies=sum(row['bodies'] for row in rows),
        own_body_status=dict(Counter(row['own_body_status'] for row in rows)),
        target_own_body_status=dict(Counter(row['own_body_status'] for row in rows if row['function'] in targets)),
        normal_rejected_entry_conditionally_passed=sum(row['control_status'] == 'rejected' and row['own_body_status'].startswith('conditionally_passed') for row in rows),
        control_census=str(control) if control else None,
        control_entries_absent=[dict(object=obj, program=prog) for obj, prog in before.keys() - current],
        new_entry_keys=[dict(object=obj, program=prog) for obj, prog in current - before.keys()] if control else [],
        scope='diagnostic BTF prototype call arm; every real body is checked; no trusted retry, body replacement, export, link or execution; conditional own-body passes are not verified targets')
    (output/'receipt.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary), flush=True)


def write_if_changed(path, text):
    """Keep an unchanged batch input and its time, as make needs."""
    if not path.is_file() or path.read_text() != text:
        temporary = path.with_name(path.name+'.new')
        temporary.write_text(text)
        temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('files', 'driver', 'kernel-image', 'run', 'output', 'native', 'objtool',
                 'config', 'source-config'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--constant-pools', type=Path)
    parser.add_argument('--jobs', type=int, default=0,
                        help='parallel batch guests; 0 sizes from available memory')
    parser.add_argument('--batch-size', type=int, default=2048)
    parser.add_argument('--memory-mib', type=int, default=6144,
                        help='guest RAM; 6,144 MiB held the largest verifier state measured')
    parser.add_argument('--cpus', type=int, default=4)
    parser.add_argument('--load-jobs', type=int, default=0,
                        help='concurrent object loads per guest; 0 uses its online CPUs')
    parser.add_argument('--load-cpu-seconds', type=int, default=60,
                        help='verify-only CPU seconds per load; budget_exceeded is not a verdict; 0 disables')
    parser.add_argument('--timeout-seconds', type=int, default=600,
                        help='stop after this many seconds without console output')
    parser.add_argument('--verify-only', action='store_true', help='fresh normal-verifier census of every prepared entry')
    parser.add_argument('--verifier-log-level', type=int,
                        help='normal-load log level for the userspace syscall loader; never builds the exporter')
    parser.add_argument('--syscall-loader', action='store_true',
                        help='Python direct normal-load replay from unchanged exporter-prepared syscall inputs')
    selected=parser.add_mutually_exclusive_group()
    selected.add_argument('--accepted-census', type=Path, help='reload accepted object/function pairs from this census')
    selected.add_argument('--retry-census',type=Path,
        help='replay only incomplete/load-infrastructure entries from retained diagnostics; keep prior verdicts separate')
    parser.add_argument('--sample-interval', type=int, default=1,
                        help='select every Nth accepted entry in object/function/program order, offset zero')
    parser.add_argument('--dry-run', action='store_true', help='preview selection/inputs without building or booting')
    parser.add_argument('--private-prototypes', action='store_true', help='diagnostic private BTF prototype arm, never publishes verified admissions')
    parser.add_argument('--baseline-manifest', type=Path, help='retained exports for the first census regression comparison')
    parser.add_argument('--previous-census', type=Path, help='prior census directory for regression reporting')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--resume', action='store_true',
                        help='finish completed guest outputs and run only unfinished batches')
    parser.add_argument('--jit-inputs', type=Path, nargs='*',
                        help='persistent tree: JIT engine inputs invalidate every load tier')
    parser.add_argument('--verifier-inputs', type=Path, nargs='*',
                        help='persistent tree: verifier changes retry every entry tier')
    args = parser.parse_args()
    if args.syscall_loader:
        args.verify_only = True
    if args.dry_run:
        selection=(census_selection(args.retry_census,{'incomplete','load_infrastructure'})[1]
                   if args.retry_census else accepted_selection(args.accepted_census,args.sample_interval)[1]
                   if args.accepted_census else None)
        print(json.dumps(dict(files=str(args.files), files_present=args.files.exists(),
            kernel_image=str(args.kernel_image), driver=str(args.driver), output=str(args.output),
            verifier_log_level=args.verifier_log_level, selection=selection,
            build=False, guest=False, syscall_loader=args.syscall_loader,verify_only=args.verify_only,
            driver_support='unchanged exporter prepares inputs; Python calls BPF_PROG_LOAD' if args.syscall_loader else 'not exercised by dry-run')))
        return
    if args.private_prototypes:
        args.verify_only = True
    run(args)


if __name__ == '__main__':
    main()
