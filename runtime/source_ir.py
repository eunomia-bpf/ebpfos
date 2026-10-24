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
            component = None
            if getattr(args, 'component_closure', False):
                # Match configured-C intake: retain real direct callees and
                # source ABI contracts before lowering the selected root.
                # Use the captured TU, never another retry's lowered product.
                with source_input(out / 'source.bc.gz') as (source, _):
                    prepared = work / 'component-source'
                    component = work / 'component-units'
                    providers = work / 'source-provider-units'
                    for label, command in [
                        ('prepare', [args.compiler_tools / 'units', '--input', source,
                            '--out', prepared, '--native-set', args.native_set, '--prepare']),
                        ('component', [args.compiler_tools / 'units', '--input', prepared / 'linked.bc',
                            '--out', component, '--native-set', args.native_set,
                            '--direct-call-closure', '--select-function',
                            ','.join(dict.fromkeys(row['function'] for row in selected))]),
                        ('providers', [args.compiler_tools / 'units', '--input', prepared / 'linked.bc',
                            '--out', providers, '--native-set', args.native_set,
                            '--direct-call-closure', '--preserve-root-inlining', '--select-function',
                            ','.join(dict.fromkeys(row['function'] for row in selected))])]:
                        command = list(map(str, command))
                        result = subprocess.run(command, capture_output=True,
                            env=dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf)), timeout=180)
                        packed(out / (label + '.json.gz'), dict(argv=command, rc=result.returncode,
                            stdout=result.stdout.decode(errors='replace'), stderr=result.stderr.decode(errors='replace')))
                        result.check_returncode()
                with (component / 'functions-0.tsv').open() as stream:
                    component_inventory = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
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
                if component is not None:
                    closure = component_inventory.get(row['function'])
                    if not closure or not (component / (closure['id'] + '.bc')).is_file():
                        row['source_error'] = 'prepared source IR has no retained definition: ' + row['function']
                        continue
                    target = component / (closure['id'] + '.bc')
                    row.update(component_closure=True,
                        source_provider=str((providers / (closure['id'] + '.bc')).resolve()))
                row.update(source_ir=original, source=str(target.resolve()))
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            for row in selected:
                row['source_error'] = 'source IR intake: ' + str(error)
    return rows
