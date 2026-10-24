#!/usr/bin/env python3
"""Enum layout identity must retain constants without granting value bounds."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.report import without_read_identities, without_range_proofs
SOURCE='''enum phase { READY=1, DONE=7 };
struct state { enum phase phase; unsigned value; };
int entry(struct state *s, unsigned n) { s->value=n; return READY; }
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','before-reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,data=None):
  args=list(map(str,args));q=subprocess.run(args,input=data,text=True,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout
 flags=run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','support']).split();host=w/'host'
 run('host-build',['clang++-18','-O2',ROOT/'tools/componentizer/effects/test_contract_host.cpp',*flags,'-std=c++17','-fexceptions','-o',host])
 cases={
 'original':(SOURCE,True,True),
 'return-only':(SOURCE.replace('return READY','return DONE'),True,True),
 'source-location':('\n/* relocated */\n'+SOURCE,True,True),
 'changed-enumerator':(SOURCE.replace('DONE=7','DONE=8'),False,True),
 'renamed-enumerator':(SOURCE.replace('DONE=7','FINISHED=7'),False,True),
 'reordered-enumerators':(SOURCE.replace('READY=1, DONE=7','DONE=7, READY=1'),True,True),
 'negative-enumerator':(SOURCE.replace('DONE=7','DONE=-1'),False,True),
 'wide-enumerator':(SOURCE.replace('DONE=7','DONE=0x100000000ULL'),False,True),
 'changed-store':(SOURCE.replace('s->value=n','s->value=31'),False,True),
 'changed-field':(SOURCE.replace('s->value=n','s->phase=n'),False,True),
 'loaded-pointer':(SOURCE.replace('unsigned value;','unsigned value; struct state *next;').replace('s->value=n','s->next->value=n'),False,True),
 'opaque-call':(SOURCE.replace('s->value=n','extern void opaque(void); opaque(); s->value=n'),False,False),
 }
 reports={};rows=[]
 for name,(code,allowed,complete) in cases.items():
  source=w/(name+'.c');source.write_text(code);frontend=w/(name+'.frontend.bc');bc=w/(name+'.bc')
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',frontend]);run(name+'-locals',['opt-18','-passes=sroa,mem2reg,simplifycfg',frontend,'-o',bc])
  for phase,reader in [('before',a.before_reader),('after',a.reader)]:
   target=w/(name+'.'+phase+'.json');run(name+'-'+phase,[reader.resolve(),'--input',bc,'--function','entry','--shared-state','--output',target]);(out/(target.name+'.gz')).write_bytes(gzip.compress(target.read_bytes()))
   if phase=='after':reports[name]=json.loads(target.read_text())
   else:
    before_report=json.loads(target.read_text())
    if name=='original':assert not before_report['complete']
  report=reports[name];assert report['complete']==complete,(name,report['unresolved'])
  result=compare(reports['original'],report);live=json.loads(run(name+'-host',[host],json.dumps(dict(old=reports['original'],new=report))))
  assert result['allowed']==live['allowed']==allowed,(name,result,live)
  assert without_range_proofs(without_read_identities({key:body['blocks'] for key,body in before_report['definitions'].items()}))==without_range_proofs(without_read_identities({key:body['blocks'] for key,body in report['definitions'].items()})), 'enum layouts must not change recorded accesses or value ranges'
  if name=='original':assert all('value_range' not in e for e in report['definitions']['$entry']['blocks'][0]['events'] if e['kind']=='write')
  rows.append(dict(case=name,allowed=int(allowed),complete=int(complete),reason=result['reason']))
  for item in [source,frontend,bc]:(out/(item.name+'.gz')).write_bytes(gzip.compress(item.read_bytes()))
 # Signed values and enum name/representation are present in the exact layout.
 assert 'enumerator(4:DONE:' in str(reports['original'])
 assert ':signed:-1)' in str(reports['negative-enumerator'])
 # Complete-source mode also keeps integer return semantics, unlike the
 # public shared-state preflight used above.
 raw_host=w/'raw-host'
 run('raw-host-build',['clang++-18','-O2',ROOT/'tools/componentizer/effects/contract.cpp',*flags,'-std=c++17','-fexceptions','-o',raw_host])
 full={}
 for name in ['original','return-only','changed-enumerator','wide-enumerator']:
  target=w/(name+'.full.json')
  run(name+'-full',[a.reader.resolve(),'--input',w/(name+'.bc'),'--function','entry','--output',target])
  full[name]=json.loads(target.read_text());assert full[name]['complete']
  verdict=compare(full['original'],full[name]);actual=json.loads(run(name+'-full-host',[raw_host],json.dumps(dict(old=full['original'],new=full[name]))))
  assert verdict['allowed']==actual['allowed']==(name=='original')
  rows.append(dict(case='full-'+name,allowed=int(verdict['allowed']),complete=1,reason=verdict['reason']))
 with (out/'results.csv').open('w') as stream:
  table=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');table.writeheader();table.writerows(rows)
 print(json.dumps(dict(controls=len(rows),passed=len(rows))))

if __name__=='__main__':main()
