"""Keep two completed raw batches and compact tables for historical deltas."""
import gzip
import json
from pathlib import Path
import re
import shutil
import tarfile


def prune(results):
    results = Path(results)
    completed = []
    for directory in sorted(results.glob('wk-*')):
        if not directory.is_dir() or not re.fullmatch(r'wk-\d{8}T\d{6}Z', directory.name): continue
        summary = directory / 'summary.json.gz'
        if not summary.exists() or not (directory / 'per-function.jsonl.gz').exists(): continue
        with gzip.open(summary, 'rt') as stream: data = json.load(stream)
        if data['diagnostic']: continue
        completed.append(directory)
    removed = []
    for directory in completed:
        # Only completed WK artifacts. Active compilation and KVM recovery
        # still need their own objects and are never selected here.
        for name in ('load-objects', 'units', 'objects'):
            path = directory / name
            if path.exists(): shutil.rmtree(path); removed.append(str(path))
        for path in directory.glob('interrupted-load-preparation-*/load-objects'):
            shutil.rmtree(path); removed.append(str(path))
    for directory in completed[:-2]:
        history = results / 'wk-history'; history.mkdir(exist_ok=True)
        target = history / (directory.name + '.tar.gz')
        with tarfile.open(target, 'w:gz') as archive:
            for name in ('summary.json.gz', 'per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz',
                         'functions.tsv.gz', 'function-debug-names.tsv.gz', 'identity.json.gz'):
                path = directory / name
                if path.exists(): archive.add(path, arcname=name)
        shutil.rmtree(directory); removed.append(str(directory))
    return removed
