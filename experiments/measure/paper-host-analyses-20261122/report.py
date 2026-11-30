"""Read saved definitions, git history, live outcomes and installed x86 code."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.composition.alternate import scan
from tools.aot.link import read_tiers, write_tiers
from tools.eval.measure import failure_classes, publication_outcome
from tools.common import thread_map, write_csv, read_packed_json

BASE = 'v7.1.8'
VERSION = 'c6426300d8'
RUNS = [('01-minimal', '2026-11-19', '7538567c23'),
        ('02-network', '2026-11-19', VERSION),
        ('03-filesystems', '2026-11-21', VERSION),
        ('04-isolation', '2026-11-20', VERSION)]
TOKENS = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_]\w*|[^\s]', re.S)


def switch_record(parent,name):
    packed=parent/(name+'.gz')
    return read_packed_json(packed) if packed.exists() else json.loads((parent/name).read_text())


def git(*args):
    # The kernel submodule is a blob:none partial clone, so an absent object
    # would start a 1-1.4 GB lazy fetch and an interrupted one leaves a pack.
    return subprocess.check_output(['git', '-C', str(ROOT/'kernel'), *args], text=True,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))


def text_at(revision, path):
    return git('show', revision+':'+path)


def bodies(text):
    found = defaultdict(list)
    for name, start, end in scan(text):
        tokens = [m.group() for m in TOKENS.finditer(text[start:end])
                  if not m.group().startswith(('/*', '//'))]
        if '{' not in tokens:
            continue
        brace = tokens.index('{')
        # A function-like alignment attribute can precede a global struct
        # initializer. That initializer is data, not a C function body.
        if '=' in tokens[:brace]:
            continue
        # BPF_CALL_N's first argument is the function's logical C name.
        if name.startswith('BPF_CALL_') and '(' in tokens:
            name = tokens[tokens.index('(')+1]
        found[name].append(tuple(tokens[brace:]))
    return found


def changed_file(item):
    status, path, version = item
    old = text_at(BASE, path) if status != 'A' else ''
    new = text_at(version, path) if status != 'D' else ''
    before, after = bodies(old), bodies(new)
    changed = sorted(name for name in before.keys() & after.keys()
                     if before[name] != after[name])
    added = after.keys()-before.keys()
    removed = before.keys()-after.keys()
    renames = {new_name: [old_name for old_name in removed if before[old_name] == after[new_name]]
               for new_name in added}
    return dict(status=status, file=path, old_functions=len(before), new_functions=len(after),
        changed_existing=changed, added=sorted(added), removed=sorted(removed),
        identical_body_rename_candidates={name: old for name, old in renames.items() if old},
        new_identifiers=sorted(set(re.findall(r'\b[A-Za-z_]\w*\b', new))-
                               set(re.findall(r'\b[A-Za-z_]\w*\b', old))))


def history(version, jobs):
    changes = [line.split('\t') for line in git('diff', '--no-renames', '--name-status', BASE, version).splitlines()]
    sources = [(status, path, version) for status, path in changes if path.endswith(('.c', '.h'))]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        details = list(pool.map(changed_file, sources))
    return changes, details


def kernel_changes(out, jobs):
    changes, details = history(VERSION, jobs)
    indexed = {r['file']: r for r in details}
    write_csv(out/'files.csv', [dict(status=status, file=path,
        c_function_body_changes=len(indexed.get(path, {}).get('changed_existing', [])),
        added_c_functions=len(indexed.get(path, {}).get('added', [])),
        removed_c_functions=len(indexed.get(path, {}).get('removed', []))) for status, path in changes])
    functions = [dict(file=r['file'], function=name, change=kind)
        for r in details for key, kind in [('changed_existing', 'existing_body_changed'),
            ('added', 'added'), ('removed', 'removed')] for name in r[key]]
    write_tiers(out/'functions.csv', functions)
    (out/'function-inventory.json').write_text(json.dumps(details, indent=2)+'\n')
    summary = dict(base=BASE, version=VERSION, changed_files=len(changes),
        file_statuses=dict(Counter(s for s, _ in changes)),
        c_and_header_files=len(details),
        files_changing_existing_c_bodies=sum(bool(r['changed_existing']) for r in details),
        c_translation_units_changing_existing_bodies=sum(bool(r['changed_existing']) and r['file'].endswith('.c') for r in details),
        header_files_changing_existing_bodies=sum(bool(r['changed_existing']) and r['file'].endswith('.h') for r in details),
        changed_existing_file_function_pairs=sum(len(r['changed_existing']) for r in details),
        added_file_function_pairs=sum(len(r['added']) for r in details),
        removed_file_function_pairs=sum(len(r['removed']) for r in details),
        method='Shared alternate.scan C definition spans; compare comment/whitespace-free body tokens for same file/name, preserving strings. Includes inline header bodies; does not preprocess macros/configurations or claim semantic equivalence. git show/diff only; no checkout.')
    write_csv(out/'results.csv', [dict(metric=k, value=v) for k, v in summary.items() if isinstance(v, int)])
    return summary


def added_definitions(out, jobs):
    upstream = set(git('ls-tree', '-r', '--name-only', BASE).splitlines())
    histories = {}
    for version in sorted({r[2] for r in RUNS}):
        _, changes = history(version, jobs)
        histories[version] = {r['file']: r for r in changes}
    totals, origins = [], []
    for rung, run, version in RUNS:
        path = ROOT/'experiments/measure/rungs'/rung/(run+'.csv')
        rows = [r for r in read_tiers(path) if r['record'] == 'function']
        counts = Counter()
        for row in rows:
            source, name = row['source'], row['function']
            file = source.removeprefix('/ebpfos/source/')
            changes = histories[version].get(file, {})
            names = {name, name.split('.')[0]}
            evidence = file
            if source == '/ebpfos/build/./arch/x86/include/generated/asm/syscalls_64.h' and re.fullmatch(r'resolve_\d+', name):
                category = 'project_syscall_resolver'
                evidence = 'kernel/ebpfos/rule_tasks.c __SYSCALL macro resolve_##nr'
            elif source.startswith('/ebpfos/source/') and file not in upstream:
                category = 'project_added_source_file'
            elif names.intersection(changes.get('identical_body_rename_candidates', {})):
                category = 'linux_identical_body_rename_candidate'
                evidence = json.dumps(changes['identical_body_rename_candidates'])
            elif names.intersection(changes.get('added', [])):
                category = 'project_added_function_in_upstream_file'
            elif names.intersection(changes.get('new_identifiers', [])):
                category = 'unresolved_new_identifier_in_upstream_file'
            elif file in upstream:
                category = 'linux_source_origin'
            elif source == '/ebpfos/build/arch/x86/entry/vdso/vdso64/vdso64-image.c':
                category = 'linux_generated_vdso'
                evidence = 'arch/x86/tools/vdso2c.h generator in upstream'
            else:
                category = 'unresolved_source_origin'
            counts[category] += 1
            origins.append(dict(rung=rung, kernel=version, function=name, source=source,
                                origin=category, evidence=evidence))
        totals.append(dict(rung=rung, kernel=version, denominator=len(rows),
            project_added=sum(n for k, n in counts.items() if k.startswith('project_')),
            syscall_resolvers=counts['project_syscall_resolver'],
            added_source_definitions=counts['project_added_source_file'],
            added_functions_in_upstream_files=counts['project_added_function_in_upstream_file'],
            linux_origin=sum(n for k, n in counts.items() if k.startswith('linux_')),
            identical_body_rename_candidates=counts['linux_identical_body_rename_candidate'],
            unresolved=sum(n for k, n in counts.items() if k.startswith('unresolved_'))))
    write_csv(out/'results.csv', totals)
    write_tiers(out/'definitions.csv', origins)
    return dict(base=BASE, configurations=totals,
        method='Join published denominator function/source rows to version-specific git file additions and named C function additions. Generated syscall resolver provenance is the rule_tasks.c macro. Linux-origin includes changed existing bodies; unresolved new identifiers are reported separately. Official denominator unchanged.')


def live_failures(out, jobs):
    from tools.eval.live_summary import folders, read
    totals, failures, actual = [], [], []
    for rung, run, _ in [RUNS[1], RUNS[3]]:
        report = ROOT/'experiments/measure/rungs'/rung/run
        source = report.with_suffix('.csv')
        rows = [r for r in read_tiers(source) if r['record'] == 'function']
        raw = Path(json.loads((report/'result.json').read_text())['raw'])
        for group in failure_classes(rows, include_live=True):
            failures.append(dict(rung=rung, **group, raw=str(raw)))
        counts = Counter('published_and_restored' if r.get('live_replaceable') == '1' else
            'observed_error' if r.get('live_cause', '').startswith(('load_error:', 'native_load_error:')) else
            'missing_evidence' for r in rows)
        totals.append(dict(rung=rung, denominator=len(rows),
            **{key: counts[key] for key in ('published_and_restored', 'observed_error', 'missing_evidence')}))
        for arm in ('runtime', 'aot'):
            def one(folder):
                receipt = folder/'run/transaction.json.gz'
                if not receipt.is_file():
                    return []
                data = json.loads(read(receipt))
                found = []
                for function in data.get('functions', []):
                    _, outcome = publication_outcome(function)
                    if outcome['value'] != 1:
                        found.append(dict(rung=rung, arm=arm, batch=folder.name,
                            function=function['function'], tier=function['tier'], cause=outcome['cause'],
                            transaction_returncode=data.get('returncode'), raw=str(receipt)))
                return found
            with thread_map(one, folders(raw/'live', arm, []), jobs=jobs) as mapped:
                actual.extend(row for group in mapped for row in group)
    write_csv(out/'results.csv', totals)
    write_csv(out/'failure-classes.csv', failures)
    write_tiers(out/'leaf-outcomes.csv', actual, fieldnames=['rung', 'arm', 'batch', 'function', 'tier', 'cause', 'transaction_returncode', 'raw'])
    groups = Counter((r['rung'], r['arm'], r['cause']) for r in actual)
    write_csv(out/'leaf-classes.csv', [dict(rung=r, arm=a, cause=c, entries=n) for (r, a, c), n in sorted(groups.items())])
    return dict(configurations=totals, leaf_entries_without_success=len(actual),
        method='Reuse measure.failure_classes on published rows and publication_outcome on saved leaves, with live_summary.folders selecting retained leaf halves. Same failure-class schema for network and isolation. Missing coverage notes on positive publications are not failed publications. Entry/arm counts are separate from unique denominator definitions.')


def disassembly(out, jobs, tree):
    from tools.aot.tree import wait_and_build
    marker = tree/'raw/04-isolation-restored.marker'
    raw = tree/'raw/paper-host-disassembly-20261122'
    raw.mkdir(parents=True, exist_ok=True)
    wait_and_build(tree, '04-isolation', marker, raw/'restore-wait', wait_only=True)
    image = tree/'inputs/aot.vmlinux'
    counts, functions, samples, indirect = Counter(), defaultdict(Counter), [], []
    current = ''
    command = ['llvm-objdump-18', '-d', '--no-show-raw-insn', str(image)]
    with gzip.open(raw/'disassembly.txt.gz', 'wt') as transcript:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            for line in proc.stdout:
                transcript.write(line)
                header = re.match(r'^[0-9a-f]+ <(.+)>:', line.strip())
                if header:
                    current = header[1]
                insn = re.match(r'^\s*([0-9a-f]+):\s+(call\w*)\s+(.+)', line)
                if not insn:
                    continue
                operand = insn[3]
                kind = 'indirect' if operand.startswith('*') else 'direct'
                counts[kind] += 1
                functions[current][kind] += 1
                record = dict(function=current, address=insn[1], kind=kind, instruction=insn[2]+' '+operand)
                if kind == 'indirect':
                    indirect.append(record)
                if len(samples) < 80 or current in ('do_syscall_64', 'x64_sys_call'):
                    samples.append(record)
            diagnostic = proc.stderr.read()
            code = proc.wait()
            (out/'objdump.stderr').write_text(diagnostic)
            if code:
                raise subprocess.CalledProcessError(code, command)
    write_csv(out/'results.csv', [dict(kind=k, calls=counts[k]) for k in ('direct', 'indirect')])
    write_tiers(out/'functions.csv', [dict(function=f, direct=c['direct'], indirect=c['indirect']) for f, c in sorted(functions.items())])
    write_csv(out/'samples.csv', samples)
    write_tiers(out/'indirect-calls.csv', indirect,
                fieldnames=['function', 'address', 'kind', 'instruction'])
    stat = image.stat()
    return dict(image=str(image), size=stat.st_size, mtime_ns=stat.st_mtime_ns, command=command,
        raw_disassembly=str(raw/'disassembly.txt.gz'),
        calls=dict(counts), functions_with_calls=len(functions),
        limitation='Static x86 call-site inventory only, not dynamic counts. Native Linux callbacks and compiler indirect boundaries may also be indirect; inspect their callers before attributing all indirect calls to syscall task-table dispatch. No claim of execution or absence of other indirection from a selected sample.')


def application_results(out, tree, run):
    """Publish the existing application's saved pair summary and observations."""
    raw = tree/'raw/attribution'/run
    summary = json.loads((raw/'summary.json').read_text())
    write_csv(out/'results.csv', summary)
    paired=(raw/'pairs.csv').is_file()
    records='pairs.csv'if paired else'arms.csv'
    shutil.copyfile(raw/records,out/records)
    if paired:
        first=next(csv.DictReader((raw/records).open()))
        images=('stock','native','aot') if 'stock' in first else ('native','aot')
    else:images=tuple(sorted({row['image']for row in csv.DictReader((raw/records).open())}))
    memory, host, programs = [], [], []
    for cycle in sorted(raw.glob('cycle*'), key=lambda p: int(p.name[5:])):
        for arm in images:
            folder = cycle/arm
            where = dict(pair=int(cycle.name[5:]), arm=arm)
            for phase in ('before', 'after'):
                path = folder/arm/('meminfo-'+phase+'-apps.gz')
                values = dict(line.split(':', 1) for line in gzip.decompress(path.read_bytes()).decode().splitlines())
                memory.append(dict(**where, phase=phase,
                    **{key+'_KiB': int(values[key].split()[0]) for key in ('MemTotal', 'MemAvailable', 'Slab')}))
            c = json.loads((folder/'contention.json').read_text())
            host.append(dict(**where, host_samples=c.get('host_samples'), host_load1_max=c.get('host_load1_max'),
                window_seconds=c.get('host_window_seconds'), vcpu_runqueue_wait_ms=c.get('host_vcpu_runqueue_wait_ms'),
                guest_steal_fraction=c.get('guest_cpu_counters', {}).get('cpu', {}).get('steal_fraction')))
            path = folder/arm/'program-counts.jsonl.gz'
            samples = [json.loads(line) for line in gzip.decompress(path.read_bytes()).decode().splitlines()]
            last = samples[-1] if samples else {}
            programs.append(dict(**where, samples=len(samples),
                positive_named_definitions_observed=len(last.get('positive_named_definitions_observed', [])),
                total_executed_definitions=last.get('total_executed_definitions'),
                observation_errors=sum(len(s.get('errors', [])) for s in samples)))
    write_csv(out/'meminfo.csv', memory)
    write_csv(out/'host-load.csv', host)
    write_csv(out/'executed-counts.csv', programs)
    return dict(raw=str(raw), summary=summary, arms=len(host), memory_records=len(memory),paired=paired,
        scope='Read completed producer summary/pairs; preserve every arm and host load, no guest or build. '
              'Positive registered BPF names are observations; total_executed_definitions remains unknown for static AOT bodies.')


