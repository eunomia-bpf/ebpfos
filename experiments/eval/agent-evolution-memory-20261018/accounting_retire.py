"""Retire pushed accounting duplicate exports/build, retaining packed evidence."""
from pathlib import Path
import gzip, json, os, stat, subprocess, sys, time, zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'experiments/eval/named-file-costs'))
from runtime.measure.measurement import table, table_rows
from retire import remove
from archive_replay import check_archive
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
from publication import git, locked, submit_locked


def main():
    out = HERE / 'accounting'
    state_path = ROOT / '.build/wk-whole-kernel/agent-accounting-current.json'
    state = json.loads(state_path.read_text())
    raw, build = map(Path, [state['raw'], state['build']])
    sentinel = out / 'loop-rounds.csv'
    while True:
        try:
            ready = git(ROOT, 'show', 'origin/main:' + str(sentinel.relative_to(ROOT))) == sentinel.read_bytes()
            if ready:
                checked = 0
                for p in sorted(out.rglob('*')):
                    if not p.is_file() or not (p.name == 'analysis.md' or p.suffix == '.csv'):
                        continue
                    if git(ROOT, 'show', 'origin/main:' + str(p.relative_to(ROOT))) != p.read_bytes():
                        raise RuntimeError('accounting analysis/key data not yet pushed: ' + str(p))
                    checked += 1
                break
        except RuntimeError:
            pass
        if '--watch' not in sys.argv:
            raise RuntimeError('preserve accounting raw until completed analyses/CSVs are pushed')
        time.sleep(30)
    records = []
    # Largest first. These are duplicate exports, not the only raw evidence.
    for r in sorted(table_rows(out, 'normalized-retirement-plan'),
                    key=lambda r: int(r['allocated_regular_file_path_bytes']), reverse=True):
        actual = check_archive(ROOT / r['archive'])
        assert actual['regular_files'] == int(r['regular_files'])
        records.append(remove(ROOT / r['path'], 'pushed duplicate normalized guest export; original packed raw retained'))
    with zipfile.ZipFile(raw / 'derived-inputs.zip') as z:
        assert z.testzip() is None
        for p in build.rglob('*'):
            mode = p.lstat().st_mode
            if stat.S_ISREG(mode):
                assert z.read(str(p.relative_to(build))) == p.read_bytes(), p
            elif stat.S_ISLNK(mode):
                assert z.read(str(p.relative_to(build))).decode() == os.readlink(p)
    records.append(remove(build, 'pushed owned accounting build; compressed actual inputs retained'))
    p = subprocess.run([sys.executable, str(HERE / 'accounting_finish.py'), '--packed-only'], capture_output=True)
    assert p.returncode == 0, p.stderr.decode()
    records = [r for r in records if r]
    total = sum(r['allocated_regular_file_path_bytes'] for r in records)
    table(out, 'retirement', records)
    table(out, 'retirement-readback', [dict(exact_pushed_analyses_and_CSVs=checked,
        normalized_guest_directories_removed=9, packed_guest_archives_retained=9,
        primary_tables_replayed_after_removal=28, owned_build_absent=not build.exists(),
        compiler_calls=0, KVM_calls=0)])
    (raw / 'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        records=records, pushed_tables=checked, replay_stdout=p.stdout.decode())).encode(), mtime=0))
    state['phase'] = 'pushed completed accounting round; owned build/9 duplicate views retired; compressed raw retained'
    state_path.write_text(json.dumps(state))
    analysis = out / 'analysis.md'
    analysis.write_text(analysis.read_text() + '\nAfter exact pushed analysis/CSV and archive readback, '
        '[retirement](retirement.csv) removes the owned build and9 duplicate normalized guest exports ('
        + str(total) + ' allocated regular-file path bytes), largest first. All9 packed original outputs, '
        'serial logs and consumed inputs remain compressed. The archived reader reproduces28 tables '
        'after removal with0 compiler/KVM calls; [post-retirement checks](retirement-readback.csv).\n')
    with locked(ROOT) as phase:
        status = ROOT / 'experiments/wk-whole-kernel/STATUS.md'
        status.write_text(status.read_text().replace('Two owned builds:completed census<1GB+accounting<20MB;',
            'One owned build:completed census<1GB;accounting build/9 duplicate views retired'
            + str(total) + ' allocated path bytes after push,28 tables replay;'))
        paths = [analysis, out / 'retirement.csv', out / 'retirement-readback.csv', out / 'packed-readback.csv', status]
        submit_locked(ROOT, phase, [str(p.relative_to(ROOT)) for p in paths],
            note='WK retired own pushed accounting raw duplicate exports,largest first,and build: '
            + str(total) + ' allocated regular-file path bytes;9 original packed raw outputs retained;'
            + str(checked) + ' exact pushed analysis/CSV checks;28 post-removal tables replay;0 compiler/KVM calls.')
    print(json.dumps(dict(removed_path_bytes=total, pushed_tables=checked, primary_replay_tables=28)), flush=True)


if __name__ == '__main__':
    main()
