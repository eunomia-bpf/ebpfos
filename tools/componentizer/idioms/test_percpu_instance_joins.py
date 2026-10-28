"""Source CPU joins preserve selected indices and retain unsupported inputs."""

import argparse,ctypes,json,subprocess

from pathlib import Path

commands=[]

def run(args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);commands.append(dict(argv=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout

def leaf(name,cpu,kind='load',table='__per_cpu_offset'):
 return ' %'+name+'idx = zext i32 %'+cpu+' to i64\n %'+name+'slot = getelementptr [8 x i64], ptr @'+table+', i64 0, i64 %'+name+'idx\n %'+name+' = '+kind+' i64, ptr %'+name+'slot, align 8\n'

def finish(offset):return ' %bits = add i64 '+offset+', ptrtoint (ptr @template to i64)\n %address = inttoptr i64 %bits to ptr\n %answer = trunc i64 '+offset+' to i32\n ret i32 %answer\n}\n'

cases=[]

libs=[]

pairs=0


def main():
    global a, arm, condition, cpu, expected, extra, fn, header, i, ir, kind, l, lib, matched, mixed, name, other, output, p, pairs, path, select, summary, table, tail, text, value, want, x
    p=argparse.ArgumentParser()
    p.add_argument('--reader',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    header='target datalayout = "e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n@template = global i64 0\n@__per_cpu_offset = constant [8 x i64] ['+', '.join('i64 '+str(i)for i in range(8))+']\n@other = constant [8 x i64] zeroinitializer\n'
    for name,mixed,select in [('same_phi',False,False),('mixed_phi',True,False),('same_select',False,True),('mixed_select',True,True)]:
     ir='define i32 @'+name+'(i32 %a, i32 %b, i1 %condition) {\n'
     if select:ir+=leaf('left','a')+leaf('right','b'if mixed else'a')+' %offset = select i1 %condition, i64 %left, i64 %right\n'
     else:ir+=' br i1 %condition, label %yes, label %no\nyes:\n'+leaf('left','a')+' br label %join\nno:\n'+leaf('right','b'if mixed else'a')+' br label %join\njoin:\n %offset = phi i64 [ %left, %yes ], [ %right, %no ]\n'
     cases.append((name,ir+finish('%offset'),True))
    for name,tail in [('nested_select',' %offset = select i1 %condition, i64 %first, i64 %right\n'),('shared_select',' %offset = select i1 %condition, i64 %first, i64 %first\n')]:
     ir='define i32 @'+name+'(i32 %a, i32 %b, i1 %condition) {\n'+leaf('left','a')+leaf('right','b')+' %first = select i1 %condition, i64 %left, i64 %right\n'+tail
     cases.append((name,ir+finish('%offset'),True))
    for name,kind,table,extra in [('volatile','load volatile','__per_cpu_offset',''),('atomic','load atomic','__per_cpu_offset',''),('foreign','load','other',''),('arithmetic','load','__per_cpu_offset',' %changed = add i64 %left, 1\n'),('undefined','load','__per_cpu_offset','')]:
     l=leaf('left','a',kind,table)
     if kind=='load atomic':l=l.replace('ptr %leftslot, align','ptr %leftslot monotonic, align')
     value='%changed'if extra else'%left';ir='define i32 @'+name+'(i32 %a, i32 %b, i1 %condition) {\n'+l+extra+' %offset = select i1 %condition, i64 '+value+', i64 '+('undef'if name=='undefined'else value)+'\n';cases.append((name,ir+finish('%offset'),False))
    cases.append(('cycle','define i32 @cycle(i32 %a, i32 %b, i1 %condition) {\n'+leaf('left','a')+' br label %loop\nloop:\n %offset = phi i64 [ %left, %0 ], [ %offset, %loop ]\n br i1 %condition, label %done, label %loop\ndone:\n'+finish('%offset'),False))
    text=header+''.join(x[1]for x in cases)
    (a.out/'source.ll').write_text(text)
    run(['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
    output=run([a.reader.resolve(),a.out/'source.bc',a.out/'after.bc'])
    matched={l.split('\t')[0]for l in output.splitlines()}
    expected={x[0]for x in cases if x[2]}
    assert matched==expected,(matched,expected)
    for arm in ['source','after']:
     path=(a.out/(arm+'.so')).resolve();run(['clang-18','-target','x86_64-linux-gnu','-O2','-shared','-fPIC',a.out/(arm+'.bc'),'-o',path]);lib=ctypes.CDLL(str(path));libs.append(lib)
     for name in expected:fn=getattr(lib,name);fn.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_bool];fn.restype=ctypes.c_uint32
    for cpu in range(8):
     for other in range(8):
      for condition in [False,True]:
       for name in expected:
        want=cpu if name.startswith('same')or condition else other
        assert getattr(libs[0],name)(cpu,other,condition)==getattr(libs[1],name)(cpu,other,condition)==want;pairs+=1
    summary=dict(positive_cases=len(expected),refusal_cases=len(cases)-len(expected),host_index_pairs=pairs,scope='CPU-index selection only; no Linux body execution')
    (a.out/'summary.json').write_text(json.dumps(summary))
    print(json.dumps(summary))
