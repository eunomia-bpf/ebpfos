"""Match actual absolute timer requests without equating different wake times."""
import csv
from scale_report import rows, write


def timer_windows(raw, out, boots):
    requests = []
    reference = {}
    words = set()
    for boot in boots:
        path = raw/boot['repeat']/boot['arm']
        windows = {r['window']:r for r in rows(path/'workload.csv.gz') if r['job'] == 'timers'}
        current = rows(path/'timer-requests.csv.gz')
        seen = {}
        for row in current:
            window, index = row['window'], int(row['request'])
            key = window, index
            if window not in windows or key in seen:
                raise ValueError('timer request outside its workload window or duplicated')
            deadline, wake = int(row['deadline_ns']), int(row['wake_ns'])
            job = windows[window]
            if int(row['errors']) or wake < deadline or not int(job['begin_ns']) <= deadline <= wake <= int(job['end_ns']):
                raise ValueError('early timer wake or request outside its timed window')
            seen[key] = deadline
            requests.append(dict(boot, **row, late_ns=wake-deadline))
            # The request supplies an absolute expiry; timer slack is set to
            # one ns. Keep soft and hard expiry comparisons explicit.
            words.add((boot['repeat'], window, deadline))
            words.add((boot['repeat'], window, deadline+1))
        expected = {(window, index) for window in windows for index in range(64)}
        if set(seen) != expected:
            raise ValueError('missing timer request')
        if boot['repeat'] in reference and reference[boot['repeat']] != seen:
            raise ValueError('absolute timer inputs differ between arms')
        reference[boot['repeat']] = seen
    write(out/'scale-timer-requests.csv', requests, list(requests[0]))
    fixture = []
    for table in sorted(out.glob('scale-matched-classes-*.csv')):
        for row in csv.DictReader(table.open()):
            if row['function'] == 'ktime_expiry_to_cycles' and row['job'] == 'timers' and row['context_switched'] == '0':
                if (row['repeat'],row['window'],int(row['arg1'])) in words:
                    fixture.append(row)
    if fixture:
        write(out/'scale-timer-fixture-body.csv', fixture, list(fixture[0]))
    summary = dict(requests=len(requests), matched_unrounded_expiry_classes=len(fixture),
                   early_wakes=sum(int(r['errors']) for r in requests))
    write(out/'scale-timer-fixture-summary.csv', [summary], list(summary))
