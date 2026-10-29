"""List every native source member and its reason in a prepared image.

Private copies belong to their holders. A compiled copy in another holder
does not remove a native copy from this list. This does not run a census.
"""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import shutil


def extraction_failures(text):
    records, current = {}, None
    for line in text.splitlines():
        match = re.fullmatch(r'COMPONENT \d+ (.+)', line)
        if match:
            current = match[1]
            records[current] = []
        elif current and line.strip():
            records[current].append(line)
    return {name: '\n'.join(lines) for name, lines in records.items()}


def native_functions(catalog, native, extraction):
    components = {c['id']: c for c in catalog['components']}
    failures = extraction_failures(extraction)
    for refusal in native:
        component = components[refusal['component']]
        reason = refusal['reason']
        detail = ''
        if reason == 'component is not replaceable in the discovered image':
            unbound = component.get('unbound_entries', [])
            if unbound:
                detail = 'Native entry has no patchable binding: ' + ', '.join(unbound)
            elif component.get('boot_only'):
                detail = 'Boot-only component after init memory was released'
            else:
                detail = 'Compiler discovery provided no replaceable live entry; see catalog.json'
        elif reason == 'source extraction refused component':
            detail = failures.get(component['id'], '')
        elif refusal.get('targets'):
            detail = json.dumps(refusal['targets'], sort_keys=True)
        root = component.get('root_function', ','.join(component['entry_points']))
        for name in sorted(set(refusal['members']) | set(component.get('source_functions', []))):
            yield dict(function=name, component=component['id'], entry=root,
                       reason=reason, detail=detail, raw=refusal.get('logs', ''))


def write_native(source, out, raw):
    source, out, raw = map(Path, (source, out, raw))
    out.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    catalog = json.loads((source/'catalog.json').read_text())
    native = json.loads((source/'native.json').read_text())
    extraction = (source/'extract.log').read_text()
    (raw/'extract.log').write_text(extraction)
    rows = list(native_functions(catalog, native, extraction))
    diagnostics = {}
    for ordinal, refusal in enumerate(native):
        if refusal['reason'] != 'compiler refused component':
            continue
        directory = Path(refusal['logs'])
        destination = raw/f'component-{ordinal}'
        destination.mkdir(exist_ok=True)
        messages, failed = [], None
        for recipe in directory.glob('*.json'):
            if json.loads(recipe.read_text()) == refusal.get('command'):
                failed = recipe.with_suffix('.log')
        for path in sorted(directory.glob('*.log')):
            shutil.copyfile(path, destination/path.name)
            text = path.read_text(errors='replace')
            if path == failed or (failed is None and ('LLVM ERROR:' in text or 'error:' in text)):
                messages.append(text.split('PLEASE submit a bug report')[0].strip())
        diagnostics[refusal['component']] = ('\n'.join(messages), str(destination))
    fields = ['function', 'component', 'entry', 'reason', 'detail', 'raw']
    def encoded(row):
        stream = io.StringIO()
        csv.DictWriter(stream, fields, lineterminator='\n').writerow(row)
        return stream.getvalue()
    header = ','.join(fields)+'\n'
    parts, body, used = [], [header], len(header.encode())
    for row in rows:
        if row['component'] in diagnostics:
            row['detail'], row['raw'] = diagnostics[row['component']]
        elif not row['raw']:
            row['raw'] = str(source/'catalog.json')
        if len(row['detail']) > 2048:
            row['detail'] = row['detail'][:2048]+' [full diagnostic in raw output]'
        text = encoded(row)
        size = len(text.encode())
        if used+size > 900_000 and len(body) > 1:
            parts.append(''.join(body))
            body, used = [header], len(header.encode())
        body.append(text)
        used += size
    parts.append(''.join(body))
    written = set()
    for index, text in enumerate(parts):
        path = out/f'native-{index:02d}.csv'
        path.write_text(text)
        written.add(path)
    for path in out.iterdir():
        if re.fullmatch(r'native-\d+\.csv', path.name) and path not in written:
            path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    write_native(args.source, args.out, args.raw)


if __name__ == '__main__':
    main()
