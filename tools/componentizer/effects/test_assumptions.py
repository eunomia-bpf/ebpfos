#!/usr/bin/env python3
"""Keep bare source assumptions exact without inventing memory effects or guards."""
import argparse,gzip,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE='''struct state { unsigned word, extra; };
int entry(struct state *s, unsigned n) {
 __builtin_assume(n < 16);
 s->word = n;
 return 0;
}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','before-reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);records=[]
 def run(label,args,data=None):
  args=list(map(str,args));q=subprocess.run(args,input=data,text=True,capture_output=True)
  records.append(dict(label=label,argv=args,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));q.check_returncode();return q.stdout
 flags=run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','support']).split()
 host=w/'host';run('host-build',['clang++-18','-O2',ROOT/'tools/componentizer/effects/test_contract_host.cpp',*flags,'-std=c++17','-fexceptions','-o',host])
 cases={'original':SOURCE,'return-only':SOURCE.replace('return 0','return 7'),'changed-assumption':SOURCE.replace('n < 16','n < 8'),'removed-assumption':SOURCE.replace('__builtin_assume(n < 16);',''),'changed-store':SOURCE.replace('s->word = n','s->word = 20'),'extra-store':SOURCE.replace('return 0','s->extra = 1; return 0'),'unknown-call':SOURCE.replace('return 0','extern void opaque(void); opaque(); return 0')}
 reports={};before={};rows=[]
 for name,code in cases.items():
  source=w/(name+'.c');source.write_text(code);front=w/(name+'.frontend.bc');bc=w/(name+'.bc')
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',front]);run(name+'-locals',['opt-18','-passes=sroa,mem2reg,simplifycfg',front,'-o',bc])
  for label,reader,store in [('before',a.before_reader,before),('after',a.reader,reports)]:
   target=w/(name+'.'+label+'.json');run(name+'-'+label,[reader.resolve(),'--input',bc,'--function','entry','--shared-state','--output',target]);store[name]=json.loads(target.read_text());(out/target.name).write_bytes(target.read_bytes())
  for item in [source,front,bc]:(out/(item.name+'.gz')).write_bytes(gzip.compress(item.read_bytes()))
 # Bundles can carry separate pointer facts; leave them unresolved.
 ir=run('disassemble',['llvm-dis-18',w/'original.bc','-o','-'])
 mutated,count=re.subn(r'call void @llvm\.assume\((i1 [^)]+)\)',r'call void @llvm.assume(\1) [ "align"(ptr %s, i64 8) ]',ir)
 assert count==1
 path=w/'bundled.ll';path.write_text(mutated)
 for label,reader,store in [('before',a.before_reader,before),('after',a.reader,reports)]:
  target=w/('bundled.'+label+'.json');run('bundled-'+label,[reader.resolve(),'--input',path,'--function','entry','--shared-state','--output',target]);store['bundled']=json.loads(target.read_text());(out/target.name).write_bytes(target.read_bytes())
 (out/'bundled.ll.gz').write_bytes(gzip.compress(path.read_bytes()))
 original=reports['original'];assert original['complete'] and not before['original']['complete']
 events=original['definitions']['$entry']['blocks'][0]['events']
 assert any(e.get('callee')=='llvm.assume' and e.get('arguments') for e in events)
 assert all('value_range' not in e for e in events if e['kind']=='write'), 'assume must not supply an unchecked store bound'
 for name,new in reports.items():
  old=before[name];clean_old=dict(old);clean_new=dict(new)
  old_unknown=set(clean_old.pop('unresolved'));new_unknown=set(clean_new.pop('unresolved'))
  clean_old.pop('complete');clean_new.pop('complete');assert clean_old==clean_new,('changed source events',name)
  expected=old_unknown-({'unmodeled_memory_intrinsic:llvm.assume'} if name!='bundled' else set())
  assert new_unknown==expected,(name,new_unknown,expected)
  verdict=compare(original,new);allowed=name in ['original','return-only']
  live=json.loads(run(name+'-host',[host],json.dumps(dict(old=original,new=new))))
  assert verdict['allowed']==live['allowed']==allowed,(name,verdict,live)
  assert new['complete']==(name not in ['unknown-call','bundled'])
  rows.append(dict(case=name,allowed=int(allowed),complete=int(new['complete']),unchanged_events=1,reason=verdict['reason'],kvm_runs=0))
 import csv
 with (out/'results.csv').open('w') as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),passed=len(rows))))

if __name__=='__main__':main()
