"""Read caller-task receipts from the shared named run; require actual selected-PID entry."""
import argparse,gzip,json
from collections import Counter
from pathlib import Path
from runtime.link.named_cohort import rows,write
from runtime.link.transactions import check_replies

def descendant_root(pid,parents,roots):
    """Optional observed ancestry, only for one cooperative exec lifetime.

    A PID-only map cannot disambiguate repeated exec roots. Missing/conflicting
    (zero) edges and cycles earn no descendant execution credit.
    """
    if len(roots)!=1:return None
    seen=set()
    while pid and pid not in seen:
        if pid in roots:return pid
        seen.add(pid);pid=parents.get(pid,0)
    return None


def checked_tables(directory):
    functions=rows(directory/'functions.csv');names={r['function']for r in functions}
    assert names and len(names)==len(functions)
    records=rows(directory/'named-commands.csv');sessions=sorted({int(r['session'])for r in records})
    executing={};selected=set();verified=set();commands=0;workload_failures=0;cooperative={}
    for session in sessions:
        sequence=[r for r in records if int(r['session'])==session]
        assert [int(r['command'])for r in sequence]==list(range(len(sequence)))
        requests=[json.loads(r['request'])for r in sequence];replies=[json.loads(r['reply'])for r in sequence]
        receipt=check_replies(requests,replies,require_bindings=True,scope='task')
        assert not receipt['active']
        active={};job=None;started=set()
        for request,reply in zip(requests,replies):
            if request['op']in ['exec','spawn']:
                if not reply['errno']or(request['op']=='exec'and reply.get('pid')and reply.get('children_drained')is True):
                    pid=int(reply['pid']);assert reply['children_drained']==(request['op']=='exec')
                    started.add(pid)
                    if request['op']=='spawn':job=pid
                    # Observer maps and offered capabilities belong to this
                    # session. A root from another session grants no credit.
                    identity=(session,pid)
                    assert identity not in executing;executing[identity]=dict(active)
                    if 'inherited_views'in reply:
                        cooperative.setdefault(session,set()).add(pid)
                        allowed={name:{value}for name,value in active.items()}
                        for view in reply['inherited_views']:
                            for binding in view['bindings']:
                                allowed.setdefault(binding['function'],set()).add(str(binding['version']))
                        executing[identity]=allowed
                    workload_failures+=int(bool(reply['errno']))
                undo=reply.get('failure_rollback')
                if undo:active={r['function']:str(r['version'])if 'version'in r else None for r in undo['bindings']}
            elif request['op']=='offer_view':
                if not reply['errno']:
                    assert job==int(reply['pid'])
                    allowed=executing[(session,job)]
                    for binding in reply['offered_view']['bindings']:
                        previous=allowed.get(binding['function'],set())
                        if not isinstance(previous,set):previous={previous}
                        allowed[binding['function']]=previous|{str(binding['version'])}
            elif request['op']not in ['join','job_status']:
                active={r['function']:str(r['version'])if 'version'in r else None for r in reply['bindings']};selected.update(active)
                verified.update(r['function']for r in reply.get('functions',[])
                                if r.get('stage')=='current_image_verified'and r.get('applied')and not r['errno'])
        # A lost ACK establishes no selection. A delivered capability can
        # nevertheless be imported later. Permit its checked source version as
        # possible ancestry attribution; only positive entry counters earn credit.
        for offered in receipt['uncertain_workload_views']:
            allowed=executing.get((session,offered['pid']))
            if allowed is None:raise RuntimeError('uncertain offer has no workload')
            for binding in offered['bindings']:
                previous=allowed.get(binding['function'],set())
                if not isinstance(previous,set):previous={previous}
                allowed[binding['function']]=previous|{str(binding['version'])}
        if len(started)!=1:cooperative[session]=set()
        commands+=len(sequence)
    assert selected==names and names<=verified
    attachments=rows(directory/'task-observers.csv')
    observed={(int(r['session']),r['function'],r['version'])for r in attachments if r['rc']=='0'}
    hits=Counter()
    parent_rows=rows(directory/'task-parents.csv')if(directory/'task-parents.csv').exists()else[]
    parents={}
    for r in parent_rows:
        session=int(r['session']);pid=int(r['pid']);parent=int(r['parent'])
        assert pid>0 and parent>=0 and pid not in parents.setdefault(session,{})
        parents[session][pid]=parent
    for r in rows(directory/'task-counts.csv'):
        key=(int(r['session']),r['function'],r['version']);assert key in observed
        calls=int(r['calls']);assert calls>=0
        if calls:
            session=int(r['session']);tgid=int(r['tgid']);assert tgid>0 and int(r['pid'])>0
            # The observer's ancestry map is keyed by TGID. Keep individual
            # thread counters, but join their process, not their TID, to the
            # actual exec receipt and this session's offered capabilities.
            root=tgid if (session,tgid)in executing else descendant_root(tgid,parents.get(session,{}),cooperative.get(session,set()))
            assert root is not None and (session,root)in executing
            assert r['function']in executing[(session,root)]
            expected=executing[(session,root)][r['function']]
            if isinstance(expected,set):assert r['version']in expected
            elif expected is not None:assert r['version']==expected
            hits[r['function']]+=calls
    for r in functions:assert r['linked']=='1'and int(r['execution_hits'])==hits[r['function']]>0
    differentials=rows(directory/'task-differentials.csv');assert differentials
    assert all(r['equal']in {'True','true','1'}and r['native_sha256']==r['compiled_sha256']for r in differentials)
    arms=rows(directory/'task-arms.csv');assert {r['arm']for r in arms}=={'native','compiled'}
    assert all(r['launch_rc']=='0'and r['clock_before']==r['clock_after']=='tsc'for r in arms)
    return functions,dict(functions=len(names),positive_compiled_calls=sum(hits.values()),
        named_commands=commands,workload_differentials=len(differentials),
        selected_workload_processes=sum(bool(v)for v in executing.values()),
        native_workload_processes=sum(not v for v in executing.values()),workload_failures=workload_failures,forced_failure_guests=0)