def case_results(out, tree, manifest, case):
    """Read completed case producers, including failed application outcomes."""
    spec = json.loads(manifest.read_text())
    rows, throughput, jobs = [], [], []
    for request in spec['jobs']:
        if case == 2 and not request['id'].startswith('case2-'):
            continue
        queue = request['queue']
        receipt = Path(queue['receipt'])
        result = json.loads(receipt.read_text())
        log = (receipt.parent/'worker.log').read_text()
        jobs.append(dict(job=queue['job'], returncode=result['returncode'],
            **{name:len(re.findall(r'^\s*'+name+r'\s', log, re.M)) for name in ('CC','LD','AR')}))
        if case == 2:
            run = next(x.split('=',1)[1] for x in request['submit_argv'] if x.startswith('PERF_RUN='))
            for image in ('native', 'aot'):
                raw = tree/'raw/attribution'/run/'component-verify'/image/'verdict/verifications.json'
                for row in json.loads(raw.read_text()):
                    rows.append(dict(job=queue['job'], version=request['id'], image=image,
                        **{k:row.get(k) for k in ('function','status','load_error','first_error_class',
                                                 'first_diagnostic','log_truncated')}, raw=str(raw)))
            continue
        raw = (tree/'raw/case1'/request['run'] if request.get('run') else
               Path(request['command'][request['command'].index('--raw')+1]))
        if request.get('kind') == 'config':
            for row in csv.DictReader((raw/'claim.csv').open()):
                publication = json.loads(row['publication_json']) if row['publication_json'] else {}
                rows.append(dict(job=queue['job'], image=request['image'], arm=row['arm'], boot=row['boot'],
                    **{key:row.get(key) for key in ('mmap_min_addr','peer_status','peer_low_ok','peer_low_errno',
                                                   'selected_status','selected_low_ok','selected_low_errno')},
                    published=publication.get('linked_entries'), restored=publication.get('restored_entries'),
                    loaded_verified=publication.get('loaded_programs',{}).get('verified'),
                    loaded_trusted=publication.get('loaded_programs',{}).get('trusted'),
                    publication_error=publication.get('publication_error'),
                    restoration_error=publication.get('restoration_error'), raw=str(raw)))
        else:
            for row in csv.DictReader((raw/'throughput.csv').open()):
                publication=json.loads(row['publication']) if row['publication'] else {}
                folder=raw/row['arm']/('boot-%02d'%int(row['boot']))/'run/case1-throughput'
                path=folder/'database-server.log.gz'
                text=gzip.decompress(path.read_bytes()).decode(errors='replace') if path.exists() else ''
                errors=[line for line in text.splitlines() if 'ldimm64 failed to find' in line]
                throughput.append(dict(job=queue['job'], image=request['image'],
                    **{k:row.get(k) for k in ('arm','boot','warm_rate','measured_rate','seconds','duration')},
                    publication_recorded=int(bool(row['publication'])),
                    published=publication.get('linked_entries'), restored=publication.get('restored_entries'),
                    loaded_verified=publication.get('loaded_programs',{}).get('verified'),
                    loaded_trusted=publication.get('loaded_programs',{}).get('trusted'),
                    publication_error=publication.get('publication_error'),
                    restoration_error=publication.get('restoration_error'),
                    import_diagnostic='; '.join(dict.fromkeys(errors)), raw=str(folder)))
    write_csv(out/'results.csv', rows or throughput)
    write_csv(out/'jobs.csv', jobs)
    if case == 1:
        write_csv(out/'throughput.csv', throughput)
    return dict(case=case, records=len(rows), throughput_records=len(throughput), jobs=jobs,
        scope='Host-only read of every completed producer. Job success is separate from workload '
              'success; missing throughput and actual trusted loads remain explicit.')


def correctness_results(out, raw):
    """Keep the existing case comparison and registered-counter observations."""
    rows = list(csv.DictReader((raw/'results.csv').open()))
    write_csv(out/'results.csv', rows)
    for name in ('differences.csv', 'unpaired.csv', 'incomplete.json', 'images.json'):
        if (raw/name).exists():
            shutil.copyfile(raw/name, out/name)
    programs = []
    for arm in ('native', 'aot'):
        folder = raw/arm/'run'
        path = folder/'program-counts.jsonl.gz'
        samples = [json.loads(line) for line in gzip.decompress(path.read_bytes()).decode().splitlines()]
        last = samples[-1] if samples else {}
        enabled = folder/'bpf-stats-enable.rc.gz'
        programs.append(dict(arm=arm, samples=len(samples),
            stats_enable_rc=gzip.decompress(enabled.read_bytes()).decode().strip() if enabled.exists() else None,
            positive_named_definitions_observed=len(last.get('positive_named_definitions_observed', [])),
            total_executed_definitions=last.get('total_executed_definitions'),
            observation_errors=sum(len(sample.get('errors', [])) for sample in samples)))
    write_csv(out/'executed-counts.csv', programs)
    return dict(raw=str(raw), cases=len(rows), compared=sum(r['compared']=='True' for r in rows),
        same=sum(r['same']=='True' for r in rows),
        native_returncodes=dict(Counter(r['native_rc'] for r in rows)),
        aot_returncodes=dict(Counter(r['aot_rc'] for r in rows)),
        program_observations=programs,
        scope='Existing producer verdict comparison; matching failure/skip outcomes count as identical. '
              'Registered counters leave the complete static-AOT execution total unknown.')


