"""Prepare the one fixed version of ptrview's per-mm page-table functions.

This splices fixed definitions into a flat copy of kernel/ebpfos/ptview.c and
compiles that copy as the same logical source file through the existing
producer, exactly as experiments/usecases/mballoc-policy-20261124/prepare.py
does for fs/ext4/mballoc.c. No source tree is copied and nothing is rebuilt for
an image: this produces one component version.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

def splice(original, definition, functions):
    """Replace each named definition span with the one fixed body of that name."""
    spans = importlib.import_module(
        'experiments.usecases.component-composition.alternate').scan
    found = {name: (begin, end) for name, begin, end in spans(original)}
    helpers = [name for name in functions if name not in found]
    replaced = [name for name in functions if name in found]
    bodies = {name: (begin, end) for name, begin, end in spans(definition)}
    text = original
    for name in sorted(replaced, key=lambda n: found[n][0], reverse=True):
        if name not in bodies:
            raise SystemExit('definition file has no ' + name)
        body = definition[bodies[name][0]:bodies[name][1]].strip()
        begin, end = found[name]
        text = text[:begin] + body + '\n' + text[end:]
    # Address-taken callbacks absent from Native keep private component names.
    # Insert them after the original types/dependencies and before their root.
    if helpers:
        at = min(found[name][0] for name in replaced)
        prefix = '\n\n'.join(definition[bodies[name][0]:bodies[name][1]].strip()
                              for name in helpers)
        text = text[:at] + prefix + '\n\n' + text[at:]
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--definition', type=Path,
                        default=Path(__file__).with_name('ptview-drain.c'))
    parser.add_argument('--source', default='kernel/ebpfos/ptview.c')
    parser.add_argument('--recipe', type=Path, default=Path('kernel/ebpfos/.ptview.o.cmd'))
    parser.add_argument('--roots', nargs='+', help='publication roots; other replaced definitions stay in their callers')
    args = parser.parse_args()

    source = ROOT / 'kernel' / args.source
    scan = importlib.import_module('experiments.usecases.component-composition.alternate').scan
    functions = tuple(name for name, _, _ in scan(args.definition.read_text()))
    roots = tuple(args.roots or functions)
    record = dict(targets=list(roots), definitions=list(functions), source=str(source),
                  definition=str(args.definition), recipe=str(args.recipe),
                  image_build=False, guest=False, publication=False)
    if args.dry_run:
        print(json.dumps(record))
        return

    from runtime.link.source_proposal import prepare
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from tools.aot.outputs import write_if_changed
    from runtime.link.image import prepare as package

    changed_text = splice(source.read_text(), args.definition.read_text(), functions)
    args.out.mkdir(parents=True, exist_ok=True)
    changed = args.out / source.name
    write_if_changed(changed, changed_text)
    overlay = args.out / 'source-overlay.json'
    write_if_changed(overlay, json.dumps(dict(version=0, roots=[dict(type='file',
        name=str(source.resolve()), **{'external-contents': str(changed.resolve()),
        'use-external-name': False})]), indent=2) + '\n')
    entries = prepare(args.tree, args.recipe, list(functions), args.out / 'component',
                     source=source, overlay=overlay, targets=list(roots), original=True)
    compiler = args.tree / 'compiler'
    image = args.tree / 'inputs/native.vmlinux'
    resolver = TargetBindings(image, census=compiler / 'census-unit',
                              ids=compiler / 'koperation-ids')
    bound = args.out / 'bound'
    original_entries = json.loads(
        (args.out / 'component/original/prepared/entries.json').read_text())
    bind(entries, resolver, bound, codegen=compiler / 'bpf-codegen', bind_pools=True,
         original_entries=original_entries)
    entries = json.loads((bound / 'entries.json').read_text())
    for entry in entries:
        entry['tier'] = 'trusted'
    package(entries, args.out / 'package')
    record.update(package=str(args.out / 'package'), changed_source=str(changed),
                  overlay=str(overlay), entries=len(entries))
    (args.out / 'preparation.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(record, entries=len(entries))))


if __name__ == '__main__':
    main()