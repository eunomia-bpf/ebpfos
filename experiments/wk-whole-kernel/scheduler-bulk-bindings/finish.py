#!/usr/bin/env python3
"""Publish the owned completed strict cut, then retire only its generated inputs."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,io,json,re,shutil,subprocess,sys,tarfile,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/scheduler-bulk-bindings-current.json'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,git,save,digest
import linked_coverage as coverage

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))
def table(p,data):
 with p.open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');q.writeheader();q.writerows(data)
 assert p.stat().st_size<=1000000,p

def commit(message,selected):
 selected=list(dict.fromkeys(str(p.relative_to(ROOT))if isinstance(p,Path)else p for p in selected))
 for p in selected:
  assert(ROOT/p).is_file()
  if p.endswith('.csv'):assert(ROOT/p).stat().st_size<=1000000
 git(ROOT,'add','--',*selected);git(ROOT,'diff','--cached','--check','--',*selected)
 out=git(ROOT,'commit','--only','-m',message,'--',*selected);identity=re.search(rb'\[main ([0-9a-f]+)\]',out)[1].decode();git(ROOT,'push','origin','main');git(ROOT,'merge-base','--is-ancestor',identity,'origin/main');return identity,selected

def finish(wait=False):
 s=json.loads(STATE.read_text());raw=Path(s['raw']);work=Path(s['build']);arm=raw/'sched'
 while not(raw/'exit.json.gz').exists():
  if not wait:raise RuntimeError('owned scoped compiler/verifier is still running')
  time.sleep(15)
 if read(raw/'exit.json.gz')['rc']!=0:raise RuntimeError('owned strict cut stopped; retain raw, no pending verdict credit')
 # The service can start during recovery from a failed host setup. Read the
 # completed controller state instead of retaining that earlier attempt's rc.
 s=json.loads(STATE.read_text());s['rc']=0
 result=read(arm/'result.json.gz');audit=read(arm/'audit.json.gz');assert result['roots']==827 and audit['own_body_evidence_matches']and audit['complete_triplets']==result['ready']
 cmd=[sys.executable,str(HERE/'report.py'),'--raw',str(raw)];q=subprocess.run(cmd,capture_output=True);packed(raw/'strict-reader-command.json.gz',dict(argv=cmd,rc=q.returncode,new_KVM_calls=0,stdout=q.stdout.decode(),stderr=q.stderr.decode()));assert q.returncode==0,q.stderr
 summary=json.loads(q.stdout);roots={r['function']:r for r in result['root_rows']};cut=[]
 for p in sorted((HERE/'cut').glob('functions-*.csv')):cut.extend(csv.DictReader(p.open()))
 assert len(cut)==827 and {r['function']for r in cut}==roots.keys()
 # The exact old strict-cut metadata is retained as a descriptive comparison.
 old_dir=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z';old=[]
 for p in sorted(old_dir.glob('functions-*.csv')):old.extend(csv.DictReader(p.open()))
 assert len(old)==827 and {r['function']for r in old}==roots.keys()
 before={r['function']:r for r in old};delta=[]
 for metric,key in [('compiled','compiled'),('own_body_admitted','own_body_admitted'),('closure_complete','closure_complete')]:
  actual=lambda r:bool(r['compiled'])if key=='compiled'else bool(r['admitted'])if key=='own_body_admitted'else bool(r['closure_complete'])
  delta.append(dict(metric=metric,previous=sum(r[key]=='True'for r in old),current=sum(actual(r)for r in roots.values()),gained=sum(before[n][key]!='True'and actual(r)for n,r in roots.items()),lost=sum(before[n][key]=='True'and not actual(r)for n,r in roots.items()),scope='Same827 originals; different compiler/image/boundary; descriptive,not isolated attribution'))
 table(HERE/'scope-delta.csv',delta)
 from scheduler_kinds import changes
 prior={n:dict(function=n,compiled=r['compiled']=='True',admitted=r['own_body_admitted']=='True',closure_complete=r['closure_complete']=='True')for n,r in before.items()};kinds=changes(prior,roots);table(HERE/'admission-gains-by-kind.csv',kinds)
 identity=read(arm/'identity.json.gz');gap=HERE/'gap';gap.mkdir(exist_ok=True)
 table(gap/'source-context.csv',[dict(compiler=identity['git'],image=result['image'],compiled=result['compiled'],own_body_admitted=result['admitted'],closure_complete=result['closure_complete'],scope='Complete strict scheduler cut;declared outside-native calls satisfied')])
 data=[dict(id=roots[r['function']]['id'],function=r['function'],compiled=int(r['compiled']=='True'),own_body_verdict=r['own_body_verdict'],load_rc=roots[r['function']].get('rc',''),cause=''if r['own_body_verdict']=='admitted'else r['cause'],instruction=r['instruction'],load_instruction=r['load_instruction'],owner=r['owner'])for r in cut]
 tmp=gap/'functions.csv.tmp';table(tmp,data);tmp.replace(gap/'functions.csv')
 cold=list(csv.DictReader((HERE/'cold-functions.csv').open()));refused=[dict(function=r['function'],stage='actual unpublished entry check',cause=r['cause'],owner=r['owner'],instruction='',processed='',stop_subprogram='',source_scope=r['source_scope'])for r in cold if r['eligible']=='False'];table(HERE/'runtime-refusals.csv',refused)
 q=subprocess.run([sys.executable,str(ROOT/'experiments/wk-whole-kernel/test_linked_coverage.py')],capture_output=True);packed(raw/'current-source-gap-tests.json.gz',dict(rc=q.returncode,new_KVM_calls=0,stdout=q.stdout.decode(),stderr=q.stderr.decode()));assert q.returncode==0,q.stderr
 metrics=read(arm/'cache-metrics.json.gz');table(HERE/'cache-operations.csv',[dict(operation=k,count=v,scope='Resumed controller only; interrupted-attempt accounting unavailable')for k,v in sorted(metrics['operations'].items())])
 p=HERE/'analysis.md';p.write_text(p.read_text().split('\n## Completed strict827-function result',1)[0]+f'''\n## Completed strict827-function result\n\n**{result['compiled']} compiled /{result['admitted']} own-body admitted /{summary['complete_loads']} complete loads admitted /{result['closure_complete']} closure-complete within the declared outside-native cut.** [Counts](summary.csv),[all827 bodies](per-function-01.csv),[named checks](per-subprogram-01.csv),[scheduler kinds](kinds.csv). {result['ready']} actual object-specific load triplets replay exactly with named-body attribution;complete loads and named successes in refused loads remain separate. Internal callees are genuine compiled globals;uncompiled dependencies block closure,with no placeholder objects. Closure here permits the declared outside native boundary and is not a fully eBPF kernel.\n\n[Full cause-only classes and owners](cut/failure-classes.csv),[uncompiled blocking callees](cut/blocking-callees.csv) and the [current compiled/unlinked join](gap/analysis.md) retain actual stops,PCs and source contexts. Inline asm,unimplemented opcode and dependency-not-compiled remain explicit rows. The [descriptive prior-cut delta](scope-delta.csv) uses all827 originals against the earlier814/346/82 strict cut;both compiler and image/boundary changed,so it is no isolated effect of one rule. [Own/closure gains and losses by kind](admission-gains-by-kind.csv) separate scheduler logic,trace-forwarders,instrumentation and init wrappers. P's matched113-original result and the earlier open-boundary646/323 source remain separate.\n\nP9 [cache operations](cache-operations.csv) retain actual hits/misses;the current image/BTF requires matching-image verifier receipts. {summary['body_records']} named subprogram/load records and the compressed complete per-function CSV survive intermediate retirement. Compiler`{identity['git']}`,image`{result['image']}`;4 CPUs/4096MiB,unchanged1,000,000 limit and inherited2048-subprogram ceiling versus upstream256. No source replacements execute in this load-only cut and it adds0 linked originals or cost credit. The separately pushed11-entry memory/VFS application and six real cold context refusals remain scoped above. PoC8 stays unaccepted.\n\nThe completed-cut publisher audits actual objects/authority protocols before retirement. After this result and all small extracts are pushed,the existing retirement helper removes raw objects/units/load objects and this owned scoped build,retaining compressed module/admitted-source inputs,KVM triplets and actual compiler source pin. Canonical IR/BTF/images and the active main census are not copied or removed.\n''')
 # Preserve the exact compiler source closure and loose host logs before cleanup.
 with tarfile.open(raw/'compiler-source.tar.gz','w:gz')as archive:archive.add(work/'sched/sources',arcname='sources',recursive=True)
 for rel in ['module-controller.log','sched/controller.log']:
  source=work/rel
  if source.is_file():(raw/(rel.replace('/','-')+'.gz')).write_bytes(gzip.compress(source.read_bytes(),mtime=0))
 with locked(ROOT)as phase:
  joined=coverage.collect();generated=coverage.render(joined)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text();oldline=next(x for x in text.splitlines()if x.startswith('Target **kernel/sched**:'))
  new=coverage.scheduler_status_line(coverage.scheduler_gap(joined)['counts']);assert new
  text=text.replace(oldline,new);text=text.replace('The827-function strict bulk-binding cut is running;closure/cost/benefit claims remain separate.','The strict bulk-binding cut is complete;its native-boundary closure,cost and benefit scopes remain separate.');status.write_text(text)
  selected=[p for p in HERE.rglob('*')if p.is_file()and '__pycache__'not in p.parts]+generated+[ROOT/'experiments/wk-module-cut/module_inputs.py',ROOT/'experiments/wk-module-cut/run.py',ROOT/'docs/lessons/failure-cause-clustering.md']
  result_commit,paths=commit(f"WK: publish strict scheduler {result['compiled']} compiled/{result['admitted']} own/{result['closure_complete']} closed; keep link and image scopes",selected)
  flags=json.loads(phase.read_text());flags['last']=time.time()
  for n in paths:flags.get('paths',{}).pop(n,None)
  save(phase,flags)
 s.update(phase='strict cut complete; all analysis/extracts pushed; retirement pending',result_commit=result_commit);STATE.write_text(json.dumps(s))
 # Immutable evidence excludes the live join,whose membership keeps refreshing.
 evidence={str(p.relative_to(ROOT)):digest(p.read_bytes())for p in HERE.rglob('*')if p.is_file()and p.suffix in ['.md','.csv']and 'gap'not in p.relative_to(HERE).parts}
 spec=importlib.util.spec_from_file_location('scoped_retirement',ROOT/'experiments/wk-busybox-open/publish_scoped.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 # Pass no build to the generic helper:the child raw is called 'sched',and
 # basename-derived controller cleanup would not identify this owned parent.
 assert module.retire_intermediates(arm,evidence,build=None)
 files=[p for p in work.rglob('*')if p.is_file()and not p.is_symlink()];amount=sum(p.stat().st_blocks*512 for p in files);table(HERE/'strict-retirement.csv',[dict(path=str(work.relative_to(ROOT)),regular_files=len(files),allocated_regular_file_bytes=amount,evidence_pushed_before_removal=result_commit,removed=True)])
 shutil.rmtree(work)
 p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter pushed result`{result_commit}`,the generic helper retires generated raw objects/units/load objects. [Owned-build retirement](strict-retirement.csv) removes{amount:,} allocated regular-file bytes,not net filesystem space freed. Compressed source/module inputs and real KVM evidence remain;only the main census build stays active.\n')
 with locked(ROOT)as phase:
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text();oldline=next(x for x in text.splitlines()if x.startswith('Cache bound:'));status.write_text(text.replace(oldline,'Cache bound:**190/200GB**,collector active. Pushed scoped build and generated units retired;latest full scoped raws are scheduler/entry and switch-progress,plus minimal frozen replay inputs and the active census. Only the census build remains active. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited subprogram cap2048 versus upstream256 is unchanged.'))
  cleanup,paths=commit(f'WK: retire pushed strict scheduler build ({amount} allocated bytes) and generated load units',[HERE/'analysis.md',HERE/'strict-retirement.csv',status]);flags=json.loads(phase.read_text());flags['last']=time.time()
  for n in paths:flags.get('paths',{}).pop(n,None)
  save(phase,flags)
 s.update(phase='strict cut and cleanup pushed; only census build active',cleanup_commit=cleanup);STATE.write_text(json.dumps(s));print(json.dumps(dict(result_commit=result_commit,cleanup_commit=cleanup,summary=summary,linked=len(joined['ledger']))),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--wait',action='store_true');a=p.parse_args();finish(a.wait)
