"""Base-address comparisons do not expose nested callback layouts."""

import argparse,json,subprocess

from pathlib import Path

commands=[]

def run(name,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 commands.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(commands))
 assert q.returncode==0,(name,q.stderr);return q.stdout

schema='struct inner { int (*callback)(int); }; struct outer { struct inner cell; unsigned long count; }; struct outer token={0};\n'

cases=[('equal','int observe(void*p){return p==&token;}',True),('unequal','int observe(void*p){return p!=&token;}',True),
 ('field','int observe(void*p){return *(unsigned long volatile*)&token.count!=0;}',False),
 ('callback','int observe(void*p){return token.cell.callback(1);}',False),
 ('escape','void *observe(void){return &token;}',False),
 ('offset','int observe(void*p){return p==&token.count;}',False),
 ('integer','unsigned long observe(void){return (unsigned long)&token;}',False),
 ('opaque','int observe(void*p){__asm__ volatile("opaque":::"memory");return p==&token;}',False),
 ('extent','int observe(void*p){return p==&token;}',False)]


def main():
    global a, accepted, body, name, p, row, rows, source, v
    p=argparse.ArgumentParser()
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--encoder',type=Path,required=True)
    p.add_argument('--pahole',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'image.c').write_text(schema+'int main(void){return 0;}\n')
    run('native',['clang-18','-O0','-g','-fno-pie','-no-pie',a.out/'image.c','-o',a.out/'image'])
    run('btf',[a.pahole.resolve(),'-J','--btf_features=var,global_var',a.out/'image'])
    run('raw',['llvm-objcopy-18','--dump-section=.BTF='+str(a.out/'image.btf'),a.out/'image',a.out/'copy'])
    run('views',[a.encoder.resolve(),a.out/'image',a.out/'image.btf','--typed-storage'])
    for name,body,accepted in cases:
     source=schema.replace('(*callback)(int)','(*callback)(long)')
     if name=='extent':source=source.replace('unsigned long count;','unsigned long count, extra;')
     (a.out/(name+'.c')).write_text(source+body+'\n')
     run(name+'-cc',['clang-18','-O2','-g','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
     rows=json.loads(run(name+'-bind',[a.tool.resolve(),a.out/(name+'.bc'),a.out/'image.btf',a.out/(name+'-out.bc')]))
     row=next(v for v in rows if v['symbol']=='token');assert (row['status']=='typed kernel symbol')==accepted,(name,rows)
     if accepted:run(name+'-unchanged',['llvm-diff-18',a.out/(name+'.bc'),a.out/(name+'-out.bc'),'observe'])
    print(json.dumps(dict(cases=len(cases),accepted=2,refused=7,source_operations_unchanged=True)))
