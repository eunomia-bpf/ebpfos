"""Prepare this experiment's single C proposal through the existing producer.

This writes one flat changed translation unit, never another source tree.
Admission, site review, publication and measurements are separate operations.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--providers',default='',help='comma-separated callees compiled as providers, never published')
    parser.add_argument('--function',default='lookup_fast')
    parser.add_argument('--source',default='fs/namei.c')
    parser.add_argument('--recipe',type=Path,default=Path('fs/.namei.o.cmd'))
    args=parser.parse_args()
    target=args.function
    source=ROOT/'kernel'/args.source
    definition=Path(__file__).with_name(target+'.c')
    recipe=args.recipe
    record=dict(target=target,source=str(source),definition=str(definition),recipe=str(recipe),
        image_build=False,guest=False,publication=False,site_review='pending',
        original_field_facts=True,providers=args.providers)
    if args.dry_run:
        print(json.dumps(record));return
    from runtime.link.source_proposal import prepare
    from tools.aot.bind_koperations import TargetBindings,prepare as bind
    from tools.aot.outputs import write_if_changed
    from runtime.link.image import prepare as package
    spans=importlib.import_module('experiments.usecases.component-composition.alternate').scan
    original=source.read_text()
    _,begin,end=next(span for span in spans(original)if span[0]==target)
    replacement=definition.read_text().strip()
    args.out.mkdir(parents=True,exist_ok=True)
    changed=args.out/source.name
    write_if_changed(changed,original[:begin]+'\n'+replacement+original[end:])
    # Compile the changed contents as the same logical source file. Existing
    # Kbuild prefix maps then preserve its identity; the overlay and flat input
    # retain which contents were actually proposed. This is not a debug rename
    # of an already compiled object or an original-site inheritance verdict.
    overlay=args.out/'source-overlay.json'
    write_if_changed(overlay,json.dumps(dict(version=0,roots=[dict(type='file',
        name=str(source.resolve()),**{'external-contents':str(changed.resolve()),
        'use-external-name':False})]),indent=2)+'\n')
    providers=[name for name in args.providers.split(',') if name]
    entries=prepare(args.tree,recipe,[target]+providers,args.out/'component',source=source,
        overlay=overlay,targets=[target],original=True)
    compiler=args.tree/'compiler'
    image=args.tree/'inputs/native.vmlinux'
    resolver=TargetBindings(image,census=compiler/'census-unit',ids=compiler/'koperation-ids')
    bound=args.out/'bound'
    original_entries=json.loads((args.out/'component/original/prepared/entries.json').read_text())
    bind(entries,resolver,bound,codegen=compiler/'bpf-codegen',bind_pools=True,
        original_entries=original_entries)
    entries=json.loads((bound/'entries.json').read_text())
    package(entries,args.out/'package')
    record.update(package=str(args.out/'package'),changed_source=str(changed),
        overlay=str(overlay),entries=entries)
    (args.out/'preparation.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(record,entries=len(entries))))


if __name__=='__main__':main()