def case4_results(out, tree, manifest):
    """Separate global entry replacement from operations/application outcomes."""
    jobs=json.loads(manifest.read_text())['case4_runs']
    def read_job(job):
        rows, metrics, handles, checks, timings, clients, host, memory = [], [], [], [], [], [], [], []
        queue=job['queue']; receipt_path=Path(queue['receipt'])
        completed=json.loads(receipt_path.read_text())
        worker=receipt_path.with_name('worker.log').read_text()
        worker_row=dict(job=queue['job'],returncode=completed['returncode'],
            **{name:len(re.findall(r'^\s*'+name+r'\s',worker,re.M)) for name in ('CC','LD','AR')})
        parent=tree/'raw/usecase-applications'/job['run']; raw=parent/'run'
        identity=dict(job=queue['job'],run=job['run'],image=job.get('image'),raw=str(raw))
        kernel=gzip.decompress((raw/'kernel.log.gz').read_bytes()).decode(errors='replace')
        unresolved=';'.join(dict.fromkeys(re.findall(r'native sequence unresolved symbol (\S+)',kernel)))
        for phase,name in [('global_map_create','map-create-publication'),('operations','publication')]:
            path=raw/(name+'.json.gz')
            receipt=json.loads(gzip.decompress(path.read_bytes())) if path.exists() else {}
            loads=[copy['load'] for function in receipt.get('functions',[])
                   for copy in function.get('copies',[]) if copy.get('load')]
            rows.append(dict(**identity,phase=phase,receipt_recorded=int(path.exists()),
                **{key:receipt.get(key) for key in ('returncode','linked_entries','restored_entries',
                    'linked_operations','restored_operations','publication_error','restoration_error')},
                loaded_verified=receipt.get('loaded_programs',{}).get('verified'),
                loaded_trusted=receipt.get('loaded_programs',{}).get('trusted'),
                recorded_load_errors=';'.join(sorted({str(load.get('load_error')) for load in loads})),
                unresolved_native_symbols=unresolved,
                application_done=int((raw/'done.gz').exists())))
        path=parent/'switch-metrics.json'
        if path.exists() or path.with_name(path.name+'.gz').exists():
            for name,value in switch_record(parent,path.name)['metrics'].items():
                metrics.append(dict(**identity,metric=name,value=value['value'],unit=value['unit'],
                    errors=json.dumps(value.get('errors',{}),sort_keys=True)))
        path=parent/'switch-observations.json'
        if path.exists() or path.with_name(path.name+'.gz').exists():
            for phase,apps in switch_record(parent,path.name)['active_clients'].items():
                clients.extend(dict(**identity,phase=phase,application=app,active=active)
                               for app,active in apps.items())
        path=raw/'file-choices.csv.gz'
        if path.exists():
            handles=[dict(**identity,**row) for row in csv.DictReader(
                gzip.decompress(path.read_bytes()).decode().splitlines())]
        path=parent/'run-serial.log.gz'
        if path.exists():
            console=gzip.decompress(path.read_bytes()).decode(errors='replace')
            checks=[dict(**identity,handle=handle,phase=phase,bytes=int(size))
                for phase,handle,size in re.findall(r'FILE_SPLICE_BYTES_OK (\S+) (\S+) bytes=(\d+)',console)]
        for path in sorted(raw.glob('*.rc.gz')):
            checks.append(dict(**identity,handle=path.name.removesuffix('.rc.gz'),phase='returncode',
                bytes='',returncode=gzip.decompress(path.read_bytes()).decode().strip()))
        path=raw/'publication.stdout.gz'
        if path.exists():
            stdout=gzip.decompress(path.read_bytes()).decode(errors='replace')
            timings=[dict(**identity,operation=operation,nanoseconds=int(ns))
                for operation,ns in re.findall(r'^control_ns\t(\w+)\t(\d+)$',stdout,re.M)]
        path=parent/'contention.json'
        if path.exists():
            record=json.loads(path.read_text())
            host.append(dict(**identity,host_load1_max=record.get('host_load1_max'),
                host_samples=record.get('host_samples'),host_window_seconds=record.get('host_window_seconds'),
                sampled_vcpu_wait_ns=sum(r.get('runqueue_wait_ns',0) for r in
                    record.get('host_vcpu_scheduler_deltas',[]))))
        for path in sorted(raw.glob('meminfo-*.gz')):
            record=dict(re.findall(r'^(MemTotal|MemAvailable|Slab):\s+(\d+)\s+kB',
                gzip.decompress(path.read_bytes()).decode(),re.M))
            memory.append(dict(**identity,phase=path.name.removesuffix('.gz'),**record))
        return rows,worker_row,metrics,handles,checks,timings,clients,host,memory
    with thread_map(read_job,jobs) as results:
        observed=list(results)
    rows=[r for result in observed for r in result[0]]
    workers=[result[1] for result in observed]
    write_csv(out/'results.csv',rows)
    write_csv(out/'jobs.csv',workers)
    for index,name in enumerate(('applications','handles','checks','control-timings','active-clients','host','memory'),2):
        values=[r for result in observed for r in result[index]]
        if values:
            write_csv(out/(name+'.csv'),values,fields=list(dict.fromkeys(k for r in values for k in r)))
    return dict(runs=len(jobs),records=len(rows),scope='Global map_create entry-link receipts, inner '
        'operations load receipts and application completion remain separate. Control-call timings '
        'are not global switching pauses; finite byte/handle observations and single shared-host '
        'application windows do not establish arbitrary per-request selection or a causal performance ratio.')


def rule_results(out, tree, manifest):
    """Read real-application timing bins and actual rule publication receipts."""
    rows, phases, transactions = [], [], []
    plan = json.loads(manifest.read_text())
    for job in plan['jobs']:
        if not job['id'].startswith('rules-'):
            continue
        argv=job['command']; run=argv[argv.index('--run')+1]
        image=argv[argv.index('--image')+1]; rules=int(argv[argv.index('--rules')+1])
        raw=tree/'raw/driver-upgrade'/run
        result=json.loads((raw/'result.json').read_text())
        host=json.loads((raw/'host-results.json').read_text())
        contention=json.loads((raw/'contention.json').read_text())
        rows.append(dict(image=image, requested_rules=rules, passed=result['passed'],
            transactions=len(result['transactions']), errors=len(host['errors']),
            mismatched_keys=len(host['mismatched_keys']), keys_checked=host['keys_checked'],
            host_load1_max=contention.get('host_load1_max'),
            vcpu_runqueue_wait_ms=contention.get('host_vcpu_runqueue_wait_ms'),raw=str(raw)))
        for tx in result['transactions']:
            receipt=tx['receipt']
            transactions.append(dict(image=image, requested_rules=rules, file=tx['file'],
                **{key:receipt.get(key) for key in ('returncode','linked_entries','restored_entries',
                                                   'publication_error','restoration_error')},
                loaded_verified=receipt.get('loaded_programs',{}).get('verified'),
                loaded_trusted=receipt.get('loaded_programs',{}).get('trusted')))
        grouped=defaultdict(list)
        for row in csv.DictReader((raw/'timeline.csv').open()):
            grouped[(row['application'],row['device'],row['phase'])].append(row)
        for (application,device,phase),bins in grouped.items():
            tails=[float(r['p99_ms']) for r in bins if r['p99_ms']]
            phases.append(dict(image=image, requested_rules=rules, application=application,
                device=device, phase=phase, one_second_bins=len(bins),
                completed=sum(int(r['completed']) for r in bins),
                completions_per_bin=sum(int(r['completed']) for r in bins)/len(bins),
                median_bin_p99_ms=statistics.median(tails) if tails else None,
                maximum_bin_p99_ms=max(tails) if tails else None))
    write_csv(out/'results.csv',rows);write_csv(out/'phases.csv',phases)
    write_csv(out/'transactions.csv',transactions)
    return dict(arms=len(rows),transactions=len(transactions),rows=rows,
        scope='Single fixed run per image/rule count. Phase bins follow host-received events; '
              'transition/drain bins are retained separately. Median bin p99 is not whole-window p99; '
              'shared-host observations do not isolate a causal rule cost.')


def guest_context(root,identity,run_dir='run'):
    host=json.loads((root/'contention.json').read_text())
    row=dict(**identity,host_load1_max=host.get('host_load1_max'),host_samples=host.get('host_samples'),
        host_window_seconds=host.get('host_window_seconds'),vcpu_wait_ms=host.get('host_vcpu_runqueue_wait_ms'))
    memory=[]
    for path in sorted((root/run_dir).glob('meminfo-*.gz')):
        values=dict(re.findall(r'^(MemTotal|MemAvailable|Slab):\s+(\d+)\s+kB',
            gzip.decompress(path.read_bytes()).decode(),re.M))
        memory.append(dict(**identity,phase=path.name[:-3],**values))
    return row,memory


def context_results(out,tree,manifest):
    records=json.loads(manifest.read_text())['arms']
    def arm(record):
        return guest_context(tree/'raw/usecase-applications'/record['run'],
            dict(image=record['image'],run=record['run']))
    with thread_map(arm,records) as values:observed=list(values)
    write_csv(out/'host.csv',[v[0] for v in observed])
    write_csv(out/'memory.csv',[row for v in observed for row in v[1]])
    return dict(arms=len(records),memory_snapshots=sum(len(v[1]) for v in observed))


