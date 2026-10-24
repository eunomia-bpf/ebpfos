#!/usr/bin/env python3
"""Compare compatible process-selected group-query versions on the current L1."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--runs',nargs='+',choices=['receipt','priced-1','priced-2'],default=['receipt','priced-1','priced-2']);p.add_argument('--skip-build',action='store_true');p.add_argument('--phase-prefix',default='matched-');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-600:],q.stderr[-600:],flush=True);q.check_returncode()

base=json.loads(gzip.decompress(Path('results/rt-directory-position-state-batch-process-20261022-01/matched/plan.json.gz').read_bytes()));build=json.loads(gzip.decompress(Path('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz').read_bytes()))['argv']
if not a.skip_build:run('groups-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],here.parent/'group-query-changing-credentials-20261022/groups.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'groups'])
versions=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));existing=json.loads(gzip.decompress(Path('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz').read_bytes()));peers=[v for v in existing if v['function']in ['__x64_sys_umask','__x64_sys_personality']];assert len(peers)==2
names=['__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'];catalogs={}
for label in ['original','three','four','both']:
 path=w/(label+'-catalog.json');path.write_text(json.dumps([versions[label],*peers]));catalogs[label]=path
sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(names)]))
for label in a.runs:
 blocks,iterations=(4,100000)if label=='receipt'else(32,200000)
 commands=[dict(op='status',lifetimes=True),dict(op='link',functions=names,require_all=True),dict(op='link',functions=names,catalog=str(catalogs['three']),require_all=True),dict(op='link',functions=names,catalog=str(catalogs['four']),require_all=True),dict(op='link',functions=names,catalog=str(catalogs['both']),require_all=True),dict(op='exec',argv=['/groups',str(blocks),str(iterations)],inherit_views=[1,2,3,4],native_stdout='groups.csv',stdout='/output/groups.csv'),dict(op='rollback'),dict(op='rollback'),dict(op='rollback'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
 command=w/(label+'-commands.jsonl');command.write_text(''.join(json.dumps(v)+'\n'for v in commands))
 files={n:base['files'][n]for n in ['controller','manager.o','task-manager.o']};files['groups']=str(w/'groups')
 session=dict(scope='task',catalog=str(catalogs['original']),commands=str(command))
 if label=='receipt':files['sample.json']=str(sample);files['observer.o']=base['files']['observer.o'];session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
 plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[session],native='/groups '+str(blocks)+' '+str(iterations)+' > /output/groups.csv',compare=[dict(native='groups.csv',compiled='groups.csv')],timeout_seconds=600)
 phase=a.phase_prefix+label;path=w/(phase+'-plan.json');path.write_text(json.dumps(plan));run(phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(phase+'-guests'),'--out',r/phase,'--guest-jobs','1'])
