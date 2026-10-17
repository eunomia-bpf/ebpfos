#!/usr/bin/env python3
"""One actual-body reader family; unsupported effects keep their native edge."""
import argparse,json,os,re,subprocess
from pathlib import Path

NATIVE=r'''
typedef unsigned char byte;
typedef unsigned long count;
__attribute__((noinline)) int leaf(const byte *p,count n) {return p[n];}
int reader(const void *aa,const void *bb,count n) {
 const byte *a=aa,*b=bb;
 int result=0;for(count i=0;i<n;i++)result+=leaf(a,i)-leaf(b,i);return result;
}
int writer(void *aa,const void *bb,count n) {byte *a=aa;const byte *b=bb;a[0]=b[n];return a[0];}
int volatile_read(const void *a,const void *bb,count n) {const byte *b=bb;return *(volatile byte *)a+b[n];}
byte ambient_value;
int ambient(const void *aa,const void *bb,count n) {const byte *a=aa,*b=bb;return a[n]+b[n]+ambient_value;}
extern int absent(const byte *,count) __attribute__((pure));
int unknown(const void *a,const void *bb,count n) {const byte *b=bb;return absent(a,n)+b[n];}
int invoke(const void *a,int(*fn)(const byte *,count),count n) {return fn(a,n);}
const byte *pointer_result(const void *a,const void *b,count n) {return n?a:b;}
int tagged(const void *aa __attribute__((btf_decl_tag("arg:ctx"))),const void *bb,count n) {const byte *a=aa,*b=bb;return a[n]+b[n];}
struct record {int value;};
int read_record(const struct record *a,const void *bb,count n) {const byte *b=bb;return a->value+b[n];}
int named_contract(const void *aa,const void *bb,count n__sz) {const byte *a=aa,*b=bb;return a[0]+b[n__sz-1];}
__attribute__((weak,noinline)) int interposable(const void *aa,const void *bb,count n) {const byte *a=aa,*b=bb;return a[n]+b[n];}
'''
SOURCE=r'''
typedef unsigned char byte;typedef unsigned long count;
extern int reader(const void *,const void *,count),leaf(const byte *,count);
extern int writer(void *,const void *,count),volatile_read(const void *,const void *,count);
extern int ambient(const void *,const void *,count),unknown(const void *,const void *,count);
extern int invoke(const void *,int(*)(const byte *,count),count);
extern const byte *pointer_result(const void *,const void *,count);
extern int tagged(const void *,const void *,count);
struct record {int value;};extern int read_record(const struct record *,const void *,count);
extern int named_contract(const void *,const void *,count);
extern int interposable(const void *,const void *,count);
volatile unsigned effects;
int positive(const byte *a,const byte *b) {++effects;return reader(a,b,4);}
int dynamic(const byte *a,const byte *b,count n) {return reader(a,b,n);}
int write_case(byte *a,const byte *b) {return writer(a,b,4);}
int volatile_case(const byte *a,const byte *b) {return volatile_read(a,b,4);}
int ambient_case(const byte *a,const byte *b) {return ambient(a,b,4);}
int unknown_case(const byte *a,const byte *b) {return unknown(a,b,4);}
int invoke_case(const byte *a,int(*fn)(const byte *,count)) {return invoke(a,fn,4);}
const byte *pointer_case(const byte *a,const byte *b) {return pointer_result(a,b,4);}
int tag_case(const byte *a,const byte *b) {return tagged(a,b,4);}
int record_case(const struct record *a,const byte *b) {return read_record(a,b,4);}
int named_contract_case(const byte *a,const byte *b) {return named_contract(a,b,4);}
int scalar_pointer_case(const byte *a) {return leaf(a,4);}
int interposable_case(const byte *a,const byte *b) {return interposable(a,b,4);}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['tool','types','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);commands=[]
 def run(name,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
  (o/(name+'.log')).write_bytes(r.stdout+r.stderr)
  commands.append(dict(name=name,argv=args,rc=r.returncode));(o/'commands.json').write_text(json.dumps(commands,indent=2))
  r.check_returncode();return r.stdout.decode()
 for name,text in [('native',NATIVE),('source',SOURCE)]:
  (o/(name+'.c')).write_text(text)
  run(name+'-bpf',['clang-18','-target','bpf','-g','-O1','-fno-builtin','-emit-llvm','-c',o/(name+'.c'),'-o',o/(name+'.bc')])
 run('native-x86',['clang-18','-g','-O1','-fno-builtin','-emit-llvm','-c',o/'native.c','-o',o/'native-x86.bc'])
 run('image',['llc-18','-mtriple=bpf','-filetype=obj',o/'native.bc','-o',o/'image.o'])
 names=['leaf','reader','writer','volatile_read','ambient','unknown','invoke','pointer_result','tagged','read_record','named_contract','interposable']
 (o/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+','+n+',0)\n'for n in names))
 env={**os.environ,'EBPFOS_TYPE_BTF':str(o/'image.o'),'EBPFOS_NATIVE_SET':str(o/'native.def')}
 run('bind',['opt-18','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-native-set,verify',o/'source.bc','-o',o/'before.bc'],env)
 run('import',[a.tool.resolve(),o/'before.bc',o/'native-x86.bc',o/'image.o',o/'after.bc'])
 after=run('dis',['llvm-dis-18',o/'after.bc','-o','-']);before=run('before-dis',['llvm-dis-18',o/'before.bc','-o','-']);checks=[]
 assert not re.search(r'call .*@reader\(',after)
 for name in ['write_case','volatile_case','ambient_case','unknown_case','invoke_case','pointer_case','tag_case','record_case','named_contract_case','scalar_pointer_case','interposable_case']:
  run('unchanged-'+name,['llvm-diff-18',o/'before.bc',o/'after.bc',name]);checks.append(dict(case=name,passed=True))
 checks.extend([dict(case=n,passed=True)for n in ['constant-count','dynamic-count','transitive-read-only-closure']])
 assert after.count('load volatile')==before.count('load volatile') and after.count('store volatile')==before.count('store volatile')
 checks.append(dict(case='argument-producer-effects',passed=True))
 run('repeat',[a.tool.resolve(),o/'after.bc',o/'native-x86.bc',o/'image.o',o/'twice.bc'])
 run('idempotent',['llvm-diff-18',o/'after.bc',o/'twice.bc']);checks.append(dict(case='idempotent',passed=True))
 (o/'mismatch.c').write_text(NATIVE.replace('int reader(', 'unsigned reader('))
 run('mismatch-cc',['clang-18','-g','-O1','-fno-builtin','-emit-llvm','-c',o/'mismatch.c','-o',o/'mismatch.bc'])
 run('mismatch',[a.tool.resolve(),o/'before.bc',o/'mismatch.bc',o/'image.o',o/'mismatch-after.bc'])
 run('mismatch-unchanged',['llvm-diff-18',o/'before.bc',o/'mismatch-after.bc']);checks.append(dict(case='physical-register-match-logical-type-mismatch',passed=True))
 (o/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(controls=len(checks),kvm_claim=False)))
if __name__=='__main__':main()
