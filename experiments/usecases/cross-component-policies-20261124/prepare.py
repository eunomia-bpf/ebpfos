"""Lower the retained policy source inputs with the existing component producer.

Outputs are source/lowering diagnostics only. This performs no layout
publication, binding, normal load, image build or guest run.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--policy',choices=('W2','W3','W2receive','W3b','W2setter','W2end','W2cache','W2one','W2inittask'),required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--project-only',action='store_true',
        help='retain changed source inputs without repeating unchanged component compilation')
    parser.add_argument('--unit',action='append',
        help='lower only this translation unit; repeat for multiple changed units')
    parser.add_argument('--original',action='store_true',
        help='lower the same units from the untouched tree, for a layout pair')
    args=parser.parse_args()
    spec=json.loads((HERE/'sources.json').read_text())[args.policy]
    units={name:spec['units'][name] for name in args.unit} if args.unit else spec['units']
    files=[*spec['headers'],*spec.get('projection_only',{}),*spec['units']]
    patches=[HERE/name for name in spec.get('patches')or[spec['patch']]]
    record=dict(policy=args.policy,patch=[str(path)for path in patches],files=files,
        units=units,lower_only=True,layout_install=False,publication=False,
        image_build=False,guest=False,projection_only=spec.get('projection_only',{}),
        project_only=args.project_only)
    if args.dry_run:
        print(json.dumps(record));return
    from runtime.link.source_projection import project_files
    from runtime.link.source_proposal import prepare
    from tools.common import memory_workers
    args.out.mkdir(parents=True,exist_ok=True)
    # Git accepts exact short-context inputs that GNU patch --fuzz=0 does not.
    # Re-emit native Git's standard context without another source checkout.
    normalization=args.out/'patch-normalization'
    normalization.mkdir(exist_ok=True)
    git_environment=dict(os.environ,GIT_INDEX_FILE=str((normalization/'index').resolve()))
    command=['git','-C',str(ROOT/'kernel')]
    subprocess.run([*command,'read-tree','HEAD'],env=git_environment,check=True)
    # Later policy layers build on earlier ones, e.g. the receive/wakeup
    # boundaries use the value fields the block layer declares.
    for patch in patches:
        subprocess.run([*command,'apply','--cached','--whitespace=nowarn',str(patch)],
            env=git_environment,check=True)
    normalized=args.out/'normalized.patch'
    normalized.write_bytes(subprocess.check_output([*command,'diff','--cached','--binary','--no-ext-diff'],
        env=git_environment))
    projected=project_files({name:ROOT/'kernel'/name for name in files},
        normalized,args.out/'projection',directions=('forward',))
    (args.out/'projection.json').write_text(json.dumps(projected,indent=2)+'\n')
    if projected['status']!='projected':
        raise RuntimeError('policy component source projection failed; diagnostics retained')
    if args.project_only:
        record.update(projection=projected,lowering_performed=False)
        (args.out/'projection-results.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps(dict(policy=args.policy,status=projected['status'],
            compiler=False,guest=False,image_build=False,publication=False)))
        return
    sources={name:args.out/'projection/new'/name for name in files}
    overlay=args.out/'overlay.json'
    overlay.write_text(json.dumps(dict(version=0,roots=[dict(type='file',
        name=str(ROOT/'kernel'/name),**{'external-contents':str(path.resolve()),
        'use-external-name':False})for name,path in sources.items()]),indent=2)+'\n')
    def lower(item):
        name,functions=item
        folder=args.out/('original' if args.original else 'units')/name
        recipe=Path(name).parent/('.'+Path(name).stem+'.o.cmd')
        detail=dict(source=name,functions=functions,recipe=str(recipe))
        try:
            units=prepare(args.tree,recipe,functions,folder,
                source=None if args.original else sources[name],
                overlay=None if args.original else overlay,lower_only=True)
            detail.update(status='lowered' if units and all(u.get('stage')=='compiled' for u in units)
                else 'lowering_incomplete',units=units,
                requested_not_emitted=sorted(set(functions)-{u['function'] for u in units}))
        except Exception as error:
            detail.update(status='producer_error',error=str(error))
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'result.json').write_text(json.dumps(detail,indent=2)+'\n')
        return detail
    workers=min(len(units),memory_workers(None,root=args.out/'units'))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        records=list(pool.map(lower,units.items()))
    record.update(projection=projected,records=records)
    (args.out/'source-results.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(policy=args.policy,results=[dict(source=r['source'],status=r['status'])
        for r in records],guest=False,image_build=False,publication=False)))
    return int(any(r['status']!='lowered' for r in records))


if __name__=='__main__':raise SystemExit(main())
