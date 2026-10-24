"""An explicit empty-policy extension is confined to a closed syscall entry."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE='''struct state { unsigned long value; };
extern void original_work(const struct state *);
long entry(const struct state *s) { original_work(s); return 0; }
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv,data=None):
  argv=list(map(str,argv));q=subprocess.run(argv,input=data,text=True,capture_output=True);commands.append(dict(label=label,argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout
 flags=run('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','support']).split();host=w/'host'
 run('host',['clang++-18','-O2',ROOT/'tools/componentizer/effects/test_contract_host.cpp',*flags,'-std=c++17','-fexceptions','-o',host])
 reports={}
 for name,body in [('original','original_work(s); return 0;'),('empty','return 0;'),('return-only','return 9;'),('read','return s->value;'),('write','((struct state *)s)->value=1; return 0;'),('pointer-bits','return (long)s;'),('call','original_work(s); return 1;')]:
  source=w/(name+'.c');source.write_text(SOURCE.replace('original_work(s); return 0;',body));bc=w/(name+'.bc');target=w/(name+'.json')
  run(name+'-compile',['clang-18','-O2','-g','-fno-discard-value-names','-emit-llvm','-c',source,'-o',bc])
  run(name+'-effects',[a.reader.resolve(),'--input',bc,'--function','entry','--shared-state','--output',target]);reports[name]=json.loads(target.read_text())
  for path in [source,bc,target]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 assert reports['original']['complete'] is False and 'unresolved_external:original_work' in reports['original']['unresolved']
 assert reports['empty']['complete'] and reports['empty']['definitions']['$entry']['effect_free_integer_entry']
 extension=dict(format=1,closed_syscall_no_effects=True);rows=[]
 def check(name,new,allowed,*,closed=True,ext=extension,resident=None,old=None):
  request=dict(old=old or reports['original'],new=new,closed_syscall=closed,extensions=ext)
  if resident is not None:request['resident']=resident
  value=json.loads(run(name,[host],json.dumps(request)));assert value['allowed']==allowed,(name,value)
  rows.append(dict(case=name,allowed=int(allowed),reason=value['reason'],compared=value['compared'],original_complete=int(request['old']['complete'])))
 for name in ['empty','return-only']:check(name,reports[name],True)
 check('ordinary-function',reports['empty'],False,closed=False)
 check('missing-declaration',reports['empty'],False,ext=None)
 check('false-declaration',reports['empty'],False,ext=dict(format=1,closed_syscall_no_effects=False))
 check('extra-declaration',reports['empty'],False,ext=dict(extension,anything=True))
 for name in ['read','write','pointer-bits','call']:check(name,reports[name],False)
 for key,value in [('target','other-target'),('data_layout','other-layout'),('primitive_contracts','invented'),('complete',False)]:
  candidate=json.loads(json.dumps(reports['empty']));candidate[key]=value;check('changed-'+key,candidate,False)
 for key,value in [('signature',[]),('ir_signature','ptr (ptr)'),('calling_convention',8)]:
  candidate=json.loads(json.dumps(reports['empty']));candidate['definitions']['$entry'][key]=value;check('changed-'+key,candidate,False)
 check('co-running-empty',reports['empty'],True,resident=[reports['return-only']])
 candidate=json.loads(json.dumps(reports['original']));candidate['definitions']['$entry']['ir_signature']='i32 (ptr)'
 check('co-running-ABI-change',reports['empty'],False,resident=[candidate])
 # The normal comparison still refuses unknown originals and cannot consume
 # this declaration through the object/function interface.
 check('complete-original-object',reports['return-only'],False,closed=False,old=reports['empty'])
 with (out/'results.csv').open('w') as stream:
  table=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');table.writeheader();table.writerows(rows)
 print(json.dumps(dict(controls=len(rows),original_effects_complete=False)))

if __name__=='__main__':main()