def compilation_results(out, tree, run):
    """Project completed guest builds and their host/memory observations."""
    root=tree/'raw'/run
    def arm(path):
        metric=json.loads((path/'metrics.json').read_text())
        host=json.loads((path/'contention.json').read_text())
        row=dict(cycle=int(path.parent.name.split('-')[1]),image=path.name,
            wall_seconds=metric['wall_ns']/1e9,returncode=metric['returncode'],
            library_bytes=metric['library_bytes'],elf_returncode=metric['elf_returncode'],
            child_user_seconds=metric['child_user_seconds'],child_system_seconds=metric['child_system_seconds'],
            maximum_child_rss_kib=metric['maximum_child_rss_kib'],
            host_load1_max=host.get('host_load1_max'),host_samples=host.get('host_samples'),
            vcpu_wait_ms=host.get('host_vcpu_runqueue_wait_ms'),raw=str(path))
        row.update(workload=metric.get('workload','libbpf'),
                   validation_returncode=metric.get('validation_returncode',metric.get('elf_returncode')))
        capture=out/(path.parent.name+'-'+path.name);capture.mkdir(exist_ok=True)
        for name in ('build.log.gz','build-metrics.json.gz','build-elf.txt.gz'):
            source=path/'run'/name
            if source.exists():shutil.copyfile(source,capture/name)
        memory=[]
        for file in sorted((path/'run').glob('meminfo-*.gz')):
            values=dict(re.findall(r'^(MemTotal|MemAvailable|Slab):\s+(\d+)\s+kB',
                gzip.decompress(file.read_bytes()).decode(),re.M))
            memory.append(dict(cycle=row['cycle'],image=path.name,phase=file.name[:-3],**values))
        return row,memory
    with thread_map(arm,[p.parent for p in sorted(root.glob('cycle-*/*/metrics.json'))]) as values:
        observed=list(values)
    rows=[value[0] for value in observed]
    write_csv(out/'results.csv',rows)
    write_csv(out/'memory.csv',[row for value in observed for row in value[1]])
    ratios=[]
    for cycle in sorted({row['cycle'] for row in rows}):
        pair={r['image']:r for r in rows if r['cycle']==cycle}
        if 'aot' in pair and 'native' in pair:
            row=dict(cycle=cycle,aot_over_native=pair['aot']['wall_seconds']/pair['native']['wall_seconds'])
            if 'stock' in pair:
                row.update(aot_over_stock=pair['aot']['wall_seconds']/pair['stock']['wall_seconds'],
                           native_over_stock=pair['native']['wall_seconds']/pair['stock']['wall_seconds'])
            ratios.append(row)
    write_csv(out/'pairs.csv',ratios,fields=list(ratios[0]) if ratios else ['cycle','aot_over_native'])
    triple_summary={}
    if ratios and 'aot_over_stock' in ratios[0]:
        for field in ('aot_over_stock','native_over_stock','aot_over_native'):
            values=[r[field] for r in ratios]
            triple_summary.update({field+'_median':statistics.median(values),
                field+'_min':min(values),field+'_max':max(values)})
    return dict(arms=len(rows),pairs=len(ratios),successful=sum(r['returncode']==0 and r['elf_returncode']==0 for r in rows),
        paired_wall_ratio_median=statistics.median(r['aot_over_native'] for r in ratios) if ratios else None,
        paired_wall_ratio_min=min((r['aot_over_native'] for r in ratios),default=None),
        paired_wall_ratio_max=max((r['aot_over_native'] for r in ratios),default=None),
        native_median_seconds=statistics.median(r['wall_seconds'] for r in rows if r['image']=='native') if any(r['image']=='native'for r in rows) else None,
        aot_median_seconds=statistics.median(r['wall_seconds'] for r in rows if r['image']=='aot') if any(r['image']=='aot'for r in rows) else None,
        **triple_summary,
        host_load_min=min(r['host_load1_max'] for r in rows),host_load_max=max(r['host_load1_max'] for r in rows),
        scope='Installed-toolchain guest workload inside unchanged Native/AOT boots. '
              'Shared-host paired wall ratios retain all arms. Kernel/toolchain/application executables remain as built.')


def component_preparation_results(out, tree, run):
    root=tree/'raw'/run
    prepared=json.loads((root/'preparation.json').read_text())
    rows=[];failures=[]
    for version,record in prepared['versions'].items():
        producer_failures=record.get('producer_failures')
        if producer_failures is None:
            retained=root/('compiler-'+version)/'producer-failures.json'
            producer_failures=json.loads(retained.read_text()) if retained.exists() else None
        rows.append(dict(version=version,components=len(prepared['components']),entries=record['entries'],
            objects=record['objects'],code_bytes=record['code_bytes'],native=len(record['native']),
            producer_failures=len(producer_failures) if producer_failures is not None else None,package=record['package']))
        def failure(item):
            path=Path(item['logs'])/'compose.log'
            text=path.read_text() if path.exists() else item['reason']
            lines=[line for line in text.splitlines() if 'mismatch' in line or 'missing' in line or 'error:' in line]
            return dict(version=version,component=item['component'],members=len(item['members']),
                stage=item['stage'],diagnostic=lines[-1] if lines else text[-500:].strip(),raw=str(path))
        with thread_map(failure,producer_failures or []) as values:
            failures.extend(values)
    write_csv(out/'results.csv',rows);write_csv(out/'failures.csv',failures,
        fields=['version','component','members','stage','diagnostic','raw'])
    classified=Counter((r['version'],r['diagnostic']) for r in failures)
    write_csv(out/'classes.csv',[dict(version=v,diagnostic=d,components=n) for (v,d),n in sorted(classified.items())],
              fields=['version','diagnostic','components'])
    projected=[];unrepresented=[]
    for path in sorted((root/'candidate-units').rglob('source-native-pointer-fields.json')):
        unit=str(path.parent.relative_to(root/'candidate-units'));record=json.loads(path.read_text())
        projected.extend(dict(unit=unit,**row)for row in record['changes'])
        unrepresented.extend(dict(unit=unit,**row)for row in record['unrepresented'])
    write_csv(out/'native-pointer-fields.csv',projected,
        fields=['unit','function','argument','byte_offset','source_loads','source_calls','native_calls','declaration'])
    write_csv(out/'native-pointer-unrepresented.csv',unrepresented,
        fields=['unit','function','argument','byte_offset','reason'])
    for name in ('preparation.json','release-selection.json'):
        source=root/name
        if source.exists():(out/(name+'.gz')).write_bytes(gzip.compress(source.read_bytes()))
    return dict(rows=rows,scope='Successful producer outputs form partial packages. Producer failures are '
        'separate from native backend exceptions; whole-subsystem composition and live execution remain unestablished.')


def request_results(out, tree, manifest):
    plan=json.loads(manifest.read_text())
    def arm(record):
        root=tree/'raw/usecase-applications'/record['run'];raw=root/'run'
        rows=[];receipts=[];witness=[]
        for phase in ('baseline','generic','specialized','rollback'):
            grouped={False:[],True:[]}
            name='request-'+phase+'-measured.jsonl.gz'
            with gzip.open(raw/name,'rt') as stream:
                for line in stream:
                    row=json.loads(line);grouped[row['selected']].append(row)
            duration=json.loads(gzip.decompress((raw/('request-'+phase+'-measured.json.gz')).read_bytes()))['seconds']
            for selected,values in grouped.items():
                row=dict(image=record['image'],phase=phase,selected=selected,requests=len(values),
                    byte_mismatches=sum(not v['byte_match'] for v in values),duration_seconds=duration,
                    requests_per_second=len(values)/duration,workers=' '.join(str(n) for n in sorted({v['worker'] for v in values})))
                for key in ('http_ns','request_ns','queue_ns','move_in_ns','move_out_ns','move_write_ns'):
                    ordered=sorted(v[key] for v in values)
                    row[key+'_median']=statistics.median(ordered)
                    row[key+'_p99']=ordered[min(len(ordered)-1,math.ceil(len(ordered)*.99)-1)]
                rows.append(row)
            if phase in ('generic','specialized'):
                receipt=json.loads(gzip.decompress((raw/(phase+'-publication.json.gz')).read_bytes()))
                receipts.append(dict(image=record['image'],phase=phase,returncode=receipt['returncode'],
                    linked_operations=receipt['linked_operations'],restored_operations=receipt['restored_operations'],
                    actual_verified=receipt['loaded_programs']['verified'],actual_trusted=receipt['loaded_programs']['trusted']))
        path=tree/'raw/usecase-applications'/record['witness_run']/'witness.json'
        if path.exists():
            registers=json.loads(path.with_name('registers.json').read_text())
            rcx=next(row for row in registers['order'] if row[0]=='rcx')
            for row in json.loads(path.read_text()):
                witness.append(dict(image=record['image'],phase=row['phase'],program_id=row['program_id'],
                    hardware_hit=row.get('hardware_hit'),task_comm=row.get('task_comm'),task_pid=row.get('task_pid'),
                    completed=row.get('guest_completed'),error=row.get('observer_error'),
                    length_argument=int.from_bytes(bytes.fromhex(row['registers_reply'][rcx[2]*2:(rcx[2]+rcx[3])*2]),'little')
                        if row.get('hardware_hit') else None,raw=str(path)))
        return rows,receipts,witness
    with thread_map(arm,plan['arms']) as values:observed=list(values)
    rows=[row for value in observed for row in value[0]]
    write_csv(out/'results.csv',rows)
    write_csv(out/'publications.csv',[row for value in observed for row in value[1]])
    witnesses=[row for value in observed for row in value[2]]
    if witnesses:write_csv(out/'witness.csv',witnesses)
    ratios=[]
    for image in ('native','aot'):
        for selected in (False,True):
            by={r['phase']:r for r in rows if r['image']==image and r['selected']==selected}
            for phase in ('generic','specialized','rollback'):
                ratios.append(dict(image=image,selected=selected,phase=phase,
                    median_http_cost_vs_baseline=by[phase]['http_ns_median']/by['baseline']['http_ns_median'],
                    median_request_cost_vs_baseline=by[phase]['request_ns_median']/by['baseline']['request_ns_median'],
                    median_request_cost_vs_generic=by[phase]['request_ns_median']/by['generic']['request_ns_median']))
    write_csv(out/'ratios.csv',ratios)
    return dict(requests=sum(r['requests'] for r in rows),byte_mismatches=sum(r['byte_mismatches'] for r in rows),
        arms=len(plan['arms']),witness_rows=len(witnesses),scope='Four nginx workers, four clients and 32 '
        'persistent connections with one leased data request per serving worker. Timed phases exclude debugger '
        'pauses. Per-class latency includes HTTP and separately records worker-lease/move cost. '
        'Finite sequential phase ratios on a shared host are observations rather than causal speedup estimates.')


