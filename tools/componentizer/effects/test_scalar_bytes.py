#!/usr/bin/env python3
"""Byte offsets retain declared integer storage, never pointer-cell or bound facts."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE='''int entry(unsigned long *p,unsigned long n,unsigned long x){
 ((unsigned char *)p)[n>>3]=x&7;return 1;}
'''
RECORD='''struct record {unsigned long flags,other;};
int entry(struct record *p,unsigned long n,unsigned long x){
 ((unsigned char *)&p->flags)[n>>3]=x&7;return 1;}
'''
ASSEMBLY='''int entry(unsigned long *p,unsigned long n,unsigned long x){
 unsigned char *byte=((unsigned char *)p)+(n>>3);
 asm volatile("lock orb %b1,%0":"+m"(*byte):"q"((unsigned char)x):"memory","cc");return 1;}
'''


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','before-reader','host','full-host','out']:parser.add_argument('--'+name,type=Path,required=True)
 args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);rows=[];commands=[];reports={};previous={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));p=subprocess.run(argv,input=data,capture_output=True,text=True)
  commands.append(dict(label=label,argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));p.check_returncode();return p.stdout
 cases=[
 ('original','original',SOURCE,True,True,True),
 ('return','original',SOURCE.replace('return 1;','return 9;'),True,True,True),
 ('location','original','\n/* moved */\n'+SOURCE,True,True,True),
 ('narrow','original',SOURCE.replace('x&7','x&3'),True,True,True),
 ('wide','original',SOURCE.replace('x&7','x&15'),False,True,True),
 ('index','original',SOURCE.replace('n>>3','(n>>3)+1'),False,True,True),
 ('stride','original',SOURCE.replace('n>>3','n>>4'),False,True,True),
 ('signed','original',SOURCE.replace('unsigned long *p','long *p'),False,True,True),
 ('word32','word32',SOURCE.replace('unsigned long *p','unsigned *p'),True,True,True),
 ('qualifier','original',SOURCE.replace('unsigned long *p','volatile unsigned long *p'),False,True,True),
 ('record-field','record-field',RECORD,True,True,True),
 ('record-other','record-field',RECORD.replace('&p->flags','&p->other'),False,True,True),
 ('record-layout','record-field',RECORD.replace('flags,other','flags,renamed'),False,True,True),
 ('aggregate','aggregate',RECORD.replace('&p->flags','p'),False,False,True),
 ('pointer','pointer',SOURCE.replace('unsigned long *p','void **p'),False,False,True),
 ('float','float',SOURCE.replace('unsigned long *p','double *p'),False,False,True),
 ('erased','erased',SOURCE.replace('unsigned long *p','unsigned long p').replace('(unsigned char *)p','(unsigned char *)(p+1)'),False,False,True),
 ('assembly','assembly',ASSEMBLY,True,True,True),
 ('assembly-index','assembly',ASSEMBLY.replace('n>>3','n>>4'),False,True,True),
 ('assembly-value','assembly',ASSEMBLY.replace('(unsigned char)x','(unsigned char)(x+1)'),False,True,True),
 ('word16','word16',SOURCE.replace('unsigned long *p','unsigned short *p'),True,True,True),
 ('word128','word128',SOURCE.replace('unsigned long *p','unsigned __int128 *p'),True,True,True),
 ('negative','negative',SOURCE.replace('n>>3','-1'),False,False,True),
 ('loop','loop',SOURCE.replace('((unsigned char *)p)[n>>3]=x&7;', 'for(unsigned long j=0;j<n;j++)((unsigned char *)p)[j]=x&7;'),True,True,True),
 ('loop-bound','loop',SOURCE.replace('((unsigned char *)p)[n>>3]=x&7;', 'for(unsigned long j=0;j<n+1;j++)((unsigned char *)p)[j]=x&7;'),False,True,True),
 ('tagged','tagged',SOURCE.replace('unsigned long *p','unsigned long __attribute__((btf_type_tag("user"))) *p'),True,True,True),
 ('tag-removed','tagged',SOURCE,False,True,True),
 ('tag-changed','tagged',SOURCE.replace('unsigned long *p','unsigned long __attribute__((btf_type_tag("rcu"))) *p'),False,True,True),
 ('integer-cell-dereference','integer-cell-dereference','struct item {unsigned long value;};\nint entry(unsigned long *p,unsigned long n,unsigned long x){unsigned long bits=*(unsigned long *)(((unsigned char *)p)+n);((struct item *)bits)->value=x&7;return 1;}',False,False,True),
 ('pointer-cell-dereference','pointer-cell-dereference','struct item {unsigned long value;};\nint entry(struct item **p,unsigned long n,unsigned long x){struct item *item=*(struct item **)(((unsigned char *)p)+n);item->value=x&7;return 1;}',False,False,True),
 ('copy','copy','int entry(unsigned long *p,unsigned long *q,unsigned long n){__builtin_memcpy(((unsigned char *)p)+n,((unsigned char *)q)+n,8);return 1;}',True,True,True),
 ('copy-shifted-source','copy','int entry(unsigned long *p,unsigned long *q,unsigned long n){__builtin_memcpy(((unsigned char *)p)+n,((unsigned char *)q)+n+1,8);return 1;}',False,False,True),
 ('copy-too-wide','copy-too-wide','int entry(unsigned long *p,unsigned long *q,unsigned long n){__builtin_memcpy(((unsigned char *)p)+n,((unsigned char *)q)+n,16);return 1;}',False,False,True),
 ('full','full',SOURCE,True,True,False),
 ('full-return','full',SOURCE.replace('return 1;','return 9;'),False,True,False),
 ]
 for name,family,source,allowed,complete,shared in cases:
  work=out/name;work.mkdir(exist_ok=True);(work/'source.c').write_text(source)
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',work/'source.c','-o',work/'frontend.bc'])
  ir=work/'source.bc';run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',work/'frontend.bc','-o',ir])
  for side,reader in [('before',args.before_reader),('after',args.reader)]:run(name+'-'+side,[reader.resolve(),'--input',ir,'--function','entry',*(['--shared-state']if shared else []),'--output',work/(side+'.json')])
  before=json.loads((work/'before.json').read_text());after=json.loads((work/'after.json').read_text());reports.setdefault(family,after);previous.setdefault(family,before);host=args.host if shared else args.full_host
  own=compare(after,after);actual_self=json.loads(run(name+'-self-host',[host.resolve()],json.dumps(dict(old=after,new=after))))
  result=compare(reports[family],after);actual=json.loads(run(name+'-host',[host.resolve()],json.dumps(dict(old=reports[family],new=after))))
  assert after['complete']==own['allowed']==actual_self['allowed']==complete,(name,after['unresolved'])
  assert result['allowed']==actual['allowed']==allowed,(name,result,actual)
  for view in after.get('source_scalar_byte_views',{}).values():assert view['extent_proved']is False and view['element_identity_proved']is False
  old=compare(previous[family],before)
  rows.append(dict(case=name,before_complete=int(before['complete']),before_allowed=int(old['allowed']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
  with(out/'controls.csv').open('w')as f:
   writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))
if __name__=='__main__':main()
