"""Named source intake for retained translation-unit IR, including export assembly."""
import csv
import gzip
import os
from pathlib import Path
import subprocess


def extract_sources(args, rows):
    from runtime.source import packed, source_input
    groups = {}
    for row in rows:
        if not row.get('source_error') and Path(row['source']).suffix != '.c':
            groups.setdefault(row['source'], []).append(row)
    for index, (original, selected) in enumerate(groups.items()):
        work = args.work / 'ir-intake' / str(index)
        out = args.out / 'ir-intake' / str(index)
        work.mkdir(parents=True, exist_ok=True)
        out.mkdir(parents=True, exist_ok=True)
        try:
            with source_input(original) as (source, _):
                (out / 'source.bc.gz').write_bytes(gzip.compress(source.read_bytes()))
                argv = list(map(str, [args.compiler_tools / 'units', '--input', source,
                    '--out', work, '--native-set', args.native_set, '--select-function',
                    ','.join(dict.fromkeys(row['function'] for row in selected))]))
                result = subprocess.run(argv, capture_output=True,
                    env=dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf)), timeout=180)
            packed(out / 'extract.json.gz', dict(argv=argv, rc=result.returncode,
                stdout=result.stdout.decode(errors='replace'),
                stderr=result.stderr.decode(errors='replace')))
            result.check_returncode()
            with (work / 'functions-0.tsv').open() as stream:
                inventory = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
            for row in selected:
                match = inventory.get(row['function'])
                if not match or match.get('native_entry') not in ('', '0', None):
                    row['source_error'] = 'source IR has no retained definition: ' + row['function']
                    continue
                target = work / (match['id'] + '.bc')
                if not target.is_file():
                    row['source_error'] = 'source extractor did not emit: ' + row['function']
                    continue
                row.update(source_ir=original, source=str(target.resolve()))
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            for row in selected:
                row['source_error'] = 'source IR intake: ' + str(error)
    return rows