def corun_results(out, tree, manifest):
    plan=json.loads(manifest.read_text())
    def arm(record):
        root=tree/'raw/usecase-applications'/record['run'];raw=root/'run'
        identity=dict(image=record['image'],arm=record['arm'])
        data=switch_record(root,'switch-metrics.json')
        build=json.loads((root/'build-metrics.json').read_text())
        rows=[dict(**identity,application=name,metric=value['value'],unit=value['unit'],
            errors=json.dumps(value['errors'],sort_keys=True)) for name,value in data['metrics'].items()]
        publication=data['publication']
        result=dict(**identity,build_seconds=build['wall_ns']/1e9,build_returncode=build['returncode'],
            elf_returncode=build['elf_returncode'],library_bytes=build['library_bytes'],
            linked_entries=publication['linked_entries'] if publication else 0,
            restored_entries=publication['restored_entries'] if publication else 0,
            actual_trusted=publication['loaded_programs']['trusted'] if publication else 0,
            actual_verified=publication['loaded_programs']['verified'] if publication else 0,
            build_start=float(gzip.decompress((raw/'build-start.uptime.gz').read_bytes()).split()[0]),
            build_end=float(gzip.decompress((raw/'build-end.uptime.gz').read_bytes()).split()[0]))
        overlaps=[]
        for app in ('nginx','redis','database'):
            start=float(gzip.decompress((raw/(app+'.client-start.gz')).read_bytes()).split()[0])
            end=float(gzip.decompress((raw/(app+'.client-end.gz')).read_bytes()).split()[0])
            overlaps.append(dict(**identity,application=app,client_start=start,client_end=end,
                overlap_seconds=max(0,min(end,result['build_end'])-max(start,result['build_start']))))
        context,memory=guest_context(root,identity)
        result.update({key:context[key] for key in ('host_load1_max','vcpu_wait_ms')})
        return result,rows,overlaps,memory
    with thread_map(arm,plan['arms']) as values:observed=list(values)
    for index,name in enumerate(('results','services','overlap','memory')):
        write_csv(out/(name+'.csv'),[row for value in observed for row in ([value[index]] if index==0 else value[index])])
    return dict(arms=len(observed),successful_builds=sum(v[0]['build_returncode']==0 and v[0]['elf_returncode']==0 for v in observed),
        scope='One Native/AOT concurrent-control and scoped-logic arm each. Frozen service windows/Redis '
        'request counts and guest build parameters stay unchanged; overlap and tails are finite shared-host observations.')


def wine_results(out,tree,manifest):
    plan=json.loads(manifest.read_text())
    def arm(record):
        root=tree/'raw/case1-wine-overlay-20261123'/record['image']/record['arm']
        observed=json.loads((root/'wine-results.json').read_text())
        identity=dict(image=record['image'],arm=record['arm'])
        publication_path=root/'run/publication.json.gz'
        publication=json.loads(gzip.decompress(publication_path.read_bytes())) if publication_path.exists() else None
        rows=[]
        for name,value in observed.items():
            # ctypes c_void_p returns None for the successful address zero.
            # Keep the original recorded field alongside its interpretation.
            address=value['mmap_address'];normalized=0 if address is None else address
            rows.append(dict(**identity,worker=name,uid=value['uid'],reported_address=address,
                normalized_address=normalized,reported_low_mapping=value['low_mapping'],
                low_mapping=normalized==0,mmap_errno=value['mmap_errno'],
                registry_values=value['registry_values'],matched_values=value['matched_values'],
                import_rc=value['operations'][0]['returncode'],query_rc=value['operations'][1]['returncode'],
                import_ns=value['operations'][0]['wall_ns'],query_ns=value['operations'][1]['wall_ns'],
                total_ns=value['wall_ns'],linked_entries=publication['linked_entries'] if publication else 0,
                restored_entries=publication['restored_entries'] if publication else 0,
                actual_trusted=publication['loaded_programs']['trusted'] if publication else 0,
                actual_verified=publication['loaded_programs']['verified'] if publication else 0,raw=str(root)))
        context,memory=guest_context(root,identity)
        return rows,context,memory
    with thread_map(arm,plan['arms']) as values:observed=list(values)
    rows=[row for v in observed for row in v[0]]
    write_csv(out/'results.csv',rows);write_csv(out/'host.csv',[v[1] for v in observed])
    write_csv(out/'memory.csv',[r for v in observed for r in v[2]])
    return dict(boots=len(observed),workers=len(rows),matched_values=sum(r['matched_values'] for r in rows),
        operation_errors=sum(r['import_rc']!=0 or r['query_rc']!=0 for r in rows),
        low_mapping_success=sum(r['low_mapping'] for r in rows),
        scope='Prebuilt Wine64 registry import/query on private prefix overlays of one initialized data template. '
        'Low-address mmap is a separate probe; this is not a 16-bit application compatibility result.')


def identity_results(out,tree,run):
    root=tree/'raw'/run
    rows=[]
    previous=sorted((root/'previous-results').glob('*/identity-result.json.gz'))
    for index,path in enumerate(previous+[root/'identity-result.json']):
        data=json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())
        rows.append(dict(control='before-'+str(index) if index<len(previous) else 'repaired',
            components=data['components'],composed=data['composed'],producer_failures=data['producer_failures'],
            estimated_incremental_bytes=data['estimated_incremental_bytes'],
            available_before=data['volume_before']['free'],available_after=data['volume_after']['free'],raw=str(path)))
    write_csv(out/'results.csv',rows)
    failures=json.loads((root/'compiler-identity/producer-failures.json').read_text())
    classified=Counter();details=[]
    for record in failures:
        path=Path(record['logs'])/'compose.log';text=path.read_text()
        diagnostic=next((line for line in reversed(text.splitlines()) if 'mismatch:' in line),text[-300:])
        classified[diagnostic]+=1
        details.append(dict(component=record['component'],members=len(record['members']),diagnostic=diagnostic,raw=str(path)))
    write_csv(out/'classes.csv',[dict(diagnostic=k,components=v) for k,v in classified.most_common()],
              ['diagnostic','components'])
    write_csv(out/'failures.csv',details,['component','members','diagnostic','raw'])
    return dict(controls=len(rows),current=rows[-1],scope='Image release through the candidate selection/frontend '
        'and unchanged composition comparisons. Residual identity refusals are candidate-path issues; '
        'they are not evidence of an upstream release difference.')


def component_pair_results(out,tree,manifest):
    cohorts=json.loads(manifest.read_text())['cohorts']
    windows=[];pairs=[];contexts=[];memories=[];receipts=[];comparisons=[];durations=[];missing_queue_artifacts=[]
    def arm(item):
        cohort,row=item
        root=Path(row['raw']);identity={key:row[key]for key in ('image','cycle','variant')}
        if cohort.get('workload')=='compilation-services':
            host,memory=guest_context(root,identity)
            receipt_rows=[]
            if row['variant']=='upstream':
                value=switch_record(root,'switch-metrics.json')['publication']
                tiers=value.get('loaded_programs',{})
                receipt_rows.append(dict(**identity,**{key:value.get(key)for key in
                    ('returncode','linked_entries','restored_entries','linked_operations','restored_operations',
                     'publication_error','restoration_error','pipeline_bugs')},
                    trusted=tiers.get('trusted'),verified=tiers.get('verified')))
            destination=out/(cohort['image']+'-pair-'+row['cycle']+'-'+row['variant'])
            destination.mkdir(exist_ok=True)
            for name in ('publication.json','kernel.log','launch.rc','database-integrity.rc',
                         'nginx.worker-rc','redis.worker-rc','database.worker-rc',
                         'before-publication.integrity-rc','published.integrity-rc',
                         'before-withdraw.integrity-rc','after-withdraw.integrity-rc'):
                source=root/'run'/(name+'.gz')
                if source.exists():shutil.copyfile(source,destination/source.name)
            for name in ('build-metrics.json','contention.json','pinning.json'):
                source=root/name
                if source.exists():(destination/(name+'.gz')).write_bytes(gzip.compress(source.read_bytes()))
            return host,memory,receipt_rows
        host,memory=guest_context(root,identity,'guest')
        result=json.loads(gzip.decompress((root/'result.json.gz').read_bytes()))
        clients=json.loads((root/'host-results.json').read_text())
        receipt_rows=[]
        for transaction in result['transactions']:
            value=transaction['receipt'];tiers=value.get('loaded_programs',{})
            receipt_rows.append(dict(**identity,**{key:value.get(key)for key in
                ('returncode','linked_entries','restored_entries','linked_operations','restored_operations',
                 'publication_error','restoration_error','pipeline_bugs')},
                trusted=tiers.get('trusted'),verified=tiers.get('verified'),
                keys_checked=clients['keys_checked'],mismatched_keys=len(clients['mismatched_keys'])))
            name=cohort['image']+'-pair-'+row['cycle']+'-'+transaction['file']
            shutil.copy2(root/'guest'/transaction['file'],out/name)
        return host,memory,receipt_rows
    work=[]
    for cohort in cohorts:
        family='usecase-applications'if cohort.get('workload')=='compilation-services'else'driver-upgrade'
        root=tree/'raw'/family/cohort['run']
        with (root/'windows.csv').open()as stream:rows=list(csv.DictReader(stream))
        with (root/'pairs.csv').open()as stream:paired=list(csv.DictReader(stream))
        windows.extend(rows);pairs.extend(paired);work.extend((cohort,row)for row in rows)
        for key in paired[0]:
            if not key.endswith('_upstream_over_image'):continue
            values=[float(row[key])for row in paired if row[key]]
            metric=key.removesuffix('_upstream_over_image')
            original=[float(row[metric])for row in rows if row['variant']=='image']
            changed=[float(row[metric])for row in rows if row['variant']=='upstream']
            comparisons.append(dict(image=cohort['image'],metric=metric,pairs=len(values),
                image_median=statistics.median(original),upstream_median=statistics.median(changed),
                paired_ratio_median=statistics.median(values),paired_ratio_min=min(values),paired_ratio_max=max(values)))
        for variant in ('image','upstream'):
            for metric in ('publish_syscall_max_ms','detach_syscall_max_ms',
                'http_selected_switch_window_max_gap_ms','http_peer_switch_window_max_gap_ms',
                'redis_selected_switch_window_max_gap_ms'):
                values=[float(row[metric])for row in rows if row['variant']==variant and row.get(metric)]
                if values:durations.append(dict(image=cohort['image'],variant=variant,metric=metric,
                    windows=len(values),median_ms=statistics.median(values),min_ms=min(values),max_ms=max(values)))
        request=Path('/workspaces/store/queue')/('job-'+str(cohort['job']))/'trials'/cohort['trial']
        for name in ('request.json','receipt.json','worker.log'):
            source=request/name
            if source.exists():
                (out/(cohort['image']+'-'+name+'.gz')).write_bytes(gzip.compress(source.read_bytes()))
            else:missing_queue_artifacts.append(str(source))
    with thread_map(arm,work)as values:
        for host,memory,receipt in values:contexts.append(host);memories.extend(memory);receipts.extend(receipt)
    for name,rows in (('windows',windows),('pairs',pairs),('comparisons',comparisons),
                      ('durations',durations),('host',contexts),('memory',memories),('receipts',receipts)):
        write_csv(out/(name+'.csv'),rows,fields=None if rows else
                  ['image','variant','metric','windows','median_ms','min_ms','max_ms'])
    return dict(windows=len(windows),pairs=len(pairs),clean_pairs=sum(
        r['clean']=='True'if 'clean'in r else r['image_returncode']=='0'and r['upstream_returncode']=='0'for r in pairs),
        upstream_transactions=len(receipts),missing_queue_artifacts=missing_queue_artifacts,
        scope='All alternating pairs retained with host context; compilation/service cohorts have no switch-pause observer. Syscall wall and full switching-window response gaps, where present, are not isolated all-CPU pause measurements')


