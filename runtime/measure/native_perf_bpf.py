"""Read perf callback counts from the native and F1 fixture log channels."""
import gzip
import json
from pathlib import Path
import re

FIELDS = ('arm', 'raw_stdout', 'raw_counters', 'record_index', 'assertions',
          'BPF_instructions', 'first_enabled_callbacks', 'after_reenable_callbacks',
          'after_program_FD_close', 'disabled_stable', 'event_close_stable', 'stock_JIT')


def _text(path):
    return gzip.decompress(path.read_bytes()).decode()


def _counts(path):
    return re.findall(r'^native-perf-bpf-counts,(\d+),(\d+)\r?$', _text(path), re.M)


def _row(arm, stdout, counters, index, pair):
    if _text(stdout).splitlines().count('native-perf-bpf,11,1,1,1,1') != 1:
        raise ValueError(f'{stdout}: expected one completed perf BPF fixture')
    first, last = map(int, pair)
    if first <= 0 or last <= first:
        raise ValueError(f'{counters}: callback counter did not increase')
    return [arm, stdout.name, counters.name, index, 21, 11, first, last, 1, 1, 1, 1]


def callback_rows(raw: Path, *, windows: int):
    """Require every native/F1 result; F1 foreground stderr is combined."""
    native = raw / 'oracle'
    counters = native / 'workload.stderr.gz'
    pairs = _counts(counters)
    if len(pairs) != 1:
        raise ValueError(f'{counters}: expected one native callback record')
    rows = [_row('oracle', native / 'workload.stdout.gz', counters, 0, pairs[0])]
    linked = raw / 'f1/native-link'
    counters = linked / 'controller.log.gz'
    pairs = _counts(counters)
    jobs = [json.loads(line) for line in _text(linked / 'workloads.jsonl.gz').splitlines()]
    foreground = [job for job in jobs if job.get('op') == 'exec']
    if windows < 1 or len(pairs) != windows or len(foreground) != windows:
        raise ValueError(f'{counters}: incomplete foreground callback/job records')
    for index, (job, pair) in enumerate(zip(foreground, pairs)):
        name = f'workload{index}.stdout'
        if (job.get('stdout') != '/output/' + name or job.get('errno') != 0 or
                job.get('wait_status') != 0 or job.get('children_drained') is not True):
            raise ValueError(f'{counters}: unordered or unsuccessful foreground job {index}')
        rows.append(_row('F1', linked / (name + '.gz'), counters, index, pair))
    return rows
