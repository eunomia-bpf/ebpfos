#!/usr/bin/env python3
"""Describe the group clients for tools/rt.py run; no guest runner lives here."""
import argparse
import gzip
import json
import re
from pathlib import Path

PHASES=[('00-native','native'),('01-scalar','scalar'),('02-pairs','pairs'),
        ('03-mixed','mixed'),('04-opposite','opposite'),('05-native','native'),
        ('06-opposite','opposite'),('07-mixed','mixed'),('08-pairs','pairs'),
        ('09-scalar','scalar'),('10-copy','copy'),('11-native','native')]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['image','controller','manager','task-manager','application','incompatible','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--original','--first-catalog',type=Path,required=True,dest='original')
    p.add_argument('--pairs','--second-catalog',type=Path,required=True,dest='pairs')
    p.add_argument('--algorithms',nargs=2,default=['scalar','pairs'],metavar=('FIRST','SECOND'))
    p.add_argument('--adaptive-catalog',type=Path,help='optional third uniform control; keeps the extra first-algorithm copy')
    p.add_argument('--observer',type=Path)
    p.add_argument('--groups',type=int,default=4097)
    p.add_argument('--jobs',type=int,default=128)
    p.add_argument('--jobs-per-group',type=int,nargs=2,metavar=('INVENTORY','AUTHORIZATION'),
                   help='request counts for the two co-running clients; overrides --jobs')
    p.add_argument('--transport',choices=['exec','service','wire'],default='exec')
    a=p.parse_args();jobs=a.jobs_per_group or [a.jobs,a.jobs]
    if len(set(a.algorithms))!=2 or any(not re.fullmatch(r'[a-z][a-z0-9-]*',x)for x in a.algorithms):
        p.error('--algorithms needs two distinct names containing lowercase letters,digits orhyphens')
    if a.adaptive_catalog and 'adaptive' in a.algorithms:
        p.error('--adaptive-catalog reserves the algorithm name adaptive')
    phases=[]
    for phase,policy in PHASES:
        prefix,label=phase.split('-',1)
        if label=='scalar':label=a.algorithms[0]
        elif label=='pairs':label=a.algorithms[1]
        phases.append((prefix+'-'+label,policy))
    if a.adaptive_catalog:
        phases.insert(3,('02-adaptive','adaptive'))
        phases.insert(next(i for i,x in enumerate(phases)if x[0].startswith('08-')),('08-adaptive','adaptive'))
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    original=a.original.read_bytes()
    rows=json.loads(gzip.decompress(original)if a.original.suffix=='.gz'else original)
    function=rows[0]['function']
    catalogs={key:str(getattr(a,key).resolve())for key in ['original','pairs','incompatible']}
    if a.adaptive_catalog:catalogs['adaptive']=str(a.adaptive_catalog.resolve())
    files={'controller':str(a.controller.resolve()),'manager.o':str(a.manager.resolve()),
           'task-manager.o':str(a.task_manager.resolve()),'group-app':str(a.application.resolve())}
    if a.observer:
        sample=out/'sample.json'
        sample.write_text(json.dumps([dict(function=function,slot=0,result_bits=64,scalar_differential=False)]))
        files.update({'observer.o':str(a.observer.resolve()),'sample.json':str(sample)})
    sessions=[]
    for group in range(2):
        commands=[];selected=None;history=[];offered=set()
        for phase,policy in phases:
            target=(None if policy=='native'else (3 if a.adaptive_catalog else 2)if policy=='copy'else 2 if policy=='adaptive'else 0 if policy=='scalar'
                    else 1 if policy=='pairs'else 1-group if policy=='mixed'else group)
            c=dict(op='unlink'if target is None else'link',functions=[function],require_all=True)
            if target is not None:
                if target not in offered:
                    c['catalog']=catalogs['adaptive'if policy=='adaptive'else'original'if policy in ('scalar','copy')else'pairs'];offered.add(target)
                else:c['candidates']={function:target}
            if target!=selected:history.append(selected);selected=target
            commands.append(c)
            if phase=='03-mixed':
                commands.append(dict(op='link',functions=[function],catalog=catalogs['incompatible'],
                                     require_all=True,expect_errno=-125))
            commands.append(dict(op='exec',argv=['/group-app',str(group),phase,str(a.groups),str(jobs[group])]+([a.transport]if a.transport!='exec'else[]),
                                 stdout=f'/output/g{group}-{phase}.csv'))
        while history:commands.append(dict(op='rollback'));selected=history.pop()
        assert selected is None
        path=out/f'commands-{group}.jsonl'
        path.write_text(''.join(json.dumps(c)+'\n'for c in commands))
        session=dict(scope='task',catalog=catalogs['original'],commands=str(path))
        if a.observer:session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
        sessions.append(session)
    native=[]
    for phase,_ in phases:
        for group in range(2):
            native.extend([f'/group-app {group} {phase} {a.groups} {jobs[group]}'+(' '+a.transport if a.transport!='exec'else'')+f' > /output/g{group}-{phase}.csv &',f'p{group}=$!'])
        native.extend(['wait "$p0" || exit 1','wait "$p1" || exit 1'])
    plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',
        launch_prefix=['/group-app','launch',str(a.groups)],memory_mib=4096,timeout_seconds=600,files=files,
        native='\n'.join(native)+'\n',sessions=sessions,
        compare=[dict(native=f'g{g}-{phase}.csv',compiled=f'g{g}-{phase}.csv')for phase,_ in phases for g in range(2)],
        compare_tables=[dict(file=f'app-{g}-{phase}-jobs.csv',columns=['job','bytes','digest','correct','allow','deny','input_gid','decision'])
                        for phase,_ in phases for g in range(2)],
        table_checks=[dict(arm=arm,file=f'app-{g}-{phase}-process.csv',equals=dict(errors=0,jobs=jobs[g]))
                      for arm in ['native','compiled']for phase,_ in phases for g in range(2)])
    if a.algorithms!=['scalar','pairs']or a.adaptive_catalog:
        plan['algorithm_labels']=a.algorithms+(['adaptive']if a.adaptive_catalog else[])
    (out/'plan.json').write_text(json.dumps(plan,indent=2))
    print(out/'plan.json')

if __name__=='__main__':main()
