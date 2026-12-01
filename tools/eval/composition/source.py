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
    parser.add_argument('--image',choices=('native','aot'),default='native',
        help='image whose symbols and BTF the entries are bound to and packaged against')
    parser.add_argument('--function',default='kernel_init_pages')
    parser.add_argument('--source',default='mm/page_alloc.c')
    parser.add_argument('--recipe',type=Path,default=Path('mm/.page_alloc.o.cmd'))
    parser.add_argument('--also-function',action='append',default=[],
        help='additional roots in the same proposed translation unit/component')
    parser.add_argument('--entry-function',action='append',default=[],
        help='publish macro-generated callers of the replaced definitions')
    parser.add_argument('--support-function',action='append',default=[],
        help='compile an existing proposed helper as a provider, without publishing it')
    parser.add_argument('--definitions',type=Path,
        help='directory of replacement function C files (default: beside this script)')
    parser.add_argument('--source-patch',type=Path,
        help='retained patch for this translation unit,including macro-generated entry bodies')
    parser.add_argument('--preamble',type=Path,
        help='shared C declarations inserted before the first replaced definition')
    parser.add_argument('--import-callee',action='append',default=[],
        help='leave this unchanged image callee as a declaration in the proposed unit')
    args=parser.parse_args()
    target=args.function
    source=ROOT/'kernel'/args.source
    functions=[target,*args.also_function]
    entries_requested=args.entry_function or functions
    directory=args.definitions or ROOT/'experiments/usecases/uc2-agent-self-change/will-agent-20261124'
    definitions={}if args.source_patch else{name:directory/(name+'.c') for name in functions}
    definition=definitions.get(target)
    recipe=args.recipe
    record=dict(target=target,source=str(source),definition=str(definition)if definition else None,recipe=str(recipe),
        source_patch=str(args.source_patch)if args.source_patch else None,
        image_build=False,guest=False,publication=False,site_review='pending',
        original_field_facts=True,native_entry_abi=True,functions=functions,
        definitions={name:str(path) for name,path in definitions.items()},
        preamble=str(args.preamble) if args.preamble else None,
        original_callee_imports=args.import_callee,
        support_functions=args.support_function,entry_functions=entries_requested)
    if args.dry_run:
        print(json.dumps(record));return
    from runtime.link.source_proposal import prepare
    from tools.aot.bind_koperations import TargetBindings,prepare as bind
    from tools.aot.outputs import write_if_changed
    from runtime.link.image import prepare as package
    spans=importlib.import_module('tools.eval.composition.alternate').scan
    original=source.read_text()
    if args.source_patch:
        from runtime.link.source_projection import project_files
        projection=project_files({source.name:source},args.source_patch,args.out/'projection',directions=('forward',))
        record['projection']=projection
        original=(args.out/'projection/new'/source.name).read_text()
    replacements=[]
    for name,path in definitions.items():
        matches=[span for span in spans(original) if span[0]==name]
        if len(matches)!=1:
            raise ValueError(f'{name}: expected one definition, found {len(matches)}')
        _,begin,end=matches[0]
        replacements.append((begin,end,path.read_text().strip()))
    for name in args.import_callee:
        if name in definitions:
            raise ValueError('a publication root cannot also be an imported callee: '+name)
        matches=[span for span in spans(original) if span[0]==name]
        if len(matches)!=1:
            raise ValueError(f'{name}: expected one original definition, found {len(matches)}')
        _,begin,end=matches[0]
        declaration=original[begin:original.index('{',begin,end)].rstrip()+';'
        replacements.append((begin,end,declaration))
    replacements.sort()
    proposed=original
    for begin,end,replacement in reversed(replacements):
        proposed=proposed[:begin]+'\n'+replacement+proposed[end:]
    if args.preamble:
        begin=replacements[0][0]
        proposed=proposed[:begin]+'\n'+args.preamble.read_text()+'\n'+proposed[begin:]
    args.out.mkdir(parents=True,exist_ok=True)
    changed=args.out/source.name
    write_if_changed(changed,proposed)
    # Compile the changed contents as the same logical source file. Existing
    # Kbuild prefix maps then preserve its identity; the overlay and flat input
    # retain which contents were actually proposed. This is not a debug rename
    # of an already compiled object or an original-site inheritance verdict.
    overlay=args.out/'source-overlay.json'
    write_if_changed(overlay,json.dumps(dict(version=0,roots=[dict(type='file',
        name=str(source.resolve()),**{'external-contents':str(changed.resolve()),
        'use-external-name':False})]),indent=2)+'\n')
    entries=prepare(args.tree,recipe,list(dict.fromkeys([*functions,*entries_requested,*args.support_function])),args.out/'component',source=source,
        overlay=overlay,targets=entries_requested,original=True,native_entry_abi=True)
    compiler=args.tree/'compiler'
    image=args.tree/'inputs'/(args.image+'.vmlinux')
    resolver=TargetBindings(image,census=compiler/'census-unit',ids=compiler/'koperation-ids')
    bound=args.out/'bound'
    original_entries=json.loads((args.out/'component/original/prepared/entries.json').read_text())
    bind(entries,resolver,bound,codegen=compiler/'bpf-codegen',bind_pools=True,
        original_entries=original_entries)
    entries=json.loads((bound/'entries.json').read_text())
    package(entries,args.out/'package',native_image=image)
    record.update(package=str(args.out/'package'),changed_source=str(changed),
        overlay=str(overlay),entries=entries)
    (args.out/'preparation.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(record,entries=len(entries))))


if __name__=='__main__':main()
