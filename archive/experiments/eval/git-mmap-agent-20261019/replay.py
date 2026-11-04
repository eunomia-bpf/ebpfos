"""Regenerate application and cost tables from the six original guest exports."""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT/'tools/eval/whole_image'),
                str(ROOT/'archive/experiments/eval/agent-evolution-memory-20261018')]
from archive_replay import check_archive, expand_run
from runtime.measure.measurement import table
from publication import submit


def main():
    state = json.loads((ROOT/'.build/wk-whole-kernel/git-mmap-agent-current.json').read_text())
    assert state['rc'] == 0 and state['phase'].startswith('complete:')
    raw = Path(state['raw'])
    archives = sorted(raw.glob('*/kvm/*-output.tar.gz'))
    assert len(archives) == 6
    normalized = [check_archive(p) for p in archives]
    spec = importlib.util.spec_from_file_location('git_packed_reader', HERE/'report.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    # Freeze precisely the readers used for this readback, not a new runtime.
    with zipfile.ZipFile(raw/'readers.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in ['runtime/measure/measurement.py',
                     'archive/experiments/eval/git-mmap-agent-20261019/report.py',
                     'archive/experiments/eval/git-mmap-agent-20261019/run.py',
                     'experiments/eval/agent-evolution-memory-20261018/archive_replay.py']:
            archive.write(ROOT/name, name)
    checks = []
    with tempfile.TemporaryDirectory(prefix='wk-git-packed-replay-') as folder:
        work = Path(folder)
        virtual = work/'raw'
        for group in ['preflight', 'main']:
            expand_run(raw/group, virtual/group)
        out = work/'tables'
        out.mkdir()
        shutil.copyfile(HERE/'analysis.md', out/'analysis.md')
        assert reader.readback(virtual, out, publish=False) == dict(boots=6, prices=3)
        for path in sorted(out.rglob('*.csv')):
            name = str(path.relative_to(out))
            assert path.read_bytes() == (HERE/name).read_bytes(), name
            checks.append(dict(table=name, bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                result='byte-identical from original packed guest outputs',
                compiler_calls=0, KVM_calls=0))
    table(HERE, 'packed-replay', checks)
    table(HERE, 'replay-summary', [dict(packed_KVM_outputs=6, tables=len(checks),
        normalized_member_readbacks=sum(r['actual_member_byte_readbacks'] for r in normalized),
        compiler_calls=0, KVM_calls=0)])
    (raw/'packed-replay.json.gz').write_bytes(gzip.compress(
        json.dumps(dict(tables=checks, normalized=normalized)).encode(), mtime=0))
    submit(ROOT, [HERE/'packed-replay.csv', HERE/'replay-summary.csv', Path(__file__)],
        note='WK Git: all regenerated tables match six packed guest exports exactly; no compiler or KVM rerun.')
    print(json.dumps(dict(tables=len(checks), packed_outputs=6)), flush=True)


if __name__ == '__main__':
    main()
