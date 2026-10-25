#!/usr/bin/env python3
"""Data-only common-runtime plan for the retained SQLite policy catalogue."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.catalogs import component_names

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['image','controller','manager','task-manager','application','database','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ['original','eager','catalog-index']:parser.add_argument('--'+name,type=Path)
    parser.add_argument('--observer',type=Path)
    parser.add_argument('--blocks',type=int,choices=[1,32],default=32)
    parser.add_argument('--learn-policies',action='store_true',help='freeze choices from eight pilot blocks;validate on the remaining blocks')
    parser.add_argument('--worker-threads',action='store_true')
    parser.add_argument('--open-retry',action='store_true',help='check failed owner setup preserves descriptors and permits retry')
    parser.add_argument('--recover-views',action='store_true')
    parser.add_argument('--retire-views',action='store_true',help='retire offered slots while fork/exec CLI children retain their selected versions')
    parser.add_argument('--sqlite-cli',type=Path,help='unchanged packaged sqlite3 executable; fork/exec from each selected process-group owner')
    parser.add_argument('--late-offer',action='store_true',help='consume a queued offer after real acknowledgement timeout,producer retirement and descriptor reuse')
    parser.add_argument('--live-offers',action='store_true',help='link fresh versions after workers start,delegate them at idle boundaries,and retire producer handles before application batches')
    parser.add_argument('--transfer-alias',action='store_true',help='check copied outgoing leases cannot close or acknowledge the original transfer,including descriptor reuse')
    parser.add_argument("--owner-alias",action="store_true",help="check copied active task journals cannot commit,restore or release another owner")
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    if not args.catalog_index and not(args.original and args.eager):parser.error('provide --catalog-index or both --original and --eager')
    catalogs=([dict(index=str(args.catalog_index.resolve()),version=v)for v in ['original','eager']]
              if args.catalog_index else[str(args.original.resolve()),str(args.eager.resolve())])
    files={'controller':str(args.controller.resolve()),'manager.o':str(args.manager.resolve()),'task-manager.o':str(args.task_manager.resolve()),'sqlite-app':str(args.application.resolve()),'shared.db':str(args.database.resolve())}
    for name,host in [('ld.so','/lib64/ld-linux-x86-64.so.2'),('libsqlite3.so.0','/usr/lib/x86_64-linux-gnu/libsqlite3.so.0'),('libm.so.6','/lib/x86_64-linux-gnu/libm.so.6'),('libc.so.6','/lib/x86_64-linux-gnu/libc.so.6')]:files[name]=str(Path(host).resolve())
    names=component_names(catalogs)
    commands=[dict(op='link',functions=names,catalog=catalogs[0],require_all=True),dict(op='link',functions=names,catalog=catalogs[1],require_all=True),dict(op='exec',argv=['/sqlite-app',str(args.blocks)],inherit_views=[0,1,2],stdout='/output/workload.stdout'),dict(op='rollback'),dict(op='rollback')]
    if args.learn_policies:
        if args.blocks!=32 or args.worker_threads:parser.error('--learn-policies requires32 blocks and process owners')
        commands[2]['argv'].append('--learn-policies')
    if args.open_retry:commands[2]['argv'].append('--open-retry')
    if args.worker_threads:commands[2]['argv'].append('--worker-threads')
    if args.recover_views:commands[2]['argv'].append('--recover-views')
    if args.retire_views:
        if not args.sqlite_cli:parser.error('--retire-views needs --sqlite-cli')
        commands[2]['argv'].append('--retire-views')
    if args.sqlite_cli:
        if args.worker_threads:parser.error('--sqlite-cli needs single-threaded process-group owners')
        commands[2]['argv'].append('--sqlite-cli')
        files['sqlite3']=str(args.sqlite_cli.resolve())
        for library in ['libz.so.1','libreadline.so.8','libtinfo.so.6']:files[library]=str((Path('/lib/x86_64-linux-gnu')/library).resolve())
    if args.owner_alias:args.live_offers=True
    if args.transfer_alias:args.live_offers=True
    if args.late_offer:args.live_offers=True
    if args.live_offers:
        if not args.sqlite_cli or args.worker_threads or args.retire_views:parser.error('--live-offers requires single-threaded CLI workers without --retire-views')
        commands[2]['op']='spawn';commands[2].update(ready=True,view_channel=True);commands[2]['argv'].append('--live-offers')
        commands=commands[:3]+[dict(op='link',functions=names,catalog=catalogs[0],require_all=True),dict(op='offer_view',history=3),dict(op='link',functions=names,catalog=catalogs[1],require_all=True),dict(op='offer_view',history=4),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names,keep_observer=bool(args.observer)),dict(op='offer_view',history=0),dict(op='join'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
    if args.owner_alias:commands[2]['argv'].append('--owner-alias')
    if args.transfer_alias:commands[2]['argv'].append('--transfer-alias')
    if args.late_offer:
        if args.blocks!=1:parser.error('--late-offer is a one-block functional control')
        commands[2]['argv'].append('--late-offer')
        commands=commands[:4]+[dict(op='offer_view',history=3,expect_errno=-110),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names,keep_observer=bool(args.observer)),dict(op='link',functions=names,catalog=catalogs[1],require_all=True),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names,keep_observer=bool(args.observer)),dict(op='status',lifetimes=True),dict(op='join'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
    path=args.out/'commands.jsonl';path.write_text(''.join(json.dumps(row)+'\n'for row in commands))
    session=dict(scope='task',catalog=catalogs[0],commands=str(path.resolve()))
    if args.observer:
        sample=args.out/'sample.json';sample.write_text(json.dumps([dict(function=name,slot=slot,result_bits=64,scalar_differential=False)for slot,name in enumerate(names)]))
        files.update({'sample.json':str(sample.resolve()),'observer.o':str(args.observer.resolve())})
        session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
    checks=[dict(arm=arm,file=f'applications-{g}.csv',equals=dict(errors=0,units=100 if g else 8,queries=100 if g else 8))for arm in ['native','compiled']for g in range(2)]
    checks.extend(dict(arm=arm,file=f'checks-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
    if args.worker_threads:checks.extend(dict(arm=arm,file=f'leaders-{g}.csv',equals=dict(errors=0,calls=8))for arm in ['native','compiled']for g in range(2))
    if args.recover_views:checks.extend(dict(arm=arm,file=f'recovery-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
    if args.retire_views:checks.extend(dict(arm=arm,file=f'retirement-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
    if args.open_retry:checks.extend(dict(arm=arm,file=f'open-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
    if args.live_offers:checks.extend(dict(arm=arm,file=f'offers-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
    if args.owner_alias:checks.extend(dict(arm='compiled',file=f'owner-alias-{g}.csv',equals=dict(errors=0))for g in range(2))
    if args.transfer_alias:checks.append(dict(arm='compiled',file='transfer-alias.csv',equals=dict(errors=0)))
    if args.late_offer:checks.extend(dict(arm=arm,file='late-offer.csv',equals=dict(errors=0))for arm in ['native','compiled'])
    tables=[dict(file=f'applications-{g}.csv',columns=['block','cell','sequence','group','units','queries','checksum','errors'])for g in range(2)]
    comparisons=[dict(native='workload.stdout',compiled='workload.stdout')]
    comparisons.extend(dict(native=name,compiled=name)for name in ['database-before.sha256','database-after.sha256'])
    comparisons.append(dict(native='database-before.sha256',compiled='database-after.sha256'))
    plan=dict(image=str(args.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[session],native=f'/sqlite-app {args.blocks}'+(' --learn-policies'if args.learn_policies else'')+(' --open-retry'if args.open_retry else'')+(' --worker-threads'if args.worker_threads else'')+(' --recover-views'if args.recover_views else'')+(' --sqlite-cli'if args.sqlite_cli else'')+(' --retire-views'if args.retire_views else'')+(' --live-offers'if args.live_offers else'')+(' --late-offer'if args.late_offer else'')+(' --owner-alias'if args.owner_alias else'')+(' --transfer-alias'if args.transfer_alias else'')+' > /output/workload.stdout\n',compare=comparisons,table_checks=checks,compare_tables=tables,memory_mib=4096,timeout_seconds=600,policy_oracle='Separate native Linux performs the same SQLite queries and mapping/error checks. MAP_POPULATE intentionally changes residency/resource work; equal application outputs are not unchanged-argument resource equivalence.')
    (args.out/'plan.json').write_text(json.dumps(plan,indent=2));print(args.out/'plan.json')

if __name__=='__main__':main()
