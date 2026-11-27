"""Per-candidate live-apply table for item 21 (USECASE, 2026-11-25).

Reads each stage's own run directory and reports, for one candidate:
whether it applied live (and the cause when it did not), the rollback result,
the switch pause, and service integrity. Prints CSV so the numbers in the
analysis are a rendering of these files, not a transcription.

usage: report.py --tree T [--stage stage-12 ...]
"""
import argparse
import csv
import ctypes
import gzip
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

STAGES = ['stage-01', 'stage-04', 'stage-08', 'stage-09', 'stage-10', 'stage-11',
          'stage-12', 'stage-13', 'stage-14', 'stage-16', 'stage-17', 'stage-18',
          'stage-19', 'stage-20']


def read(path, name):
    p = Path(path)/name
    if p.suffix == '.gz' or not p.exists():
        g = Path(path)/(name+'.gz')
        if g.exists():
            return gzip.open(g, 'rt').read()
        return None
    return p.read_text()


def one(tree, stage, *, out=None):
    out = out or tree/'raw/usecase-applications'/f'20261125-will-update-{stage}'
    row = dict(stage=stage, applied='', cause='', rollback='',
               services_ok='', linked='', restored='')
    if not (out/'switch-workload.json').is_file():
        row['applied'] = 'not run'
        return row
    pkg = json.loads((out/'switch-workload.json').read_text()).get('package')
    if not pkg:
        row['applied'] = 'no package'
        return row
    raw = out/'run'
    log = read(out, 'run-serial.log') or ''
    receipt = read(raw, 'publication.json')
    receipt = json.loads(receipt) if receipt else None
    if receipt:
        row['linked'] = receipt.get('linked_entries')
        row['restored'] = receipt.get('restored_entries')
        ok = (receipt.get('returncode') == 0 and
              receipt.get('linked_entries') == receipt.get('restored_entries'))
        row['applied'] = 'yes' if ok else 'partial'
        if not ok:
            row['cause'] = str(receipt.get('publication_error') or
                               receipt.get('restoration_error') or 'incomplete')[:120]
        row['rollback'] = ('entry count restored' if ok else 'incomplete')
    else:
        # The run export keeps the console, not the receipt, when the guest
        # never finishes. Recover the publication from the console itself so
        # the row reports what happened rather than "no receipt".
        linked = [l.split('\t')[1] for l in log.splitlines()
                  if l.startswith('linked\t') and len(l.split('\t')) > 1]
        restored = [l.split('\t')[1] for l in log.splitlines()
                    if l.startswith('restored\t') and len(l.split('\t')) > 1]
        row['linked'] = linked[-1].strip() if linked else ''
        row['restored'] = restored[-1].strip() if restored else ''
        row['applied'] = 'yes (console)' if linked else 'no publication'
        if restored:
            row['rollback'] = ('entry count restored' if restored[-1].strip() == row['linked']
                               else f"restored {restored[-1].strip()} of {row['linked']}")
        rc = read(raw, 'publication.rc')
        if rc:
            row['cause'] = f'publication.rc={rc.strip()}'
    # Rejections are a console fact whether or not the run produced a receipt:
    # a receipt counts what was linked, not what the verifier refused.
    rejected = [l.split('\t')[1].strip() for l in log.splitlines()
                if l.startswith('verified rejection')]
    row['rejected'] = ','.join(sorted(set(rejected)))[:160]
    services = {}
    for app in ('nginx', 'database', 'redis'):
        v = read(raw, app+'.worker-rc')
        services[app] = (v or '').strip()
        row[app+'_worker_returncode'] = services[app]
    if any(services.values()):
        row['services_ok'] = all(v == '0' for v in services.values())
    for phase in ('before-publication', 'published', 'before-withdraw', 'after-withdraw'):
        v = read(raw, phase+'.integrity-rc')
        if v is not None:
            row[phase] = v.strip()
    row['finished'] = 'yes' if 'RT_COMPONENT_COMPLETE' in log else 'no'
    missing = [l.split("'")[1] for l in log.splitlines()
               if 'failed to find BTF for extern' in l]
    row['missing_externs'] = ','.join(sorted(set(missing)))[:160]
    tx = [l for l in log.splitlines() if 'actually processed' in l]
    row['pgbench_transactions'] = ''.join(c for c in tx[-1] if c.isdigit()) if tx else ''
    failed = [l for l in log.splitlines() if 'number of failed transactions' in l]
    row['pgbench_failed'] = failed[-1].split(':')[1].strip() if failed else ''
    return row


