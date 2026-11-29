"""Compile one component version of timestamp_truncate with the existing producer.

One flat changed translation unit (fs/inode.c) spliced at the definition's own
span, the tree's own Kbuild recipe and pass groups, then the ordinary binding
and packaging steps. No image, Native, kernel source or recipe changes; the
only product is one package (object, frames, image.tsv, files.json).
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--function', default='timestamp_truncate')
    parser.add_argument('--source', default='fs/inode.c')
    parser.add_argument('--recipe', type=Path, default=Path('fs/.inode.o.cmd'))
    parser.add_argument('--definition', type=Path,
                        help='definition body to splice; default is <function>.c')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    target = args.function
    source = ROOT/'kernel'/args.source
    definition = args.definition or Path(__file__).with_name(target+'.c')
    record = dict(target=target, source=str(source), definition=str(definition),
                  recipe=str(args.recipe), image_build=False, guest=False,
                  publication=False, original_field_facts=True)
    if args.dry_run:
        print(json.dumps(record)); return
    from runtime.link.source_proposal import prepare
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from tools.aot.outputs import write_if_changed
    from runtime.link.image import prepare as package
    spans = importlib.import_module('experiments.usecases.component-composition.alternate').scan
    original = source.read_text()
    _, begin, end = next(span for span in spans(original) if span[0] == target)
    args.out.mkdir(parents=True, exist_ok=True)
    changed = args.out/source.name
    write_if_changed(changed, original[:begin]+'\n'+definition.read_text().strip()+'\n'+original[end:])
    overlay = args.out/'source-overlay.json'
    write_if_changed(overlay, json.dumps(dict(version=0, roots=[dict(type='file',
        name=str(source.resolve()), **{'external-contents': str(changed.resolve()),
        'use-external-name': False})]), indent=2)+'\n')
    entries = prepare(args.tree, args.recipe, [target], args.out/'component', source=source,
                      overlay=overlay, targets=[target], original=True)
    compiler = args.tree/'compiler'
    resolver = TargetBindings(args.tree/'inputs/native.vmlinux',
                              census=compiler/'census-unit', ids=compiler/'koperation-ids')
    original_entries = json.loads((args.out/'component/original/prepared/entries.json').read_text())
    bound = args.out/'bound'
    bind(entries, resolver, bound, codegen=compiler/'bpf-codegen', bind_pools=True,
         original_entries=original_entries)
    entries = json.loads((bound/'entries.json').read_text())
    package(entries, args.out/'package')
    record.update(package=str(args.out/'package'), changed_source=str(changed),
                  overlay=str(overlay), entries=len(entries))
    (args.out/'preparation.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(dict(record, entries=len(entries))))


if __name__ == '__main__':
    main()
