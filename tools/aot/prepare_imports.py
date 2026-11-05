"""Resolve compiled callees absent from the producer's native BTF namespace."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from runtime.link.image import prepare as prepare_image
from tools.aot.frames import frames
from tools.aot.prepare import prepare as prepare_export
from tools.aot.link import write_tiers
from tools.common import thread_map


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('entries', 'compiler', 'codegen', 'providers', 'native-functions', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    entries = json.loads(args.entries.read_text())

    def one(entry):
        source = Path(entry['object']).parent
        folder = args.output/source.name
        folder.mkdir(exist_ok=True)
        load, obj = folder/'load.bc', folder/'program.o'
        record_path = folder/'result.json'
        if args.resume and record_path.is_file() and load.exists() and obj.exists():
            try:
                record = json.loads(record_path.read_text())
                return {**entry, 'object': str(obj)}, record
            except json.JSONDecodeError:
                pass  # cancelled or failed record write: redo the unfinished unit
        if args.resume:
            for path in (load, obj):
                path.unlink(missing_ok=True)
        log_path = folder/('imports-resume.log' if args.resume else 'imports.log')
        with log_path.open('w') as log:
            rc = subprocess.run([args.compiler, source/'load.bc', load, args.providers,
                                 args.native_functions], stdout=log, stderr=subprocess.STDOUT).returncode
        text = log_path.read_text()
        imported = text.count('linked census body:')
        status = 'unchanged'
        if rc or not imported:
            load.unlink(missing_ok=True)
            load.symlink_to((source/'load.bc').resolve())
            obj.symlink_to((source/'program.o').resolve())
            if rc:
                status = 'import_failed'
        else:
            command = [args.codegen, '-mtriple=bpf', '-mcpu=v4', '-stack-size-section',
                       '-filetype=obj', load, '-o', obj]
            with (folder/'codegen.log').open('w') as log:
                rc = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
            status = 'imported' if not rc else 'codegen_failed'
            if rc:
                # Keep the earlier complete body, never a partial compilation.
                obj.unlink(missing_ok=True)
                obj.symlink_to((source/'program.o').resolve())
                load.unlink()
                load.symlink_to((source/'load.bc').resolve())
        record = dict(id=source.name, function=entry['target'],
                      status=status, imported=imported, error=rc)
        temporary_record = folder/'result.json.tmp'
        temporary_record.write_text(json.dumps(record)+'\n')
        temporary_record.replace(record_path)
        return {**entry, 'object': str(obj)}, record

    with thread_map(one, entries, jobs=args.jobs) as mapped_results:
        results = list(mapped_results)
    updated = [entry for entry, _ in results]
    write_tiers(args.output/'imports.csv', [row for _, row in results])
    (args.output/'entries.json').write_text(json.dumps(updated, indent=2)+'\n')
    prepare_image(updated, args.output, frame_reader=frames)
    prepare_export(args.output, args.output/'export')


if __name__ == '__main__':
    main()