def control(log, operation):
    """The loader's own measurement of a switch: `control_ns<TAB>op<TAB>ns`."""
    for line in (log or '').splitlines():
        parts = line.split('\t')
        if len(parts) >= 3 and parts[0] == 'control_ns' and parts[1] == operation:
            return parts[2]
    return ''


def completion_jobs(plan_path, plan):
    if not plan.get('completion_jobs'):
        return []
    path = Path(plan['completion_jobs'])
    path = path if path.is_absolute() else plan_path.parent/path
    return json.loads(path.read_text())['records']


def arm_completed(out):
    # execute() writes contention.json after guest export/extraction.
    # An incomplete guest still retains its final serial/memory files.
    # A clock precheck exit has no transaction/contention record, but its
    # extracted failure and completed export establish that the guest ended.
    if read(Path(out)/'run', 'clock-not-ready') is not None:
        exported = read(out, 'run-export.json')
        if exported:
            receipt = json.loads(exported)
            if receipt.get('returncode') == 0 and receipt.get('stop_reason') == 'guest completion marker':
                return True
    return (out/'contention.json').is_file() or ((out/'run-memory.json.gz').is_file()
        and 'RT_COMPONENT_COMPLETE' not in (read(out, 'run-serial.log') or ''))


def next_completion(tree, plan_path, since_table, destination):
    """One filesystem event wakes collection; no interval or sleep polling."""
    plan = json.loads(plan_path.read_text())
    observed = {row['commit'] for row in csv.DictReader(since_table.open())
                if row.get('completion_observed') == 'True' or
                   ('completion_observed' not in row and row['run_status'] == 'receipt_observed')}
    pending = [(row['commit'], tree/'raw/usecase-applications'/('20261126-will-real-fix-'+row['commit']))
               for row in plan['records'] if row.get('package') and row['commit'] not in observed]
    jobs = [row for row in completion_jobs(plan_path, plan) if set(row['commits'])-observed]
    if not pending:
        return None

    def completed():
        for commit, out in pending:
            if arm_completed(out):
                return dict(commit=commit, directory=str(out), event='guest completion records')
        for row in jobs:
            if Path(row['receipt']).is_file():
                return dict(job=row['job'], receipt=row['receipt'], event='batch completion receipt')
        return None

    libc = ctypes.CDLL(None, use_errno=True)
    libc.inotify_init1.argtypes = [ctypes.c_int]
    libc.inotify_init1.restype = ctypes.c_int
    libc.inotify_add_watch.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
    libc.inotify_add_watch.restype = ctypes.c_int
    fd = libc.inotify_init1(os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), 'inotify_init1')
    try:
        paths = {out for _, out in pending} | {Path(row['receipt']).parent for row in jobs}
        for path in paths:
            if libc.inotify_add_watch(fd, os.fsencode(path), 0x00000008 | 0x00000080) < 0:
                raise OSError(ctypes.get_errno(), 'inotify_add_watch', str(path))
        # Recheck after registration so an export during setup is not lost.
        event = completed()
        while event is None:
            payload = os.read(fd, 65536)
            offset, relevant = 0, False
            while offset < len(payload):
                _, mask, _, length = struct.unpack_from('iIII', payload, offset)
                name = payload[offset+16:offset+16+length].split(b'\0', 1)[0]
                relevant |= bool(mask & 0x00004000) or name in (
                    b'contention.json', b'run-memory.json.gz', b'receipt.json')
                offset += 16+length
            if relevant:
                event = completed()
        destination.mkdir(parents=True, exist_ok=True)
        (destination/'completion-event.json').write_text(json.dumps(event, indent=2)+'\n')
        return event
    finally:
        os.close(fd)


