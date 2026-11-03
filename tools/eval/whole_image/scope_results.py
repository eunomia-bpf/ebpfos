"""Reuse compiler observations only across load retries of unchanged units."""
import gzip
import json
from pathlib import Path
import time

from tools.componentizer.scope.prepare import context_records


def recover_context(run, rows):
    report = Path(run)/'scope/context-records.jsonl.gz'
    try:
        with gzip.open(report, 'rt') as stream:
            records = [json.loads(line) for line in stream]
        context_records(records, rows)
    except (OSError, EOFError, ValueError, KeyError):
        return False
    return True


def recover_authority(run, rows):
    """A completed terminal report and its table belong to this load phase."""
    run = Path(run)
    try:
        with gzip.open(run/'terminal-field-authority.json.gz', 'rt') as stream:
            report = json.load(stream)
        actual = {int(row['id']): row['function'] for row in report['units']}
        expected = {int(row['id']): row['function'] for row in rows.values()
                    if row['compiled'] and not row.get('native_entry')}
        if actual != expected:
            return False
        # Packing may have been interrupted by the observed full disk.
        with gzip.open(run/'field-authority.tsv.gz', 'rb') as stream:
            while stream.read(1 << 20):
                pass
    except (OSError, EOFError, ValueError, KeyError):
        return False
    return True


def invalidate_context(run):
    """Compilation may replace units; preserve, then retire their observations."""
    for relative in ['scope/context-records.jsonl.gz', 'terminal-field-authority.json.gz']:
        report = Path(run)/relative
        if report.exists():
            report.rename(report.with_name(report.name.removesuffix('.jsonl.gz').removesuffix('.json.gz')+
                f'-before-compilation-{time.time_ns()}'+(''.join(report.suffixes))))
