"""Prepare original function bodies from a completed census for AOT export.

Only packaging and BPF emission are repeated. The retained lowered units are
the compiler input; component membership and live entry eligibility are unused.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import subprocess

from runtime.link.image import prepare as prepare_image
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.prepare import prepare as prepare_export
from tools.aot.link import read_tiers, write_tiers


def prepare(census, native, output, compiler, codegen, *, jobs=4, init_only=False, limit=None,
            reuse_lowered=None, reuse_prepared=None, refresh_symbols=False,
            providers=None, native_symbols=None, selection=None):
    census, output = Path(census), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    image = ELF(native)
    functions = {}
    for _, name, section, _, _ in image.functions():
        functions.setdefault(name, []).append(image.sections[section].name)
    rows = [json.loads(gzip.decompress(path.read_bytes()))
            for path in (census/'rows').glob('*.json.gz')]
    rows.sort(key=lambda row: row['id'])
    selected = [row for row in rows if row['compiled'] and
                (selection is None or row['function'] in selection) and
                (not init_only or any(section.startswith('.init.text')
                                     for section in functions.get(row['function'], [])))]
    if limit is not None:
        selected = selected[:limit]
    previous = {row['id']: row for row in read_tiers(Path(reuse_prepared)/'preparation.csv')} if reuse_prepared else {}

    def package(row):
        index, name = row['id'], row['function']
        folder = output/str(index)
        folder.mkdir(exist_ok=True)
        source, load, obj = (folder/n for n in ('source.bc', 'load.bc', 'program.o'))
        record = dict(id=index, function=name, native_sections=';'.join(functions.get(name, [])),
                      status='', error='')
        reusable = previous.get(str(index), {}).get('status') == 'prepared'
        if reusable:
            source.symlink_to((Path(reuse_prepared)/str(index)/'source.bc').resolve())
            if not refresh_symbols:
                for path in (load, obj):
                    path.symlink_to((Path(reuse_prepared)/str(index)/path.name).resolve())
                record['status'] = 'prepared'
                return record, dict(object=str(obj), program='__wk_load_test', target=name, tier='auto')
        elif reuse_lowered:
            source.symlink_to((Path(reuse_lowered)/str(index)/'source.bc').resolve())
        else:
            source.write_bytes(gzip.decompress((census/'units'/f'{index}.bc.gz').read_bytes()))
        commands = [[str(compiler),
                     *(['--imports', str(providers), str(native_symbols)] if providers else []), *(['--refresh-symbols'] if reusable and refresh_symbols else []),
                     str(source), name, str(load)],
                    [str(codegen), '-mtriple=bpf', '-mcpu=v4', '-stack-size-section',
                     '-filetype=obj', str(load), '-o', str(obj)]]
        for step, command in zip(('package', 'codegen'), commands):
            with (folder/(step+'.log')).open('w') as stream:
                rc = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                                    env={**os.environ, 'TMPDIR': '/var/tmp'}).returncode
            if rc == 3 and step == 'package' and reusable and refresh_symbols:
                for path in (load, obj):
                    path.symlink_to((Path(reuse_prepared)/str(index)/path.name).resolve())
                record['status'] = 'prepared'
                return record, dict(object=str(obj), program='__wk_load_test', target=name, tier='auto')
            if rc:
                record.update(status=step+'_failed', error=str(rc))
                return record, None
        record['status'] = 'prepared'
        # Duplicate local names need a source-unit binding at final link. Keep
        # each census unit as an independent load rather than merging callers.
        return record, dict(object=str(obj), program='__wk_load_test', target=name, tier='auto')

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(package, selected))
    records = [record for record, _ in results]
    entries = [entry for _, entry in results if entry]
    write_tiers(output/'preparation.csv', records)
    packaging_bugs = [record for record in records if record['status'] == 'package_failed']
    if packaging_bugs:
        # Preserve every diagnostic, but never publish a partial body set as
        # if packaging failures were backend/JIT decisions to remain native.
        for name in ('entries.json', 'manifest.json'):
            (output/name).unlink(missing_ok=True)
        raise RuntimeError('AOT packaging pipeline bug; see '+str(output/'preparation.csv'))
    (output/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    prepare_image(entries, output, frame_reader=frames)
    prepare_export(output, output/'export')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--codegen', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--init-only', action='store_true')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--reuse-lowered', type=Path,
                        help='reuse a retained AOT preparation directory instead of copying its lowered units')
    parser.add_argument('--reuse-prepared', type=Path,
                        help='retain successful emitted inputs and retry every packaging/codegen refusal')
    parser.add_argument('--refresh-symbols', action='store_true',
                        help='repair finite pointer result codecs and retain other prepared objects')
    parser.add_argument('--providers', type=Path,
                        help='JSON map of compiled callee names to retained ABI-restored modules')
    parser.add_argument('--native-symbols', type=Path,
                        help='native function names; other available compiled callees join the load closure')
    parser.add_argument('--selection', type=Path,
                        help='JSON functions list for a focused compiler failure class')
    args = parser.parse_args()
    prepare(args.census, args.native, args.output, args.compiler.resolve(), args.codegen.resolve(),
            jobs=args.jobs, init_only=args.init_only, limit=args.limit,
            reuse_lowered=args.reuse_lowered, reuse_prepared=args.reuse_prepared,
            refresh_symbols=args.refresh_symbols, providers=args.providers,
            native_symbols=args.native_symbols,
            selection=set(json.loads(args.selection.read_text())['functions']) if args.selection else None)


if __name__ == '__main__':
    main()