def real_fixes(tree, plan_path, destination):
    """Report retained transactions, keeping loaded bodies and bindings separate."""
    from experiments.perf.attribution.applications import parse
    from tools.common import write_csv
    plan = json.loads(plan_path.read_text())
    ended_jobs = {}
    for job in completion_jobs(plan_path, plan):
        path = Path(job['receipt'])
        if path.is_file():
            ended_jobs.update((commit, str(path)) for commit in job['commits'])
    production = {}
    if plan.get('production_results'):
        path = Path(plan['production_results'])
        path = path if path.is_absolute() else plan_path.parent/path
        production = {row['commit']: row for row in json.loads(path.read_text())['records']}
    commits, functions, metrics = [], [], []
    for record in plan['records']:
        commit = record['commit']
        out = tree/'raw/usecase-applications'/('20261126-will-real-fix-'+commit)
        raw = out/'run'
        row = one(tree, commit, out=out)
        row.pop('stage')
        row.update(commit=commit, requested_functions=';'.join(p['function'] for p in record['pairs']),
                   package_entries=record['entries'], text_entry_requests=record['text_entry_requests'],
                   table_only_entries=record['table_only_entries'], source_kernel=record['source_kernel'],
                   bound_text_entries=0, restored_text_entries=0, linked_operations=0,
                   loaded_verified=0, loaded_trusted=0, run_status='not_run',
                   completion_observed=bool(record.get('package')) and arm_completed(out),
                   publication_controller_returncode=(read(raw, 'publication.rc') or '').strip(),
                   code_execution='unobserved; no entry witness in this cohort', raw=str(out))
        text = read(raw, 'publication.json')
        publication = json.loads(text) if text else None
        loads = []
        if publication is not None:
            by_program = {}
            for function in publication.get('functions', []):
                for copy in function.get('copies', []):
                    if load := copy.get('load'):
                        key = (load.get('object'), load.get('program'), load.get('target'), load.get('program_id'))
                        by_program.setdefault(key, load)
            loads = list(by_program.values())
            bound = [load for load in loads if load.get('target_binding') is not None
                     and load['target_binding'].get('error') == 0
                     and (load.get('publication') or {}).get('published')]
            row.update(bound_text_entries=len(bound),
                       restored_text_entries=sum(bool(load['publication'].get('restored')) for load in bound),
                       linked_operations=publication.get('linked_operations', 0),
                       loaded_verified=publication.get('loaded_programs', {}).get('verified', 0),
                       loaded_trusted=publication.get('loaded_programs', {}).get('trusted', 0),
                       publication_returncode=publication.get('returncode'), run_status='receipt_observed')
            if row['bound_text_entries'] or row['linked_operations']:
                row['applied'] = 'yes' if publication.get('returncode') == 0 else 'partial'
            else:
                row['applied'] = 'no runnable binding'
                row['rollback'] = 'no runnable binding to restore'
            failures = [f"{load.get('target')}: load_error={load.get('load_error')}; "
                        f"{load.get('native_rejection') or load.get('rejection') or ''}"
                        for load in loads if load.get('load_error')]
            failures += [f"{load.get('target')}: target_binding={load['target_binding']}"
                         for load in loads if (load.get('target_binding') or {}).get('error')]
            if failures:
                row['cause'] = '\n'.join(failures)[:3000]
            elif not (row['bound_text_entries'] or row['linked_operations']):
                row['cause'] = 'Loaded programs have no observed text or operations binding'
        elif not record.get('package'):
            row.update(run_status='no_retained_package', applied='no package',
                       cause='No retained post-fix entry map for: '+', '.join(record['functions_without_entries']))
            if produced := production.get(commit):
                details = []
                for attempt in produced.get('attempts', []):
                    details.append(attempt['source']+': '+(attempt.get('error') or attempt['status']))
                    details.extend(item.get('error', '') for item in attempt.get('compilation', [])
                                   if item.get('error'))
                if (produced.get('projection') or {}).get('status') == 'patch_did_not_apply':
                    details.extend(attempt['direction']+': '+attempt.get('stdout', '')+attempt.get('stderr', '')
                                   for attempt in produced['projection']['attempts'])
                row.update(production_status=produced['status'],
                           production_source_kernel=produced.get('source_kernel'),
                           cause=(produced['status']+'\n'+'\n'.join(details))[:3000])
        elif row['completion_observed']:
            row.update(run_status='guest_without_publication_receipt',
                       cause='Missing run/publication.json; publication.rc='+
                           (row['publication_controller_returncode'] or 'unobserved'),
                       publication_stderr_tail=(read(raw, 'publication.stderr') or '')[-4000:])
            if clock_failure := read(raw, 'clock-not-ready'):
                row.update(applied='unobserved',
                           cause='Guest exited before load: '+clock_failure.strip())
        else:
            row.update(run_status='transaction_unobserved', applied='unobserved', rollback='', linked='', restored='',
                       cause='First online transaction not yet observed')
            if commit in ended_jobs:
                row.update(run_status='batch_finished_without_export',
                           cause='No arm completion export; batch has ended: '+ended_jobs[commit])
        if any(load.get('load_error') and not (load.get('native_rejection') or load.get('rejection'))
               for load in loads):
            # libbpf can fail before a verifier verdict exists. Retain its
            # actual diagnostic rather than reading verified_error=0 as proof.
            row['publication_stderr_tail'] = (read(raw, 'publication.stderr') or '')[-4000:]
        log = read(raw, 'publication.stdout') or ''
        for operation, name in [('publish', 'publish_pause_ns'), ('detach', 'detach_pause_ns')]:
            row[name] = control(log, operation)
        holder_text = read(raw, 'retained-real-fix.json')
        holder = json.loads(holder_text) if holder_text else {}
        fdinfo = read(raw, 'real-fix-holder-after-withdraw.fdinfo') or ''
        row.update(holder_program_ids=';'.join(str(p['program_id']) for p in holder.get('programs', [])),
                   holder_post_withdraw_fd_program_ids=';'.join(line.split(':', 1)[1].strip()
                       for line in fdinfo.splitlines() if line.startswith('prog_id:')),
                   retained_jited_bytes=holder.get('bytes_jited', ''),
                   retained_memlock_bytes=holder.get('bytes_memlock', ''),
                   holder_acquisition_rss_bytes=holder.get('holder_rss_bytes', ''),
                   holder_release=holder.get('release', 'unobserved'))
        if read(raw, 'nginx.txt') and read(raw, 'redis.csv') and read(raw, 'database.txt'):
            try:
                parsed = parse(raw, ('nginx', 'redis', 'database'), 'postgres')
                metrics.extend(dict(commit=commit, metric=key, **value) for key, value in parsed.items())
            except (OSError, ValueError, KeyError) as error:
                row['metrics_error'] = str(error)
        build_text = read(raw, 'build-metrics.json')
        if build_text:
            build = json.loads(build_text)
            row.update(build_returncode=build.get('returncode'), build_elf_returncode=build.get('elf_returncode'),
                       build_wall_ns=build.get('wall_ns'))
        row['database_integrity_returncode'] = (read(raw, 'database-integrity.rc') or '').strip()
        for pair in record['pairs']:
            observed = [load for load in loads if load.get('target') == pair['function']]
            functions.append(dict(pair=pair['pair'], commit=commit, function=pair['function'],
                run_status=row['run_status'], retained_entry=pair['function'] not in record['functions_without_entries'],
                observed_copies=len(observed),
                load_errors=';'.join(str(load.get('load_error')) for load in observed),
                verified_errors=';'.join(str(load.get('verified_error')) for load in observed),
                normal_load_results=';'.join('rejected' if load.get('verified_error') else
                    'accepted' if load.get('program_id') and load.get('load_error') == 0
                        and load.get('execution_tier') == 'verified' else 'unobserved' for load in observed) or 'unobserved',
                trusted_retry_results=';'.join('loaded' if load.get('verified_error')
                    and load.get('program_id') and load.get('load_error') == 0 and load.get('execution_tier') == 'trusted'
                    else 'failed' if load.get('verified_error') and load.get('load_error') else 'unobserved'
                    for load in observed) or 'unobserved',
                tiers=';'.join(str(load.get('tier')) for load in observed),
                execution_tiers=';'.join(str(load.get('execution_tier', 'unobserved')) for load in observed),
                program_ids=';'.join(str(load.get('program_id')) for load in observed),
                bound_text_copies=sum(load in bound for load in observed) if publication else 0,
                reason=row['cause'], code_execution=row['code_execution']))
        commits.append(row)
    destination.mkdir(parents=True, exist_ok=True)
    for name, rows in [('commits', commits), ('functions', functions), ('metrics', metrics)]:
        fields = list(dict.fromkeys(key for row in rows for key in row))
        write_csv(destination/(name+'.csv'), rows, fields=fields or ['commit', 'metric', 'value'])
    summary = dict(research_questions=['RQ2'], requested_commits=len(commits), requested_function_pairs=len(functions),
        retained_packages=sum(bool(row.get('package')) for row in plan['records']),
        receipts_observed=sum(row['run_status'] == 'receipt_observed' for row in commits),
        completed_guest_arms=sum(row['completion_observed'] for row in commits),
        completed_without_publication_receipt=sum(row['completion_observed'] and
            row['run_status'] == 'guest_without_publication_receipt' for row in commits),
        completed_service_failures=sum(row['completion_observed'] and row['services_ok'] is False for row in commits),
        completed_integrity_failures=sum(row['completion_observed'] and any(
            row.get(key) not in (None, '', '0') for key in ('before-publication', 'published',
                'before-withdraw', 'after-withdraw', 'database_integrity_returncode')) for row in commits),
        commits_with_runnable_publication=sum(bool(row['bound_text_entries'] or row['linked_operations']) for row in commits),
        complete_publication_transactions=sum(row['applied'] == 'yes' for row in commits),
        partial_publication_transactions=sum(row['applied'] == 'partial' for row in commits),
        commits_without_retained_package=sum(row['run_status'] == 'no_retained_package' for row in commits),
        no_runnable_binding_receipts=sum(row['run_status'] == 'receipt_observed' and not
            (row['bound_text_entries'] or row['linked_operations']) for row in commits),
        C_frontends=0, image_compilation=dict(CC=0, LD=0, AR=0),
        scope='Actual retained transactions only. Unrun and missing packages stay in denominator. Loaded table-only bodies '
              'are separate from bindings. Current full caller coverage, historical-baseline correspondence and entry execution stay open.')
    (destination/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--stage', action='append', default=[])
    parser.add_argument('--real-fix-plan', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--next-since', type=Path,
                        help='collect on the next guest completion event beyond this committed commit table')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run and args.real_fix_plan is None:
        print(json.dumps(dict(stages=args.stage or STAGES, image_build=False, guest=False)))
        return
    if args.real_fix_plan is not None:
        if args.out is None:
            parser.error('--real-fix-plan requires --out')
        if args.dry_run:
            plan = json.loads(args.real_fix_plan.read_text())
            if args.next_since is not None:
                with args.next_since.open() as source:
                    since_rows = len(list(csv.DictReader(source)))
            else:
                since_rows = None
            print(json.dumps(dict(records=len(plan['records']), since_rows=since_rows,
                next_since=str(args.next_since), out=str(args.out), image_build=False, guest=False)))
            return
        if args.next_since is not None:
            next_completion(args.tree, args.real_fix_plan, args.next_since, args.out)
        real_fixes(args.tree, args.real_fix_plan, args.out)
        return
    stages = args.stage or STAGES
    rows = []
    for s in stages:
        r = one(args.tree, s)
        log = read(args.tree/'raw/usecase-applications'/f'20261125-will-update-{s}', 'run-serial.log')
        # The loader stamps `control_ns publish` per publication and
        # `control_ns detach` for the withdrawal; the last of each is the one
        # made with the workload running (`--scope-from-start`), the earlier
        # ones being boot-time passes.
        pauses = [l.split('\t')[2] for l in (log or '').splitlines()
                  if l.startswith('control_ns\tpublish\t')]
        pause = pauses[-1].strip() if pauses else ''
        r['publish_pause_ns'] = pause
        r['publish_pause_ms'] = f'{int(pause)/1e6:.3f}' if pause.isdigit() else ''
        detaches = [l.split('\t')[2] for l in (log or '').splitlines()
                    if l.startswith('control_ns\tdetach\t')]
        detach = detaches[-1].strip() if detaches else ''
        r['detach_pause_ns'] = detach
        r['detach_pause_ms'] = f'{int(detach)/1e6:.6f}' if detach.isdigit() else ''
        rows.append(r)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(sys.stdout, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow(r)


if __name__ == '__main__':
    main()
