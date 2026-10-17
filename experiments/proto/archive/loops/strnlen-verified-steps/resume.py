#!/usr/bin/env python3
"""Resume only the compiled guest after an interrupted host orchestration."""
import argparse
import gzip
import importlib.util
import json
import shutil
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw.resolve()
    work = raw / 'resume-work'
    work.mkdir()
    try:
        assert gzip.decompress((raw/'native/control.rc.gz').read_bytes()).strip() == b'0'
        files = {}
        for name in ('control', '0.o', '1.o', '16.o'):
            target = work/name
            target.write_bytes(gzip.decompress((raw/(name+'.gz')).read_bytes()))
            files[name] = target
        oracle = work/'oracle.txt'
        oracle.write_bytes(gzip.decompress((raw/'native/oracle.txt.gz').read_bytes()))
        files['oracle.txt'] = oracle
        transport_path = ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
        spec = importlib.util.spec_from_file_location('transport', transport_path)
        transport = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(transport)
        context = json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()))
        transport.guest(raw, work, Path(context['image']), files,
                        '/control compiled > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc',
                        'compiled-resume')
        assert gzip.decompress((raw/'compiled-resume/control.rc.gz').read_bytes()).strip() == b'0'
        shutil.copytree(raw/'compiled-resume', raw/'compiled')
        note = dict(scope='compiled guest only; saved controller/BPF objects and completed native oracle',
                    original_attempt='host orchestration stopped without a compiled verdict',
                    resumed_label='compiled-resume', changed_source_or_instructions=False)
        (raw/'resume.json.gz').write_bytes(gzip.compress(json.dumps(note).encode()))
    except Exception:
        (raw/'resume-failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
        raise
    finally:
        shutil.rmtree(work)
        # Preserve any interrupted guest serial before dropping expanded work.
        old = raw/'work'
        for serial in old.glob('compiled-guest/serial.log'):
            name = serial.parent.name + '-interrupted-serial.log.gz'
            (raw/name).write_bytes(gzip.compress(serial.read_bytes()))
        shutil.rmtree(old, ignore_errors=True)


if __name__ == '__main__':
    main()