def collect(run,directory):
    from runtime.link.pipeline import check_plan
    plan=json.loads(gzip.decompress((run/'plan.json.gz').read_bytes()))
    assert plan['sessions']and all(r.get('scope')=='task'for r in plan['sessions'])
    check_plan(plan,run)
    directory.mkdir(parents=True,exist_ok=True)
    def read(arm,name):return gzip.decompress((run/arm/(name+'.gz')).read_bytes())
    def table(arm,name):
        import csv,io
        return list(csv.DictReader(io.StringIO(read(arm,name).decode())))
    records=[];counts=[];attachments=[];selected=set();executing=set();parents=[];cooperative={}
    for session in range(len(plan['sessions'])):
        prefix=f'session-{session}/'
        started=set()
        requests=[json.loads(r)for r in gzip.decompress((run/f'session-{session}-requests.jsonl.gz').read_bytes()).splitlines()]
        replies=[json.loads(r)for r in read('compiled',prefix+'commands.jsonl').splitlines()]
        for index,(request,reply)in enumerate(zip(requests,replies)):
            records.append(dict(scope='task',session=session,command=index,request=json.dumps(request),reply=json.dumps(reply)))
            selected.update(reply.get('active',[]))
            if request['op']in ['exec','spawn']and(reply.get('pid')and(not reply['errno']or(request['op']=='exec'and reply.get('children_drained')is True))):executing.add((session,int(reply['pid'])));started.add(int(reply['pid']))
            if request['op']in ['exec','spawn']and reply.get('pid')and 'inherited_views'in reply:cooperative.setdefault(session,set()).add(int(reply['pid']))
        for name,target in [('call-counts-pid.csv',counts),('sample-attachments.csv',attachments)]:
            path=run/'compiled'/(prefix+name+'.gz')
            if path.exists():target.extend(dict(session=session,**r)for r in table('compiled',prefix+name))
        if(run/'compiled'/(prefix+'process-parents.csv.gz')).exists():parents.extend(dict(session=session,**r)for r in table('compiled',prefix+'process-parents.csv'))
        if len(started)!=1:cooperative[session]=set()
    write(directory/'named-commands.csv',records)
    if parents:write(directory/'task-parents.csv',parents,['session','pid','parent'])
    parent_maps={}
    for r in parents:
        m=parent_maps.setdefault(int(r['session']),{});pid=int(r['pid']);assert pid not in m;m[pid]=int(r['parent'])
    def owned(r):return (int(r['session']),int(r['tgid']))in executing or descendant_root(int(r['tgid']),parent_maps.get(int(r['session']),{}),cooperative.get(int(r['session']),set()))is not None
    excluded=[r for r in counts if not owned(r)]
    counts=[r for r in counts if owned(r)]
    write(directory/'task-counts-excluded.csv',excluded,['session','function','version','tgid','pid','calls'])
    write(directory/'task-counts.csv',counts,['session','function','version','tgid','pid','calls'])
    write(directory/'task-observers.csv',attachments,['session','function','version','slot','rc'])
    hits=Counter()
    for r in counts:hits[r['function']]+=int(r['calls'])
    write(directory/'functions.csv',[dict(function=name,linked=1,execution_hits=hits[name],
        per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='')for name in sorted(selected)])
    write(directory/'task-differentials.csv',json.loads(gzip.decompress((run/'differential.json.gz').read_bytes())))
    write(directory/'task-arms.csv',[dict(arm=arm,launch_rc=read(arm,'launch.rc').decode().strip(),
        clock_before=read(arm,'clock-before').decode().strip(),clock_after=read(arm,'clock-after').decode().strip())for arm in ['native','compiled']])
    functions,metrics=checked_tables(directory)
    write(directory/'readback.csv',[dict(metric=k,value=v)for k,v in metrics.items()]);return functions,metrics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['run','out']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();_,metrics=collect(args.run,args.out);print(json.dumps(metrics))
if __name__=='__main__':main()
