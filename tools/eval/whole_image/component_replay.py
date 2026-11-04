"""Replace rebuilt component records and prepare one whole-image transaction.

Rebuild catalogs select complete components by a recorded failure class. Valid
objects outside that class remain reusable; the shared native resolver binds
all candidates against the execution image again.
"""
import argparse
import json
from pathlib import Path

from runtime.link.components import Components
from runtime.link.image_source import prepare_components
from runtime.link.image import prepare


def prepare_replay(config, output):
    def read(directory, name):
        return json.loads((Path(directory)/name).read_text())

    entries = read(config['baseline'], 'programs.json')
    native = read(config['baseline'], 'native.json')
    for directory in config['rebuilds']:
        selected = {c['id'] for c in read(directory, 'catalog.json')['components']}
        entries = [e for e in entries if e['component_id'] not in selected]
        entries += read(directory, 'programs.json')
        native = [r for r in native if r['component'] not in selected]
        native += read(directory, 'native.json')
    # Re-resolve native binding refusals along with all emitted candidates.
    native = [r for r in native if r['reason'] != 'native target resolution refused component']
    result = prepare_components(Components.open(config['catalog']), entries, native, output,
        target_resolver=config['target_resolver'], image_btf=config['image_btf'])
    if config.get('bundle'):
        bundle = Path(config['bundle'])
        bundle.mkdir(parents=True, exist_ok=True)
        # The transaction preparer owns object staging and every companion
        # record. Reusing a hand-picked symlink list loses operations/authority
        # metadata and keeps old producers after a rebuilt component changes.
        (bundle/'native.json').write_text(json.dumps(result[1])+'\n')
        if result[0]:
            prepare(result[0], bundle)
        else:
            (bundle/'image.tsv').unlink(missing_ok=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--config', type=Path)
    inputs.add_argument('--compile-config', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.compile_config:
        from .component_census import compile_catalog
        config = json.loads(args.compile_config.read_text())
        catalog = Components.open(config.pop('catalog'))
        source = config.pop('source_ir')
        jobs = config.pop('jobs', 1)
        window = config.pop('window', 256)
        # Bind once against the execution image in prepare_replay. Completed
        # compilation windows need only the actual emitted objects and native
        # compiler failures, and survive an interrupted later window.
        config.pop('target_resolver', None)
        entries, native = compile_catalog(catalog, source, args.out, jobs=jobs,
            window=window, resume=args.resume, target_resolver=None, **config)
        prepare_components(catalog, entries, native, args.out)
    else:
        prepare_replay(json.loads(args.config.read_text()), args.out)


if __name__ == '__main__':
    main()
