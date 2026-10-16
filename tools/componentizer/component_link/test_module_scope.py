#!/usr/bin/env python3
"""Complete originals, owned callback tables, outside declarations and callers."""
import argparse,ctypes,json,re,subprocess
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(args,expected=0):
        args=list(map(str,args));q=subprocess.run(args,capture_output=True)
        commands.append(dict(argv=args,rc=q.returncode,stderr=q.stderr.decode()))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        assert q.returncode==expected,(args,q.returncode,q.stderr.decode());return q.stdout.decode()
    (a.out/'inside.c').write_text('''extern int foreign(int);
static int state=5;
int counter __attribute__((section(".data..percpu")))=7;
int helper(int x){return x+3;}
int entry(int x){state+=x;return foreign(helper(x))+state;}
int callback(int x){return x*2;}
int trace_unused(int x){return x+7;}
int (*module_ops[2])(int)={callback,foreign};
extern int entry_alias(int) __attribute__((alias("entry")));
''')
    (a.out/'outside.c').write_text('''extern int entry(int);
int foreign(int x){return x^55;}
int dropped(int x){return x-5;}
int outside_caller(int x){return entry(x);}
static __attribute__((used)) int outside_registration=29;
extern int outside_alias __attribute__((alias("outside_registration")));
int (*outside_ops[1])(int)={entry};
''')
    for name in ['inside','outside']:
        run(['clang-18','-g','-O1','-fPIC','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
    run(['llvm-link-18',a.out/'inside.bc',a.out/'outside.bc','-o',a.out/'source.bc'])
    (a.out/'members').write_text('entry\nhelper\ncallback\ntrace_unused\n')
    (a.out/'units').write_text('inside.c\n')
    result=json.loads(run([a.tool.resolve(),a.out/'source.bc',a.out/'members',a.out/'units',a.out/'module.bc']))
    assert (result['source_originals'],result['defined_functions'],result['source_support'])==(4,4,0)
    names={r['function']:r for r in result['entry_requirements']}
    assert names['entry']['table_reference'] and names['callback']['table_reference']
    assert names['entry']['outside_direct_caller']
    assert {'state','module_ops'}<={r['name'] for r in result['owned_objects']}
    text=run(['llvm-dis-18',a.out/'module.bc','-o','-'])
    assert '@module_ops =' in text and re.search(r'declare [^\n]*@foreign\(',text)
    assert not re.search(r'define [^\n]*@(?:foreign|dropped)\(',text)
    assert '@outside_registration' not in text
    assert '@outside_alias' not in text and '@entry_alias = ' in text
    assert '@counter = ' in text
    retained=next(line for line in text.splitlines()if line.startswith('@llvm.compiler.used ='))
    assert '@counter' not in retained and '@module_ops' not in retained
    for name in ['entry','helper','callback','trace_unused']:assert '@'+name+'(' in text
    # Preparation can already have removed outside native bodies. Read
    # original callers separately without importing their executable bodies.
    recovered=json.loads(run([a.tool.resolve(),a.out/'module.bc',a.out/'members',a.out/'units',
                              a.out/'with-callers.bc','--callers',a.out/'source.bc']))
    assert next(r for r in recovered['entry_requirements']if r['function']=='entry')['outside_direct_caller']
    inspected=json.loads(run([a.tool.resolve(),'--inspect',a.out/'with-callers.bc',
                              a.out/'members',a.out/'units',a.out/'no-output.bc']))
    assert inspected['source_originals']==4 and not(a.out/'no-output.bc').exists()
    libraries=[]
    for label,args in [('source',[a.out/'source.bc']),('module',[a.out/'module.bc',a.out/'outside.c'])]:
        run(['clang-18','-shared','-O2','-fPIC',*args,'-o',a.out/(label+'.so')])
        library=ctypes.CDLL(str((a.out/(label+'.so')).resolve()))
        for name in ['entry','callback','trace_unused']:
            getattr(library,name).argtypes=[ctypes.c_int];getattr(library,name).restype=ctypes.c_int
        libraries.append(library)
    for value in range(-128,128):
        for name in ['entry','callback','trace_unused']:
            assert getattr(libraries[0],name)(value)==getattr(libraries[1],name)(value)
    (a.out/'missing').write_text((a.out/'members').read_text()+'absent\n')
    refusal=json.loads(run([a.tool.resolve(),a.out/'source.bc',a.out/'missing',a.out/'units',a.out/'refused.bc'],5))
    assert refusal['missing']==['absent'] and not(a.out/'refused.bc').exists()
    summary=dict(required=4,retained=4,owned_table_retained=True,outside_body_definitions=0,
        host_return_pairs=768,differences=0,missing_body_refused=True)
    (a.out/'summary.json').write_text(json.dumps(summary)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
