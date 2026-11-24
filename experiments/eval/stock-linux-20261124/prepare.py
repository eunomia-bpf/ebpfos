"""Read archive metadata/configuration without retaining a second kernel build."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import tarfile
from urllib.request import Request, urlopen


def read_url(url):
    with urlopen(url, timeout=45) as response:
        return response.read()


def config_values(text):
    result = {}
    for line in text.splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            name, value = line.split('=', 1)
            result[name] = value
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            result[line[2:-11]] = 'n'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--native-config', type=Path, required=True)
    parser.add_argument('--native-label', required=True)
    parser.add_argument('--stock-config', type=Path,
                        help='reuse the retained text configuration after Native restoration')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.dry_run:
        print(json.dumps(dict(config=config, image_build=False, guest=False,
                              binary_retained=False, source_tree_created=False)))
        return
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if args.stock_config:
        stock = args.stock_config.read_text()
        package_members = []
    else:
        (out/'archive-index.html').write_bytes(read_url(config['archive']))
        (out/'amd64-index.html').write_bytes(read_url(config['archive']+'amd64/'))
        # dpkg emits the tar to a pipe; the package and headers stay in memory.
        # Only .config text is saved, never vmlinuz or a source/header tree.
        package = read_url(config['headers'])
        result = subprocess.run(['dpkg-deb', '--fsys-tarfile', '/dev/stdin'],
                                input=package, capture_output=True)
        (out/'dpkg.stderr').write_bytes(result.stderr)
        result.check_returncode()
        with tarfile.open(fileobj=io.BytesIO(result.stdout), mode='r:*') as archive:
            package_members = [member.name for member in archive]
            member = archive.getmember(config['config_member'])
            stock = archive.extractfile(member).read().decode()
    native = args.native_config.read_text()
    (out/'stock.config').write_text(stock)
    (out/'native-observed.config').write_text(native)
    before, after = config_values(native), config_values(stock)
    rows = [dict(option=name, native=before.get(name, 'absent'),
                 stock=after.get(name, 'absent'))
            for name in sorted(before.keys() | after.keys())
            if before.get(name) != after.get(name)]
    with (out/'config-differences.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, ['option', 'native', 'stock'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    locations = {}
    for name in ('image', 'modules'):
        with urlopen(Request(config[name], method='HEAD'), timeout=45) as response:
            locations[name] = dict(url=response.url, status=response.status,
                                   bytes=response.headers.get('Content-Length'),
                                   last_modified=response.headers.get('Last-Modified'))
    stat = args.native_config.stat()
    summary = dict(research_question='RQ6', native_label=args.native_label,
                   native_config=dict(path=str(args.native_config.resolve()),
                                      bytes=stat.st_size, mtime_ns=stat.st_mtime_ns),
                   native_options=len(before), stock_options=len(after),
                   different_options=len(rows), locations=locations,
                   package_members=package_members, CC=0, LD=0, AR=0,
                   guest=0, binary_retained=False,
                   limits='Configuration text only; no boot/config equivalence or performance result')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key:value for key,value in summary.items() if key!='package_members'}))


if __name__ == '__main__':
    main()
