#!/usr/bin/env python3
"""Command data for contended packaged SQLite writers on the shared runner."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.catalogs import component_names

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['inputs','application','database','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--catalog-index',type=Path,help='source versions.json.gz; resolve original/eager through the shared catalogue interface')
 p.add_argument('--crash-writer',action='store_true',help='kill a spilled writer while the other version waits, then recover its hot journal')
 p.add_argument('--effect-trials',action='store_true',help='journal trial-owned aliases/fds; recover a refused code restoration after resource undo')
 p.add_argument('--inverse-failures',action='store_true',help='retry a real middle-unmap failure under a temporarily lowered guest VMA limit')
 p.add_argument('--memory-unmap',action='store_true',help='check rejected and middle-page unmaps under each live trial view')
 p.add_argument('--controller-unlink',action='store_true',help='unlink and drain controller history while both process groups retain their selected versions at a held writer/waiter boundary')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);inputs=a.inputs.resolve()
 catalogs=([dict(index=str(a.catalog_index.resolve()),version=v)for v in ['original','eager']]
           if a.catalog_index else[inputs/(v+'.json.gz')for v in ['original','eager']])
 names=component_names(catalogs)
 commands=[dict(op='link',functions=names,catalog=path if isinstance(path,dict)else str(path),require_all=True)for path in catalogs]
 argv=['/mutable-app']+(['--crash-writer']if a.crash_writer else[])+(['--effect-trials']if a.effect_trials else[])+(['--inverse-failures']if a.inverse_failures else[])+(['--memory-unmap']if a.memory_unmap else[])
 if a.controller_unlink:
  argv+=['--controller-unlink']
  commands[:0]=[dict(op='status',counts=True,expect_errno=-95),dict(op='status',counts='invalid',expect_errno=-22),dict(op='status',counts=False)]
  commands.extend([dict(op='spawn',argv=argv,inherit_views=[0,1,2],stdout='/output/workload.stdout',ready=True,view_channel=True),
   dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='rollback'),dict(op='rollback'),
   dict(op='status',counts=True),dict(op='offer_view',history=0),dict(op='join'),dict(op='status',counts=True)])
 else:commands.extend([dict(op='exec',argv=argv,inherit_views=[0,1,2],stdout='/output/workload.stdout'),dict(op='rollback'),dict(op='rollback')])
 command=a.out/'commands.jsonl';command.write_text(''.join(json.dumps(r)+'\n'for r in commands))
 files={name:str(inputs/name)for name in ['controller','manager.o','task-manager.o','ld.so','libsqlite3.so.0','libm.so.6','libc.so.6','sqlite3','libz.so.1','libreadline.so.8','libtinfo.so.6','observer.o']}
 files.update({'mutable-app':str(a.application.resolve()),'shared.db':str(a.database.resolve())})
 sample=a.out/'sample.json';sample.write_text(json.dumps([dict(function=name,slot=index,result_bits=64,scalar_differential=False)for index,name in enumerate(names)]))
 files['sample.json']=str(sample.resolve())
 tables=[dict(file=f'mutable-{g}.csv',columns=['group','round','check','errors'])for g in range(2)]
 tables.append(dict(file='locks.csv',columns=['round','holder','waiter','errors']))
 if a.crash_writer:tables.append(dict(file='crash.csv',columns=['check','errors']))
 if a.effect_trials:tables.extend(dict(file=f'effects-{g}.csv',columns=['group','round','check','errors'])for g in range(2))
 if a.inverse_failures:tables.extend(dict(file=f'inverse-{g}.csv',columns=['group','check','errors'])for g in range(2))
 if a.memory_unmap:tables.extend(dict(file=f'unmap-{g}.csv',columns=['group','check','errors'])for g in range(2))
 if a.controller_unlink:tables.append(dict(file='controller-unlink.csv',columns=['check','errors']))
 checks=[dict(arm=arm,file=name,equals=dict(errors=0))for arm in ['native','compiled']for name in ['mutable-0.csv','mutable-1.csv','locks.csv','object-0.csv','object-1.csv']]
 if a.crash_writer:checks.extend(dict(arm=arm,file='crash.csv',equals=dict(errors=0))for arm in ['native','compiled'])
 if a.effect_trials:checks.extend(dict(arm=arm,file=f'effects-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
 if a.inverse_failures:checks.extend(dict(arm=arm,file=f'inverse-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
 if a.memory_unmap:checks.extend(dict(arm=arm,file=f'unmap-{g}.csv',equals=dict(errors=0))for arm in ['native','compiled']for g in range(2))
 if a.controller_unlink:checks.extend(dict(arm=arm,file='controller-unlink.csv',equals=dict(errors=0))for arm in ['native','compiled'])
 plan=dict(image=str(inputs/'bzImage'),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,
  sessions=[dict(scope='task',catalog=catalogs[0]if isinstance(catalogs[0],dict)else str(catalogs[0]),commands=str(command.resolve()),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],
  native=' '.join(argv)+' > /output/workload.stdout\n',compare=[dict(native='workload.stdout',compiled='workload.stdout')],
  compare_tables=tables,table_checks=checks,memory_mib=4096,timeout_seconds=180,
  policy_oracle='Same writable SQLite inode,normal unix VFS and rollback-journal transactions. Native Linux is a separate boot. Mapping policy resource work may differ; no isolated timing or independent compiled writer claim.')
 path=a.out/'plan.json';path.write_text(json.dumps(plan,indent=2));print(path)

if __name__=='__main__':main()
