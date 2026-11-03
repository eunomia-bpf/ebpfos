"""Pin a small bisection input set independently of its exporting lane.

Existing files are copied so an exporter can also rewrite them. If an export directory was
retired, restore its JIT ELF from the retained raw guest export and reapply
the ordinary section metadata. This performs no compilation or JIT run.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import tempfile

from tools.aot.elf import ELF
from tools.aot.jit import finish


def pin(source, destination):
    source, destination = Path(source).resolve(), Path(destination)
    if destination.exists() and source.samefile(destination):
        return
    # A producer may regenerate the same export path after a backend repair.
    # Replace the snapshot even when its old destination already exists.
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def prepare(entries, native, exports, raw, output):
    output, exports, raw = Path(output), Path(exports), Path(raw)
    output.mkdir(parents=True, exist_ok=True)
    objects, data = output/'objects', output/'data'
    objects.mkdir(exist_ok=True)
    data.mkdir(exist_ok=True)
    image = ELF(native)
    sections = {name: image.sections[section].name for _, name, section, _, _ in image.functions()}
    pools, result, recovered = {}, [], 0
    for index, original in enumerate(entries):
        entry = original.copy()
        source, destination = Path(entry['object']), objects/f'{index}.o'
        if source.exists():
            pin(source, destination)
        else:
            relative = source.relative_to(exports)
            archive = raw/relative.parts[0]/'run/objects'/(source.name+'.gz')
            with tempfile.TemporaryDirectory(prefix='aot-input-recovery-', dir='/var/tmp') as temporary:
                unpacked = Path(temporary)/'export.o'
                unpacked.write_bytes(gzip.decompress(archive.read_bytes()))
                finish(unpacked, destination, section=sections.get(entry['function'], '.text.'+entry['function']))
            recovered += 1
        entry['object'] = str(destination.resolve())
        if entry.get('data'):
            source = entry['data']
            if source not in pools:
                destination = data/f'{len(pools)}.o'
                pin(source, destination)
                pools[source] = str(destination.resolve())
            entry['data'] = pools[source]
        result.append(entry)
    return result, recovered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'native', 'exports', 'raw', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    entries, recovered = prepare(json.loads(args.manifest.read_text()), args.native,
                                  args.exports, args.raw, args.output)
    (args.output/'manifest.json').write_text(json.dumps(entries, indent=2)+'\n')
    print(json.dumps(dict(objects=len(entries), recovered_from_raw=recovered)))


if __name__ == '__main__':
    main()