def release_trace_results(out,root,image):
    """Join observed release addresses to same-boot JIT function inventories."""
    from runtime.measure.native_trace import events,trace_text,workqueue_intervals,serial_json_record
    serial=root/'guest-serial.log.gz'
    functions=[];registrations=[];callback_setup=None;barrier=None;suffixes=[]
    def metadata(line, marker, number):
        value,suffix=serial_json_record(line,marker)
        if suffix.strip():suffixes.append(dict(serial_line=number,marker=marker.rstrip(),suffix=suffix))
        return value
    with trace_text(serial)as stream:
        for number,line in enumerate(stream,1):
            if 'LOADER_JIT_FUNCTIONS\t'in line:
                record=metadata(line,'LOADER_JIT_FUNCTIONS\t',number)
                functions.extend(dict(moment=record['moment'],metadata_line=number,**row)
                                 for row in record['functions'])
            if 'LOADER_RELEASE_TRACE\t'in line:
                registrations.extend(metadata(line,'LOADER_RELEASE_TRACE\t',number))
            if 'LOADER_CALLBACK_TRACE\t'in line:
                callback_setup=metadata(line,'LOADER_CALLBACK_TRACE\t',number)
            if 'CS2_CALLBACK_POST_LOADER 'in line:
                seconds,fraction=line.split('CS2_CALLBACK_POST_LOADER ',1)[1].split()[0].split('.')
                barrier=int(seconds)*10**9+int(fraction.ljust(9,'0'))+10**7
    by_address=defaultdict(dict)
    for row in functions:
        by_address[row['address']][(row['program_id'],row['function'])]=row
    counts=Counter();joins=[];work_rows=[];private_work=defaultdict(list)
    requested_work={row['kernel_symbol']:row for row in (callback_setup or {}).get('work_functions',[])
                    if row.get('kernel_symbol')}
    names={'entry_release','entry_free','code_put','prog_free','jit_free',
           'workqueue_queue_work','workqueue_execute_start','workqueue_execute_end','queue','queue_return'}
    # The common trace parser retains printed CPU/PID/time and source lines;
    # cross-CPU adjacency is not promoted to an ownership or causal edge.
    for row in events(serial,event_names=names,decode_fields=True):
        counts[row['event']]+=1
        if row['event'].startswith('workqueue_'):
            symbol=row['_fields'].get('function')
            if symbol in requested_work:private_work[symbol].append(row)
            else:work_rows.append(row)
        elif row['event']in('queue','queue_return'):work_rows.append(row)
        candidate=row['_fields'].get('function_candidate')
        if not candidate:continue
        for metadata in by_address.get(int(candidate,16),{}).values():
            joins.append(dict(serial_line=row['line'],monotonic_ns=row['monotonic_ns'],
                cpu=row['cpu'],pid=row['pid'],comm=row['comm'],event=row['event'],
                program_pointer=row['_fields'].get('argument'),function_address=candidate,
                metadata_program_id=metadata['program_id'],function=metadata['function'],
                metadata_line=metadata['metadata_line'],detail=row['detail']))
    write_csv(out/(image+'-private-functions.csv'),functions)
    write_csv(out/(image+'-serial-metadata-suffixes.csv'),suffixes,
              fields=None if suffixes else ['serial_line','marker','suffix'])
    write_csv(out/(image+'-release-events.csv'),[dict(event=k,observed=v)for k,v in sorted(counts.items())])
    write_csv(out/(image+'-release-address-joins.csv'),joins,
              fields=None if joins else ['serial_line','monotonic_ns','function_address','function'])
    (out/(image+'-release-registration.json')).write_text(json.dumps(registrations,indent=2)+'\n')
    summary=dict(function_records=len(functions),observed_release_events=dict(counts),
        appended_serial_fragments=len(suffixes),
        address_joins=len(joins),probe_errors=sum(bool(row.get('error'))for row in registrations),
        enabled_probes=sum(row.get('stage')=='enabled'for row in registrations),
        scope='Same-boot address observations; no trace-loss accounting, complete escape coverage or causal release-chain proof')
    if (callback_setup or {}).get('work_functions'):
        private_rows=[];private_counts=[]
        for symbol,metadata in requested_work.items():
            completed,state=workqueue_intervals(private_work[symbol],queue_after_ns=0)
            private_rows.extend(dict(function=metadata['function'],program_id=metadata['program_id'],
                function_address=metadata['address'],kernel_symbol=symbol,**row)for row in completed)
            private_counts.append(dict(function=metadata['function'],program_id=metadata['program_id'],
                function_address=metadata['address'],kernel_symbol=symbol,completed_triples=len(completed),**state))
        write_csv(out/(image+'-private-worker-callbacks.csv'),private_rows,
                  fields=None if private_rows else ['function','program_id','function_address','kernel_symbol'])
        summary['private_workers']=dict(functions=private_counts,
            missing_kernel_symbols=[r for r in callback_setup['work_functions']if not r.get('kernel_symbol')],
            scope='Same-boot JIT address to kallsyms identity and stock queue/start/end; no instruction-level or physical reclamation proof')
    if callback_setup is not None:
        witness=root/'guest/callback-witness'
        ready=switch_record(witness,'ready.json');done=switch_record(witness,'done.json')
        with gzip.open(witness/'writes.jsonl.gz','rt')as stream:
            writes=[json.loads(line)for line in stream]
        completed,state=workqueue_intervals(work_rows,queue_after_ns=barrier,
            writes=writes,witness_pid=ready['pid'],witness_files=ready['files'])
        write_csv(out/(image+'-post-loader-callbacks.csv'),completed,
                  fields=None if completed else ['work','queue_ns','start_ns','end_ns'])
        (out/(image+'-callback-setup.json')).write_text(json.dumps(callback_setup,indent=2)+'\n')
        summary['callback_witness']=dict(post_loader_barrier_upper_ns=barrier,
            writes=len(writes),ready=ready,done=done,completed_triples=len(completed),
            write_correlated_triples=sum(row['witness_write_matches']==1 for row in completed),
            inode_joined_triples=sum(bool(row.get('witness_inode_match'))for row in completed),
            object_write_correlated_triples=sum(row.get('object_write_matches',0)==1 for row in completed),
            registration_errors=sum(bool(row.get('error'))for row in callback_setup['observations']),
            **state)
        shutil.copyfile(witness/'writes.jsonl.gz',out/(image+'-callback-writes.jsonl.gz'))
    (out/(image+'-release-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def component_retention_results(out,root,image):
    """Read the retained repair link and candidate program inventory snapshots."""
    from tools.eval.composition.controller import receipt_loads
    transaction=switch_record(root/'guest','tx-1-1.json')
    bootstrap=switch_record(root/'guest','bootstrap-publication.json')
    repairs={row['program_id']for row in receipt_loads(bootstrap)if row.get('program_id')}
    loads={row['program_id']:row for row in receipt_loads(transaction)if row.get('program_id')}
    snapshots=[];retained=[]
    for path in sorted((root/'guest/capture').glob('*/*/*/*/*/programs.json.gz')):
        moment=path.parent.name
        programs=read_packed_json(path);by_id={row['id']:row for row in programs}
        links=switch_record(path.parent,'links.begin.json')
        repair_links=[row for row in links if repairs.intersection(
            {row.get('prog_id'),*(m.get('prog_id')for m in row.get('members',[]))})]
        snapshots.append(dict(moment=moment,path=str(path),
            repair_programs=[row for row in programs if row['id']in repairs],repair_links=repair_links,
            candidate_programs_present=len(loads.keys()&by_id.keys()),
            candidate_programs_with_userspace_pids=sum(bool(row.get('pids'))for row in programs if row['id']in loads)))
        if moment=='rollback':
            for identity,load in loads.items():
                observed=by_id.get(identity,{})
                retained.append(dict(program_id=identity,program=load.get('program'),
                    published=bool((load.get('publication')or{}).get('published')),
                    observed_present=bool(observed),userspace_pids=json.dumps(observed.get('pids',[])),
                    bytes_jited=observed.get('bytes_jited'),bytes_memlock=observed.get('bytes_memlock')))
    write_csv(out/(image+'-candidate-retention.csv'),retained,
        fields=None if retained else ['program_id','program','published','observed_present'])
    (out/(image+'-repair-snapshots.json')).write_text(json.dumps(snapshots,indent=2)+'\n')
    (out/(image+'-bootstrap-publication.json.gz')).write_bytes(gzip.compress(json.dumps(bootstrap).encode()))
    summary=dict(bootstrap_program_ids=sorted(repairs),candidate_programs=len(loads),
        published_present=sum(row['published']and row['observed_present']for row in retained),
        published_absent=sum(row['published']and not row['observed_present']for row in retained),
        unpublished_present=sum(not row['published']and row['observed_present']for row in retained),
        unpublished_absent=sum(not row['published']and not row['observed_present']for row in retained),
        published_reported_jit_bytes=sum(row['bytes_jited']or 0 for row in retained if row['published']),
        published_reported_memlock_bytes=sum(row['bytes_memlock']or 0 for row in retained if row['published']),
        scope='Program inventories and repair link snapshots; conservative guest-lifetime retention, not physical reclamation or private-worker execution proof')
    (out/(image+'-retention-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def component_application_results(out,tree,manifest):
    arms=json.loads(manifest.read_text())['arms']
    def arm(record):
        root=tree/'raw/driver-upgrade'/record['run']
        identity=dict(image=record['image'],run=record['run'])
        result=switch_record(root,'result.json')
        clients=json.loads((root/'host-results.json').read_text())
        rows=[];unpublished=[]
        for transaction in result['transactions']:
            receipt=transaction['receipt']
            rows.append(dict(**identity,transaction=transaction['file'],
                **{key:receipt.get(key) for key in ('returncode','linked_entries','restored_entries',
                    'linked_operations','restored_operations','publication_error','restoration_error','pipeline_bugs')},
                loaded_trusted=receipt.get('loaded_programs',{}).get('trusted'),
                loaded_verified=receipt.get('loaded_programs',{}).get('verified')))
            copies={}
            for function in receipt['functions']:
                for copy in function.get('copies',[]):
                    load=copy.get('load')or{}
                    if load:copies[(load.get('target'),load.get('object'),load.get('program'))]=load
            for (target,obj,program),load in copies.items():
                if not (load.get('publication')or{}).get('published'):
                    unpublished.append(dict(**identity,target=target,object=obj,program=program,
                        load_error=load.get('load_error'),binding=json.dumps(load.get('target_binding')),
                        publication=json.dumps(load.get('publication'))))
            shutil.copyfile(root/'guest'/transaction['file'],out/(record['image']+'-'+transaction['file']))
        applications=[]
        for side in ('selected','peer'):
            connections=[row for row in clients['connections'] if row['kind']=='http' and row['side']==side]
            applications.append(dict(**identity,side=side,requests=sum(row['requests'] for row in connections),
                seconds=clients['seconds'],max_response_gap_ns=max((row['max_response_gap_ns'] for row in connections),default=None),
                connection_errors=sum(len(row['errors']) for row in connections),passed=result['passed']))
        host,memory=guest_context(root,identity,'guest')
        for name in ('host-results.json','contention.json','upgrade-markers.json'):
            (out/(record['image']+'-'+name+'.gz')).write_bytes(gzip.compress((root/name).read_bytes()))
        missing=[]
        for name in record.get('extra_files',[]):
            source=root/name
            if not source.exists():missing.append(str(source));continue
            destination=out/(record['image']+'-'+name)
            if source.suffix=='.gz':shutil.copyfile(source,destination)
            else:destination.with_name(destination.name+'.gz').write_bytes(gzip.compress(source.read_bytes()))
        segmented=result.get('within_boot')
        if record.get('release_trace'):release_trace_results(out,root,record['image'])
        if record.get('retained_bootstrap'):component_retention_results(out,root,record['image'])
        if segmented:
            for name in ('segments.csv','adjacent-pairs.csv','guest-adjacent-pairs.csv',
                         'within-boot-summary.json','guest-segment-observations.json'):
                source=root/name
                if source.exists():shutil.copyfile(source,out/(record['image']+'-'+name))
            (out/(record['image']+'-controller.json')).write_text(json.dumps(result['controller'],indent=2)+'\n')
        return rows,unpublished,applications,host,memory,dict(**identity,keys_checked=clients['keys_checked'],
            mismatched_keys=len(clients['mismatched_keys']),errors=len(clients['errors']),
            http_continuity_failures=clients['http_continuity_failures']),missing
    with thread_map(arm,arms)as values:results=list(values)
    for name,index in (('publications',0),('unpublished',1),('applications',2),('memory',4)):
        rows=[row for result in results for row in result[index]]
        fields=['image','run','target','object','program','load_error','binding','publication']if name=='unpublished'and not rows else None
        write_csv(out/(name+'.csv'),rows,fields=fields)
    write_csv(out/'host.csv',[result[3]for result in results])
    write_csv(out/'integrity.csv',[result[5]for result in results])
    return dict(arms=len(results),missing_extra_files=[p for result in results for p in result[6]],
        scope='Retained real-application windows; actual trusted tier, unpublished entries and host contention retained. Segmented arms export every segment and adjacent pair without treating overlapping pairs as independent replicates.')


def site_export(out,tree,run,manifest=None):
    """Transport retained site evidence and its original objects as data."""
    source=tree/'raw'/run
    copies={};objects={};deliveries=[]
    replays=sorted(source.rglob('replay.json'))
    for replay in replays:
        copies[replay]=out/replay.relative_to(source)
        image=replay.parent.name
        for plan in json.loads(replay.read_text())['plans']:
            inputs=Path(plan['files']).parent
            for path in inputs.iterdir():
                if path.is_file():copies[path]=out/path.relative_to(source)
            mapping=json.loads(Path(plan['files']).read_text())
            for name,value in mapping.items():
                path=Path(value)
                if path.is_file() and path not in copies:
                    objects.setdefault(path,out/'objects'/('input-%05d'%len(objects))/path.name)
            load=replay.parent/plan['relative_output']
            guest=replay.parent/plan['relative_run']
            for path in load.rglob('*'):
                if path.is_file():copies[path]=out/path.relative_to(source)
            worker=load.parent/'worker.log'
            if worker.is_file():copies[worker]=out/worker.relative_to(source)
            for path in guest.rglob('*'):
                if path.is_file():copies[path]=out/path.relative_to(source)
            for path in guest.glob('*.json*'):
                if path.is_file():copies[path]=out/path.relative_to(source)
            serial=guest/'run-serial.log.gz'
            if serial.exists():copies[serial]=out/serial.relative_to(source)
            for name in ('launch.rc.gz','export.rc.gz','export.stderr.gz'):
                path=guest/'run'/name
                if path.exists():copies[path]=out/path.relative_to(source)
            deliveries.append(dict(image=image,
                origins=str((replay.parent/plan['relative_origins']).relative_to(source)),
                verdicts=str((load/'verifications.json').relative_to(source)),
                captures=str((guest/'run/verbose').relative_to(source))))
    if not replays:
        for path in source.rglob('*'):
            if path.is_file():copies[path]=out/path.relative_to(source)
    jobs=[]
    if manifest:
        for record in json.loads(manifest.read_text()):
            trial=Path(record['request']).parent
            counts=Counter()
            for path in trial.iterdir():
                if path.is_file():copies[path]=out/'queue'/str(record['job'])/path.name
            worker=trial/'worker.log'
            if worker.exists():
                counts.update(re.findall(r'^\s*(CC|LD|AR)\s+',worker.read_text(errors='replace'),re.M))
            jobs.append(dict(**record,worker_build_lines={name:counts[name] for name in ('CC','LD','AR')}))
        (out/'jobs.json').write_text(json.dumps(jobs,indent=2)+'\n')
    def save(item):
        src,dest=item
        dest.parent.mkdir(parents=True,exist_ok=True)
        # Existing compressed logs keep their transport names. Objects and
        # plain records retain complete contents in gzip, with an explicit map.
        if src.suffix=='.gz':shutil.copyfile(src,dest)
        else:
            dest=dest.with_name(dest.name+'.gz')
            dest.write_bytes(gzip.compress(src.read_bytes()))
        return dict(source=str(src),transport=str(dest.relative_to(out)),bytes=src.stat().st_size,
                    mtime_ns=src.stat().st_mtime_ns)
    with thread_map(save,list(copies.items())+list(objects.items())) as rows:
        transported=list(rows)
    (out/'transported-files.json').write_text(json.dumps(transported,indent=2)+'\n')
    # The existing delivered reader accepts gzip for origins and verdicts.
    for delivery in deliveries:
        delivery['origins']+='.gz';delivery['verdicts']+='.gz'
    (out/'deliveries.json').write_text(json.dumps(deliveries,indent=2)+'\n')
    return dict(raw=str(source),files=len(transported),objects=len(objects),deliveries=len(deliveries),
                build=False,producer=False,scope='Retained evidence transport; loader child failures remain in replay and verdict records.')


def ros2_scope_results(out,tree,run):
    source=tree/'raw/realtime'/run
    for name in ('ros2-pairs.csv','ros2-summary.json','config.json'):
        shutil.copyfile(source/name,out/name)
    def arm(path):
        data=json.loads((path/'metrics.json').read_text())
        identity=dict(arm=path.name,image=data['image'])
        receipt=json.loads(gzip.decompress((path/'run/publication.json.gz').read_bytes()))
        row=dict(**identity,commands_completed=data['commands_completed'],
            statuses=json.dumps(data['statuses'],sort_keys=True),
            observed_joint_positions=json.dumps(data['observed_joint_positions']),
            linked_entries=receipt.get('linked_entries'),restored_entries=receipt.get('restored_entries'),
            loader_returncode=receipt.get('returncode'),publication_error=receipt.get('publication_error'),
            restoration_error=receipt.get('restoration_error'),pipeline_bugs=receipt.get('pipeline_bugs'),
            actual_trusted=receipt.get('loaded_programs',{}).get('trusted'),
            actual_verified=receipt.get('loaded_programs',{}).get('verified'))
        host,memory=guest_context(path,identity)
        return row,host,memory
    with thread_map(arm,sorted(source.glob('[0-9][0-9]-*'))) as values:
        results=list(values)
    write_csv(out/'publications.csv',[x[0] for x in results])
    write_csv(out/'host.csv',[x[1] for x in results])
    write_csv(out/'memory.csv',[r for x in results for r in x[2]])
    return dict(arms=len(results),scope='Same-source unroll control in ROS2 process scope; '
        'partial trusted publication, shutdown status and actual returned state remain separate observations.')


def switch_results(out,tree,manifest):
    """Real selected/peer application windows, with their actual load tier."""
    records=json.loads(manifest.read_text())['arms']
    def arm(record):
        root=tree/'raw/usecase-applications'/record['run']
        identity=dict(image=record['image'],variant=record['variant'],run=record['run'])
        data=switch_record(root,'switch-metrics.json')
        rows=[dict(**identity,metric=name,value=value['value'],unit=value['unit'],
                   errors=json.dumps(value.get('errors',{}),sort_keys=True)) for name,value in data['metrics'].items()]
        receipt=data['publication'] or {}
        publication=dict(**identity,**{k:receipt.get(k) for k in ('returncode','linked_entries','restored_entries',
            'publication_error','restoration_error')},actual_trusted=receipt.get('loaded_programs',{}).get('trusted'),
            actual_verified=receipt.get('loaded_programs',{}).get('verified'))
        observation=switch_record(root,'switch-observations.json')
        active=[dict(**identity,phase=phase,application=app,active=value)
                for phase,apps in observation['active_clients'].items() for app,value in apps.items()]
        host,memory=guest_context(root,identity)
        return rows,publication,active,host,memory
    with thread_map(arm,records) as values:results=list(values)
    rows=[r for value in results for r in value[0]]
    write_csv(out/'applications.csv',rows)
    write_csv(out/'publications.csv',[r[1] for r in results])
    write_csv(out/'active-clients.csv',[r for value in results for r in value[2]])
    write_csv(out/'host.csv',[r[3] for r in results])
    write_csv(out/'memory.csv',[r for value in results for r in value[4]])
    return dict(arms=len(results),scope='One original/debug window per image; selected nginx and peer '
                'services retain their own metrics and shared host/memory observations. Hardware pauses are excluded.')


def post2400_results(out,tree):
    """Retained observations for the four host-side tasks of 19:45 UTC."""
    paths={name:out/name for name in ('case3','case1','case2','item7')}
    for path in paths.values():path.mkdir(parents=True,exist_ok=True)
    rt=tree/'raw/realtime'
    receipt=read_packed_json(rt/'real-loop-ros2-ready-process/00-native/run/publication.json.gz')
    ledger=[]
    for function in receipt['functions']:
        errors={copy['load'].get('load_error')for copy in function['copies']}
        if function['tier']=='pipeline_bug':
            ledger.append(dict(function=function['function'],eperm=-1 in errors,enoent=-2 in errors,
                               also_successful_copy=0 in errors))
    write_csv(paths['case3']/'failed-functions.csv',ledger)
    log=gzip.open(rt/'real-loop-ros2-ready-process/00-native/run/controller-manager.txt.gz','rt').read()
    failures=[dict(object=m[0],message=m[1],errno=int(m[2]))for m in
        re.findall(r'pipeline bug: load ([^:\n]+): ([^\n]*?) \((-\d+)\)',log)]
    write_csv(paths['case3']/'failed-objects.csv',failures)
    classes=Counter(('EPERM+ENOENT'if r['eperm']and r['enoent']else'EPERM'if r['eperm']else'ENOENT'if r['enoent']else'other')for r in ledger)
    write_csv(paths['case3']/'failure-classes.csv',[
        dict(kind='function-ledger',error=k,count=v)for k,v in sorted(classes.items())]+[
        dict(kind='object-load',error=k,count=v)for k,v in sorted(Counter(r['errno']for r in failures).items())])
    for source,name in [(rt/'real-loop-ros2-ready-process/00-native/run/publication.json.gz','old-scoped-publication.json.gz'),
                        (rt/'real-loop-ros2-ready-shared/00-native/run-serial.log.gz','old-shared-serial.log.gz'),
                        (rt/'loop-mapfix-shared-diagnostic/pilot-native/publication-samples.json','global-publication-samples.json')]:
        shutil.copyfile(source,paths['case3']/name)
    # The ordinary cost reducer already exports contexts, memory, publications
    # and every selected/peer metric. Reuse it for the completed four arms.
    costs=ROOT/'experiments/case1-per-process-config/debug-20261123/cost-config.json'
    switch_results(paths['case1'],tree,costs)
    data=list(csv.DictReader((paths['case1']/'applications.csv').open()))
    ratios=[]
    for image in ('native','aot'):
        for metric in sorted({r['metric']for r in data}):
            arms={r['variant']:r for r in data if r['image']==image and r['metric']==metric}
            original,debug=(float(arms[v]['value'])for v in ('original','debug'))
            ratios.append(dict(image=image,metric=metric,original=original,debug=debug,
                debug_over_original=debug/original if original else None,unit=arms['original']['unit'],
                scope='one window per version; host contention retained; debugger absent'))
    write_csv(paths['case1']/'cost-ratios.csv',ratios)
    fault=tree/'raw/usecase-applications/20261123-debug-list-fault-aot'
    shutil.copyfile(fault/'witness.json',paths['case1']/'aot-fault-witness.json')
    for name in ('run-output.tar.gz','run-serial.log.gz','contention.json','pinning.json'):
        shutil.copyfile(fault/name,paths['case1']/('aot-fault-'+name))
    for name in ('publication.json','kernel.log','launch.rc'):
        source=fault/'run'/(name+'.gz')
        if source.exists():shutil.copyfile(source,paths['case1']/source.name)
    witness=json.loads((fault/'witness.json').read_text())[0]
    write_csv(paths['case1']/'aot-fault.csv',[dict(job=2216,task=witness['task_comm'],pid=witness['task_pid'],
        inside_jit=witness['inside_jit'],hardware_hit=witness['hardware_hit'],
        guest_completed=witness['guest_completed'],checker_return=witness['debug_fault']['checker_return'],
        repair=witness['debug_fault']['restore_reply'],forced_true=witness['debug_fault']['forced_true_reply'])])
    controls=[]
    for source in sorted((ROOT/'experiments/final-real-applications/agent-workloads-20261123').glob('*/results.csv')):
        for row in csv.DictReader(source.open()):
            controls.append(dict(workload=row['workload'],image=row['image'],wall_seconds=row['wall_seconds'],
                returncode=row['returncode'],validation_returncode=row['validation_returncode'],
                proposed_kernel_versions=0,item19_verdict='not run: no proposed version',
                service_tails='not recorded',role='installed-toolchain control; not an agent modification loop',
                raw=row['raw']))
    write_csv(paths['case2']/'workload-controls.csv',controls)
    executed=ROOT/'experiments/final-real-applications/executed-llvm-20261123/result.json'
    perf=json.loads(executed.read_text())
    shutil.copyfile(executed,paths['item7']/'result.json')
    write_csv(paths['item7']/'observed-definitions.csv',[dict(job=2303,image='aot',workload='LLVMCore',
        window_seconds=(perf['end_monotonic_ns']-perf['start_monotonic_ns'])/1e9,
        exit_sample_period=perf['exit_sample_period'],samples=perf['samples'],
        mapped_samples=perf['samples']-perf['unmapped_samples'],unmapped_samples=perf['unmapped_samples'],
        observed_definition_addresses=perf['observed_definition_addresses'],slide=perf['slide'],
        interpretation='exit-biased sampling lower bound; aliases coalesced by ELF start address')])
    return dict(guest=False,build=False,failed_objects=len(failures),failed_function_rows=len(ledger),
        failed_functions_with_successful_copy=sum(r['also_successful_copy']for r in ledger),
        debug_cost_arms=4,agent_control_windows=len(controls),observed_definitions=perf['observed_definition_addresses'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['post2400-results', 'kernel-changes', 'added-definitions', 'live-failures', 'disassembly', 'application-results', 'compilation-results', 'component-preparation-results', 'component-application-results', 'component-pair-results', 'identity-results', 'request-results', 'context-results', 'corun-results', 'wine-results', 'site-export', 'ros2-scope-results', 'switch-results', 'case1-results', 'case2-results', 'case4-results', 'correctness-results', 'rule-results'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    parser.add_argument('--run', help='completed application producer raw/attribution run')
    parser.add_argument('--manifest', type=Path, help='completed case producer requests')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(mode=args.mode, out=str(args.out), guest=False, build=False,
            inputs='retained published rows, git history and raw transactions; disassembly waits04 marker', jobs=args.jobs)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    if args.mode == 'post2400-results':
        summary = post2400_results(args.out,args.tree)
    elif args.mode == 'disassembly':
        summary = disassembly(args.out, args.jobs, args.tree)
    elif args.mode == 'application-results':
        summary = application_results(args.out, args.tree, args.run)
    elif args.mode == 'compilation-results':
        summary = compilation_results(args.out, args.tree, args.run)
    elif args.mode == 'component-preparation-results':
        summary = component_preparation_results(args.out, args.tree, args.run)
    elif args.mode == 'component-application-results':
        summary = component_application_results(args.out,args.tree,args.manifest)
    elif args.mode == 'component-pair-results':
        summary = component_pair_results(args.out,args.tree,args.manifest)
    elif args.mode == 'request-results':
        summary = request_results(args.out, args.tree, args.manifest)
    elif args.mode == 'corun-results':
        summary = corun_results(args.out, args.tree, args.manifest)
    elif args.mode == 'context-results':
        summary = context_results(args.out, args.tree, args.manifest)
    elif args.mode == 'wine-results':
        summary = wine_results(args.out,args.tree,args.manifest)
    elif args.mode == 'identity-results':
        summary = identity_results(args.out,args.tree,args.run)
    elif args.mode == 'site-export':
        summary = site_export(args.out,args.tree,args.run,args.manifest)
    elif args.mode == 'ros2-scope-results':
        summary = ros2_scope_results(args.out,args.tree,args.run)
    elif args.mode == 'switch-results':
        summary = switch_results(args.out,args.tree,args.manifest)
    elif args.mode in ('case1-results', 'case2-results'):
        summary = case_results(args.out, args.tree, args.manifest, int(args.mode[4]))
    elif args.mode == 'case4-results':
        summary = case4_results(args.out, args.tree, args.manifest)
    elif args.mode == 'correctness-results':
        summary = correctness_results(args.out, args.tree/'raw'/args.run)
    elif args.mode == 'rule-results':
        summary = rule_results(args.out, args.tree, args.manifest)
    else:
        summary = globals()[args.mode.replace('-', '_')](args.out, args.jobs)
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
