"""Verify four real bodies; reuse completed helpers from the interrupted batch."""
from pathlib import Path
import gzip, hashlib, json, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]


def main():
    state = json.loads((ROOT / '.build/wk-whole-kernel/agent-pipe-current.json').read_text())
    raw, work = map(Path, [state['raw'], state['build']])
    old = json.loads((work / 'caller-sources.json').read_text())
    records = []
    for row in old:
        if row['id'] not in [1, 2]:
            continue
        ident = str(row['id'])
        b = work / 'source-complete/compile' / ident
        unit = work / 'source-complete/units' / (ident + '.bc')
        obj, fields, terminal = b / 'load/load.o', b / 'load/merged.fields', b / 'percpu-bounds.bc'
        observed = json.loads(gzip.decompress((raw / 'source-complete/compile' / ident / 'native-source-graph.json.gz').read_bytes()))
        assert observed['function'] == row['function'] and observed.get('native_entry') in ['', None, '0']
        assert all(p.is_file() for p in [unit, obj, fields, terminal])
        records.append(dict(row, source_c=row['source'], source=str(unit),
            source_sha256=hashlib.sha256(unit.read_bytes()).hexdigest(), component_closure=True,
            ready=True, stage='ready', diagnostic='', terminal=str(terminal), object=str(obj), fields=str(fields),
            elf_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),
            authority_sha256=hashlib.sha256(fields.read_bytes()).hexdigest(),
            artifact_reuse='completed helper object retained before unrelated caller root guard aborted the prior batch'))
    records += json.loads(gzip.decompress((raw / 'caller-quoted/compiled.json.gz').read_bytes()))
    assert len(records) == 4 and all(x['ready'] for x in records)
    out = raw / 'verified'
    out.mkdir(exist_ok=True)
    (out / 'compiled.json.gz').write_bytes(gzip.compress(json.dumps(records).encode(), mtime=0))
    (raw / 'partial-artifact-recovery.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        reused_helper_objects=2, unchanged_helper_source_compiles=0,
        changed_caller_units_recompiled=2, rows=records)).encode(), mtime=0))
    command = json.loads(gzip.decompress((raw / 'source-complete-command-start.json.gz').read_bytes()))['argv']
    for flag, value in [('--work', work / 'verified'), ('--out', out), ('--through', 'prepare')]:
        command[command.index(flag) + 1] = str(value)
    command += ['--from-phase', 'verify']
    (raw / 'verify-command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command)).encode(), mtime=0))
    (raw / 'verify-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    begin = time.monotonic_ns()
    result = subprocess.run(command, cwd=ROOT, capture_output=True)
    (raw / 'verify-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,
        rc=result.returncode, elapsed_ns=time.monotonic_ns()-begin, clock='CLOCK_MONOTONIC')).encode()
        + b'\n' + result.stdout + result.stderr, mtime=0))
    print(result.returncode, flush=True)
    print((result.stdout + result.stderr).decode(errors='replace')[-4000:], flush=True)


if __name__ == '__main__':
    main()
