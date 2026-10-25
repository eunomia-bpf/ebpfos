"""Agent feedback: narrow the policy to the observed application's map footprint."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
def now():return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());parent=Path(state['build']);source=Path(state['raw']);raw=source/'round2';build=parent/'round2';out=HERE/'round2'
 assert not raw.exists(),'preserve first refinement attempt'
 raw.mkdir();build.mkdir();out.mkdir(exist_ok=True);begin=now();costs=[]
 (raw/'refine.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 observed=table_rows(HERE,'counted-engagement');peak=max(int(r['peak_vmas'])for r in observed);limit=1<<((peak+16-1).bit_length());assert limit<128
 proposal=dict(parent_proposal='../proposal.json',function='is_mergeable_anon_vma',feedback='bound the policy to observed map footprint plus16 maps of slack,rounded up to a power of two',peak_observed_vmas=peak,policy_map_limit=limit,previous_policy_map_limit=128,future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,scope='global native entry;exclusive-mm and actual map-limit headroom guards retained',cost_rule='charge every current incremental command;first-round tooling construction and failures remain charged to first round and reported in cumulative study costs',proposed_at_utc=datetime.now(timezone.utc).isoformat())
 (out/'proposal.json').write_text(json.dumps(proposal,indent=2)+'\n');(raw/'proposal.json.gz').write_bytes(gzip.compress(json.dumps(proposal).encode(),mtime=0))
 (out/'analysis.md').write_text('# Resource-bounded refinement from actual application feedback\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Agent proposes cap'+str(limit)+' after measuring peak'+str(peak)+' VMAs,retaining16 maps of slack. [Fixed proposal](proposal.json). Horizon remains5,000,threshold5%,wins75%. Fresh source compilation and verification pending;no benefit or keep claimed. The first round retains all its failed preparation costs;this round prices actual incremental preparation,andthe final report must retain cumulative cost and full round wall separately.\n')
 table(out,'progress',[dict(stage='proposed',status='pending compilation and KVM',KVM_boots=0)])
 def command(label,args):
  args=list(map(str,args));start=now();p=subprocess.run(args,cwd=ROOT,capture_output=True);elapsed=now()-start;costs.append(dict(stage=label,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW'))
  (raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
  if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-3000:])
  return p
 command('policy',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-fshort-wchar','-DEV_MERGE_MAP_LIMIT='+str(limit),'-I'+str(parent),'-emit-llvm','-c',ROOT/'experiments/eval/usefulness/single_user_policy.c','-o',build/'policy.bc'])
 command('propose',[parent/'propose',parent/'12399.bc',build/'policy.bc',build/'12399.bc'])
 rows=json.loads(gzip.decompress((parent/'manifest.json.gz').read_bytes()));rows[0]['ir_sha256']=hashlib.sha256((build/'12399.bc').read_bytes()).hexdigest();(build/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
 prior=json.loads(gzip.decompress((source/'prepare-v1-2.json.gz').read_bytes()).split(b'\n',1)[0])['argv'];args=prior[:]
 for flag,value in[('--manifest',build/'manifest.json.gz'),('--units',build),('--work',build/'prepared'),('--out',raw/'prepared')]:args[args.index(flag)+1]=str(value)
 command('prepare',args);ready=json.loads((build/'prepared/functions.json').read_text());assert len(ready)==1 and ready[0]['status']=='emitted',ready
 (build/'v0.o').write_bytes((parent/'v0.o').read_bytes());(build/'fields-v0.tsv').write_bytes((parent/'fields-v0.tsv').read_bytes());(build/'catalog-v0.json').write_bytes((parent/'catalog-v0.json').read_bytes())
 (build/'v1.o').write_bytes(Path(ready[0]['object']).read_bytes());(build/'fields-v1.tsv').write_bytes(Path(ready[0]['fields']).read_bytes());(build/'catalog-v1.json').write_text(json.dumps([dict(ready[0],object='/v1.o',fields='/fields-v1.tsv')]))
 plan=json.loads((HERE/'plan.json').read_text());(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(out/'plan.json').write_bytes((build/'plan.json').read_bytes())
 elapsed=now()-begin;(build/'known-cost.ns').write_text(str(elapsed)+'\n')
 (raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='complete incremental source policy compilation,LLVM proposal transform,shared preparation and derived object/catalog materialization;first-round shared construction/failures remain charged there,guest transport excluded')).encode(),mtime=0))
 session=json.loads((HERE/'session.json').read_text())
 for name in ['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','plan.json','known-cost.ns']:session['files'][name]=str(build/name)
 (out/'session.json').write_text(json.dumps(session,indent=2)+'\n');table(out,'host-preparation',costs);table(out,'preparation',[dict(function='is_mergeable_anon_vma',source_policy_map_limit=limit,status='emitted',KVM_boots=0,canonical_copies=0,known_incremental_cost_ns=elapsed)])
 print(json.dumps(dict(raw=str(raw),build=str(build),map_limit=limit,setup_ns=elapsed)),flush=True)
if __name__=='__main__':main()
