#!/usr/bin/env python3
"""Check actual randomize_page replacement and separate native Linux calls."""
import argparse,csv,gzip,json,re,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows,target_id
from extract_stepped import executable_sections
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--contexts',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,passed=1))
 with tempfile.TemporaryDirectory(prefix='rt-random-link-prior-') as d:
  subprocess.run([sys.executable,HERE/'extract_pending_effects.py','--run',a.run,'--regression',a.regression,'--extended-manager','--out',d],check=True)
  for f in Path(d).glob('*.csv'):tables['preceding-'+f.stem]=list(csv.DictReader(f.open()))
 tables['word-offset-relations']=[];tables['source-call-duration']=[]
 for mode in ['native','compiled']:
  root=a.run/mode;check(mode+' controller completes',raw(root,'control.rc').strip()=='0')
  for n in ['programs','trials','counts','operations','removal','word-capacity']:
   data=rows(root,'random-link-'+n)
   if data:tables.setdefault(n,[]).extend(dict(r,implementation=mode) for r in data)
  samples=rows(root,'random-link-samples');words=rows(root,'random-link-words');check(mode+' actual source-call samples',len(samples)==(128 if mode=='compiled' else 64) and all(r['complete']=='1' and int(r['begin'])<int(r['end']) for r in samples))
  for version in sorted({s['version'] for s in samples}):
   durations=[int(s['end'])-int(s['begin']) for s in samples if s['version']==version]
   tables['source-call-duration'].append(dict(implementation=mode,version=version,samples=len(durations),minimum_ns=min(durations),median_ns=statistics.median(durations),maximum_ns=max(durations)))
  by_task={}
  for w in words:by_task.setdefault(w['task'],[]).append(w)
  for s in samples:
   matches=[w for w in by_task.get(s['task'],[]) if int(s['begin'])<=int(w['time'])<=int(s['end'])]
   check(mode+' one native RNG return v'+s['version']+' sample'+s['index'],len(matches)==1)
   word=int(matches[0]['value']);start=int(s['start']);size=int(s['range']);value=int(s['result']);delta=value-start;page=delta//4096;pages=size//4096
   related=start%4096==0 and pages>0 and start+size<1<<64 and 0<=delta<size and delta%4096==0 and word>=page and (word-page)%pages==0
   check(mode+' exact native word to returned page v'+s['version']+' sample'+s['index'],related)
   tables['word-offset-relations'].append(dict(implementation=mode,version=s['version'],sample=s['index'],task=s['task'],start=start,range=size,result=value,word=word,word_time=matches[0]['time'],page=page,pages=pages,matching_returns=len(matches),equal=int(related)))
  cap=rows(root,'random-link-word-capacity')[0];check(mode+' complete bounded word capture',len(words)==min(int(cap['seen']),int(cap['capacity']))==int(cap['stored']))
  for i in range(8):check(mode+' BusyBox exec output '+str(i),raw(root,'random-busybox-'+str(i)+'.stdout').splitlines()==['random '+str(j) for j in range(16)])
  check(mode+' BusyBox after removal',raw(root,'random-absent-0.stdout').splitlines()==['random '+str(j) for j in range(16)])
  counts=rows(root,'random-link-counts');check(mode+' complete source call accounting',len(counts)==18 and all(r['entered']==r['completed'] and int(r['entered'])==int(r['zero'])+int(r['nonzero']) and r['bad']=='0' for r in counts))
  finals=counts[-2:] if mode=='compiled' else counts[-2:-1];check(mode+' actual BusyBox randomization',all(int(r['busybox'])>0 and int(r['nonzero'])>0 for r in finals))
 for i in range(8):check('BusyBox differential '+str(i),raw(a.run/'native','random-busybox-'+str(i)+'.stdout')==raw(a.run/'compiled','random-busybox-'+str(i)+'.stdout'))
 check('BusyBox after removal differential',raw(a.run/'native','random-absent-0.stdout')==raw(a.run/'compiled','random-absent-0.stdout'))
 profiles=lambda m:set((r['start'],r['range']) for r in rows(a.run/m,'random-link-samples'))
 check('native and compiled actual exec input profile agrees',profiles('native')==profiles('compiled'))
 trials=rows(a.run/'compiled','random-link-trials');check('eight held randomization publications',len(trials)==8)
 for i,r in enumerate(trials):
  check('whole source call remains in one version '+str(i),r['held_in_flight']=='1' and r['result']=='0' and int(r['epoch'])==i+2 and r['held_first']==r['held_last']==r['old_version'] and r['other_journals_unchanged']=='1' and r['observer_cpu']=='2' and r['publisher_cpu']=='0')
  gate=rows(a.run/'compiled','random-link-gate-'+str(i));check('explicit release before hold expires '+str(i),len(gate)==1 and gate[0]['seen']=='1' and gate[0]['cpu']=='1' and gate[0]['bad']=='0' and 0<int(gate[0]['progress'])<8388608);tables.setdefault('gates',[]).extend(gate)
 removal=rows(a.run/'compiled','random-link-removal');check('inverse reaches absent epoch ten independently',len(removal)==1 and removal[0]['state']=='4' and removal[0]['epoch']=='10' and removal[0]['other_journals_unchanged']=='1')
 programs=rows(a.run/'compiled','random-link-programs');check('two actual-entry replacement descriptors',len(programs)==2 and all(r['entry']=='randomize_page' and r['btf_target']==target_id(a.run,'randomize_page','') and int(r['jit_bytes'])>0 for r in programs))
 controls=rows(a.run/'compiled','random-link-controls');check('ordinary observer native call rejected without execution',len(controls)==1 and controls[0]['case']=='ordinary_observer' and int(controls[0]['result'])<0 and controls[0]['executed']=='0');tables['controls']=controls
 check('ordinary observer retains native call context refusal','calling kernel function get_random_u64 is not allowed' in raw(a.run/'compiled','random-link-observer-refused-verifier.log'))
 for n in [19,20]:check('source needs no kernel write authority '+str(n),raw(a.run,'fields'+str(n)+'.tsv').splitlines()==['function\tbtf_id\toffset\tsize'])
 boundary=[r for r in rows(a.run,'native-entry-types') if r['function'] in ['randomize_page','get_random_u64']];tables['native-boundary']=boundary
 check('image native RNG prototype has zero arguments',len(boundary)==2 and next(r for r in boundary if r['function']=='get_random_u64')['arguments']=='0')
 for v in [1,2]:check('native call resolved against actual image BTF version '+str(v),'get_random_u64#'+target_id(a.run,'get_random_u64','') in raw(a.run/'compiled','random-link-v'+str(v)+'-verifier.log'))
 original=Path('results/rt-busybox-random-20261014-07/random-original.bc.gz');check('unmodified original body equals earlier native-boundary experiment',gzip.decompress(original.read_bytes())==gzip.decompress((a.run/'random-original.bc.gz').read_bytes()))
 for n in [19,20]:
  ir=raw(a.run,'component'+str(n)+'.ll');check('original native RNG call directly linked '+str(n),'call i64 @get_random_u64()' in ir and 'section ".ksyms"' in ir and '@rt_random_private' not in ir)
 current=executable_sections(gzip.decompress((a.run/'manager.o.gz').read_bytes()));previous=executable_sections(gzip.decompress((a.regression/'manager.o.gz').read_bytes()));check('manager adds a compiled dispatch group',current!=previous);tables['manager-extension']=[dict(object='manager.o',before_sections=len(previous),after_sections=len(current),byte_equal=0)]
 tables['verifier']=[]
 for mode,names in [('native',['random-link-word-verifier','rt_random_link_before-verifier','rt_random_link_observe-verifier']),('compiled',['manager-verifier','random-link-word-verifier','random-link-v1-verifier','random-link-v2-verifier'])]:
  for name in names:
   m=re.search(r'processed (\d+) insns \(limit (\d+)\)',raw(a.run/mode,name+'.log'));check(mode+' unchanged verifier budget '+name,bool(m) and m[2]=='1000000');tables['verifier'].append(dict(implementation=mode,program=name,processed=m[1],limit=m[2]))
 values=[int(r['elapsed_ns']) for r in trials];tables['timings']=[dict(implementation='compiled',metric='held_randomization_publication',samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values))]
 contexts=rows(a.contexts/'controls','contexts');tables['filter-contexts']=contexts
 check('context control guest completes',raw(a.contexts/'controls','contexts.rc').strip()=='0')
 check('twelve existing instruction context controls',len(contexts)==12)
 for c in contexts:
  registered=c['context'] in ['syscall','marked_raw'];log=raw(a.contexts/'controls',c['family']+'-'+c['context']+'.log')
  check(c['family']+' retains '+c['context']+' context',c['result']=='-1' and c['executed']=='0' and c['registration_refused']==('0' if registered else '1') and ('R1 type=ctx expected=percpu' in log if registered else 'is not registered as a KOperation' in log))
 tables['checks']=checks
 for name,data in tables.items():
  if not data:continue
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_random_link.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(checks=len(checks),failures=0)))
if __name__=='__main__':main()
