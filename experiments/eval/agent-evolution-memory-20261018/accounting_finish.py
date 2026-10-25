"""Archive only owned derived inputs and replay accounting from packed exports."""
from pathlib import Path
import gzip, hashlib, json, os, shutil, stat, subprocess, sys, tempfile, zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from runtime.measure.measurement import table, table_rows
from archive_replay import check_archive, expand_run


def finish(packed_only=False):
    state = json.loads((ROOT / '.build/wk-whole-kernel/agent-accounting-current.json').read_text())
    raw, build, out = map(Path, [state['raw'], state['build'], state['out']])
    if not packed_only:
        plan = [check_archive(p) for p in sorted(raw.rglob('*-output.tar.gz'))]
        assert len(plan) == 9
        table(out, 'normalized-retirement-plan', plan)
        regular, links = [], []
        with zipfile.ZipFile(raw / 'derived-inputs.zip', 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(build.rglob('*')):
                mode = p.lstat().st_mode
                name = str(p.relative_to(build))
                if stat.S_ISREG(mode):
                    z.write(p, name)
                    regular.append(p)
                elif stat.S_ISLNK(mode):
                    info = zipfile.ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(info, os.readlink(p))
                    links.append(p)
            for p in [*HERE.glob('accounting*.py'), *out.glob('*.c')]:
                z.write(p, 'source/' + str(p.relative_to(ROOT)))
        with zipfile.ZipFile(raw / 'derived-inputs.zip') as z:
            assert z.testzip() is None
            for p in regular:
                assert z.read(str(p.relative_to(build))) == p.read_bytes()
            for p in links:
                assert z.read(str(p.relative_to(build))).decode() == os.readlink(p)
        table(out, 'archives', [dict(path=str((raw / 'derived-inputs.zip').relative_to(ROOT)),
                                     bytes=(raw / 'derived-inputs.zip').stat().st_size,
                                     regular_members=len(regular), symlink_records=len(links),
                                     actual_build_byte_readbacks=len(regular), canonical_copies=0)])
        with zipfile.ZipFile(raw / 'matched-v2/consumed-inputs.zip') as z:
            common = z.read('source/runtime/measure/measurement.py')
        (raw / 'common-reader-source.py.gz').write_bytes(gzip.compress(common, mtime=0))
        (raw / 'cost-reader-source.py.gz').write_bytes(gzip.compress((HERE / 'accounting_cost_report.py').read_bytes(), mtime=0))
    checks = []
    with tempfile.TemporaryDirectory(prefix='wk-accounting-replay-', dir=ROOT / '.build/wk-whole-kernel') as td:
        work = Path(td)
        source = work / 'source'
        (source / 'runtime').mkdir(parents=True)
        (source / 'runtime/__init__.py').write_text('')
        (source / 'runtime/measure/measurement.py').write_bytes(gzip.decompress((raw / 'common-reader-source.py.gz').read_bytes()))
        reader = source / 'experiments/eval/agent-evolution-memory-20261018/accounting_cost_report.py'
        reader.parent.mkdir(parents=True)
        reader.write_bytes(gzip.decompress((raw / 'cost-reader-source.py.gz').read_bytes()))
        mirror = work / 'raw'
        mirror.mkdir()
        for name in ['configured-proposal-facts.json.gz', 'launch-wall-proxy.json.gz']:
            (mirror / name).symlink_to(raw / name)
        for name in ['measurement', 'matched', 'matched-v2']:
            expand_run(raw / name, mirror / name)
        target = work / 'tables'
        target.mkdir()
        p = subprocess.run([sys.executable, str(reader), str(mirror), '--out', str(target)], capture_output=True)
        assert p.returncode == 0, p.stderr.decode()
        for path in sorted(target.rglob('*.csv')):
            relative = path.relative_to(target)
            assert path.read_bytes() == (out / relative).read_bytes(), relative
            checks.append(dict(table=str(relative), bytes=path.stat().st_size,
                               SHA256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               byte_identical=1, original_normalized_reads=0, compiler_calls=0, KVM_calls=0))
    table(out, 'packed-readback', checks)
    (raw / ('packed-replay-after-retirement.json.gz' if packed_only else 'packed-replay.json.gz')).write_bytes(
        gzip.compress(json.dumps(dict(tables=len(checks), compiler_calls=0, KVM_calls=0)).encode(), mtime=0))
    print(json.dumps(dict(packed_tables_replayed=len(checks), compiler_calls=0, KVM_calls=0)), flush=True)


if __name__ == '__main__':
    finish('--packed-only' in sys.argv)
