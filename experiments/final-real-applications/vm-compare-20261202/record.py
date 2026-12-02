"""Record the retained VM cohort without launching or changing a guest."""
import csv
import gzip
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
RAW = Path('/workspaces/store/trees/edit-loop-native/raw/vm-compare-20261202/cohort')
QUEUE = Path('/workspaces/store/queue')
JOBS = {
    '3426': ('1796220283995561279', '5d869bb3cd7f925d3bf304806eba4faacd31cd20'),
    '3429': ('1796221513346581775', '597e0c884848d0a41e2f5126b2d6c91be1a918ce'),
}


def write_csv(name, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (HERE/name).open('w') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def identity(window, boot=None):
    original = window == '0-A' or (window == '0-B' and boot in ('neighbours', 'postgres-off', 'postgres-on'))
    job = '3426' if original else '3429'
    trial, commit = JOBS[job]
    return dict(job=job, trial=trial, run_commit=commit, window=window)


def read_guest(boot, name):
    path = boot/'guest'/(name+'.gz')
    return gzip.decompress(path.read_bytes()).decode(errors='replace') if path.exists() else None


def table(fields, rows):
    return '\n'.join(['| '+' | '.join(fields)+' |', '| '+' | '.join(['---']*len(fields))+' |',
                       *['| '+' | '.join(map(str, row))+' |' for row in rows]])+'\n'


def number(value, digits=3):
    return f'{float(value):.{digits}f}' if value not in ('', None) else '—'


def main():
    rows = list(csv.DictReader((RAW/'results.csv').open()))
    # Keep the raw summary's values and its original run_commit labels unchanged.
    for name in ('results.csv', 'results-3429.csv'):
        (HERE/name).write_text((RAW/'results.csv').read_text())
    for job, (trial, _) in JOBS.items():
        source = QUEUE/('job-'+job)/'trials'/trial
        for name in ('receipt.json', 'worker.log', 'request.json'):
            shutil.copyfile(source/name, HERE/(name.rsplit('.', 1)[0]+'-'+job+'.'+name.rsplit('.', 1)[1]))
    for source in RAW.glob('run*.json'):
        shutil.copyfile(source, HERE/source.name)
    with (RAW/'qemu-rss.jsonl').open('rb') as source, gzip.open(HERE/'qemu-rss.jsonl.gz', 'wb') as dest:
        shutil.copyfileobj(source, dest)
    window_names = [f'{pair}-{variant}' for pair in range(3) for variant in ('A', 'B')]
    apps = [('postgres', 'selected'), ('http', 'selected'), ('http', 'peer'), ('redis', 'selected'), ('redis-get', 'selected')]
    applications, settings, resources, boots, observations = [], [], [], [], []
    def metric(kind, window, raw=None):
        return next((row for row in rows if row['metric']==kind and f"{row['pair']}-{row['variant']}"==window
                     and (raw is None or row['raw']==str(raw))), {})
    for window in window_names:
        base = identity(window)
        for app, side in apps:
            found = next((row for row in rows if row['metric']=='application' and
                          f"{row['pair']}-{row['variant']}"==window and row['application']==app and row['side']==side), {})
            applications.append(dict(base, application=app, side=side, **{key: found.get(key, '') for key in
                ('requests', 'throughput', 'median_ms', 'p99_ms', 'max_ms', 'seconds', 'requested_seconds', 'completions_after_end')},
                observation='recorded' if found else "no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused')"))
        found = metric('setting_change_seconds', window)
        settings.append(dict(base, seconds=found.get('value', ''), raw=found.get('raw', ''),
            interval='image-link start to published child ready' if window.endswith('A') else 'shutdown request through export/relaunch to service-ready',
            observation=found.get('observation', ''), begin_host_monotonic=found.get('begin_host_monotonic', ''),
            end_host_monotonic=found.get('end_host_monotonic', '')))
        total = metric('qemu_window_total_rss_kib', window)
        resources.append(dict(base, mean_rss_kib=total.get('value', ''), peak_rss_kib=total.get('peak', ''), samples=total.get('samples', ''),
            original_summary_run_commit=total.get('run_commit', ''), observation='recorded window' if total else 'no application window'))
        for command in sorted((RAW/window).glob('*/guest-command.json.gz')):
            boot = command.parent
            ready = metric('boot_service_ready_seconds', window, boot)
            lifetime = metric('qemu_lifetime_rss_kib', window, boot)
            during = metric('qemu_window_rss_kib', window, boot)
            serial_markers = []
            for line in gzip.decompress((boot/'guest-serial.log.gz').read_bytes()).splitlines():
                offset = line.find(b'VMCOMPARE ')
                if offset >= 0:
                    serial_markers.append(json.loads(line[offset+len(b'VMCOMPARE '):]))
            service = next((row for row in serial_markers if row['event']=='service_ready'), {})
            record = dict(identity(window, boot.name), boot=boot.name, raw=str(boot),
                host_boot_to_service_seconds=ready.get('value', ''), guest_service_seconds=ready.get('guest_seconds', ''),
                serial_service_seconds=service.get('monotonic_ns', 0)/1e9 if service else '',
                lifetime_mean_rss_kib=lifetime.get('mean', ''), lifetime_peak_rss_kib=lifetime.get('value', ''), lifetime_samples=lifetime.get('samples', ''),
                window_mean_rss_kib=during.get('value', ''), window_peak_rss_kib=during.get('peak', ''), window_samples=during.get('samples', ''),
                launch_rc=(read_guest(boot, 'launch.rc') or '').strip(), pgbench_rc=(read_guest(boot, 'segment-pgbench.rc') or '').strip(),
                amcheck_rc=(read_guest(boot, 'segment-pg-check.rc') or '').strip())
            boots.append(record)
            command_data = json.loads(gzip.decompress(command.read_bytes()))
            observation = dict(record, command=command_data, serial_markers=serial_markers,
                events=json.loads((boot/'events.json').read_text()) if (boot/'events.json').exists() else [],
                guest_files={name:read_guest(boot, name) for name in ('cmdline','controller.stderr','database-init.txt','database-start.txt','database-stop.rc','publication.rc','publication-time.json','publication.json')})
            observations.append(observation)
    write_csv('applications.csv', applications)
    write_csv('setting-changes.csv', settings)
    write_csv('window-resources.csv', resources)
    write_csv('boots.csv', boots)
    (HERE/'guest-observations.json').write_text(json.dumps(observations, indent=2)+'\n')
    app_table = []
    for window in window_names:
        selected = [row for row in applications if row['window']==window]
        app_table.append([window, selected[0]['job'], *[number(row['throughput'], 2)+' / '+number(row['p99_ms']) for row in selected]])
    resource_table = []
    for window in window_names:
        resource = next(row for row in resources if row['window']==window)
        setting = next(row for row in settings if row['window']==window)
        active = [row for row in boots if row['window']==window and
                  (row['boot']=='all' or row['boot'] in (('postgres-on-continuation','neighbours-continuation') if window=='0-B' else ('postgres-on','neighbours')))]
        rss = '; '.join(row['boot']+': '+number(float(row['window_mean_rss_kib'])/1024, 2) for row in active if row['window_mean_rss_kib']) or '—'
        total = number(float(resource['mean_rss_kib'])/1024, 2) if resource['mean_rss_kib'] else '—'
        boot_times = '; '.join(row['boot']+': '+number(row['host_boot_to_service_seconds']) for row in active)
        resource_table.append([window, resource['job'], rss, total, boot_times, number(setting['seconds'])])
    boot_table = [[row['window'], row['boot'], row['job'], number(row['host_boot_to_service_seconds']),
        number(row['serial_service_seconds']), number(float(row['lifetime_peak_rss_kib'])/1024, 2) if row['lifetime_peak_rss_kib'] else '—',
        row['launch_rc'] or '—', row['pgbench_rc'] or '—', row['amcheck_rc'] or '—'] for row in boots]
    marker = '## Recorded A/B windows (jobs 3426 and 3429)'
    report = '\n\n'+marker+'''\n\nJob 3426 submitted/executed 5d869bb3cd7f925d3bf304806eba4faacd31cd20, trial 1796220283995561279, returncode 1. Job 3429 submitted/executed 597e0c884848d0a41e2f5126b2d6c91be1a918ce, trial 1796221513346581775, returncode 1. A0 belongs to 3426; all other planned windows belong to 3429. Five windows have 25 application rows. B2 records ConnectionRefusedError(111, 'Connection refused') before an application window. Its five planned application rows remain blank, not zero. No new run was submitted. All 14 boot observations and the original 3426 results remain.\n\nThroughput/s (PostgreSQL TPS) / p99 ms; per-request p50/max/counts and exact window durations are in applications.csv.\n\n'''
    report += table(['Window','Job','PostgreSQL','nginx selected','nginx peer','Redis SET','Redis GET'], app_table)
    report += '\nWindow QEMU RSS means in MiB, host QEMU-start to service-ready seconds, PostgreSQL setting-change seconds:\n\n'
    report += table(['Window','Job','Individual RSS mean MiB','Simultaneous total mean MiB','Boot to service-ready s','Setting change s'], resource_table)
    report += '\nEvery recorded boot, including preliminary, initial and continuation boots. Host service-ready and the serial marker use their recorded distinct clocks; a blank host endpoint stays blank. Lifetime RSS is the maximum sampled individual QEMU RSS, not a sum of separate peaks.\n\n'
    report += table(['Window','Guest','Job','Host ready s','Serial guest ready s','Lifetime RSS max MiB','Launch rc','PG rc','amcheck rc'], boot_table)
    report += '''\nA uses one 8-vCPU/4096-MiB Native guest plus the two-entry slab-zeroing component scoped to PostgreSQL. B uses two Native 4-vCPU/2048-MiB guests, PG init_on_free=1 and neighbours init_on_free=0. Native and images remain frozen. Full init_on_free covers additional paths beyond the component. A's interval includes component load/publication and child startup; B's interval includes shutdown, evidence export, payload preparation, QEMU relaunch and service startup. UART polling is 0.5 seconds. B0's original setting-change endpoint is absent and is not reconstructed from continuation boot time. B2's 170.59221022948623-second setting-change interval remains despite its absent application window.\n\nA0's window-RSS raw summary rows carry 597e0c8848 because 3429 recomputed those summaries from the retained time series; the measurement itself belongs to job 3426 / 5d869bb3cd. window-resources.csv preserves the original_summary_run_commit and records the measurement job separately. results.csv and results-3429.csv retain every original summary value and run_commit string. The committed CSV copies normalize line endings; the original raw CSV remains in the tree. qemu-rss.jsonl.gz retains the full sample series.\n\nA0/A1/A2 each record 2 trusted and 0 verified loaded programs, 2 published/restored entries, publication/restoration error 0/0. Arena compat isolation is not verification. The descriptive function_counts.verified=2 is retained separately. The five measured windows each record pgbench/amcheck 0/0, 8000 Redis keys, mismatches 0, client/HTTP errors 0/0, replication increments 0/0/0. A0 cleanup launch.rc=1 and the B0 initial boot errors remain in the checkpoint above and guest-observations.json. B2 neighbours' serial transcript records console inactivity for 180s; the client controller records connection refusal. No execution condition is inferred from those records.\n\nThe 6-window tables contain all planned rows, 5 application windows and the B2 missing measurements. Receipts, requests and worker logs for both jobs and both run records are committed alongside the tables. Large transaction/request logs remain at the raw path above.\n'''
    path = HERE/'analysis.md'
    path.write_text(path.read_text().split('\n\n'+marker, 1)[0]+report)
    print(table(['Window','Job','PG TPS/p99','HTTP selected','HTTP peer','Redis SET','Redis GET'], app_table))
    print(table(['Window','Job','Individual RSS MiB','Total MiB','Boot s','Setting s'], resource_table))
    print('application rows', len(applications), 'with throughput', sum(bool(row['throughput']) for row in applications), 'boots', len(boots))


if __name__ == '__main__':
    main()
